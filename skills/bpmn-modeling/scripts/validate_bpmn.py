"""Validates a BPMN model by initializing the navigator.

Loads the BPMN schema and hierarchy, then initializes the navigator
with the given data file. Outputs basic statistics about the loaded
process description.

Exit Codes:
    0: Validation successful
    1: Validation failed

Usage:
    python validate_bpmn.py <data_file> [validation_level]

Layout assumption:
    This script expects a sibling ``references/`` directory containing
    ``bpmn-schema.md``, ``bpmn-hierarchy.md`` and ``rules/``::

        <root>/
            scripts/validate_bpmn.py
            references/
                bpmn-schema.md
                bpmn-hierarchy.md
                rules/*.md

    ``<root>`` is derived from ``__file__``; no absolute path or CLI
    argument for the metadata directory is required.

Libraries:
    In the release package the libraries (bpmn_lib, basic_framework) are
    bundled in ``<root>/lib/`` and take precedence over anything installed
    in the Python environment. In the development checkout there is no
    ``lib/``; the libraries come from the active venv.

Validation Levels:
    The optional third argument selects which rule set is applied. If
    omitted, "spec_v2" is used.

    spec_v2 (default):
        Applies all rules required by the BPMN 2.0 specification
        (includes the basic rule set).
    best_practice:
        Applies spec_v2 rules plus additional best-practice rules
        recommended for clean, maintainable BPMN models.
    personal:
        Applies the best_practice rule set, additionally includes any
        rule explicitly marked as ``personal: include`` and skips any
        rule marked as ``personal: skip``. Useful for project- or
        author-specific rule customizations.
"""

import logging
import sys
import re
from pathlib import Path

LIB_DIR: Path = Path(__file__).resolve().parent.parent / "lib"
if LIB_DIR.is_dir():
    sys.path.insert(0, str(LIB_DIR))

from basic_framework import (
    proc_frame_start,
    proc_frame_end
)
from basic_framework.proc_frame import log_and_raise
from bpmn_lib.navigator import create_navigator
from bpmn_lib.validation import BPMNValidationError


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
    skill_md: Path = Path(__file__).resolve().parent.parent / "SKILL.md"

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
    """Main function - initializes navigator and outputs statistics."""
    #proc_frame_start("validate_bpmn", get_version(), "config.ini")
    proc_frame_start("validate_bpmn", get_version(), level=logging.ERROR)

    try:
        if len(sys.argv) < 2:
            log_and_raise(ValueError("Usage: python validate_bpmn.py <data_file> [validation_level]"))

        print(f"Validating BPMN model...")

        data_file: str = sys.argv[1]
        validation_level: str = sys.argv[2] if len(sys.argv) >= 3 else "spec_v2"
        metadata_dir: Path = (Path(__file__).parent.parent / "references").resolve()

        # Create navigator via bpmn_lib
        navigator = create_navigator(
            skill_dir=str(metadata_dir),
            data_file=data_file,
            validation_level=validation_level,
            report_target=sys.stdout,
        )

        # Output statistics
        element_count = len(navigator.m_element_mapping)
        process_count = len(navigator.m_process_elements)

        print(f"Validation successful.")
        proc_frame_end()

    except BPMNValidationError as e:
        print(f"Validation failed: {e}")
        sys.exit(1)

    except Exception as e:
        print(f"System error: {e}")
        sys.exit(2)


if __name__ == "__main__":
    main()
