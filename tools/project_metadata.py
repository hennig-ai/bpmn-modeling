"""Reads and cross-checks the project metadata used by build and release.

Single sources:
    pyproject.toml              version of the release, pinned libraries
    .claude-plugin/plugin.json  plugin name (its version must match)
    skills/<name>/SKILL.md      one folder per skill (metadata.version must match)

Requirements:
    Python 3.11+ (tomllib).
"""

import json
import re
import tomllib
from pathlib import Path
from typing import Any, Dict, List

from basic_framework.proc_frame import log_and_raise

REPO_ROOT: Path = Path(__file__).resolve().parent.parent
PYPROJECT: Path = REPO_ROOT / "pyproject.toml"
PLUGIN_MANIFEST: Path = REPO_ROOT / ".claude-plugin" / "plugin.json"
SKILLS_DIR: Path = REPO_ROOT / "skills"

PIN_PATTERN: re.Pattern[str] = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)==([A-Za-z0-9.]+)$")
FRONTMATTER_PATTERN: re.Pattern[str] = re.compile(r"^---\r?\n(.*?)\r?\n---", re.DOTALL)
SKILL_VERSION_PATTERN: re.Pattern[str] = re.compile(r'^\s+version:\s*"([^"]+)"\s*$', re.MULTILINE)


def normalize_name(name: str) -> str:
    """Normalizes a distribution name according to PEP 503."""
    return re.sub(r"[-_.]+", "-", name).lower()


def read_pyproject() -> Dict[str, Any]:
    """Loads pyproject.toml and checks that the [project] table exists."""
    with PYPROJECT.open("rb") as file:
        data: Dict[str, Any] = tomllib.load(file)
    if "project" not in data:
        log_and_raise(ValueError(f"[project] missing in {PYPROJECT}"))
    return data


def read_version() -> str:
    """Reads [project].version from pyproject.toml."""
    project: Dict[str, Any] = read_pyproject()["project"]
    if "version" not in project:
        log_and_raise(ValueError(f"[project].version missing in {PYPROJECT}"))
    version: str = project["version"]
    return version


def read_pins() -> Dict[str, str]:
    """Reads [project].dependencies; each must be an exact pin.

    Returns:
        Mapping of normalized distribution name to pinned version.
    """
    project: Dict[str, Any] = read_pyproject()["project"]
    if "dependencies" not in project or not project["dependencies"]:
        log_and_raise(ValueError(f"[project].dependencies missing or empty in {PYPROJECT}"))

    pins: Dict[str, str] = {}
    for dependency in project["dependencies"]:
        match = PIN_PATTERN.match(dependency.strip())
        if match is None:
            log_and_raise(ValueError(
                f"Dependency '{dependency}' in {PYPROJECT} is not an exact pin (name==version)"
            ))
        pins[normalize_name(match.group(1))] = match.group(2)
    return pins


def read_plugin_manifest() -> Dict[str, Any]:
    """Loads .claude-plugin/plugin.json and checks name and version."""
    if not PLUGIN_MANIFEST.is_file():
        log_and_raise(FileNotFoundError(f"Plugin manifest not found: {PLUGIN_MANIFEST}"))
    manifest: Dict[str, Any] = json.loads(PLUGIN_MANIFEST.read_text(encoding="utf-8"))
    for key in ("name", "version"):
        if key not in manifest:
            log_and_raise(ValueError(f"'{key}' missing in {PLUGIN_MANIFEST}"))
    return manifest


def skill_names() -> List[str]:
    """Returns the names of all skill folders below skills/, sorted."""
    names: List[str] = sorted(
        path.name for path in SKILLS_DIR.iterdir() if (path / "SKILL.md").is_file()
    )
    if not names:
        log_and_raise(ValueError(f"No skill folders with a SKILL.md found in {SKILLS_DIR}"))
    return names


def read_skill_version(skill_name: str) -> str:
    """Reads metadata.version from the frontmatter of skills/<skill_name>/SKILL.md."""
    skill_md: Path = SKILLS_DIR / skill_name / "SKILL.md"
    content: str = skill_md.read_text(encoding="utf-8")

    frontmatter = FRONTMATTER_PATTERN.match(content)
    if frontmatter is None:
        log_and_raise(ValueError(f"No frontmatter found in {skill_md}"))

    match = SKILL_VERSION_PATTERN.search(frontmatter.group(1))
    if match is None:
        log_and_raise(ValueError(f"metadata.version not found in {skill_md}"))
    return match.group(1)


def check_versions() -> str:
    """Checks that pyproject.toml, plugin.json and every SKILL.md agree.

    Returns:
        The common version.
    """
    version: str = read_version()
    found: Dict[str, str] = {
        str(PLUGIN_MANIFEST.relative_to(REPO_ROOT)): read_plugin_manifest()["version"],
    }
    for name in skill_names():
        found[f"skills/{name}/SKILL.md"] = read_skill_version(name)

    mismatches: Dict[str, str] = {source: v for source, v in found.items() if v != version}
    if mismatches:
        log_and_raise(ValueError(
            f"Version mismatch: pyproject.toml has {version}, but {mismatches}"
        ))
    return version
