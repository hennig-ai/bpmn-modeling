# Elementregeln: Pool

**Hierarchie-Ebene:** pool (haengt direkt an bpmn_element)

**Uebergeordnete Regeln:** keine

---

| rule_id | level | element_type | subtype | where_clause | assertion | description | message_template | spec_reference | spec_verified | personal |
|---------|-------|-------------|---------|-------------|-----------|-------------|-----------------|----------------|---------------|----------|
| POL-001 | best_practice | pool | | | ASSERT COLLABORATION_POOL_COUNT(self) < 2 OR POOL_MESSAGE_FLOW_COUNT(self) >= 1 | In einer Kollaboration mit mehreren Teilnehmern sollte jeder Pool an mindestens einem Message Flow beteiligt sein — direkt oder ueber ein enthaltenes Element. Ein Teilnehmer, der mit niemandem kommuniziert, ist fast immer ein vergessener Pfeil. | Pool {element_id} exchanges no messages although its collaboration has several participants | BPMN 2.0.2 | no | |
| POL-002 | basic | pool | | | ASSERT PROCESS_OF(self) == null | Ein Pool gehoert zu einer Kollaboration, nicht zu einem Prozess, und darf deshalb keinen Eintrag in process_element besitzen. Die Spalte bpmn_process_id ist eine Referenz auf den ausgefuehrten Prozess, keine Enthaltensein-Beziehung. | Pool {element_id} has a process_element row but belongs to a collaboration | Schema v4.1, Validation Rule 9 | no | |

---

## Hinweise zur Auswertung

**Der Vorspann `COLLABORATION_POOL_COUNT(self) < 2` ist notwendig, nicht kosmetisch.** Eine
Kollaboration mit einem einzigen Teilnehmer hat voellig zu Recht keine Message Flows — ohne
diese Bedingung wuerde die Regel bei jedem normalen Ein-Teilnehmer-Prozess anschlagen und
die Ebene `best_practice` unbrauchbar machen.

**Gezaehlt wird pro Kollaboration, nicht pro Modell.** Seit Schema v4.1 kann ein Modell
mehrere Kollaborationen enthalten. Eine modellweite Zaehlung wuerde einen legitimen
Ein-Teilnehmer-Fall melden, sobald irgendwo im Modell ein zweiter Pool existiert.

**Warum POL-002 auf `basic` steht und nicht auf `spec_v2`.** Die Regel folgt aus
Validierungsregel 9 des Schemas, nicht aus der Spezifikation. In einer BPMN-XML ist der
Verstoss nicht formulierbar — ein Participant steht in der Kollaboration, weil er dort
geschrieben ist. Erst die relationale Darstellung, in der Zugehoerigkeit eine eigene Zeile
ist, macht den Fehler moeglich. Da `spec_v2` ausschliesslich Nachweisbares enthalten soll
(siehe [collaboration.md](collaboration.md)), steht die Regel eine Ebene tiefer; geprueft wird
sie dadurch nicht seltener, weil `basic` in `spec_v2` aufgeht. Gleiches gilt fuer
[MFL-021](message_flow.md) und [ELM-001](bpmn_element.md).

**Beteiligung zaehlt indirekt.** `POOL_MESSAGE_FLOW_COUNT` zaehlt jeden Message Flow, bei
dem Quelle *oder* Ziel zu diesem Pool gehoert. Ein Pool gilt damit auch dann als beteiligt,
wenn nicht er selbst, sondern eine Aktivitaet in einer seiner Lanes sendet oder empfaengt.
