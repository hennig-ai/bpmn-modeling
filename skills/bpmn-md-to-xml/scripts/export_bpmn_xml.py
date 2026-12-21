"""Export BPMN process models from MD files to BPMN 2.0 XML format.

Loads the BPMN schema and hierarchy, then initializes the navigator
with the given data file. Exports all processes as .bpmn files.

Exit Codes:
    0: Export successful
    1: Export failed
    2: System error

Usage:
    python export_bpmn_xml.py <data_file> <output_dir> [--layout=auto|node|python]

Layout modes:
    auto    Default. Re-layout with the vendored bpmn-auto-layout when Node.js is
            available, otherwise use the built-in layouter. The choice is logged.
    node    Require bpmn-auto-layout; abort when Node.js is missing.
    python  Always use the built-in layouter.

References:
    ``create_navigator()`` is handed a ``references/`` directory as
    ``skill_dir`` and reads the schema, the hierarchy and the modelling-rule
    catalogue from fixed names below it. Schema, hierarchy and rules are
    shared with the bpmn-modeling skill and exist only once in the
    repository, in ``skills/bpmn-modeling/references/``::

        skills/
            bpmn-modeling/
                references/          the single source
                    bpmn-schema.md
                    bpmn-hierarchy.md
                    rules/
            bpmn-md-to-xml/
                scripts/export_bpmn_xml.py

    The release build copies them into this skill's own ``references/``.
    The script therefore uses ``<skill>/references/`` when it exists (release
    package) and the bpmn-modeling copy next to this skill otherwise
    (repository). It aborts when neither exists.

Libraries:
    In the release package the libraries (bpmn_lib, basic_framework) are
    bundled in ``<skill>/lib/`` and take precedence over anything installed
    in the Python environment. In the repository there is no ``lib/``; the
    libraries come from the active venv.
"""

import logging
import sys
import re
from pathlib import Path

SKILL_ROOT: Path = Path(__file__).resolve().parent.parent
LIB_DIR: Path = SKILL_ROOT / "lib"
if LIB_DIR.is_dir():
    sys.path.insert(0, str(LIB_DIR))

from basic_framework import proc_frame_start, proc_frame_end
from basic_framework.proc_frame import log_and_raise
from bpmn_lib.navigator import create_navigator

from bpmn_xml_exporter import BpmnXmlExporter
from node_layout_engine import LAYOUT_MODE_AUTO, LAYOUT_MODES

# create_navigator() derives bpmn-schema.md, bpmn-hierarchy.md and rules/ from
# skill_dir itself, so the individual filenames are no longer named here.
# spec_v2 enforces BPMN spec conformance, which the exporter relies on, without
# failing a valid model on the subjective best_practice/personal rules.
VALIDATION_LEVEL: str = "spec_v2"
LAYOUT_ARGUMENT_PREFIX: str = "--layout="

# Release package: copied in by the build. Repository: the single source in the
# bpmn-modeling skill next to this one. See the module docstring.
OWN_REFERENCES_DIR: Path = SKILL_ROOT / "references"
SHARED_REFERENCES_DIR: Path = SKILL_ROOT.parent / "bpmn-modeling" / "references"


def resolve_references_dir() -> Path:
    """Returns the references directory handed to create_navigator().

    Returns:
        ``<skill>/references/`` if it exists, else the bpmn-modeling copy.

    Raises:
        FileNotFoundError: If neither directory exists.
    """
    if OWN_REFERENCES_DIR.is_dir():
        return OWN_REFERENCES_DIR
    if SHARED_REFERENCES_DIR.is_dir():
        return SHARED_REFERENCES_DIR
    log_and_raise(FileNotFoundError(
        f"No references directory found: neither {OWN_REFERENCES_DIR} (release package) "
        f"nor {SHARED_REFERENCES_DIR} (repository) exists"
    ))


def parse_layout_mode(arguments: list[str]) -> str:
    """Extracts the layout mode from the command line arguments.

    Args:
        arguments: The positional and optional arguments after the script name.

    Returns:
        The requested layout mode, or the default when the switch is absent.

    Raises:
        ValueError: If the switch is given more than once or names an unknown mode.
    """
    modes: list[str] = [
        argument[len(LAYOUT_ARGUMENT_PREFIX):]
        for argument in arguments
        if argument.startswith(LAYOUT_ARGUMENT_PREFIX)
    ]

    if len(modes) == 0:
        return LAYOUT_MODE_AUTO

    if len(modes) > 1:
        log_and_raise(ValueError(f"{LAYOUT_ARGUMENT_PREFIX} was given more than once"))

    if modes[0] not in LAYOUT_MODES:
        log_and_raise(ValueError(
            f"Unknown layout mode '{modes[0]}'; expected one of {sorted(LAYOUT_MODES)}"
        ))

    return modes[0]


def get_version() -> str:
    """Reads ``metadata.version`` from the frontmatter of this skill's SKILL.md.

    SKILL.md is the one file that sits next to ``scripts/`` both in the
    repository and in the release package, so it is the version source at
    runtime. (pyproject.toml lives at the repository root and is not part of
    the skill folder.)

    Returns:
        The version number as string (e.g. "5.0.0")

    Raises:
        FileNotFoundError: If SKILL.md is not found
        ValueError: If the frontmatter or the version cannot be extracted
    """
    skill_md: Path = SKILL_ROOT / "SKILL.md"

    if not skill_md.is_file():
        log_and_raise(FileNotFoundError(f"SKILL.md not found: {skill_md}"))

    content: str = skill_md.read_text(encoding="utf-8")
    frontmatter: re.Match[str] | None = re.match(r"^---\r?\n(.*?)\r?\n---", content, re.DOTALL)
    if frontmatter is None:
        log_and_raise(ValueError(f"No frontmatter found in {skill_md}"))

    match: re.Match[str] | None = re.search(
        r'^\s+version:\s*"([^"]+)"\s*$', frontmatter.group(1), re.MULTILINE
    )
    if match is None:
        log_and_raise(ValueError(f"metadata.version not found in {skill_md}"))

    return match.group(1)


def main() -> None:
    """Main function - initializes navigator and exports BPMN XML files."""
    proc_frame_start("export_bpmn_xml", get_version(), level=logging.ERROR)

    try:
        arguments: list[str] = sys.argv[1:]
        layout_mode: str = parse_layout_mode(arguments)
        positional: list[str] = [
            argument for argument in arguments
            if not argument.startswith(LAYOUT_ARGUMENT_PREFIX)
        ]

        if len(positional) < 2:
            log_and_raise(ValueError(
                "Usage: python export_bpmn_xml.py <data_file> <output_dir> "
                "[--layout=auto|node|python]"
            ))

        print("Exporting BPMN model...")

        data_file: str = positional[0]
        output_dir: Path = Path(positional[1])
        references_dir: Path = resolve_references_dir()

        navigator = create_navigator(
            skill_dir=str(references_dir),
            data_file=data_file,
            validation_level=VALIDATION_LEVEL,
            report_target=sys.stdout,
        )

        exporter: BpmnXmlExporter = BpmnXmlExporter(navigator, layout_mode)
        exported_files: list[Path] = exporter.export(output_dir)

        print(exporter.layout_announcement())
        print(f"Export successful. {len(exported_files)} file(s) written to {output_dir}")
        proc_frame_end()

    except Exception as e:
        print(f"Export failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
