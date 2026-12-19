"""Creates the release tag for the version in pyproject.toml and pushes it.

Usage:
    python tools/release.py

The tag is ``v<version>``. The script pushes ``main`` and the tag to the
private repository (``origin``) and to the public repository (``public``).
The tag push to the public repository starts the GitHub workflow
``release.yml`` there, which builds ``bpmn-modeling-skill.zip`` and
publishes it as a GitHub Release.

Preconditions, each checked before anything is changed:
    - the current branch is ``main``
    - the working tree is clean
    - the tag does not exist yet, neither locally nor on a remote

Requirements:
    Python 3.11+ (tomllib), git.
"""

import subprocess
import tomllib
from pathlib import Path
from typing import Any, Dict, List

from basic_framework.proc_frame import log_and_raise

REPO_ROOT: Path = Path(__file__).resolve().parent.parent
PYPROJECT: Path = REPO_ROOT / "pyproject.toml"
TAG_PREFIX: str = "v"
RELEASE_BRANCH: str = "main"
REMOTES: List[str] = ["origin", "public"]
PUBLIC_RELEASES_URL: str = "https://github.com/hennig-ai/bpmn-modeling/releases/tag/"


def read_version() -> str:
    """Reads [project].version from pyproject.toml."""
    with PYPROJECT.open("rb") as file:
        data: Dict[str, Any] = tomllib.load(file)

    if "project" not in data or "version" not in data["project"]:
        log_and_raise(ValueError(f"[project].version missing in {PYPROJECT}"))
    version: str = data["project"]["version"]
    return version


def git(args: List[str]) -> str:
    """Runs a git command in the repository and returns its stdout."""
    result = subprocess.run(["git", *args], cwd=REPO_ROOT, capture_output=True, text=True)
    if result.returncode != 0:
        log_and_raise(RuntimeError(f"git {' '.join(args)} failed:\n{result.stderr}"))
    return result.stdout.strip()


def check_preconditions(tag: str) -> None:
    """Fails unless branch, working tree and tag allow a release."""
    branch: str = git(["branch", "--show-current"])
    if branch != RELEASE_BRANCH:
        log_and_raise(ValueError(f"Releases are made from '{RELEASE_BRANCH}', current branch is '{branch}'"))

    status: str = git(["status", "--porcelain"])
    if status:
        log_and_raise(ValueError(f"Working tree is not clean:\n{status}"))

    if git(["tag", "--list", tag]):
        log_and_raise(ValueError(f"Tag {tag} already exists locally"))

    for remote in REMOTES:
        if git(["ls-remote", "--tags", remote, f"refs/tags/{tag}"]):
            log_and_raise(ValueError(f"Tag {tag} already exists on remote '{remote}'"))


def main() -> None:
    version: str = read_version()
    tag: str = f"{TAG_PREFIX}{version}"
    print(f"Version : {version}")
    print(f"Tag     : {tag}")

    check_preconditions(tag)

    git(["tag", "-a", tag, "-m", f"Release {tag}"])
    print(f"Created tag {tag}")

    for remote in REMOTES:
        git(["push", remote, RELEASE_BRANCH, tag])
        print(f"Pushed {RELEASE_BRANCH} and {tag} to {remote}")

    print()
    print("The release workflow is now running in the public repository:")
    print(f"{PUBLIC_RELEASES_URL}{tag}")


if __name__ == "__main__":
    main()
