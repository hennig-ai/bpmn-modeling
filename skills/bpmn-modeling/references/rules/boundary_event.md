# Elementregeln: Boundary-Event

**Hierarchie-Ebene:** event / subtype: boundary

**Uebergeordnete Regeln:** Es gelten zusaetzlich die Regeln aus [flow_object.md](flow_object.md);
bei `event_definition_type = message` zusaetzlich [message_event.md](message_event.md)

---

Ein Boundary-Event haengt am Rand einer Aktivitaet und unterbricht oder begleitet sie. Seine
Zugehoerigkeit steht seit Schema v4.1 in `event.attached_to_bpmn_element_id`. Der Fremdschluessel
zeigt auf `bpmn_element` und kann deshalb auf Schema-Ebene nicht erzwingen, dass das Ziel eine
Aktivitaet ist oder im selben Prozess liegt — beides pruefen BND-003 und BND-004.

Anders als jedes andere Flow-Objekt hat ein Boundary-Event **keinen** eingehenden Sequence Flow:
Es wird nicht angesteuert, sondern durch das Ereignis an der Aktivitaet ausgeloest.

---

| rule_id | level | element_type | subtype | where_clause | assertion | description | message_template | spec_reference | spec_verified | personal |
|---------|-------|-------------|---------|-------------|-----------|-------------|-----------------|----------------|---------------|----------|
| BND-001 | spec_v2 | event | boundary | | ASSERT attached_to_bpmn_element_id != null AND attached_to_bpmn_element_id != "" | Ein Boundary-Event muss an eine Aktivitaet angeheftet sein. | Boundary event {element_id} is not attached to any activity | Schema v4.1, Validation Rule 8 | no | |
| BND-002 | spec_v2 | event | | event_type NOT IN (boundary) | ASSERT attached_to_bpmn_element_id == null OR attached_to_bpmn_element_id == "" | Nur ein Boundary-Event darf angeheftet sein; jedes andere Event muss attached_to_bpmn_element_id leer lassen. | Event {element_id} is attached to an activity but is not a boundary event | Schema v4.1, Validation Rule 8 | no | |
| BND-003 | spec_v2 | event | boundary | | ASSERT attached_to_bpmn_element_id == null OR attached_to_bpmn_element_id == "" OR TYPE_OF(attached) IN (service_task, user_task, script_task, business_rule_task, subprocess, call_activity) | Ein Boundary-Event darf nur an einer Aktivitaet haengen, nicht an einem Gateway, Event oder Artefakt. | Boundary event {element_id} is attached to an element that is not an activity | Schema v4.1, Validation Rule 8 | no | |
| BND-004 | spec_v2 | event | boundary | | ASSERT attached_to_bpmn_element_id == null OR attached_to_bpmn_element_id == "" OR PROCESS_OF(self) == PROCESS_OF(attached) | Ein Boundary-Event und seine Aktivitaet muessen zum selben Prozess gehoeren. | Boundary event {element_id} and the activity it is attached to belong to different processes | Schema v4.1, Validation Rule 8 | no | |
| BND-005 | spec_v2 | event | boundary | | COUNT(incoming_flows) == 0 | Ein Boundary-Event wird durch das Ereignis an seiner Aktivitaet ausgeloest und darf keinen eingehenden Sequence Flow besitzen. | Boundary event {element_id} has incoming sequence flows | BPMN 2.0.2 | no | |
| BND-006 | best_practice | event | boundary | | COUNT(outgoing_flows) >= 1 | Ein Boundary-Event sollte einen Ausnahmepfad eroeffnen, sonst bleibt sein Auftreten folgenlos. | Boundary event {element_id} has no outgoing sequence flow | BPMN 2.0.2 | no | |

---

## Hinweise zur Auswertung

**Warum BND-003 und BND-004 den Leer-Fall selbst abfangen:** Fehlt die Anheftung ganz, meldet
das BND-001. Ohne den vorangestellten `OR`-Zweig wuerden BND-003 und BND-004 denselben Mangel
ein zweites und drittes Mal melden — mit irrefuehrendem Text, denn „haengt an etwas Falschem"
ist etwas anderes als „haengt an gar nichts".

**BND-002 deckt alle uebrigen Event-Auspraegungen mit einer Regel ab,** weil `where_clause`
auf `event_type` filtern kann. Ein `subtype` waere hier hinderlich: Er wuerde eine eigene
Regel je Auspraegung erzwingen.

**Verhaeltnis zu FLO-001:** Das Flow-Objekt-Kriterium „mindestens ein Sequence Flow" erfuellt
ein Boundary-Event ueber seinen ausgehenden Flow. Ein Boundary-Event ganz ohne Flows meldet
deshalb sowohl FLO-001 als auch BND-006 — auf unterschiedlichen Ebenen (`basic` und
`best_practice`), sodass sich das erst bei voller Pruefung ueberlagert.
