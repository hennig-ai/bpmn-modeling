---
name: bpmn-md-to-xml
description: >
  Convert BPMN markdown tables to BPMN 2.0 XML (.bpmn), and show BPMN models as diagrams by uploading the .bpmn files to bpmn.io in the browser. TRIGGER when: user wants to convert/export a BPMN markdown model to XML, or wants to see, show, display, visualize, render or draw a BPMN model, process or diagram — from a markdown model or from a .bpmn file. Always use this skill to show a BPMN diagram; never draw one yourself.
metadata:
  version: "5.3.0"
---

# BPMN MD to XML & Visualizer

Two capabilities that can be used separately or together:

- **Part A — Conversion**: BPMN markdown tables → BPMN 2.0 XML (.bpmn files)
- **Part B — Visualization**: Upload a .bpmn file to bpmn.io in the browser

To show a model that exists only as markdown, run Part A first, then Part B with the
files it wrote.

**Part B is the only permitted way to show a BPMN model as a diagram.** Never draw a
BPMN diagram yourself — no Mermaid, no ASCII art, no SVG, no HTML or canvas page, no
artifact, no generated image — not as a quick preview, and not when Part B fails.

---

## Part A — Conversion (Markdown → BPMN XML)

### Prerequisites

- The BPMN model exists as a markdown file (`.md`) with pipe-delimited tables
- The user provides the path to this file
- Node.js >= 22.12 is **optional**; see "Diagram layout" below

### Workflow

#### Step 1 — Run the export script

```bash
python <skill-path>/scripts/export_bpmn_xml.py <input.md> <output_dir>
```

Where `<input.md>` is the markdown file and `<output_dir>` is the target directory.

The script needs Python 3.10 or newer. It brings its own libraries in `lib/` next to `scripts/`. Do NOT install anything with pip — not even when an import fails; report the error to the user instead.

Before writing anything, the script validates the model against the BPMN 2.0 rules (`spec_v2`) — the same rules the `bpmn-modeling` skill applies by default. A model that fails there is not exported; report the validation errors to the user.

The script creates one `.bpmn` file per process found in the model.

If the script errors, check that:
- The markdown file has proper `## TableName` headings
- `bpmn_element`, `event`, and `sequence_flow` tables are present

#### Step 2 — Report results

List the generated `.bpmn` files to the user, and pass on the `Layout:` line the
script prints — it names the layouter that produced the diagrams.

If the user wants to see the model, continue with Part B.

---

## Diagram layout

Two layouters exist. The built-in one in `scripts/bpmn_auto_layout.py` always runs and
produces a complete diagram, but it does not check for collisions: edges can cross
straight through elements. The vendored [bpmn-auto-layout](vendor/README.md) by bpmn.io
routes edges around obstacles and is used when available. Measured on a collaboration
with two pools and four lanes, it brought edges running through elements from 17 to 0
and edge crossings from 39 to 12, with every element preserved.

It is a JavaScript library and therefore needs Node.js. The library itself ships with
this skill under `vendor/`, so the only question at runtime is whether `node` is on the
PATH. The export detects this by itself; nothing needs to be installed or configured.
All files of one export are laid out in a single Node.js run.

Both layouters draw data objects and data stores together with their data
associations. The built-in one places each data element in the column and lane of the
first activity or event that reads or writes it.

```bash
python scripts/export_bpmn_xml.py <input.md> <out> --layout=auto    # default
python scripts/export_bpmn_xml.py <input.md> <out> --layout=node
python scripts/export_bpmn_xml.py <input.md> <out> --layout=python
```

| Mode | Behaviour |
|---|---|
| `auto` | Default. Uses bpmn-auto-layout when Node.js >= 22.12 is present, otherwise the built-in layouter. Either way the choice is printed. |
| `node` | Requires bpmn-auto-layout. Aborts before writing anything when Node.js is missing. |
| `python` | Always the built-in layouter, even when Node.js is present. Use it to compare, or to sidestep the layouter entirely. |

A missing Node.js is the only condition that falls back. If Node.js is present but the
layouter fails, or returns a diagram that lost elements, the export aborts with an error
instead of quietly delivering the weaker layout — otherwise a broken layouter would look
like a working one.

**Known limitation**: bpmn-auto-layout parks text annotations outside their pool, at
times far from the element they annotate. The built-in layouter places them tightly
below their anchor. If annotation placement matters more than collision-free edges for
a given model, `--layout=python` is the better choice for it.

---

## Message flow captions

A message flow carries two names in the model: its own, from the `bpmn_element` table,
and the one of the message it references, from `message_definition`. bpmn-js renders
**both** — the message flow's label at its DI position, and the message's name next to
the envelope marker. With both filled they land on top of each other, which is a known
open point of bpmn-js itself (see its issue #447: "it should be avoided to have 2 labels
at the end").

The export therefore writes `<bpmn:message>` declarations **without a name**. What stays
visible is the message flow's own name — the caption every BPMN tool renders, so the
file also reads correctly outside bpmn.io.

Nothing is lost semantically: the `messageRef` references stay intact, so a message
shared between a message flow and a message event still ties the two together, and the
model keeps both names as documentation. Message events are unaffected either way; they
are captioned with their own name.

Consequence to keep in mind: a message flow **without** a name in the model now shows no
caption at all. Its caption mirrors the message flow's name and nothing else.

---

## Part B — Visualization (.bpmn → bpmn.io)

The `.bpmn` file goes to bpmn.io **by upload, straight from disk**. Never pass its
content through your own output: do not read the file in order to paste the XML into a
script, a JavaScript call or any other tool call. Writing out the XML takes minutes for
a large model and can introduce copying errors; the upload takes a second.

### Prerequisites

- One or more `.bpmn` files, either from Part A or provided by the user
- The Claude in Chrome browser tools: `navigate`, `find`, `file_upload`, and `computer`
  for the screenshot. Without them, see "When the upload is not possible".

### Which file to show

bpmn.io shows one diagram at a time.

- If the user named a process or a file, show that one.
- Otherwise show the first file in the order the export listed them (the lowest
  number), and name the other files so the user can ask for them.

### Workflow

#### Step 1 — Open bpmn.io

Navigate to `https://demo.bpmn.io`. If a cookie banner appears, decline the
non-essential cookies or close the banner.

#### Step 2 — Find the file input

Use `find` to locate the page's file input (`input type=file`). It is hidden, but `find`
returns a reference to it. If nothing is found right after loading, wait 1–2 seconds and
search again.

Do NOT click the "Open" link or the folder icon: they open the operating system's file
dialog, which you cannot see or operate.

#### Step 3 — Upload the file

Call `file_upload` with the absolute path of the `.bpmn` file and the reference from
Step 2. bpmn.io loads and draws the diagram at once.

To show another file of the same export, call `file_upload` again with the same
reference. The page does not need to be reloaded.

#### Step 4 — Check the result

Take a screenshot and confirm that the diagram is visible.

If bpmn.io shows the notice "Diagram may not render correctly due to import warnings",
tell the user that bpmn.io reported import warnings for this file and that the diagram
may be incomplete or misplaced. Do not leave this out.

Judge this from the screenshot only. The page always contains that notice in hidden
form, so `find` or `read_page` report it even when there are no warnings.

#### Step 5 — Report

Tell the user which file is shown in bpmn.io, and list the other files of the export,
if any.

### When the upload is not possible

This applies when the Claude in Chrome tools are not available, when `file_upload`
rejects the path, or when no file input can be found on the page. Then stop. Do not
switch to another way of showing the diagram — no JavaScript import, no drawing of your
own. Tell the user instead:

- the absolute path of each `.bpmn` file
- how to open it themselves: open `https://demo.bpmn.io`, click "Open" and choose the
  file, or drag the file onto the page
- in one sentence, what failed

---

## Tips & Edge Cases

**Cookie banner**: If bpmn.io shows a cookie consent dialog in a different language,
look for any "reject" / "decline" / "ablehnen" button, or simply close the x.

**XML ids**: XML `id` attributes must start with a letter or underscore — numeric ids
like `001` are invalid XML and make bpmn.io fail silently. The export script handles
this; keep it in mind for `.bpmn` files from other sources.
