# Elementregeln: Message-Event

**Hierarchie-Ebene:** event / event_definition_type: message

**Uebergeordnete Regeln:** Es gelten zusaetzlich die Regeln aus [flow_object.md](flow_object.md)
sowie die Regeln der jeweiligen Event-Auspraegung ([start_event.md](start_event.md), [end_event.md](end_event.md))

---

## Regelgruppen

- **MSG-001 bis MSG-003 — Definition vollstaendig:** Ist das Event ueberhaupt sauber als Message-Event beschrieben?
- **MSG-010 bis MSG-014 — Verdrahtung:** Bekommt bzw. sendet das Event tatsaechlich eine Nachricht?
- **MSG-020 bis MSG-024 und MSG-040 — Richtung:** Passt die Flussrichtung zur Event-Auspraegung?
- **MSG-030 bis MSG-034 — Nachrichtentyp:** Passt die gelieferte Nachricht zur erwarteten?

Eine Regeldatei darf genau **eine** Markdown-Tabelle enthalten — der Rule Store liest jede
Tabelle der Datei als Regeltabelle. Uebersichten gehoeren deshalb in Listenform.

Die Verdrahtungsregeln stehen bewusst auf `best_practice` und nicht auf `spec_v2`:
Ein Message-Event ohne modellierten Gegenpart ist nach BPMN 2.0.2 zulaessig, weil der
Absender bzw. Empfaenger ausserhalb der modellierten Kollaboration liegen darf.
Die Richtungsregeln dagegen beschreiben echte Spec-Verstoesse.

---

| rule_id | level | element_type | subtype | where_clause | assertion | description | message_template | spec_reference | spec_verified | personal |
|---------|-------|-------------|---------|-------------|-----------|-------------|-----------------|----------------|---------------|----------|
| MSG-001 | spec_v2 | event | | event_definition_type == message | COUNT(message_event_definitions) >= 1 | Ein Event vom Typ 'message' muss einen zugehoerigen message_event_definition-Satz besitzen. | Message event {element_id} has no message_event_definition | BPMN 2.0.2 | no | |
| MSG-002 | spec_v2 | event | | event_definition_type NOT IN (message) | COUNT(message_event_definitions) == 0 | Nur Events vom Typ 'message' duerfen einen message_event_definition-Satz besitzen. | Event {element_id} has a message_event_definition but its event_definition_type is not message | BPMN 2.0.2 | no | |
| MSG-003 | best_practice | event | | event_definition_type == message | FOR_EACH message_event_definitions: message_definition_id != null AND message_definition_id != "" | Ein Message-Event sollte den Nachrichtentyp benennen, den es sendet oder erwartet. | Message event {element_id} references no message definition | BPMN 2.0.2 | no | |
| MSG-010 | best_practice | event | start | event_definition_type == message | COUNT(incoming_message_flows) >= 1 | Ein Message-Start-Event sollte Ziel mindestens eines Message Flows sein, sonst wartet es auf eine Nachricht, die niemand sendet. | Message start event {element_id} receives no message flow | BPMN 2.0.2 | no | |
| MSG-011 | best_practice | event | intermediate_catch | event_definition_type == message | COUNT(incoming_message_flows) >= 1 | Ein fangendes Message-Zwischenereignis sollte Ziel mindestens eines Message Flows sein. | Catching message event {element_id} receives no message flow | BPMN 2.0.2 | no | |
| MSG-012 | best_practice | event | boundary | event_definition_type == message | COUNT(incoming_message_flows) >= 1 | Ein Message-Boundary-Event sollte Ziel mindestens eines Message Flows sein. | Message boundary event {element_id} receives no message flow | BPMN 2.0.2 | no | |
| MSG-013 | best_practice | event | intermediate_throw | event_definition_type == message | COUNT(outgoing_message_flows) >= 1 | Ein werfendes Message-Zwischenereignis sollte Quelle mindestens eines Message Flows sein. | Throwing message event {element_id} sends no message flow | BPMN 2.0.2 | no | |
| MSG-014 | best_practice | event | end | event_definition_type == message | COUNT(outgoing_message_flows) >= 1 | Ein Message-End-Event sollte Quelle mindestens eines Message Flows sein. | Message end event {element_id} sends no message flow | BPMN 2.0.2 | no | |
| MSG-020 | spec_v2 | event | start | event_definition_type == message | COUNT(outgoing_message_flows) == 0 | Ein Message-Start-Event faengt Nachrichten und darf keine senden. | Message start event {element_id} is the source of a message flow but can only catch messages | BPMN 2.0.2 | no | |
| MSG-021 | spec_v2 | event | intermediate_catch | event_definition_type == message | COUNT(outgoing_message_flows) == 0 | Ein fangendes Message-Zwischenereignis darf keine Nachricht senden. | Catching message event {element_id} is the source of a message flow but can only catch messages | BPMN 2.0.2 | no | |
| MSG-022 | spec_v2 | event | boundary | event_definition_type == message | COUNT(outgoing_message_flows) == 0 | Ein Message-Boundary-Event darf keine Nachricht senden. | Message boundary event {element_id} is the source of a message flow but can only catch messages | BPMN 2.0.2 | no | |
| MSG-023 | spec_v2 | event | intermediate_throw | event_definition_type == message | COUNT(incoming_message_flows) == 0 | Ein werfendes Message-Zwischenereignis darf keine Nachricht empfangen. | Throwing message event {element_id} is the target of a message flow but can only throw messages | BPMN 2.0.2 | no | |
| MSG-024 | spec_v2 | event | end | event_definition_type == message | COUNT(incoming_message_flows) == 0 | Ein Message-End-Event darf keine Nachricht empfangen. | Message end event {element_id} is the target of a message flow but can only throw messages | BPMN 2.0.2 | no | |
| MSG-030 | spec_v2 | event | start | event_definition_type == message | FOR_EACH incoming_message_flows: message_definition_id == EXPECTED_MESSAGE_OF(self) OR EXPECTED_MESSAGE_OF(self) == null | Ein eingehender Message Flow muss den Nachrichtentyp liefern, den das Start-Event erwartet. | Message start event {element_id} expects a different message type than message flow {flow_id} delivers | BPMN 2.0.2 | no | |
| MSG-031 | spec_v2 | event | intermediate_catch | event_definition_type == message | FOR_EACH incoming_message_flows: message_definition_id == EXPECTED_MESSAGE_OF(self) OR EXPECTED_MESSAGE_OF(self) == null | Ein eingehender Message Flow muss den Nachrichtentyp liefern, den das fangende Ereignis erwartet. | Catching message event {element_id} expects a different message type than message flow {flow_id} delivers | BPMN 2.0.2 | no | |
| MSG-032 | spec_v2 | event | boundary | event_definition_type == message | FOR_EACH incoming_message_flows: message_definition_id == EXPECTED_MESSAGE_OF(self) OR EXPECTED_MESSAGE_OF(self) == null | Ein eingehender Message Flow muss den Nachrichtentyp liefern, den das Boundary-Event erwartet. | Message boundary event {element_id} expects a different message type than message flow {flow_id} delivers | BPMN 2.0.2 | no | |
| MSG-033 | spec_v2 | event | intermediate_throw | event_definition_type == message | FOR_EACH outgoing_message_flows: message_definition_id == EXPECTED_MESSAGE_OF(self) OR EXPECTED_MESSAGE_OF(self) == null | Ein ausgehender Message Flow muss den Nachrichtentyp transportieren, den das werfende Ereignis sendet. | Throwing message event {element_id} sends a different message type than message flow {flow_id} carries | BPMN 2.0.2 | no | |
| MSG-034 | spec_v2 | event | end | event_definition_type == message | FOR_EACH outgoing_message_flows: message_definition_id == EXPECTED_MESSAGE_OF(self) OR EXPECTED_MESSAGE_OF(self) == null | Ein ausgehender Message Flow muss den Nachrichtentyp transportieren, den das End-Event sendet. | Message end event {element_id} sends a different message type than message flow {flow_id} carries | BPMN 2.0.2 | no | |
| MSG-040 | spec_v2 | event | | event_definition_type NOT IN (message) | COUNT(incoming_message_flows) + COUNT(outgoing_message_flows) == 0 | Nur Message-Events duerfen Endpunkt eines Message Flows sein. | Event {element_id} is connected to a message flow but is not a message event | BPMN 2.0.2 | no | |

---

## Hinweise zur Auswertung

**MSG-003 und MSG-030 bis MSG-034 greifen ineinander:** Die Typvergleichsregeln pruefen nur
dann, wenn das Event ueberhaupt einen Nachrichtentyp benennt (`OR EXPECTED_MESSAGE_OF(self) == null`).
Fehlt der Typ, meldet das ausschliesslich MSG-003 — derselbe Mangel wird also nicht doppelt gemeldet.

**Warum `message_event_definitions` wie ein Flow behandelt wird:** Die Tabelle
`message_event_definition` haengt an `event.event_id` und ist bewusst nicht Teil der
`bpmn_element`-Hierarchie (siehe [event-detail-tables.md](../event-detail-tables.md)).
Ueber `where_clause` ist sie damit nicht erreichbar. Die Rule Engine stellt sie deshalb als
Liste mit 0 oder 1 Eintraegen bereit, sodass Vorhandensein und Fehlen mit `COUNT(...)`
formuliert werden koennen.
