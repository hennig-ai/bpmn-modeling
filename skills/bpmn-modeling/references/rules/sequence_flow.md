# Elementregeln: Sequence Flow

**Hierarchie-Ebene:** sequence_flow (haengt direkt an bpmn_element)

**Uebergeordnete Regeln:** keine — ein Sequence Flow ist kein Flow-Objekt, die Regeln aus
[flow_object.md](flow_object.md) gelten fuer ihn nicht.

---

Ein Sequence Flow beschreibt den Kontrollfluss *innerhalb* eines Prozesses. Daraus ergeben
sich die beiden Kernfragen dieser Datei: Verbindet er ueberhaupt Flow-Objekte (SEQ-001,
SEQ-002) und bleibt er dabei im eigenen Prozess (SEQ-003, SEQ-004)?

Das Datenbankschema erzwingt keins von beidem: `source_bpmn_element_id` und
`target_bpmn_element_id` verweisen auf `bpmn_element` und lassen damit jedes beliebige Element
zu — auch eine Text Annotation, einen Pool oder ein Element eines anderen Prozesses.

---

| rule_id | level | element_type | subtype | where_clause | assertion | description | message_template | spec_reference | spec_verified | personal |
|---------|-------|-------------|---------|-------------|-----------|-------------|-----------------|----------------|---------------|----------|
| SEQ-001 | spec_v2 | sequence_flow | | | ASSERT TYPE_OF(source) IN (event, gateway, service_task, user_task, script_task, business_rule_task, subprocess, call_activity) | Quelle eines Sequence Flows muss ein Flow-Objekt sein — ein Event, ein Gateway oder eine Aktivitaet. Artefakte, Datenelemente und Swimlanes fuehren keinen Kontrollfluss. | Sequence flow {element_id} has a source that is not a flow node | BPMN 2.0.2 | no | |
| SEQ-002 | spec_v2 | sequence_flow | | | ASSERT TYPE_OF(target) IN (event, gateway, service_task, user_task, script_task, business_rule_task, subprocess, call_activity) | Ziel eines Sequence Flows muss ein Flow-Objekt sein — ein Event, ein Gateway oder eine Aktivitaet. | Sequence flow {element_id} has a target that is not a flow node | BPMN 2.0.2 | no | |
| SEQ-003 | spec_v2 | sequence_flow | | | ASSERT PROCESS_OF(self) == null OR PROCESS_OF(self) == PROCESS_OF(source) | Ein Sequence Flow und seine Quelle muessen zum selben Prozess gehoeren. Ueber eine Prozess- oder Pool-Grenze hinweg verbindet in BPMN nicht der Sequence Flow, sondern der Message Flow. | Sequence flow {element_id} has a source outside its own process | BPMN 2.0.2 | no | |
| SEQ-004 | spec_v2 | sequence_flow | | | ASSERT PROCESS_OF(self) == null OR PROCESS_OF(self) == PROCESS_OF(target) | Ein Sequence Flow und sein Ziel muessen zum selben Prozess gehoeren. Ueber eine Prozess- oder Pool-Grenze hinweg verbindet in BPMN nicht der Sequence Flow, sondern der Message Flow. | Sequence flow {element_id} has a target outside its own process | BPMN 2.0.2 | no | |

---

## Hinweise zur Auswertung

**Die Typliste ist dieselbe wie in MFL-002 und MFL-003, ohne `pool`.** Ein Pool kann Endpunkt
eines Message Flows sein — er vertritt dann den Teilnehmer als Ganzes —, aber niemals Endpunkt
eines Sequence Flows: Kontrollfluss laeuft zwischen Schritten, nicht zwischen Teilnehmern.
Positiv formuliert ist die Liste, weil die erlaubten Endpunkte in BPMN abschliessend
aufgezaehlt sind; eine Negativliste wuerde bei jedem neuen Elementtyp im Schema stillschweigend
zu weit werden.

**Die Richtung prueft SEQ-001/002 nicht.** Dass ein Start-Event keinen eingehenden und ein
End-Event keinen ausgehenden Sequence Flow hat, steht in [SRT-001](start_event.md) und
[END-001](end_event.md), und ein Boundary-Event faengt [BND-005](boundary_event.md) ab. Eine
Richtungsbedingung in der Typliste waere dieselbe Aussage ein zweites Mal.

**Warum der Vorspann `PROCESS_OF(self) == null` in SEQ-003 und SEQ-004 steht.** Fehlt dem
Sequence Flow selbst die `process_element`-Zeile, meldet das [ELM-001](bpmn_element.md). Ohne
den Vorspann kaeme derselbe Mangel hier zweimal zusaetzlich — mit dem falschen Text, denn
„fuehrt aus dem Prozess heraus" ist etwas anderes als „liegt in keinem Prozess".

**Subprozesse loesen hier nichts aus.** Schema v4.1 kennt keinen eigenen Container fuer den
Inhalt eines Subprozesses: Auch die Elemente innerhalb eines Subprozesses tragen die
`process_element`-Zeile des umgebenden Prozesses. `PROCESS_OF` liefert damit fuer Flow und
Endpunkte denselben Wert, und SEQ-003/004 schlagen nicht faelschlich an.

**Ein Pool oder Message Flow als Endpunkt meldet zwei Regeln.** Er ist kein Flow-Objekt
(SEQ-001/002) und gehoert zu keinem Prozess (SEQ-003/004) — beide Aussagen treffen zu und sind
voneinander unabhaengig: Ein Flow-Objekt aus einem anderen Prozess meldet nur die
Container-Regel, eine Text Annotation im selben Prozess nur die Typregel. Zusammenlegen liesse
sich das nur mit gemischtem AND/OR in einer Assertion, und die Regelsprache kennt pro
Assertion genau einen Verknuepfungsoperator. Die Ueberlagerung ist damit hingenommen, wie die
zwischen FLO-001 und BND-006 in [boundary_event.md](boundary_event.md) — nur dass beide Regeln
hier auf derselben Ebene stehen und sich deshalb in jedem Lauf ueberlagern.

**Zur Ebene von SEQ-003 und SEQ-004.** Anders als die Container-Regeln fuer Artefakte
([ASS-001](association.md), [DAS-001](data_association.md)) stehen diese beiden auf `spec_v2`:
Die Spezifikation verbietet den Fall selbst — ein Sequence Flow ueberquert keine Pool-Grenze —
und eine BPMN-XML kann ihn hinschreiben. Die genaue Fundstelle ist nicht nachgeschlagen,
`spec_verified` steht deshalb wie im ganzen Katalog auf `no`. Findet sich keine Belegstelle,
gehoeren beide Regeln nach derselben Logik auf `basic`, mit Validierungsregel 11 als Referenz.
