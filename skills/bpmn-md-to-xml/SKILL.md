---
name: bpmn-md-to-xml
description: >
  Convert BPMN markdown tables to BPMN 2.0 XML (.bpmn) and/or visualize .bpmn files live in bpmn.io. TRIGGER when: user wants to convert/export a BPMN markdown model to XML, or visualize/display/render a .bpmn file in the browser.
metadata:
  version: "5.0.0"
---

# BPMN MD to XML & Visualizer

Two independent capabilities that can be used separately or together:

- **Part A — Conversion**: BPMN markdown tables → BPMN 2.0 XML (.bpmn files)
- **Part B — Visualization**: Open a .bpmn file in bpmn.io in the browser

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

### Prerequisites

- A `.bpmn` file exists (either from Part A or provided by the user)

### Workflow

#### Step 1 — Read the .bpmn file

Read the content of the `.bpmn` file.

#### Step 2 — Open bpmn.io and load the diagram

Use the browser tools:

1. Navigate to `https://demo.bpmn.io`
2. Wait for the page to load (title should be "BPMN Editor | bpmn-js modeler Demo")
3. Close the cookie banner if present — click the "Nicht wesentliche Cookies ablehnen"
   button or the x icon
4. Inject the XML via JavaScript:

```javascript
const modeler = window.bpmnio.modeler;
modeler.importXML(bpmnXML).then(() => {
  modeler.get('canvas').zoom('fit-viewport');
}).catch(err => console.error('BPMN import error:', err));
```

Where `bpmnXML` is the string content of the `.bpmn` file.

> **Note on IDs**: XML `id` attributes must start with a letter or underscore —
> numeric IDs like `001` are invalid XML and cause silent import failures in bpmn.io.
> The export script handles this automatically.

5. Take a screenshot to confirm the diagram loaded correctly

---

## Tips & Edge Cases

**Cookie banner**: If bpmn.io shows a cookie consent dialog in a different language,
look for any "reject" / "decline" / "ablehnen" button, or simply close the x.

**If `window.bpmnio` is undefined**: The page may not have finished loading. Wait 1-2
seconds and retry.
