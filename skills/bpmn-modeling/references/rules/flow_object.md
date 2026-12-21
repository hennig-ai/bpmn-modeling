# Elementregeln: Flow-Objekt

**Hierarchie-Ebene:** flow_object (Basisebene fuer alle Flow-Objekte)

**Uebergeordnete Regeln:** keine

---

| rule_id | level | element_type | subtype | where_clause | assertion | description | message_template | spec_reference | spec_verified | personal |
|---------|-------|-------------|---------|-------------|-----------|-------------|-----------------|----------------|---------------|----------|
| FLO-001 | basic | flow_object | | event_type NOT IN (start, end) | COUNT(incoming_flows) + COUNT(outgoing_flows) >= 1 | Jedes Flow-Objekt, das kein Start-Event und kein End-Event ist, muss mindestens einen eingehenden oder einen ausgehenden Sequence Flow besitzen. | Flow-Objekt {element_id} has no sequence flows | VAL-05 | no | |

---

## Hinweise zur Auswertung

**Der Filter laeuft ueber `event_type`, nicht ueber `element_type`.** Ein Start-Event traegt
`element_type = event`; ob es ein Start- oder End-Event ist, steht ausschliesslich in
`event.event_type`. Die frueher hier stehende Bedingung `element_type NOT IN (startEvent,
endEvent)` verglich mit Werten, die es in der Domaene nicht gibt — sie filterte nachweislich
nichts und die Regel lief ueber alle Flow-Objekte.

**Aktivitaeten und Gateways bleiben erhalten.** Sie haben gar keine Spalte `event_type`; der
Attributzugriff liefert dort nichts, und „nichts" liegt nicht in `(start, end)`. Genau das ist
gewollt.

**Warum ueberhaupt gefiltert wird:** Ein voellig isoliertes Start- oder End-Event meldet auf
Ebene `spec_v2` bereits SRT-002 bzw. END-002. Ohne den Filter kaeme FLO-001 als zweite Meldung
zum selben Mangel hinzu.
