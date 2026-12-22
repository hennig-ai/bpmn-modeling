# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repository is

Two **Agent Skills** (agentskills.io standard), not a library, delivered individually and together as the plugin `bpmn-tools`:

| Folder | Skill | Entry script |
|---|---|---|
| [skills/bpmn-modeling/](skills/bpmn-modeling/) | create, modify and validate BPMN models as Markdown tables | `scripts/validate_bpmn.py` |
| [skills/bpmn-md-to-xml/](skills/bpmn-md-to-xml/) | export such models to BPMN 2.0 XML, visualize in bpmn.io | `scripts/export_bpmn_xml.py` |

Each skill has a `SKILL.md` — the instructions an AI agent reads. Behaviour changes there matter as much as code changes.

Consumers do **not** clone this repository. They install the release ZIPs built by [tools/build_skill_zip.py](tools/build_skill_zip.py), which add `lib/` (the pinned libraries) to every skill and the shared references to `bpmn-md-to-xml`. See the Development section of [README.md](README.md).

## Commands

```bash
# Validate a model (default level spec_v2)
python skills/bpmn-modeling/scripts/validate_bpmn.py <model.md> [spec_v2|best_practice|personal]

# Export a model to .bpmn files (the output directory must exist)
python skills/bpmn-md-to-xml/scripts/export_bpmn_xml.py <model.md> <output_dir>
python skills/bpmn-md-to-xml/scripts/export_bpmn_xml.py <model.md> <out> --layout=auto     # node if available, else python
python skills/bpmn-md-to-xml/scripts/export_bpmn_xml.py <model.md> <out> --layout=node     # require Node.js, abort if missing
python skills/bpmn-md-to-xml/scripts/export_bpmn_xml.py <model.md> <out> --layout=python   # force built-in layouter

# End-to-end smoke test against the bundled example model
python skills/bpmn-modeling/scripts/validate_bpmn.py skills/bpmn-modeling/references/bpmn-instance-example.md
python skills/bpmn-md-to-xml/scripts/export_bpmn_xml.py skills/bpmn-modeling/references/bpmn-instance-example.md <output_dir>

# Build the three release ZIPs into dist/
python tools/build_skill_zip.py
```

There is **no test suite or linter config**. Verification is the round trip above, the same round trip on the unpacked ZIPs with a Python that has none of the libraries installed, and loading the result in bpmn.io (Part B of the converter's SKILL.md). The release workflow repeats the ZIP round trip with Python 3.10.

`scripts/` of the converter is a flat script directory, **not a package** — modules import each other bare (`from bpmn_xml_exporter import ...`), which only resolves because Python puts the script's own directory on `sys.path[0]`. Run `python .../export_bpmn_xml.py`, never `python -m`, and not with `-I`/`-P` (isolated / safe-path mode drops that directory).

## Shared foundations

**Schema, hierarchy and rule catalogue exist once**, in [skills/bpmn-modeling/references/](skills/bpmn-modeling/references/): `bpmn-schema.md`, `bpmn-hierarchy.md`, `rules/*.md`. Both scripts hand a `references/` directory to `bpmn_lib.navigator.create_navigator()` as `skill_dir`, which reads these files from fixed names below it — they are **loaded at runtime**, not just documentation. Since bpmn_lib 4.1 the rule catalogue is executable: it is syntax-checked at load time and enforced at the requested `validation_level`, so a rule using a resolver the engine lacks aborts every validation and export. A rule waiting for a resolver therefore stays out of the table until bpmn_lib has it (TAN-010 waited for `LANE_OF` until bpmn_lib 5.2).

- `bpmn-modeling` uses its own `references/`.
- `bpmn-md-to-xml` has **no `references/` in the repository**. It uses `<skill>/references/` if present (release ZIP, copied in by the build) and otherwise `skills/bpmn-modeling/references/` next to it. The build aborts if someone creates a `references/` in the converter's repository folder.

**Id width of models:** new models use four-digit ids (`0001`), models from before 5.3 three (`001`); an existing model keeps its width forever and writes numbers that need more digits in full (`1000`). Rule 4 in [skills/bpmn-modeling/SKILL.md](skills/bpmn-modeling/SKILL.md) is the source. Ids are compared as text everywhere (bpmn_lib's database, the converter's XML ids), so a reference must match its target character for character. Only an id passed to the navigator as `int` is padded — to the model's width, determined by bpmn_lib ≥ 5.1.0 from its shortest primary key. The reference example is four-digit.

**Libraries** (`bpmn_lib`, `basic_framework`) are pinned exactly in [pyproject.toml](pyproject.toml). In the release ZIPs they sit unpacked in `<skill>/lib/`, which both entry scripts put first on `sys.path`. In the repository there is no `lib/`; the libraries come from the active venv.

**Version:** one version for the plugin and both skills. `pyproject.toml`, [.claude-plugin/plugin.json](.claude-plugin/plugin.json) and `metadata.version` in both `SKILL.md` must match — [tools/project_metadata.py](tools/project_metadata.py) checks this for build and release. At runtime each script reads the version from its own `SKILL.md`, because `pyproject.toml` is not part of a skill folder.

## Converter architecture

The export is a five-stage pipeline, each stage in its own module:

```
markdown tables
  → bpmn_lib.navigator          (external: parses ## TableName pipe tables into a queryable model, validates at spec_v2)
  → BpmnXmlExporter             (scripts/bpmn_xml_exporter.py — semantic BPMN XML)
  → BpmnAutoLayout              (scripts/bpmn_auto_layout.py — built-in DI: shapes, edges, waypoints)
  → _validate_references        (closes the IDREF graph before anything is written)
  → NodeLayoutEngine            (scripts/node_layout_engine.py — optional DI replacement via Node.js)
```

**The navigator is the only data access path.** The exporter validates at `spec_v2` — the same level `bpmn-modeling` uses by default — so every model the modeling skill accepts can be exported.

**Output granularity:** one `.bpmn` per *collaboration* (holding all its participants and message flows), plus one per process that no pool references. See `BpmnXmlExporter.export()`.

**Two layouters, deliberately.** The Python one in `bpmn_auto_layout.py` always runs and always produces a complete DI, but cannot detect collisions. `NodeLayoutEngine` then optionally overwrites those coordinates using the vendored bpmn.io library, which routes edges around obstacles. The Python layout is the safety net — it is written to disk first, and the Node result replaces it only after passing `_verify_result()`. All files of one export go through a single Node.js run (`scripts/node_layout_batch.mjs`, imported `layoutProcess`), and no file is replaced unless every result passed; starting Node once per file dominated the export time of multi-process models.

## Invariants worth knowing before editing the converter

**Container split (since schema v4.1).** `pool` and `message_flow` belong to a *collaboration*, not a process, and have no `process_element` row. `_add_process_element()` will therefore never see them; `NON_FLOW_ELEMENT_TYPES` in [element_type_mapping.py](skills/bpmn-md-to-xml/scripts/element_type_mapping.py) documents per-type why each remaining non-flow type is skipped there.

**Adding an `element_type` means touching three places**, or references break silently:
1. `ELEMENT_TYPE_MAPPING` (MD type → XML tag)
2. `XML_ID_PREFIXES` in [bpmn_xml_exporter.py](skills/bpmn-md-to-xml/scripts/bpmn_xml_exporter.py) — omitting it emits the element under one prefix while every cross-reference uses `Element_`, producing an unresolvable IDREF
3. Whatever emits it (a flow node via `_create_element_xml()`, or a dedicated code path)

All XML ids go through `_element_xml_id()`. Never build one inline. XML ids must start with a letter or underscore — the model's numeric ids (`001`) are invalid XML, which is what the prefixes solve.

**`_validate_references()` runs before every write** and fails the export on any dangling IDREF, because bpmn.io reports these only at import time, long after a silent success. When adding a new referencing attribute or child tag, register it in `REFERENCE_ATTRIBUTES` / `REFERENCE_TEXT_TAGS` or it goes unchecked.

**BPMN XSD child order is enforced by construction.** `documentation` first (tBaseElement), then name/text, then `incoming`/`outgoing`, then data associations, then `eventDefinition` last. The method order inside `_create_element_xml()` *is* the schema sequence — reordering calls produces XML that validators reject.

**`<bpmn:message>` is emitted without a name, intentionally.** bpmn-js otherwise draws two overlapping labels at a message flow (its own name plus the message name). `messageRef` links stay intact. Consequence: an unnamed message flow shows no caption at all. Documented in the converter's SKILL.md § Message flow captions — change both together.

**Fail-fast boundary in `NodeLayoutEngine`.** Only a *missing or too-old Node.js* falls back to the Python layouter. A non-zero exit, unparsable output, or a result with fewer shapes/edges than the input is raised, never swallowed — otherwise a broken layouter looks like a working one. The vendored library is pinned to an **alpha commit** because pool/lane support is unreleased; [vendor/README.md](skills/bpmn-md-to-xml/vendor/README.md) has the update procedure, and updating requires re-measuring element counts and edge collisions, not a routine bump.

**`vendor/node_modules/*/dist/` holds the vendored JavaScript.** The root `.gitignore` anchors `/dist/` and `/build/` to the repository root for that reason; an unanchored `dist/` pattern would silently drop the layouter from git and from the ZIPs.

**Hard-coded checks cite rule ids** from the shared catalogue — e.g. the boundary-event guard in `_create_element_xml()` references BND-005. Keep the citation accurate when changing a check or a rule.

## Conventions

- Commit messages are in **German**; code, comments and docstrings in **English**.
- The codebase follows the global rules in `~/.claude/CLAUDE.md` throughout: `log_and_raise()` instead of bare `raise`, no `.get()` defaults or `or`-fallbacks, full type annotations. Match this — the fail-fast style is deliberate and pervasive.
- Comments explain *why*, and frequently record a rejected alternative. Preserve that when editing nearby code.
- `nulltxt.txt` is the (git-ignored) redirect target for shell output (per the global no-`/dev/null` rule).

## Remotes and releases

- `origin` → **private** repo (`bpmn-modeling-private`), `public` → the published one (`bpmn-modeling`). Check the remote before pushing.
- There is only `main`. Releases are made with `python tools/release.py` on `main`; the workflow in the public repository builds and publishes the ZIPs.
