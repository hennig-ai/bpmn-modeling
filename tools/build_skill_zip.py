"""Builds the release ZIP of the skill.

The ZIP contains the skill files and the libraries pinned in
pyproject.toml. The libraries are installed unpacked into ``lib/``, so the
skill runs without any installation step and without network access::

    bpmn-modeling/
        SKILL.md
        LICENSE
        pyproject.toml
        references/
        scripts/
        lib/            bpmn_lib, basic_framework (pinned versions)

Usage:
    python tools/build_skill_zip.py

Output:
    dist/bpmn-modeling-skill.zip

Requirements:
    Python 3.11+ (tomllib), pip, network access to PyPI.

The build fails if a dependency in pyproject.toml is not an exact pin
(name==version), if a library is not available as pure-Python wheel for
the target Python, or if lib/ ends up with anything other than exactly
the pinned distributions (e.g. an unpinned transitive dependency).

The libraries are staged in a fresh directory below the system temp
folder; it is not removed by this script.
"""

import os
import re
import subprocess
import sys
import tempfile
import tomllib
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Set

from basic_framework.proc_frame import log_and_raise

REPO_ROOT: Path = Path(__file__).resolve().parent.parent
PYPROJECT: Path = REPO_ROOT / "pyproject.toml"
ZIP_PATH: Path = REPO_ROOT / "dist" / "bpmn-modeling-skill.zip"
ZIP_PREFIX: str = "bpmn-modeling"

SKILL_FILES: List[str] = ["SKILL.md", "LICENSE", "pyproject.toml"]
SKILL_DIRS: List[str] = ["references", "scripts"]
EXCLUDED_DIRS: Set[str] = {"__pycache__"}

# Oldest Python the skill has to run on (Claude Cowork VM: Python 3.10).
TARGET_PYTHON: str = "3.10"

PIN_PATTERN: re.Pattern[str] = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)==([A-Za-z0-9.]+)$")


def normalize_name(name: str) -> str:
    """Normalizes a distribution name according to PEP 503."""
    return re.sub(r"[-_.]+", "-", name).lower()


def read_pins() -> Dict[str, str]:
    """Reads the dependencies from pyproject.toml; each must be an exact pin.

    Returns:
        Mapping of normalized distribution name to pinned version.
    """
    with PYPROJECT.open("rb") as file:
        data: Dict[str, Any] = tomllib.load(file)

    if "project" not in data or "dependencies" not in data["project"]:
        log_and_raise(ValueError(f"[project].dependencies missing in {PYPROJECT}"))

    dependencies: List[str] = data["project"]["dependencies"]
    if not dependencies:
        log_and_raise(ValueError(f"[project].dependencies is empty in {PYPROJECT}"))

    pins: Dict[str, str] = {}
    for dependency in dependencies:
        match = PIN_PATTERN.match(dependency.strip())
        if match is None:
            log_and_raise(ValueError(
                f"Dependency '{dependency}' in {PYPROJECT} is not an exact pin (name==version)"
            ))
        pins[normalize_name(match.group(1))] = match.group(2)
    return pins


def install_libs(pins: Dict[str, str], lib_dir: Path) -> None:
    """Installs the pinned libraries unpacked into lib_dir.

    Only pure-Python wheels compatible with TARGET_PYTHON are accepted.
    """
    requirements: List[str] = [f"{name}=={version}" for name, version in pins.items()]
    command: List[str] = [
        sys.executable, "-m", "pip", "install",
        "--target", str(lib_dir),
        "--only-binary=:all:",
        "--platform", "any",
        "--python-version", TARGET_PYTHON,
        "--no-compile",
        "--disable-pip-version-check",
        *requirements,
    ]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        log_and_raise(RuntimeError(
            f"pip install into {lib_dir} failed:\n{result.stdout}\n{result.stderr}"
        ))


def verify_libs(pins: Dict[str, str], lib_dir: Path) -> None:
    """Checks that lib_dir contains exactly the pinned distributions."""
    installed: Dict[str, str] = {}
    for dist_info in lib_dir.glob("*.dist-info"):
        name, version = dist_info.name.removesuffix(".dist-info").rsplit("-", 1)
        installed[normalize_name(name)] = version

    if installed != pins:
        log_and_raise(ValueError(
            "lib/ does not match the pins in pyproject.toml. Every runtime dependency, "
            "including transitive ones, must be pinned.\n"
            f"  pinned:    {pins}\n"
            f"  installed: {installed}"
        ))


def add_tree(archive: zipfile.ZipFile, source_dir: Path, arc_root: str) -> None:
    """Adds source_dir recursively to the archive below arc_root."""
    if not source_dir.is_dir():
        log_and_raise(FileNotFoundError(f"Directory not found: {source_dir}"))

    for root, dirs, files in os.walk(source_dir):
        dirs[:] = sorted(d for d in dirs if d not in EXCLUDED_DIRS)
        for filename in sorted(files):
            path: Path = Path(root) / filename
            archive.write(path, f"{arc_root}/{path.relative_to(source_dir).as_posix()}")


def main() -> None:
    pins: Dict[str, str] = read_pins()
    print("Pinned libraries:")
    for name, version in pins.items():
        print(f"  {name}=={version}")

    staging_dir: Path = Path(tempfile.mkdtemp(prefix="bpmn-skill-build-"))
    lib_dir: Path = staging_dir / "lib"
    print(f"Staging: {staging_dir}")

    install_libs(pins, lib_dir)
    verify_libs(pins, lib_dir)

    ZIP_PATH.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(ZIP_PATH, "w", zipfile.ZIP_DEFLATED) as archive:
        for filename in SKILL_FILES:
            archive.write(REPO_ROOT / filename, f"{ZIP_PREFIX}/{filename}")
        for dirname in SKILL_DIRS:
            add_tree(archive, REPO_ROOT / dirname, f"{ZIP_PREFIX}/{dirname}")
        add_tree(archive, lib_dir, f"{ZIP_PREFIX}/lib")

    print(f"Created: {ZIP_PATH}")


if __name__ == "__main__":
    main()
