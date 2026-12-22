# BPMN Database Schema Documentation

## Schema Overview

**Name**: BPMN Process Model Database Schema  
**Version**: 4.2  
**Purpose**: Store and manage Business Process Model and Notation (BPMN) process definitions, including flow objects, connecting objects, swimlanes, and artifacts.

## Domain Model Semantics

- A **model** is the top-level container that represents a complete BPMN model (exactly one per instance)
- A **process** is a container for BPMN elements that represents a complete business process (a model can contain multiple processes)
- A **collaboration** is a container for the interaction between participants (a model can contain multiple collaborations). Its **pools** are the participants, its **message flows** the connections between them. Pools and message flows belong to a collaboration, never to a process.
- **Flow objects** (activities, events, gateways) are the main building blocks of a process
- **Connecting objects** (sequence flows, message flows, associations) link flow objects together
- **Swimlanes** (pools, lanes) represent organizational responsibilities
- **Data objects** and **data stores** represent information used in the process
- All BPMN elements inherit from a common base entity (`bpmn_element`)

## Tables

### Table: bpmn_model

**Description**: Represents the BPMN model container metadata (exactly ONE row per model instance).

| Column | Data Type | Description | Constraints | References |
|--------|-----------|-------------|------------|------------|
| bpmn_model_id | VARCHAR(50) | Unique model identifier | PK, NOT NULL | |
| name | VARCHAR(255) | Name of the model | NOT NULL | |
| version | VARCHAR(20) | Version number of the model | | |
| author | VARCHAR(100) | Author or creator of the model | | |
| creation_date | TIMESTAMP | Model creation date | | |
| modification_date | TIMESTAMP | Date of last modification | | |
| documentation | TEXT | Model-level documentation | | |

### Table: bpmn_process

**Description**: Represents a BPMN process that belongs to a model and serves as a container for BPMN elements.

| Column | Data Type | Description | Constraints | References |
|--------|-----------|-------------|------------|------------|
| bpmn_process_id | INTEGER | Unique identifier for the process | PK, AUTO_INCREMENT | |
| bpmn_model_id | VARCHAR(50) | Reference to the model | FK, NOT NULL | bpmn_model.bpmn_model_id |
| name | VARCHAR(255) | Name of the process | NOT NULL | |
| is_executable | BOOLEAN | Indicates whether the process is executable | | |
| documentation | TEXT | Textual documentation of the process | | |

### Table: collaboration

**Description**: Represents a BPMN collaboration that belongs to a model and describes the interaction between participants. A model can contain several independent collaborations; each one is rendered as its own diagram.

| Column | Data Type | Description | Constraints | References |
|--------|-----------|-------------|------------|------------|
| collaboration_id | INTEGER | Unique identifier for the collaboration | PK, AUTO_INCREMENT | |
| bpmn_model_id | VARCHAR(50) | Reference to the model | FK, NOT NULL | bpmn_model.bpmn_model_id |
| name | VARCHAR(255) | Name of the collaboration | NOT NULL | |
| documentation | TEXT | Textual documentation of the collaboration | | |

**NOTE**: A collaboration is a container directly below the model, just like a process. It is therefore **not** a `bpmn_element` and does not appear in the value domain of `element_type`.

### Table: bpmn_element

**Description**: The central base entity from which all BPMN elements are derived.

| Column | Data Type | Description | Constraints | References |
|--------|-----------|-------------|------------|------------|
| bpmn_element_id | INTEGER | Unique identifier for the element | PK, AUTO_INCREMENT | |
| name | VARCHAR(255) | Name of the element | | |
| documentation | TEXT | Textual documentation or description of the element | | |
| element_type | VARCHAR(50) | Discriminator indicating the type of element | NOT NULL | |

**Value Domain for element_type**: ["service_task", "user_task", "script_task", "business_rule_task", "subprocess", "call_activity", "event", "gateway", "sequence_flow", "message_flow", "association", "pool", "lane", "data_object", "data_store", "text_annotation", "data_input", "data_output", "data_association"]

**NOTE**: The values "activity" and "task" are NOT valid element_type values. Always use the most specific subtype (e.g. "user_task" instead of "task", "subprocess" instead of "activity").

**NOTE**: Every element except a text annotation carries a name. The name identifies the element for a human reader independently of its numeric id, which is why it is mandatory even for elements whose name is never drawn in the diagram (see Validation Rule 12). The placeholder `##!empty!##` is not a name. Per the BPMN 2.0 specification, `name` is optional and carries no uniqueness constraint; this model requires it (for readability) but does not enforce uniqueness across the model, in line with the spec.

The obligation is not a column constraint but rule **ELM-002** on level `basic` in `rules/bpmn_element.md`. `basic` is part of every validation level, so the rule applies to every run, exactly as strictly as a `NOT NULL` would. Being a rule, it can make the one exception the model needs: a **text annotation gets no name**. BPMN 2.0 knows no name for a text annotation (`tTextAnnotation` derives from `tArtifact`); its content belongs in `text_annotation.text` (TAN-001), and at level `best_practice` rule TAN-002 asks for the name to stay empty. A column constraint applies before any rule and on every level, so it would make TAN-002 impossible to satisfy.

### Table: message_definition

**Description**: Defines message types used in Message Events and Message Flows.

| Column | Data Type | Description | Constraints | References |
|--------|-----------|-------------|------------|------------|
| message_definition_id | INTEGER | Unique identifier for the message | PK, AUTO_INCREMENT | |
| name | VARCHAR(255) | Name of the message | NOT NULL | |
| item_id | VARCHAR(50) | Reference to an Item Definition element | | |

**NOTE**: A message is not a `bpmn_element` — a message and the message flow carrying it may well have the same name. The name is mandatory here because it identifies the message type in the model, but it is deliberately **not** exported to BPMN XML (see Validation Rule 12).

### Table: signal_definition

**Description**: Defines signal types used in Signal Events.

| Column | Data Type | Description | Constraints | References |
|--------|-----------|-------------|------------|------------|
| signal_definition_id | INTEGER | Unique identifier for the signal | PK, AUTO_INCREMENT | |
| name | VARCHAR(255) | Name of the signal | NOT NULL | |
| signal_type | VARCHAR(50) | Type of the signal | | |

### Table: error_definition

**Description**: Defines error types used in Error Events.

| Column | Data Type | Description | Constraints | References |
|--------|-----------|-------------|------------|------------|
| error_definition_id | INTEGER | Unique identifier for the error | PK, AUTO_INCREMENT | |
| name | VARCHAR(255) | Name of the error | NOT NULL | |
| error_code | VARCHAR(50) | Error code | | |
| structure_id | VARCHAR(50) | Reference to a data structure | | |

### Table: process_element

**Description**: Junction table defining the membership of elements to processes. Elements of type `pool` and `message_flow` have **no** row here — they belong to a collaboration and carry a `collaboration_id` instead. Lanes do have a row, because a lane set is contained in a process.

| Column | Data Type | Description | Constraints | References |
|--------|-----------|-------------|------------|------------|
| process_element_id | INTEGER | Unique identifier | PK, AUTO_INCREMENT | |
| bpmn_process_id | INTEGER | Reference to the process | FK | bpmn_process.bpmn_process_id |
| bpmn_element_id | INTEGER | Reference to the element | FK | bpmn_element.bpmn_element_id |

### Table: activity

**Description**: Represents activities in the BPMN process, such as Tasks or Subprocesses.

| Column | Data Type | Description | Constraints | References |
|--------|-----------|-------------|------------|------------|
| activity_id | INTEGER | Unique identifier | PK, AUTO_INCREMENT | |
| bpmn_element_id | INTEGER | Reference to the base element | FK, UNIQUE | bpmn_element.bpmn_element_id |
| activity_type | VARCHAR(50) | Type of activity | NOT NULL | |
| is_multi_instance | BOOLEAN | Indicates whether this is a multi-instance activity | | |
| loop_type | VARCHAR(20) | Type of loop | | |
| is_ad_hoc | BOOLEAN | Indicates whether the activity is ad hoc | | |
| is_compensation | BOOLEAN | Indicates whether the activity is a compensation | | |
| start_quantity | INTEGER | Number of required incoming tokens to start | | |
| completion_quantity | INTEGER | Number of tokens generated upon completion | | |

**Value Domain for activity_type**: ["task", "subprocess", "call_activity"]
**Value Domain for loop_type**: ["standard", "multi_instance_sequential", "multi_instance_parallel", "none"]

### Table: task

**Description**: Specialization of an activity that represents an atomic work step.

| Column | Data Type | Description | Constraints | References |
|--------|-----------|-------------|------------|------------|
| task_id | INTEGER | Unique identifier | PK, AUTO_INCREMENT | |
| activity_id | INTEGER | Reference to the activity | FK, UNIQUE | activity.activity_id |
| task_type | VARCHAR(50) | Type of task | NOT NULL | |
| implementation | VARCHAR(50) | Type of implementation | | |

**Value Domain for task_type**: ["user", "service", "send", "receive", "manual", "business_rule", "script"]
**Value Domain for implementation**: ["webservice", "##unspecified", "other"]

### Table: service_task

**Description**: A specialized task that represents a service or application.

| Column | Data Type | Description | Constraints | References |
|--------|-----------|-------------|------------|------------|
| service_task_id | INTEGER | Unique identifier | PK, AUTO_INCREMENT | |
| task_id | INTEGER | Reference to the task | FK, UNIQUE | task.task_id |
| operation_id | VARCHAR(50) | Reference to an operation | | |
| implementation_id | VARCHAR(255) | Reference to a specific implementation | | |

### Table: user_task

**Description**: A specialized task performed by a human user.

| Column | Data Type | Description | Constraints | References |
|--------|-----------|-------------|------------|------------|
| user_task_id | INTEGER | Unique identifier | PK, AUTO_INCREMENT | |
| task_id | INTEGER | Reference to the task | FK, UNIQUE | task.task_id |
| implementation | VARCHAR(100) | Implementation details for user interaction | | |
| assignment_expression | TEXT | Expressions for assignment rules | | |

### Table: script_task

**Description**: A specialized task that executes a script.

| Column | Data Type | Description | Constraints | References |
|--------|-----------|-------------|------------|------------|
| script_task_id | INTEGER | Unique identifier | PK, AUTO_INCREMENT | |
| task_id | INTEGER | Reference to the task | FK, UNIQUE | task.task_id |
| script | TEXT | The script code to execute | | |
| script_format | VARCHAR(50) | Format or language of the script | | |

**Value Domain for script_format**: ["javascript", "groovy", "python", "java", "other", "text/x-git-diff", "text/markdown", "text/x-pytest-output", "text/x-flutter-output"]

### Table: business_rule_task

**Description**: A specialized task that executes business rules.

| Column | Data Type | Description | Constraints | References |
|--------|-----------|-------------|------------|------------|
| business_rule_task_id | INTEGER | Unique identifier | PK, AUTO_INCREMENT | |
| task_id | INTEGER | Reference to the task | FK, UNIQUE | task.task_id |
| implementation | VARCHAR(100) | Implementation details for rule execution | | |
| rule_names | TEXT | Names of the rules to execute | | |

### Table: subprocess

**Description**: A composite activity that contains a self-contained process flow.

| Column | Data Type | Description | Constraints | References |
|--------|-----------|-------------|------------|------------|
| subprocess_id | INTEGER | Unique identifier | PK, AUTO_INCREMENT | |
| activity_id | INTEGER | Reference to the activity | FK, UNIQUE | activity.activity_id |
| is_transaction | BOOLEAN | Indicates whether the subprocess is treated as a transaction | | |
| triggered_by_event | BOOLEAN | Indicates whether the subprocess is triggered by an event | | |

### Table: call_activity

**Description**: An activity that references and executes another process.

| Column | Data Type | Description | Constraints | References |
|--------|-----------|-------------|------------|------------|
| call_activity_id | INTEGER | Unique identifier | PK, AUTO_INCREMENT | |
| activity_id | INTEGER | Reference to the activity | FK, UNIQUE | activity.activity_id |
| bpmn_process_id_reference | INTEGER | Reference to the called process | FK | bpmn_process.bpmn_process_id |

### Table: event

**Description**: Represents events in the BPMN process (Start, End, Intermediate events).

| Column | Data Type | Description | Constraints | References |
|--------|-----------|-------------|------------|------------|
| event_id | INTEGER | Unique identifier | PK, AUTO_INCREMENT | |
| bpmn_element_id | INTEGER | Reference to the base element | FK, UNIQUE | bpmn_element.bpmn_element_id |
| event_type | VARCHAR(50) | Type of event | NOT NULL | |
| event_definition_type | VARCHAR(50) | Type of event definition | | |
| is_interrupting | BOOLEAN | Indicates whether the event is interrupting | | |
| attached_to_bpmn_element_id | INTEGER | Reference to the activity a boundary event is attached to | FK | bpmn_element.bpmn_element_id |

**Value Domain for event_type**: ["start", "end", "intermediate_catch", "intermediate_throw", "boundary"]
**Value Domain for event_definition_type**: ["message", "timer", "error", "signal", "none", "conditional", "escalation", "compensation", "link", "terminate"]

### Table: message_event_definition

**Description**: Defines a message-based event.

| Column | Data Type | Description | Constraints | References |
|--------|-----------|-------------|------------|------------|
| message_event_definition_id | INTEGER | Unique identifier | PK, AUTO_INCREMENT | |
| event_id | INTEGER | Reference to the event | FK, UNIQUE | event.event_id |
| message_definition_id | INTEGER | Reference to a message definition | FK | message_definition.message_definition_id |
| operation_id | VARCHAR(50) | Reference to an operation | | |

### Table: timer_event_definition

**Description**: Defines a time-based event.

| Column | Data Type | Description | Constraints | References |
|--------|-----------|-------------|------------|------------|
| timer_event_definition_id | INTEGER | Unique identifier | PK, AUTO_INCREMENT | |
| event_id | INTEGER | Reference to the event | FK, UNIQUE | event.event_id |
| time_date | TEXT | A specific date (ISO-8601) | | |
| time_duration | TEXT | A time duration (ISO-8601) | | |
| time_cycle | TEXT | A recurring time interval (ISO-8601) | | |

### Table: error_event_definition

**Description**: Defines an error-based event.

| Column | Data Type | Description | Constraints | References |
|--------|-----------|-------------|------------|------------|
| error_event_definition_id | INTEGER | Unique identifier | PK, AUTO_INCREMENT | |
| event_id | INTEGER | Reference to the event | FK, UNIQUE | event.event_id |
| error_definition_id | INTEGER | Reference to an error definition | FK | error_definition.error_definition_id |

### Table: signal_event_definition

**Description**: Defines a signal-based event.

| Column | Data Type | Description | Constraints | References |
|--------|-----------|-------------|------------|------------|
| signal_event_definition_id | INTEGER | Unique identifier | PK, AUTO_INCREMENT | |
| event_id | INTEGER | Reference to the event | FK, UNIQUE | event.event_id |
| signal_definition_id | INTEGER | Reference to a signal definition | FK | signal_definition.signal_definition_id |

### Table: sequence_flow

**Description**: Defines the control flow between activities, events, and gateways.

| Column | Data Type | Description | Constraints | References |
|--------|-----------|-------------|------------|------------|
| sequence_flow_id | INTEGER | Unique identifier | PK, AUTO_INCREMENT | |
| bpmn_element_id | INTEGER | Reference to the base element | FK, UNIQUE | bpmn_element.bpmn_element_id |
| source_bpmn_element_id | INTEGER | Reference to the source element | FK, NOT NULL | bpmn_element.bpmn_element_id |
| target_bpmn_element_id | INTEGER | Reference to the target element | FK, NOT NULL | bpmn_element.bpmn_element_id |
| is_default | BOOLEAN | Indicates whether this is the default flow from a gateway | | |
| condition_expression | TEXT | Condition expression for conditional flows | | |

### Table: gateway

**Description**: Represents decision and branching points in the process flow.

| Column | Data Type | Description | Constraints | References |
|--------|-----------|-------------|------------|------------|
| gateway_id | INTEGER | Unique identifier | PK, AUTO_INCREMENT | |
| bpmn_element_id | INTEGER | Reference to the base element | FK, UNIQUE | bpmn_element.bpmn_element_id |
| gateway_type | VARCHAR(50) | Type of gateway | NOT NULL | |
| gateway_direction | VARCHAR(50) | Direction of gateway | | |
| sequence_flow_id | INTEGER | Reference to a sequence flow used as default | FK | sequence_flow.bpmn_element_id |

**Value Domain for gateway_type**: ["exclusive", "inclusive", "parallel", "event_based", "complex"]
**Value Domain for gateway_direction**: ["converging", "diverging", "mixed"]

### Table: message_flow

**Description**: Defines the message flow between pools or participants.

| Column | Data Type | Description | Constraints | References |
|--------|-----------|-------------|------------|------------|
| message_flow_id | INTEGER | Unique identifier | PK, AUTO_INCREMENT | |
| bpmn_element_id | INTEGER | Reference to the base element | FK, UNIQUE | bpmn_element.bpmn_element_id |
| collaboration_id | INTEGER | Reference to the collaboration this message flow belongs to | FK, NOT NULL | collaboration.collaboration_id |
| source_bpmn_element_id | INTEGER | Reference to the sending element | FK, NOT NULL | bpmn_element.bpmn_element_id |
| target_bpmn_element_id | INTEGER | Reference to the receiving element | FK, NOT NULL | bpmn_element.bpmn_element_id |
| message_definition_id | INTEGER | Reference to a message definition | FK | message_definition.message_definition_id |

### Table: association

**Description**: Connects information and artifact elements with BPMN base elements.

| Column | Data Type | Description | Constraints | References |
|--------|-----------|-------------|------------|------------|
| association_id | INTEGER | Unique identifier | PK, AUTO_INCREMENT | |
| bpmn_element_id | INTEGER | Reference to the base element | FK, UNIQUE | bpmn_element.bpmn_element_id |
| source_bpmn_element_id | INTEGER | Reference to the source element | FK, NOT NULL | bpmn_element.bpmn_element_id |
| target_bpmn_element_id | INTEGER | Reference to the target element | FK, NOT NULL | bpmn_element.bpmn_element_id |
| association_direction | VARCHAR(20) | Direction of association | | |

**Value Domain for association_direction**: ["none", "one", "both"]

### Table: pool

**Description**: Represents a participant in the BPMN process.

| Column | Data Type | Description | Constraints | References |
|--------|-----------|-------------|------------|------------|
| pool_id | INTEGER | Unique identifier | PK, AUTO_INCREMENT | |
| bpmn_element_id | INTEGER | Reference to the base element | FK, UNIQUE | bpmn_element.bpmn_element_id |
| collaboration_id | INTEGER | Reference to the collaboration this pool participates in | FK, NOT NULL | collaboration.collaboration_id |
| bpmn_process_id | INTEGER | Reference to the contained process | FK | bpmn_process.bpmn_process_id |
| is_closed | BOOLEAN | Indicates whether the pool is closed | | |

### Table: lane

**Description**: Represents a subdivision within a pool, often for roles or organizational units.

| Column | Data Type | Description | Constraints | References |
|--------|-----------|-------------|------------|------------|
| lane_id | INTEGER | Unique identifier | PK, AUTO_INCREMENT | |
| bpmn_element_id | INTEGER | Reference to the base element | FK, UNIQUE | bpmn_element.bpmn_element_id |
| pool_id | INTEGER | Reference to the parent pool | FK, NOT NULL | pool.bpmn_element_id |

### Table: lane_element

**Description**: Junction table defining the membership of elements to lanes.

| Column | Data Type | Description | Constraints | References |
|--------|-----------|-------------|------------|------------|
| lane_element_id | INTEGER | Unique identifier | PK, AUTO_INCREMENT | |
| lane_bpmn_element_id | INTEGER | Reference to the lane | FK | lane.bpmn_element_id |
| bpmn_element_id | INTEGER | Reference to the contained element | FK | bpmn_element.bpmn_element_id |

### Table: data_object

**Description**: Represents data used in the process.

| Column | Data Type | Description | Constraints | References |
|--------|-----------|-------------|------------|------------|
| data_object_id | INTEGER | Unique identifier | PK, AUTO_INCREMENT | |
| bpmn_element_id | INTEGER | Reference to the base element | FK, UNIQUE | bpmn_element.bpmn_element_id |
| is_collection | BOOLEAN | Indicates whether this is a collection of data objects | | |
| state | VARCHAR(100) | State of the data object | | |

### Table: data_store

**Description**: Represents a persistent data storage.

| Column | Data Type | Description | Constraints | References |
|--------|-----------|-------------|------------|------------|
| data_store_id | INTEGER | Unique identifier | PK, AUTO_INCREMENT | |
| bpmn_element_id | INTEGER | Reference to the base element | FK, UNIQUE | bpmn_element.bpmn_element_id |
| capacity | INTEGER | Capacity of the data store | | |
| is_unlimited | BOOLEAN | Indicates whether the data store has unlimited capacity | | |

### Table: text_annotation

**Description**: Allows adding text comments to the diagram.

| Column | Data Type | Description | Constraints | References |
|--------|-----------|-------------|------------|------------|
| text_annotation_id | INTEGER | Unique identifier | PK, AUTO_INCREMENT | |
| bpmn_element_id | INTEGER | Reference to the base element | FK, UNIQUE | bpmn_element.bpmn_element_id |
| text | TEXT | The content of the text annotation | | |

### Table: data_input

**Description**: Represents input data for an activity or process.

| Column | Data Type | Description | Constraints | References |
|--------|-----------|-------------|------------|------------|
| data_input_id | INTEGER | Unique identifier | PK, AUTO_INCREMENT | |
| bpmn_element_id | INTEGER | Reference to the base element | FK, UNIQUE | bpmn_element.bpmn_element_id |
| name | VARCHAR(255) | Name of the input element | | |
| is_collection | BOOLEAN | Indicates whether this is a collection of data | | |

### Table: data_output

**Description**: Represents output data from an activity or process.

| Column | Data Type | Description | Constraints | References |
|--------|-----------|-------------|------------|------------|
| data_output_id | INTEGER | Unique identifier | PK, AUTO_INCREMENT | |
| bpmn_element_id | INTEGER | Reference to the base element | FK, UNIQUE | bpmn_element.bpmn_element_id |
| name | VARCHAR(255) | Name of the output element | | |
| is_collection | BOOLEAN | Indicates whether this is a collection of data | | |

### Table: data_association

**Description**: Connects activities with data elements and defines the data flow.

| Column | Data Type | Description | Constraints | References |
|--------|-----------|-------------|------------|------------|
| data_association_id | INTEGER | Unique identifier | PK, AUTO_INCREMENT | |
| bpmn_element_id | INTEGER | Reference to the base element | FK, UNIQUE | bpmn_element.bpmn_element_id |
| source_bpmn_element_id | INTEGER | Reference to the source data element | FK, NOT NULL | bpmn_element.bpmn_element_id |
| target_bpmn_element_id | INTEGER | Reference to the target data element | FK, NOT NULL | bpmn_element.bpmn_element_id |
| transformation_expression | TEXT | Expression for data transformation | | |
| assignment_expression | TEXT | Expression for data assignment | | |

## Key Relationships

### Process to Elements
- **Type**: many-to-many
- **Junction Table**: process_element
- **Description**: Defines which elements belong to which processes. Pools and message flows are excluded — they belong to a collaboration

### Collaboration to Participants
- **Type**: one-to-many
- **Example**: collaboration → pool(s), collaboration → message flow(s)
- **Description**: A pool and a message flow each belong to exactly one collaboration. Two pools in different collaborations may reference the same process — the same process acting in two participant roles

### Element Specialization
- **Type**: one-to-one (inheritance)
- **Example**: bpmn_element → activity → task → service_task
- **Description**: Specialized elements inherit from more general elements

### Process Flow
- **Type**: one-to-many
- **Example**: source_element → sequence_flow → target_element
- **Description**: Sequence flows connect source and target elements defining the process execution path

### Pool to Lanes
- **Type**: one-to-many
- **Example**: pool → lane(s)
- **Description**: A pool can contain multiple lanes representing different responsibilities

### Lanes to Elements
- **Type**: many-to-many
- **Junction Table**: lane_element
- **Description**: Elements can be assigned to lanes representing organizational responsibilities

### Data Flow
- **Type**: one-to-many
- **Example**: source_element → data_association → target_element
- **Description**: Data associations connect activities with data objects/stores

## Validation Rules

1. Every process must have at least one start event and one end event
2. Sequence flows cannot have the same element as both source and target
3. Every task must be connected with at least one incoming and one outgoing sequence flow (except start/end events)
4. Pools must either reference a process or contain lanes
5. Elements assigned to a lane must belong to the same process as the lane's pool
6. For any message flow, let:
   - `source_pool` = the pool containing the source element (or the source itself if it's a pool)
   - `target_pool` = the pool containing the target element (or the target itself if it's a pool)
   
   The constraint `source_pool ≠ target_pool` must be satisfied.
   
   **Implementation Notes**:
   - A message flow is invalid if both its source and target elements belong to the same pool
   - An element "belongs to" a pool if it is either:
     - The pool itself (when the pool acts as a message sender/receiver)
     - Contained within the pool (either directly or through lanes)
   - This rule ensures that message flows only represent communication between different pools (participants)
7. All IDs are now numeric integers with AUTO_INCREMENT
8. A boundary event must be attached to an activity. For any row in `event`:
   - If `event_type = 'boundary'`, then `attached_to_bpmn_element_id` is required
   - If `event_type ≠ 'boundary'`, then `attached_to_bpmn_element_id` must be empty
   
   **Implementation Notes**:
   - The referenced element must be an activity — its `element_type` is one of `service_task`, `user_task`, `script_task`, `business_rule_task`, `subprocess`, `call_activity`
   - The boundary event and the activity it is attached to must belong to the same process
   - An activity can carry several boundary events; a boundary event is attached to exactly one activity
9. Every element belongs to exactly one container:
   - An element with `element_type` `pool` or `message_flow` belongs to a collaboration, named by its `collaboration_id`, and has **no** row in `process_element`
   - Every other element belongs to a process and has exactly one row in `process_element`
   
   **Implementation Notes**:
   - No element has both a `collaboration_id` and a `process_element` row, and none has neither
   - A pool's `bpmn_process_id` is not a containment link but a reference: it names the process the participant carries out. A pool without it is a black-box participant
10. A message flow must stay inside its collaboration. Let `source_pool` and `target_pool` be defined as in rule 6. Both must be participants of the collaboration named in `message_flow.collaboration_id`.
    
    **Implementation Notes**:
    - This complements rule 6: rule 6 requires the two pools to be *different*, rule 10 requires them to be in the *same* collaboration
    - A message flow between participants of two different collaborations is invalid — such an interaction is one collaboration, not two
11. A connecting or artifact element must not leave its own container. For any row in `sequence_flow`, `association` or `data_association`, let `container(e)` be the process that element `e` belongs to per rule 9. Then both `container(self) = container(source)` and `container(self) = container(target)` must hold.
    
    **Implementation Notes**:
    - A pool and a message flow have no process (rule 9) and can therefore never be an endpoint of these three element types
    - This is a consequence of rule 9, not an independent requirement: containment determines which diagram an element is laid out in, and a connection can only be drawn between elements of the same diagram
    - The message flow is the exception that proves the rule — it is the only element type that may connect across container boundaries, and it belongs to the collaboration for exactly that reason
    - BPMN itself does allow an association to a message flow, but only as an artifact *of the collaboration*. This schema has no container assignment for artifacts other than a process, so that case cannot be modelled — annotate the sending or receiving element instead
12. An element name and a diagram label are two different things. `bpmn_element.name` is mandatory for every element except a text annotation (rule ELM-002); whether that name is drawn in the diagram is decided per element type when exporting, not by leaving the name empty.
    
    **Implementation Notes**:
    - Sequence flows are labelled where the name carries information — at the exits of a diverging gateway — and stay unlabelled elsewhere. Associations have no `name` attribute in BPMN at all, so their names never reach the diagram
    - A message flow is a special case, because the message it carries has no shape of its own: a BPMN viewer draws the envelope on the message flow's edge and puts the *message* name next to it. If both the message flow and its message have a name, two texts appear at the same place
    - Therefore the message is exported **without** a name — `<bpmn:message id="Message_001" />` — while the message flow keeps its own. The single visible label is the element name, positioned by the layouter, and `messageRef` stays intact, so a message shared between a message flow and a message event still ties the two together
    - `message_definition.name` stays mandatory in the model: it names the message type for a human reader and keeps the tables legible. It simply never reaches the XML — a field that is validated but not exported
    - Consequence to be aware of: a process engine resolves incoming messages by the message *name*. A model exported this way documents the process faithfully but cannot be executed unchanged. Adding the names back later is additive — the ids and all references stay as they are

## Sample Process Instance

A complete minimal process instance would include:
- A process
- At least one start and one end event
- At least one activity (task)
- Sequence flows connecting the events and activities
- Optionally a pool, if the process is to appear as a participant — a pool always implies a collaboration

A model with a single process and no pool is complete without a collaboration: the `collaboration`, `pool` and `message_flow` tables simply stay empty. Note that lanes are not available in that case, since `lane.pool_id` is mandatory.

This documentation provides a comprehensive overview of the BPMN database schema with all information required to understand the structure, relationships, and constraints necessary to create valid BPMN process instances.