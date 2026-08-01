# Elementregeln: Association

**Hierarchie-Ebene:** association (haengt direkt an bpmn_element)

**Uebergeordnete Regeln:** keine — eine Association ist kein Flow-Objekt, die Regeln aus
[flow_object.md](flow_object.md) gelten fuer sie nicht.

---

Eine Association verbindet ein Artefakt — in der Regel eine Text Annotation — mit einem
Element. `source_bpmn_element_id` und `target_bpmn_element_id` verweisen auf `bpmn_element`
und lassen damit jedes beliebige Element zu, auch eines aus einem anderen Container. Genau
diesen Fall fangen ASS-001 und ASS-002 ab: eine Annotation im Prozess, die auf einen Message
Flow oder einen Pool der Kollaboration zeigt.

**Der Fall ist nicht bloss falsch verdrahtet, er ist im Schema nicht darstellbar.** BPMN
selbst erlaubt eine Annotation an einem Message Flow — aber nur als Artefakt *der
Kollaboration*. Schema v4.1 kennt den Container-Split nur fuer Pool und Message Flow
(Validierungsregel 9); ein Artefakt gehoert immer einem Prozess. Es gibt also keine gueltige
Kodierung fuer diesen Wunsch, und diese Datei verbietet ihn, statt ihn zu ermoeglichen. Wer
einen Nachrichtenaustausch kommentieren will, haengt die Annotation an das sendende oder
empfangende Element im Prozess.

**Eine Typregel gibt es bewusst nicht.** BPMN schraenkt die Endpunkte einer Association nicht
ein — ein Message Flow ist dort ein voellig legales Ziel. Eine Negativliste waere damit
sachlich falsch und muesste zurueckgenommen werden, sobald das Schema Artefakte in
Kollaborationen aufnehmen kann. Die Container-Regel traegt deshalb die ganze Last: Pool und
Message Flow scheiden ueber ihren Container aus, ohne dass ihr Typ genannt wird.

---

| rule_id | level | element_type | subtype | where_clause | assertion | description | message_template | spec_reference | spec_verified | personal |
|---------|-------|-------------|---------|-------------|-----------|-------------|-----------------|----------------|---------------|----------|
| ASS-001 | basic | association | | | ASSERT PROCESS_OF(self) == null OR PROCESS_OF(self) == PROCESS_OF(source) | Eine Association und ihre Quelle muessen zum selben Prozess gehoeren. Zeigt sie aus dem Prozess heraus — etwa auf einen Pool oder Message Flow der Kollaboration —, hat die Verbindung in keinem Diagramm einen Ort. | Association {element_id} has a source outside its own process | Schema v4.1, Validation Rule 11 | no | |
| ASS-002 | basic | association | | | ASSERT PROCESS_OF(self) == null OR PROCESS_OF(self) == PROCESS_OF(target) | Eine Association und ihr Ziel muessen zum selben Prozess gehoeren. Ein Artefakt im Prozess kann nicht auf ein Element der Kollaboration zeigen, weil beide in verschiedenen Diagrammen liegen. | Association {element_id} has a target outside its own process | Schema v4.1, Validation Rule 11 | no | |

---

## Hinweise zur Auswertung

**Warum der Vorspann `PROCESS_OF(self) == null` notwendig ist.** Fehlt der Association selbst
die `process_element`-Zeile, meldet das [ELM-001](bpmn_element.md). Ohne den Vorspann kaeme
derselbe Mangel hier ein zweites und drittes Mal — und mit irreführendem Text, denn „zeigt
aus dem Prozess heraus" ist etwas anderes als „liegt in keinem Prozess". Dieselbe
Konstruktion nutzen BND-003 und BND-004 fuer die fehlende Anheftung.

**Fuer leere Endpunkte braucht es keinen Vorspann.** `source_bpmn_element_id` und
`target_bpmn_element_id` sind NOT NULL, und ein leerer Wert ist damit eine
Constraint-Verletzung. Die Constraint-Pruefung bricht ab, bevor ueberhaupt eine Regel laeuft —
der Fall kann hier also nicht ankommen. Das unterscheidet die Association von der Anheftung
eines Boundary-Events, deren Spalte nullable ist.

**Warum `basic` und nicht `spec_v2`.** Eine BPMN-XML kann die Referenz durchaus hinschreiben —
`targetRef` ist eine Referenz und zeigt, wohin sie will. Was den Fall unzulaessig macht, ist
nicht ein Satz der Spezifikation, sondern der Container-Split des Schemas und die Tatsache,
dass eine Kante nur zwischen Elementen derselben Diagrammebene gezogen werden kann. Nach der
Konvention des Katalogs — `spec_v2` enthaelt ausschliesslich Nachweisbares — gehoert das
nicht auf die Spec-Ebene. Enthalten ist es dort trotzdem, weil `basic` in `spec_v2` aufgeht.

**Was hier nicht geprueft wird:** dass eine Association ueberhaupt ein Artefakt mit etwas
verbindet, also dass eine Seite eine Text Annotation ist. BPMN nutzt Associations auch fuer
Kompensationsverbindungen; eine solche Regel waere zu eng.
