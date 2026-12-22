"""Re-layouts exported .bpmn files with the vendored bpmn-auto-layout library.

The exporter's own layouter in bpmn_auto_layout.py always produces a complete
DI. This module optionally replaces its coordinates with those of bpmn-auto-layout
(bpmn.io), which routes edges around obstacles and therefore avoids the edge/shape
collisions the built-in layouter cannot detect.

The library is JavaScript and needs Node.js. It is vendored under vendor/, so the
only environment variable is whether ``node`` is installed. All files of one export
are laid out in a single Node.js process (scripts/node_layout_batch.mjs): starting
Node.js and loading the library once per file dominated the export time of models
with many processes.

    auto    Use the vendored library when Node.js is available, otherwise fall
            back to the built-in layouter. The fallback is announced in the log.
    node    Require the vendored library; abort when Node.js is missing.
    python  Always use the built-in layouter, even when Node.js is available.

Fail-fast boundary: a missing or too-old Node.js is an environment property and
leads to the announced fallback in ``auto`` mode. Everything else - a non-zero
exit code, unparsable output, a result that lost elements - is an error and is
raised, never silently swallowed. Otherwise a broken layouter would look like a
working one for months.
"""

import json
import os
import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

from basic_framework.proc_frame import log_msg, log_and_raise

LAYOUT_MODE_AUTO: str = "auto"
LAYOUT_MODE_NODE: str = "node"
LAYOUT_MODE_PYTHON: str = "python"
LAYOUT_MODES: frozenset[str] = frozenset({
    LAYOUT_MODE_AUTO, LAYOUT_MODE_NODE, LAYOUT_MODE_PYTHON,
})

# The vendored library declares this minimum in its package.json engines field.
MIN_NODE_VERSION: tuple[int, int] = (22, 12)

# Provenance of vendor/node_modules; see vendor/README.md for the update procedure.
LIBRARY_VERSION: str = "2.0.0-alpha.2"
LIBRARY_COMMIT: str = "5e67a72e7caf028091d3d5eae98b9da270b88e56"

# The batch script imports layoutProcess from this module of the vendored library.
VENDOR_LIBRARY_PARTS: tuple[str, ...] = (
    "vendor", "node_modules", "bpmn-auto-layout", "dist", "index.js",
)
BATCH_SCRIPT_NAME: str = "node_layout_batch.mjs"

# A single diagram lays out in well under a second; this only guards against a
# hang. The batch run gets this budget once per file it lays out.
SUBPROCESS_TIMEOUT_SECONDS: int = 120

BPMNDI_NS: str = "http://www.omg.org/spec/BPMN/20100524/DI"


class NodeLayoutEngine:
    """Applies the vendored bpmn-auto-layout to written .bpmn files."""

    def __init__(self, mode: str) -> None:
        """Initializes the engine for one export run.

        Args:
            mode: One of LAYOUT_MODES.

        Raises:
            ValueError: If mode is not a known layout mode.
        """
        if mode not in LAYOUT_MODES:
            log_and_raise(ValueError(
                f"Unknown layout mode '{mode}'; expected one of {sorted(LAYOUT_MODES)}"
            ))

        self._mode: str = mode
        self._project_root: Path = Path(__file__).parent.parent
        self._library_path: Path = self._project_root.joinpath(*VENDOR_LIBRARY_PARTS)
        self._batch_script_path: Path = Path(__file__).parent / BATCH_SCRIPT_NAME
        # Resolved on first use: the availability probe spawns a process, and the
        # answer cannot change during a single export run.
        self._node_executable: str | None = None
        self._availability_checked: bool = False
        self._unavailable_reason: str = ""
        # The chosen layouter is announced once per run, not once per file.
        self._announcement: str = ""

    def is_active(self) -> bool:
        """Reports whether written files will be re-layouted.

        In ``auto`` mode this probes the environment once and logs the outcome, so
        every export states which layouter produced the diagrams.

        Returns:
            True if apply_all() will re-layout, False if the built-in layouter stands.

        Raises:
            Exception: In ``node`` mode when Node.js is unavailable.
        """
        if self._mode == LAYOUT_MODE_PYTHON:
            self._announce("Layout: built-in layouter (mode 'python')")
            return False

        available: bool = self._probe_availability()

        if available:
            self._announce(
                f"Layout: bpmn-auto-layout {LIBRARY_VERSION} "
                f"(commit {LIBRARY_COMMIT[:12]}) via {self._node_executable}"
            )
            return True

        if self._mode == LAYOUT_MODE_NODE:
            log_and_raise(RuntimeError(
                f"Layout mode 'node' requires Node.js >= "
                f"{MIN_NODE_VERSION[0]}.{MIN_NODE_VERSION[1]}, but {self._unavailable_reason}. "
                f"Install Node.js or use --layout=auto to fall back to the built-in layouter."
            ))

        self._announce(
            f"Layout: built-in layouter - {self._unavailable_reason}. "
            f"Install Node.js >= {MIN_NODE_VERSION[0]}.{MIN_NODE_VERSION[1]} "
            f"for collision-free edge routing."
        )
        return False

    def announcement(self) -> str:
        """Returns which layouter was used, for reporting to the caller.

        Returns:
            The announcement line, empty until the first file was written.
        """
        return self._announcement

    def _announce(self, message: str) -> None:
        """Logs the chosen layouter once per export run.

        Args:
            message: The line to log.
        """
        if self._announcement:
            return
        self._announcement = message
        log_msg(message)

    def apply_all(self, file_paths: list[Path]) -> bool:
        """Re-layouts the written .bpmn files of one export in place.

        Node.js is started once for all files. Every result is verified before any
        file is replaced, so a rejected result leaves all files from the built-in
        layouter untouched.

        Args:
            file_paths: The .bpmn files to re-layout.

        Returns:
            True if the files were re-layouted, False if the built-in layout stands.

        Raises:
            Exception: If the layouter fails or returns an unusable result.
        """
        if not self.is_active() or len(file_paths) == 0:
            return False

        jobs: list[tuple[Path, Path]] = [
            (file_path, file_path.with_suffix(".bpmn.relayout")) for file_path in file_paths
        ]
        try:
            self._run_batch(jobs)
            for source_path, candidate_path in jobs:
                self._verify_result(source_path, candidate_path)
        except Exception:
            # A rejected candidate must not stay behind next to the export. The
            # exception was logged where it was raised and is passed on unchanged.
            for _, candidate_path in jobs:
                if candidate_path.is_file():
                    candidate_path.unlink()
            raise

        # os.replace is atomic on Windows and POSIX alike: each file is either the
        # old or the new one, never a half-written mixture.
        for source_path, candidate_path in jobs:
            os.replace(candidate_path, source_path)
            log_msg(f"Re-layouted: {source_path}")
        return True

    def _probe_availability(self) -> bool:
        """Determines once whether the vendored library can run.

        Returns:
            True if a suitable Node.js and the vendored CLI are present.

        Raises:
            Exception: If the vendored library is missing from the repository.
        """
        if self._availability_checked:
            return self._node_executable is not None

        self._availability_checked = True

        # Library and batch script ship with the skill. Their absence is a broken
        # checkout, not a property of the machine, and must not hide behind the
        # fallback.
        if not self._library_path.is_file():
            log_and_raise(FileNotFoundError(
                f"Vendored bpmn-auto-layout not found at {self._library_path}. "
                f"The repository is incomplete; see vendor/README.md."
            ))
        if not self._batch_script_path.is_file():
            log_and_raise(FileNotFoundError(
                f"Layout batch script not found at {self._batch_script_path}. "
                f"The skill is incomplete."
            ))

        executable: str | None = shutil.which("node")
        if executable is None:
            self._unavailable_reason = "Node.js was not found on PATH"
            return False

        version: tuple[int, int] = self._query_node_version(executable)
        if version < MIN_NODE_VERSION:
            self._unavailable_reason = (
                f"Node.js {version[0]}.{version[1]} is too old"
            )
            return False

        self._node_executable = executable
        return True

    def _query_node_version(self, executable: str) -> tuple[int, int]:
        """Reads major and minor version from ``node --version``.

        Args:
            executable: Path to the node binary.

        Returns:
            Major and minor version.

        Raises:
            Exception: If node cannot be run or its output is not parsable.
        """
        try:
            completed: subprocess.CompletedProcess[str] = subprocess.run(
                [executable, "--version"],
                capture_output=True,
                text=True,
                timeout=SUBPROCESS_TIMEOUT_SECONDS,
                check=False,
            )
        except OSError as error:
            log_and_raise(RuntimeError(f"Could not run '{executable} --version': {error}"))
        except subprocess.TimeoutExpired:
            log_and_raise(RuntimeError(f"'{executable} --version' did not return in time"))

        if completed.returncode != 0:
            log_and_raise(RuntimeError(
                f"'{executable} --version' failed with exit code {completed.returncode}: "
                f"{completed.stderr.strip()}"
            ))

        # Format is "vMAJOR.MINOR.PATCH", e.g. "v22.18.0".
        raw: str = completed.stdout.strip()
        if not raw.startswith("v"):
            log_and_raise(ValueError(f"Unexpected output of 'node --version': {raw!r}"))

        parts: list[str] = raw[1:].split(".")
        if len(parts) < 2:
            log_and_raise(ValueError(f"Unexpected output of 'node --version': {raw!r}"))

        try:
            return int(parts[0]), int(parts[1])
        except ValueError:
            log_and_raise(ValueError(f"Unexpected output of 'node --version': {raw!r}"))

    def _run_batch(self, jobs: list[tuple[Path, Path]]) -> None:
        """Runs the vendored layouter once for all jobs.

        Args:
            jobs: Pairs of (.bpmn file to read, where its layouted result is written).

        Raises:
            Exception: If the layouter cannot be run, exits non-zero or leaves a
                result missing.
        """
        if self._node_executable is None:
            log_and_raise(RuntimeError("Node.js executable was not resolved"))

        command: list[str] = [self._node_executable, str(self._batch_script_path)]
        payload: str = json.dumps([
            {"input": str(source_path), "output": str(target_path)}
            for source_path, target_path in jobs
        ])
        timeout_seconds: int = SUBPROCESS_TIMEOUT_SECONDS * len(jobs)

        try:
            completed: subprocess.CompletedProcess[str] = subprocess.run(
                command,
                input=payload,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=timeout_seconds,
                check=False,
            )
        except OSError as error:
            log_and_raise(RuntimeError(f"Could not run bpmn-auto-layout: {error}"))
        except subprocess.TimeoutExpired:
            log_and_raise(RuntimeError(
                f"bpmn-auto-layout did not finish {len(jobs)} file(s) within "
                f"{timeout_seconds}s"
            ))

        # The layouter reports every element it could not place on stderr. These are
        # findings about the model, so they belong in the log rather than being dropped.
        for line in completed.stderr.splitlines():
            if line.strip():
                log_msg(f"bpmn-auto-layout: {line.strip()}")

        if completed.returncode != 0:
            log_and_raise(RuntimeError(
                f"bpmn-auto-layout failed with exit code {completed.returncode}: "
                f"{completed.stderr.strip()}"
            ))

        for _, target_path in jobs:
            if not target_path.is_file():
                log_and_raise(FileNotFoundError(
                    f"bpmn-auto-layout reported success but wrote no {target_path}"
                ))

    def _verify_result(self, source_path: Path, candidate_path: Path) -> None:
        """Rejects a result that is unparsable or lost diagram elements.

        The published npm release of this library silently drops pools, lanes and
        their elements. That failure mode is invisible in the exit code, so the
        result is compared against the input before it is accepted.

        Args:
            source_path: The file produced by the built-in layouter.
            candidate_path: The file produced by the vendored layouter.

        Raises:
            Exception: If the candidate is unusable.
        """
        source_shapes, source_edges = self._count_di_elements(source_path)
        candidate_shapes, candidate_edges = self._count_di_elements(candidate_path)

        if candidate_shapes < source_shapes or candidate_edges < source_edges:
            log_and_raise(RuntimeError(
                f"bpmn-auto-layout lost diagram elements for {source_path}: "
                f"{source_shapes} shapes / {source_edges} edges before, "
                f"{candidate_shapes} / {candidate_edges} after. Result rejected; "
                f"the built-in layout stands. Use --layout=python to skip this step."
            ))

    def _count_di_elements(self, file_path: Path) -> tuple[int, int]:
        """Counts BPMNShape and BPMNEdge entries of a .bpmn file.

        Args:
            file_path: The file to read.

        Returns:
            Number of shapes and number of edges.

        Raises:
            Exception: If the file is not parsable XML.
        """
        try:
            root: ET.Element = ET.parse(str(file_path)).getroot()
        except ET.ParseError as error:
            log_and_raise(ValueError(f"{file_path} is not parsable BPMN XML: {error}"))

        shapes: int = len(list(root.iter(f"{{{BPMNDI_NS}}}BPMNShape")))
        edges: int = len(list(root.iter(f"{{{BPMNDI_NS}}}BPMNEdge")))
        return shapes, edges
