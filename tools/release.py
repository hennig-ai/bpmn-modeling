"""Creates the release tag for the version in pyproject.toml and pushes it.

Usage:
    python tools/release.py

The tag is ``v<version>``. The script pushes ``main`` and the tag to the
private repository (``origin``) and to the public repository (``public``).
The tag push to the public repository starts the GitHub workflow
``release.yml`` there, which builds the skill ZIPs and the plugin ZIP and
publishes them as a GitHub Release.

Preconditions, each checked before anything is changed:
    - pyproject.toml, .claude-plugin/plugin.json and every skills/*/SKILL.md
      carry the same version
    - the current branch is ``main``
    - the working tree is clean
    - the tag does not exist yet, neither locally nor on a remote

Requirements:
    Python 3.11+ (tomllib), git.
"""

import subprocess
import sys
from pathlib import Path
from typing import List

sys.path.insert(0, str(Path(__file__).resolve().parent))

from basic_framework.proc_frame import log_and_raise

from project_metadata import REPO_ROOT, check_versions

TAG_PREFIX: str = "v"
RELEASE_BRANCH: str = "main"
REMOTES: List[str] = ["origin", "public"]
PUBLIC_RELEASES_URL: str = "https://github.com/hennig-ai/bpmn-modeling/releases/tag/"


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
    version: str = check_versions()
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
