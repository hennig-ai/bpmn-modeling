---
name: bpmn-modeling
description: >
  Create, modify, and validate BPMN process models. TRIGGER when: user mentions BPMN,
  process modeling with BPMN, Start Event, Gateway, Sequence Flow, User Task, or asks
  to validate/check a BPMN model. Do NOT trigger for general process descriptions
  without BPMN context or other model types.
metadata:
  version: "5.3.0"
---

# BPMN Modeling — Skill

## Trigger Examples

Examples that trigger:
- "Create a BPMN model for an order process"
- "Model this as BPMN"
- "Add an Exclusive Gateway" (in the context of an existing BPMN model)
- "Let's modify the BPMN model order-process.md" (modification of an existing BPMN file)
- "Validate the BPMN model" (explicit validation request)
- "Check the BPMN file for errors"

**Do NOT trigger for:**
- "Let's describe a process" (no BPMN context)
- "Model an order process" (no explicit BPMN context)
- "Create a data model" (different model type)
- General process descriptions without BPMN context
- General BPMN questions without a modeling request

---

## Reference Files

This skill works with the following reference documents in the skill folder:

| File | Purpose |
|------|---------|
| `references/bpmn-instance-example.md` | Reference instance: authoritative table format and example data |
| `references/bpmn-hierarchy.md` | Inheritance hierarchy of BPMN elements, `element_type` overview |
| `references/event-detail-tables.md` | Event definition tables and their relationship to `element_type` |
| `references/bpmn-schema.md` | Complete schema documentation of all tables, columns, constraints, value domains |

### Loading Strategy

**MUST load before every modeling task:**
- `references/bpmn-instance-example.md` — authoritative table format and FK relationship patterns
- `references/bpmn-hierarchy.md` — `element_type` mapping
- `references/event-detail-tables.md` — event definition delineation

**Consult as needed:**
- `references/bpmn-schema.md` — only when a specific table definition is unclear (e.g. columns, constraints, value domains of a particular table)

---

## Mode Detection

Determine the mode at the start of each interaction:

### Mode A: New Model
- User describes a process without an existing model
- User wants to "create a new model"
- → Generate a complete new model from scratch

### Mode B: Modification
- User provides an existing model (Markdown tables) and describes changes
- User wants to add, remove, or modify elements
- → Adopt the existing model, apply targeted modifications, output the complete model

**When unclear**: Explicitly ask whether an existing model is present.

---

## Output Format

- Use **exclusively** the Markdown table format from `references/bpmn-instance-example.md`
- All tables with `## TableName` as heading
- Output the complete model (not just modified tables)
- No additional explanations between tables
- Explanations of design decisions **before** or **after** the model, not within it

---

## Rules

### 1. Format Conformity
- Use **EXACTLY** the Markdown table format from `references/bpmn-instance-example.md`
- No deviations in formatting, column order, or structure
- Column names exactly as defined in the schema
- Empty/unfilled optional fields: `##!empty!##` as placeholder value

### 2. Table Order
Tables must be output in the following canonical order. Tables without data rows are omitted (see Rule 3).

1. `bpmn_model`
2. `bpmn_process`
3. `collaboration`
4. `bpmn_element`
5. `message_definition`
6. `signal_definition`
7. `error_definition`
8. `process_element`
9. `activity`
10. `task`
11. `service_task`
12. `user_task`
13. `script_task`
14. `business_rule_task`
15. `subprocess`
16. `call_activity`
17. `event`
18. `message_event_definition`
19. `timer_event_definition`
20. `error_event_definition`
21. `signal_event_definition`
22. `sequence_flow`
23. `gateway`
24. `message_flow`
25. `association`
26. `pool`
27. `lane`
28. `lane_element`
29. `data_object`
30. `data_store`
31. `text_annotation`
32. `data_input`
33. `data_output`
34. `data_association`

### 3. Table Generation — CRITICAL
- **NEVER output empty tables**
- A table is ONLY included in the output if it contains at least one data row (not just the header)
- **FORBIDDEN**: Tables with only a header row and no data rows
- **ALLOWED**: Only tables with header + at least one data row
- The order of actually generated tables must follow the list above (Rule 2)

### 4. Primary Keys (PK)
- Format: integers written with leading zeros to the **id width of the model**
  - A new model uses four digits: `0001`, `0002`, …
  - An existing model keeps the width its ids already have — older models use three digits (`001`). Never rewrite the ids of an existing model to another width
  - A number that needs more digits than the width is written out in full, without leading zeros: `1000` in a three-digit model, `10000` in a four-digit one
  - Every reference (FK) is written exactly like the id it points to: `0124` refers to `0124`, never to `124`
- Exception: `bpmn_model_id` — format `YYYYMMDD_HHMM_SS_NNN` (e.g. `20251026_1730_56_001`); its suffix is not an id width
- Unique within each table
- For new entries: highest existing PK + 1, written in the width of the model
- Existing PKs are NEVER changed — neither their number nor their notation

### 5. Foreign Keys (FK) — Referential Integrity
- FK values MUST exist in the referenced table
- Schema notation: `<table>.<column>` indicates the reference target
- FK values must be semantically meaningful (not arbitrary)
- During modifications: verify all existing FKs for consistency after the change

### 6. CRITICAL: element_type Population

#### Base Rule
`element_type` contains the MOST SPECIFIC type in the inheritance hierarchy **that has its own `bpmn_element_id`**.

#### Determination Algorithm
1. Identify all tables in which the element has entries
2. Find the DEEPEST table that references `bpmn_element_id` as FK
3. The table name (without prefix/suffix) = element_type

#### Specialization via Subtype Tables vs. Type Columns

The schema uses two mechanisms for specialization:

| Mechanism | element_type | Specialization via |
|-----------|--------------|-------------------|
| **Subtype table** | Table name | Separate table with its own PK |
| **Type column** | Parent table name | Column in the parent table |

#### Overview of All Element Types and Their Specialization

| element_type | Further specialization | Column/Table |
|--------------|----------------------|--------------|
| `event` | event_type (start, end, intermediate_catch, intermediate_throw, boundary) | `event.event_type` |
| `event` | event_definition_type (message, timer, error, signal, none, ...) | `event.event_definition_type` |
| `gateway` | gateway_type (exclusive, inclusive, parallel, event_based, complex) | `gateway.gateway_type` |
| `gateway` | gateway_direction (converging, diverging, mixed) | `gateway.gateway_direction` |
| `subprocess` | is_transaction, triggered_by_event | `subprocess.*` |
| `service_task` | - | Subtype table of `task` |
| `user_task` | - | Subtype table of `task` |
| `script_task` | - | Subtype table of `task` |
| `business_rule_task` | - | Subtype table of `task` |
| `call_activity` | - | Subtype table of `activity` |
| `sequence_flow` | is_default, condition_expression | `sequence_flow.*` |
| `data_object` | is_collection, state | `data_object.*` |

#### IMPORTANT: Event Definitions are NOT bpmn_elements
The tables `message_event_definition`, `timer_event_definition`, `error_event_definition`, `signal_event_definition` have NO `bpmn_element_id` — they reference `event_id`. Therefore, for events with a definition, the `element_type` is always `event`; specialization is done via `event.event_definition_type`.

#### IMPORTANT: Gateways Have NO Subtype Tables
There are no separate tables for `exclusive_gateway`, `parallel_gateway`, etc. The `element_type` is always `gateway`; specialization is done via `gateway.gateway_type`.

#### Common Mistakes to Avoid

**Tasks:**
❌ WRONG: element_type='task' for a User Task
✅ CORRECT: element_type='user_task'

❌ WRONG: element_type='activity' for a Service Task
✅ CORRECT: element_type='service_task'

**Events:**
❌ WRONG: element_type='message_event_definition' for a Message Event
✅ CORRECT: element_type='event' (specialization via event.event_definition_type='message')

**Gateways:**
❌ WRONG: element_type='exclusive_gateway' for an XOR Gateway
✅ CORRECT: element_type='gateway' (specialization via gateway.gateway_type='exclusive')

❌ WRONG: element_type='parallel_gateway' for an AND Gateway
✅ CORRECT: element_type='gateway' (specialization via gateway.gateway_type='parallel')

**Boundary Events:**
❌ WRONG: `event.event_type='boundary'` with an empty `attached_to_bpmn_element_id`
✅ CORRECT: `attached_to_bpmn_element_id` names the activity the event sits on

❌ WRONG: a sequence flow leading INTO the boundary event
✅ CORRECT: the boundary event has outgoing flows only — the attachment takes the place of the incoming flow

**Pools and Message Flows:**
❌ WRONG: a `process_element` row for a pool or a message flow
✅ CORRECT: `collaboration_id` on the pool / message flow, no `process_element` row

❌ WRONG: leaving the name of a message flow or of its `message_definition` empty to avoid a doubled caption at the envelope symbol
✅ CORRECT: both names are mandatory and stay filled — the export decides what is drawn and emits the message without a name (see Validation Rule 12 in `references/bpmn-schema.md`)

**Connections and Artifacts:**
❌ WRONG: an association from a text annotation in a process to a message flow or pool of the collaboration
✅ CORRECT: an artifact cannot leave its process — annotate the sending or receiving element instead

❌ WRONG: a sequence flow whose source or target lies in another process, or is an artifact or data element
✅ CORRECT: sequence flows connect flow objects of one and the same process; across container boundaries only a message flow connects

❌ WRONG: a text annotation with a name in `bpmn_element.name`
✅ CORRECT: the text annotation's `name` stays empty and its content goes into `text_annotation.text` — BPMN 2.0 knows no name for a text annotation (rules TAN-001, TAN-002)

❌ WRONG: a data association from an end event to a data object ("the process ends with the approved invoice")
✅ CORRECT: the activity before the end event writes the data object — a throwing event (end, intermediate throw) only reads data, a catching event (start, intermediate catch, boundary) only writes data (rules EVT-001, EVT-002)

❌ WRONG: a text annotation listed in `lane_element`
✅ CORRECT: only flow nodes belong to a lane; a text annotation is drawn next to the element its association points to (rule TAN-010)

### 7. Data Integrity
- Observe all constraints defined in the schema
- Every element except a text annotation carries a name (rule ELM-002, level `basic`, so it applies at every validation level); names need not be unique — per the BPMN 2.0 spec only IDs are unique. This holds regardless of whether the name is drawn in the diagram — `##!empty!##` is not a name
- A text annotation gets no name: its content goes into `text_annotation.text`. This satisfies every validation level, including TAN-002 at `best_practice`
- A name is not a label: whether an element's name becomes visible in the diagram is decided per element type when exporting (see Validation Rule 12 in `references/bpmn-schema.md`). Never leave a name empty to keep the diagram clean
- Use only values from defined value domains (see `references/bpmn-schema.md`)
- Ensure inheritance relationships are consistent
- Every executable process (`is_executable=true`) must have at least one start event and one end event
- All flow objects must be connected via sequence flows — no isolated elements ("islands"). Exceptions: start events (outgoing only), end events (incoming only), and boundary events (outgoing only — their incoming connection is the attachment to an activity, not a sequence flow)
- Containment is split by element type: pools and message flows get **no** row in `process_element` — they belong to a collaboration via `collaboration_id`. Every other element gets exactly one `process_element` row
- Connecting and artifact elements stay inside their own container: for a sequence flow, an association and a data association, both endpoints must belong to the same process as the element itself. The message flow is the only element type that connects across container boundaries — which is why it belongs to the collaboration

---

## Workflow

### Mode A: New Model

1. Fully understand the business requirements — ask for clarification if anything is unclear
2. Map BPMN concepts to database structures (reference: `references/bpmn-hierarchy.md`)
3. Generate `bpmn_model_id` using the format `YYYYMMDD_HHMM_SS_001` (current date)
4. Populate all tables top to bottom (canonical order, Rule 2), with four-digit ids starting at `0001` (Rule 4)
5. Output the complete model

### Mode B: Modification

1. Analyze the existing model — capture all PKs, FKs, and relationships
2. Clarify desired changes with the user if needed
3. Modify only the affected tables
4. New entries: PK = current maximum + 1, written in the id width the model already has (Rule 4) — a three-digit model stays three-digit
5. Deleted elements: verify and clean up all dependent FK references
6. Output the **complete** model (not just modified tables)

### When Unclear
- Ask specifically about missing details
- Resolve ambiguities before output
- Confirm critical design decisions (e.g. transaction subprocess, event-based gateway)
- Point out potential BPMN conformity issues

---

## Automated Validation

The skill includes a validation script (`scripts/validate_bpmn.py`) that programmatically validates BPMN models against the schema and hierarchy.

### Trigger — MANDATORY

The script MUST be executed in both cases — never skip it, never replace it with manual checks:

- **Explicit**: The user requests validation (e.g. "Validate the model", "Check the BPMN file") → run the script immediately. A manual review of the Rules is NO substitute for the script.
- **After modeling**: Once ALL modeling changes for a request are done and the model file has been written → run the script once at the end (NOT after each atomic change)

### Invocation

Save the model to a Markdown file, then run:
```bash
python <skill-path>/scripts/validate_bpmn.py <model_file>
```

The script writes all output to stdout (results and errors).

By default the script validates against `spec_v2`, the rules required by the BPMN 2.0 specification. Only when the user explicitly asks for best practices, pass the level as second argument:
```bash
python <skill-path>/scripts/validate_bpmn.py <model_file> best_practice
```

The script needs Python 3.10 or newer. It brings its own libraries in `lib/` next to `scripts/`. Do NOT install anything with pip — not even when an import fails; report the error to the user instead.

### Auto-Repair Loop

When validation reports errors:

1. **Analyze** the validation output
2. **Categorize** each error:
   - **Clearly resolvable**: The correct fix can be unambiguously derived from the schema, hierarchy, and model context (e.g. wrong `element_type`, missing FK, incorrect PK format) → fix automatically
   - **Ambiguous**: The fix requires a design decision or additional information from the user (e.g. missing process elements, contradictory relationships) → ask the user before proceeding
3. **Apply** all clear fixes to the model
4. **Re-validate** by running the script again
5. **Repeat** until validation passes or only ambiguous errors remain that require user input

### Important

- Never suppress or ignore validation errors
- Never skip validation to save time — it is a mandatory quality gate
- If validation fails repeatedly on the same error, do not loop indefinitely — present the issue to the user after 2 failed repair attempts

---

## Visualization

Whenever the user asks to see, show, display, visualize or draw a BPMN model, use the `bpmn-md-to-xml` skill: it exports the model to `.bpmn` files and uploads them to bpmn.io in the browser.

Never draw a BPMN diagram yourself — no Mermaid, no ASCII art, no SVG, no HTML or canvas page, no artifact, no generated image — not even as a quick preview. If the `bpmn-md-to-xml` skill is not available, tell the user so instead of drawing the diagram.

---

## Error Handling

When BPMN rules are violated:
- Inform the user about the specific rule violation
- Suggest a conforming alternative
- Do NOT create non-conforming models

When requirements are contradictory:
- Explicitly name the contradiction
- Ask which requirement takes priority
- Only model after clarification
