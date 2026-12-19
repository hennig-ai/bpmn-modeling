# BPMN Modeling

An agent skill that creates and modifies BPMN process models
in Markdown table format based on the BPMN Database Schema.

This skill follows the open [Agent Skills](https://agentskills.io) standard
and works across multiple AI platforms.

## What it does

This skill enables AI agents to generate complete, schema-compliant
BPMN models as structured Markdown tables. It supports:

- **New model creation** from natural language process descriptions
- **Model modification** of existing BPMN Markdown models
- **Automated validation** via `validate_bpmn.py` with auto-repair loop
- Full referential integrity (PK/FK validation)
- BPMN 2.0 conformance checks

## Installation

The skill is distributed as a single ZIP for all platforms: download `bpmn-modeling-skill.zip` from the [latest GitHub Release](https://github.com/hennig-ai/bpmn-modeling/releases/latest).

The ZIP brings its own Python libraries in `lib/`. Nothing has to be installed with pip, and the skill does not touch the Python environment of your machine. The only requirement is **Python 3.10 or newer**.

The ZIP contains the folder `bpmn-modeling/`. Unpack it **into** the skills directory of your agent, so that the result is `<skills-directory>/bpmn-modeling/SKILL.md`. The agent discovers the skill automatically.

> **Note:** Cloning this repository does not give you a working skill — the libraries in `lib/` are only added when the release ZIP is built.

### Claude Code

| Scope | Unpack into |
|-------|-------------|
| Project-level (shared via git) | `.claude/skills/` in your project |
| Personal (all your projects) | `~/.claude/skills/` |

### Claude.ai (Cowork)

Upload `bpmn-modeling-skill.zip` via the Claude.ai interface as it is, without unpacking. See [Using skills in Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude) for details.

### OpenAI Codex CLI

Unpack into `.agents/skills/` in your project.

### GitHub Copilot

Unpack into `.github/skills/` in your project.

### Claude.ai Projects (alternative)

You can also use this skill manually via Claude.ai Projects. However, this requires adjustments:

1. Paste the content of `SKILL.md` into the **Project Prompt** (system instructions)
2. Upload the four files from `references/` as **Project Knowledge**
3. **Remove or adapt the "Loading Strategy" section** from the prompt — it references file paths that don't apply in a Projects context, since all knowledge files are already loaded into the conversation

Note that in Projects, all reference files are always in context (no lazy loading), which uses more of the context window.

### Other platforms

Any AI agent that supports the [Agent Skills standard](https://agentskills.io) can use this skill. Unpack the release ZIP into the platform's skills directory.

> **Note:** This skill has only been tested on Claude Code and Claude.ai (Cowork). It should work on any platform that supports the Agent Skills standard, but is not guaranteed.

## Validation Levels

The validation script supports an optional `validation_level` parameter:

```bash
python scripts/validate_bpmn.py <data_file> [validation_level]
```

| Level | Description |
|-------|-------------|
| `spec_v2` (default) | Rules required by the BPMN 2.0 specification |
| `best_practice` | spec_v2 + additional rules for clean, maintainable models |

## Usage

Trigger the skill with BPMN-specific requests, e.g.:
- "Create a BPMN model for an order process"
- "Add an Exclusive Gateway to the model"
- "Modify the existing BPMN model"
- "Validate the BPMN model including best practices"

## Development

The libraries `bpmn-lib` and `basic-framework` are pinned to exact versions in `pyproject.toml`. These pins decide what goes into `lib/` of the release ZIP.

- **Working on the skill:** In the repository there is no `lib/`, so `validate_bpmn.py` uses the libraries of the active venv. Install them there, editable from their source folders if you develop them at the same time.
- **Building the ZIP locally:** `python tools/build_skill_zip.py` (Python 3.11+) writes `dist/bpmn-modeling-skill.zip`. Test it by unpacking it and running the validation with a Python that has none of the libraries installed.
- **Releasing:** Raise the version in `pyproject.toml` and `SKILL.md`, commit on `main`, then run `python tools/release.py`. It tags `v<version>` and pushes `main` and the tag to both repositories; the workflow in the public repository builds, smoke-tests and publishes the ZIP.

A new library version only reaches the skill after it is published on PyPI and its pin is raised here.

## License

MIT — see [LICENSE](LICENSE) for details.
