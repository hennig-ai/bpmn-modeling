# Elementregeln: Event

**Hierarchie-Ebene:** event (alle Ereignisarten; die Unterscheidung laeuft ueber `event_type`)

**Uebergeordnete Regeln:** Es gelten zusaetzlich die Regeln aus [flow_object.md](flow_object.md)

---

| rule_id | level | element_type | subtype | where_clause | assertion | description | message_template | spec_reference | spec_verified | personal |
|---------|-------|-------------|---------|-------------|-----------|-------------|-----------------|----------------|---------------|----------|
| EVT-001 | spec_v2 | event | | event_type NOT IN (start, intermediate_catch, boundary) | COUNT(data_output_associations) == 0 | Ein werfendes Ereignis (End-Event, Zwischen-Throw-Event) gibt keine Daten aus. `tThrowEvent` kennt nur `dataInputAssociation`; Daten, die ein Prozess am Ende liefert, schreibt die Aktivitaet davor. | Event {element_id} is a throwing event and cannot write data (data output association) | BPMN 2.0.2, tThrowEvent | no | |
| EVT-002 | spec_v2 | event | | event_type NOT IN (end, intermediate_throw) | COUNT(data_input_associations) == 0 | Ein fangendes Ereignis (Start-Event, Zwischen-Catch-Event, Boundary-Event) nimmt keine Daten auf. `tCatchEvent` kennt nur `dataOutputAssociation`. | Event {element_id} is a catching event and cannot read data (data input association) | BPMN 2.0.2, tCatchEvent | no | |

---

## Hinweise zur Auswertung

**Werfen und Fangen bestimmen die Richtung der Daten.** BPMN 2.0 trennt Ereignisse in
werfende (`tThrowEvent`: End, Zwischen-Throw) und fangende (`tCatchEvent`: Start,
Zwischen-Catch, Boundary). Ein werfendes Ereignis nimmt Daten auf, um sie mit dem Ereignis
weiterzugeben (`dataInputAssociation`); ein fangendes gibt die Daten aus, die mit dem
Ereignis ankommen (`dataOutputAssociation`). Die umgekehrte Richtung hat im XML keinen
Platz: bpmn.io verwirft eine `dataOutputAssociation` an einem End-Event beim Import, und
die Verbindung fehlt im Diagramm.

**Die Richtung steht in `data_association`.** Eine Zeile mit dem Ereignis als Quelle ist
eine Datenausgabe des Ereignisses (`data_output_associations`), eine mit dem Ereignis als
Ziel eine Datenaufnahme (`data_input_associations`). Die Mengen liefert bpmn-lib ab 5.2.0.

**Warum `spec_v2`.** Beide Regeln folgen unmittelbar aus den Typen der Spezifikation und
sind damit nachweisbar, nicht nur Empfehlung. Ein Modell, das sie verletzt, laesst sich
nicht verlustfrei als BPMN 2.0 XML schreiben.

**Der Filter laeuft ueber `event_type`, nicht ueber `subtype`.** Jede Regel gilt fuer
mehrere Ereignisarten; mit `subtype` muesste sie je Art einzeln geschrieben werden.
