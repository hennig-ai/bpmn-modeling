"""Builds the release ZIPs: one per skill and one for the plugin.

Every skill is assembled into a complete, self-contained folder first:

    <skill>/
        SKILL.md, scripts/, ...   the skill folder from skills/<skill>/
        LICENSE
        lib/                      bpmn_lib, basic_framework (pinned versions)
        references/               bpmn-md-to-xml only: schema, hierarchy and
                                  rules/, copied from skills/bpmn-modeling/

The assembled folders are zipped individually and, together with the
plugin manifest, as the plugin:

    dist/bpmn-modeling-skill.zip      bpmn-modeling/...
    dist/bpmn-md-to-xml-skill.zip     bpmn-md-to-xml/...
    dist/<plugin>-plugin.zip          .claude-plugin/plugin.json, LICENSE,
                                      skills/bpmn-modeling/...,
                                      skills/bpmn-md-to-xml/...

Usage:
    python tools/build_skill_zip.py

Requirements:
    Python 3.11+ (tomllib), pip, network access to PyPI.

The build fails if
    - pyproject.toml, plugin.json and the SKILL.md files disagree on the version,
    - a dependency is not an exact pin (name==version),
    - a library is not available as pure-Python wheel for the target Python,
    - lib/ ends up with anything other than exactly the pinned distributions,
    - a skill folder in the repository already contains lib/ or a references/
      that the build is supposed to provide (single source).

Everything is assembled in a fresh directory below the system temp folder,
which is printed and not removed by this script, so the assembled skill
folders can be tested directly.
"""

import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Dict, List, Set

sys.path.insert(0, str(Path(__file__).resolve().parent))

from basic_framework.proc_frame import log_and_raise

from project_metadata import (
    PLUGIN_MANIFEST,
    REPO_ROOT,
    SKILLS_DIR,
    check_versions,
    normalize_name,
    read_pins,
    read_plugin_manifest,
    skill_names,
)

DIST_DIR: Path = REPO_ROOT / "dist"
LICENSE_FILE: Path = REPO_ROOT / "LICENSE"
EXCLUDED_DIRS: Set[str] = {"__pycache__"}

# Oldest Python the skills have to run on (Claude Cowork VM: Python 3.10).
TARGET_PYTHON: str = "3.10"

# Schema, hierarchy and rules exist once, in the bpmn-modeling skill. Skills
# listed here get a copy of the named entries in their own references/.
REFERENCES_SOURCE: Path = SKILLS_DIR / "bpmn-modeling" / "references"
SHARED_REFERENCES: Dict[str, List[str]] = {
    "bpmn-md-to-xml": ["bpmn-schema.md", "bpmn-hierarchy.md", "rules"],
}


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


def check_source_skill(name: str) -> None:
    """Fails if the repository skill folder holds what the build provides."""
    source: Path = SKILLS_DIR / name
    if (source / "lib").exists():
        log_and_raise(ValueError(
            f"{source / 'lib'} must not exist in the repository; lib/ is added by the build"
        ))
    if name in SHARED_REFERENCES and (source / "references").exists():
        log_and_raise(ValueError(
            f"{source / 'references'} must not exist in the repository; schema, hierarchy "
            f"and rules exist only in {REFERENCES_SOURCE} and are copied in by the build"
        ))


def assemble_skill(name: str, lib_dir: Path, target: Path) -> None:
    """Assembles the complete skill folder <name> at target."""
    check_source_skill(name)
    shutil.copytree(
        SKILLS_DIR / name, target, ignore=shutil.ignore_patterns(*EXCLUDED_DIRS)
    )
    shutil.copy2(LICENSE_FILE, target / "LICENSE")
    shutil.copytree(lib_dir, target / "lib")

    if name in SHARED_REFERENCES:
        references: Path = target / "references"
        references.mkdir()
        for entry in SHARED_REFERENCES[name]:
            source: Path = REFERENCES_SOURCE / entry
            if source.is_dir():
                shutil.copytree(source, references / entry,
                                ignore=shutil.ignore_patterns(*EXCLUDED_DIRS))
            elif source.is_file():
                shutil.copy2(source, references / entry)
            else:
                log_and_raise(FileNotFoundError(f"Shared reference not found: {source}"))


def zip_tree(zip_path: Path, source_dir: Path, arc_prefix: str) -> None:
    """Writes source_dir recursively into zip_path below arc_prefix.

    An empty arc_prefix puts the contents of source_dir at the archive root.
    """
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for root, dirs, files in os.walk(source_dir):
            dirs.sort()
            for filename in sorted(files):
                path: Path = Path(root) / filename
                relative: str = path.relative_to(source_dir).as_posix()
                archive.write(path, f"{arc_prefix}/{relative}" if arc_prefix else relative)


def main() -> None:
    version: str = check_versions()
    pins: Dict[str, str] = read_pins()
    plugin_name: str = read_plugin_manifest()["name"]
    names: List[str] = skill_names()

    print(f"Version: {version}")
    print(f"Plugin:  {plugin_name}")
    print(f"Skills:  {', '.join(names)}")
    print("Pinned libraries:")
    for lib_name, lib_version in pins.items():
        print(f"  {lib_name}=={lib_version}")

    staging_dir: Path = Path(tempfile.mkdtemp(prefix="bpmn-tools-build-"))
    print(f"Staging: {staging_dir}")

    lib_dir: Path = staging_dir / "lib"
    install_libs(pins, lib_dir)
    verify_libs(pins, lib_dir)

    plugin_dir: Path = staging_dir / "plugin"
    (plugin_dir / ".claude-plugin").mkdir(parents=True)
    shutil.copy2(PLUGIN_MANIFEST, plugin_dir / ".claude-plugin" / "plugin.json")
    shutil.copy2(LICENSE_FILE, plugin_dir / "LICENSE")
    for name in names:
        assemble_skill(name, lib_dir, plugin_dir / "skills" / name)

    DIST_DIR.mkdir(exist_ok=True)
    for name in names:
        zip_path: Path = DIST_DIR / f"{name}-skill.zip"
        zip_tree(zip_path, plugin_dir / "skills" / name, name)
        print(f"Created: {zip_path}")

    plugin_zip: Path = DIST_DIR / f"{plugin_name}-plugin.zip"
    zip_tree(plugin_zip, plugin_dir, "")
    print(f"Created: {plugin_zip}")


if __name__ == "__main__":
    main()
