# BPMN Tools

Two agent skills for BPMN process models in Markdown table format, based on the BPMN Database Schema:

| Skill | What it does |
|-------|--------------|
| **bpmn-modeling** | Creates and modifies BPMN models as Markdown tables and validates them against the schema and the BPMN 2.0 rules |
| **bpmn-md-to-xml** | Exports such models to BPMN 2.0 XML (`.bpmn`) with automatic layout, and visualizes `.bpmn` files in bpmn.io |

Both skills share one schema and one rule catalogue: a model that `bpmn-modeling` accepts can be exported by `bpmn-md-to-xml`.

The skills follow the open [Agent Skills](https://agentskills.io) standard and work across multiple AI platforms. Together they are also available as the plugin **bpmn-tools**.

## What the skills do

**bpmn-modeling**

- **New model creation** from natural language process descriptions
- **Model modification** of existing BPMN Markdown models
- **Automated validation** via `validate_bpmn.py` with auto-repair loop
- Full referential integrity (PK/FK validation)
- BPMN 2.0 conformance checks

**bpmn-md-to-xml**

- **Markdown to XML conversion** via `export_bpmn_xml.py`, after validating the model with the same rules as `bpmn-modeling`
- **Auto-layout**, including pools, lanes and message flows
- **Collision-free edge routing** when Node.js is available, see below
- **Live visualization** by uploading `.bpmn` files to bpmn.io in the browser, see below

## Installation

Every release on the [latest GitHub Release](https://github.com/hennig-ai/bpmn-modeling/releases/latest) page offers three ZIPs:

| File | Content |
|------|---------|
| `bpmn-modeling-skill.zip` | the skill `bpmn-modeling` |
| `bpmn-md-to-xml-skill.zip` | the skill `bpmn-md-to-xml` |
| `bpmn-tools-plugin.zip` | the plugin `bpmn-tools` with both skills |

Each skill brings its own Python libraries in `lib/`. Nothing has to be installed with pip, and the skills do not touch the Python environment of your machine. The only requirement is **Python 3.10 or newer**.

> **Note:** Cloning this repository does not give you working skills — the libraries in `lib/` are only added when the release ZIPs are built.

### Claude.ai (Cowork) and organizations

Upload `bpmn-tools-plugin.zip` via the Claude.ai interface as it is, without unpacking. Upload either the plugin or the two skill ZIPs, not both — otherwise each skill shows up twice. See [Using skills in Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude) for details.

Plugins and skills from your organization's library are also synced to Claude Code automatically.

### Claude Code, Codex, Copilot and other platforms

Unpack the skill ZIPs **into** the skills directory of your agent. Each ZIP contains a folder named after the skill, so the result is `<skills-directory>/<skill>/SKILL.md`. The agent discovers the skills automatically.

| Platform | Unpack into |
|----------|-------------|
| Claude Code, project-level (shared via git) | `.claude/skills/` in your project |
| Claude Code, personal (all your projects) | `~/.claude/skills/` |
| OpenAI Codex CLI | `.agents/skills/` in your project |
| GitHub Copilot | `.github/skills/` in your project |
| Other platforms supporting the [Agent Skills standard](https://agentskills.io) | the platform's skills directory |

> **Note:** The skills have only been tested on Claude Code and Claude.ai (Cowork). They should work on any platform that supports the Agent Skills standard, but this is not guaranteed.

### Claude.ai Projects (alternative for bpmn-modeling)

You can also use `bpmn-modeling` manually via Claude.ai Projects. However, this requires adjustments:

1. Paste the content of its `SKILL.md` into the **Project Prompt** (system instructions)
2. Upload the four files from its `references/` as **Project Knowledge**
3. **Remove or adapt the "Loading Strategy" section** from the prompt — it references file paths that don't apply in a Projects context, since all knowledge files are already loaded into the conversation

Note that in Projects, all reference files are always in context (no lazy loading), which uses more of the context window.

## Validation levels

`validate_bpmn.py` supports an optional `validation_level` parameter:

```bash
python scripts/validate_bpmn.py <data_file> [validation_level]
```

| Level | Description |
|-------|-------------|
| `spec_v2` (default) | Rules required by the BPMN 2.0 specification |
| `best_practice` | spec_v2 + additional rules for clean, maintainable models |

`export_bpmn_xml.py` always validates with `spec_v2` before it writes anything.

## Id format

Every row of a model has an integer id written with leading zeros. **New models use four digits** (`0001`, `0002`, …). Models created before version 5.3 use three digits (`001`) and keep them: `bpmn-modeling` never rewrites the ids of an existing model, and adds new rows in the width the model already has. A number that needs more digits is written out in full, so a three-digit model continues with `1000` after `999`. Validation and export handle every width, also mixed ones; references must be written exactly like the id they point to. Files and XML ids of an export carry the id as it is (`0001_Invoice_Collaboration.bpmn`, `Element_0001`).

## Diagram layout

`bpmn-md-to-xml` lays out every diagram on its own. A built-in layouter written in Python always works and needs nothing but Python. It has one weakness: it does not detect collisions, so edges can cross through elements.

When **Node.js >= 22.12** is on the PATH, the export instead uses [bpmn-auto-layout](https://github.com/bpmn-io/bpmn-auto-layout) by bpmn.io, which routes edges around obstacles. The library ships with the skill under `vendor/`, so nothing needs to be installed — the export detects Node.js by itself and reports which layouter it used. Node.js is optional; without it the built-in layouter is used.

Use `--layout=node` to require the better layouter, or `--layout=python` to force the built-in one. See the skill's `SKILL.md` for details.

Both layouters draw data objects and data stores together with their data associations. Routing those extra edges makes bpmn-auto-layout slower on models with many data objects: a process with dozens of them takes several seconds, while `--layout=python` stays at about a second.

## Visualization

To show a model, `bpmn-md-to-xml` opens [demo.bpmn.io](https://demo.bpmn.io) in the browser and uploads the `.bpmn` file from disk. The XML does not pass through the agent's own output, so even large models appear within seconds. This needs the Claude in Chrome browser tools.

Without them the skill does not improvise: it names the path of the `.bpmn` file, and you open it in bpmn.io yourself via "Open". Both skills are instructed never to draw a BPMN diagram on their own (Mermaid, SVG, HTML or similar).

## Usage

Trigger the skills with BPMN-specific requests, e.g.:

- "Create a BPMN model for an order process"
- "Add an Exclusive Gateway to the model"
- "Validate the BPMN model including best practices"
- "Convert the BPMN model to XML"
- "Show me the model as a diagram"
- "Visualize the .bpmn file in bpmn.io"

## Development

```
.claude-plugin/plugin.json     plugin manifest
skills/bpmn-modeling/          skill; references/ is the single source of schema, hierarchy and rules
skills/bpmn-md-to-xml/         skill; no references/ of its own
tools/                         build and release
pyproject.toml                 version and library pins for both skills
```

- **One version for everything.** `pyproject.toml`, `.claude-plugin/plugin.json` and the `metadata.version` of both `SKILL.md` files must carry the same version; build and release abort otherwise. The scripts read their version at runtime from their own `SKILL.md`.
- **Libraries.** `bpmn-lib` and `basic-framework` are pinned to exact versions in `pyproject.toml`. These pins decide what goes into `lib/`. In the repository there is no `lib/`, so the scripts use the libraries of the active venv. Install them there, editable from their source folders if you develop them at the same time. A new library version only reaches the skills after it is published on PyPI and its pin is raised here.
- **Schema, hierarchy and rules** exist once, in `skills/bpmn-modeling/references/`. In the repository `bpmn-md-to-xml` reads them from there; the build copies them into its ZIP.
- **Building locally:** `python tools/build_skill_zip.py` (Python 3.11+) writes the three ZIPs to `dist/`. Test them by unpacking and running the scripts with a Python that has none of the libraries installed.
- **Releasing:** Raise the version (see above), commit on `main`, then run `python tools/release.py`. It tags `v<version>` and pushes `main` and the tag to both repositories; the workflow in the public repository builds, smoke-tests and publishes the ZIPs.

See [CLAUDE.md](CLAUDE.md) for the architecture of the converter and the invariants to keep when editing it.

## License

MIT — see [LICENSE](LICENSE) for details.

`skills/bpmn-md-to-xml/vendor/node_modules/` contains bpmn-auto-layout and its five runtime dependencies, all MIT-licensed, with their own license files. See [vendor/README.md](skills/bpmn-md-to-xml/vendor/README.md) for versions and provenance.
