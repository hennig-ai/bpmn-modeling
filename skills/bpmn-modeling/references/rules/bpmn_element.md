# Elementregeln: BPMN-Element

**Hierarchie-Ebene:** bpmn_element (Wurzel der Elementhierarchie)

**Uebergeordnete Regeln:** keine — dies ist die oberste Ebene. Ihre Regeln gelten fuer
jedes Element, gleich welchen Typs.

---

Jedes Element gehoert zu genau einem Container (Schema v4.1, Validierungsregel 9). Pools und
Message Flows nennen ihre Kollaboration in der eigenen Spalte `collaboration_id`, jedes andere
Element braucht dafuer eine Zeile in `process_element`. Diese Datei prueft die positive
Haelfte dieser Regel: dass die Zeile ueberhaupt da ist.

Ohne Container hat ein Element keinen Ort. Es erscheint in keinem Diagramm, und jede Regel,
die Zugehoerigkeit vergleicht, wird an ihm still wahr — `PROCESS_OF` liefert `null`, und
`null == null` trifft zu. ELM-001 ist deshalb Voraussetzung dafuer, dass ASS-001, DAS-001 und
SEQ-003 ueberhaupt etwas aussagen.

---

| rule_id | level | element_type | subtype | where_clause | assertion | description | message_template | spec_reference | spec_verified | personal |
|---------|-------|-------------|---------|-------------|-----------|-------------|-----------------|----------------|---------------|----------|
| ELM-001 | basic | bpmn_element | | element_type NOT IN (pool, message_flow) | ASSERT PROCESS_OF(self) != null | Jedes Element ausser Pool und Message Flow gehoert zu einem Prozess und braucht dafuer eine Zeile in process_element. Ohne sie hat es keinen Container, erscheint in keinem Diagramm und ist fuer jede container-bezogene Pruefung unsichtbar. | Element {element_id} belongs to no process (no process_element row) | Schema v4.1, Validation Rule 9 | no | |
| ELM-002 | basic | bpmn_element | | element_type NOT IN (text_annotation) | ASSERT name != null AND name != "" | Jedes Element ausser einer Text Annotation traegt einen Namen. Der Name dient dem menschlichen Leser, unabhaengig davon, ob er im Diagramm erscheint. Text Annotations sind ausgenommen: BPMN 2.0 kennt fuer sie keinen Namen, ihr Inhalt steht in `text` (siehe TAN-001, TAN-002). | Element {element_id} has no name | Schema-Konvention (bpmn-schema.md, Validation Rule 12) | no | |

---

## Hinweise zur Auswertung

**Warum `basic` und nicht `spec_v2`.** Eine BPMN-2.0-XML kann diesen Verstoss nicht
ausdruecken: Dort *ist* ein Element in seinem Container, weil es dort steht. Der Mangel
entsteht erst durch die relationale Darstellung, in der Zugehoerigkeit eine eigene Zeile ist.
Die Ebene `spec_v2` soll ausschliesslich Nachweisbares aus der Spezifikation enthalten (siehe
[collaboration.md](collaboration.md)) — deshalb steht die Regel auf `basic` und verweist auf
das Schema, nicht auf BPMN. Abgeschwaecht wird dadurch nichts: `basic` ist in `spec_v2` und
`best_practice` enthalten, die Regel laeuft also in jedem Lauf mit.

**Der Filter laeuft ueber `element_type`, weil die Regel sonst zweimal geschrieben werden
muesste.** Selektiert wird die Wurzeltabelle, also jedes Element; ausgenommen werden genau die
zwei Typen, die laut Regel 9 zu einer Kollaboration gehoeren. Zwei getrennte Regeln je Typ
waeren derselbe Satz zweimal.

**Gegenstueck sind [MFL-021](message_flow.md) und [POL-002](pool.md).** Die beiden pruefen die
andere Richtung — dass ein Message Flow bzw. ein Pool *keine* `process_element`-Zeile hat.
Zusammen mit ELM-001 ist Validierungsregel 9 in beide Richtungen vollzogen. Alle drei Regeln
stehen aus demselben Grund auf `basic`.

**Warum die Namenspflicht eine Regel ist (ELM-002).** Bis Version 5.1 stand sie als
Spalten-Constraint `NOT NULL` an `bpmn_element.name` im Schema. Ein Constraint wird beim Laden
geprueft, vor jeder Regel und unabhaengig von der Stufe — er steht damit ausserhalb des
Stufensystems. Das liess genau eine Ausnahme nicht zu, die der Katalog braucht: Eine Text
Annotation hat in BPMN 2.0 keinen Namen, und [TAN-002](text_annotation.md) verlangt ab
`best_practice`, dass er leer bleibt. Mit dem Constraint scheiterte deshalb jedes Modell mit
einer Text Annotation an `best_practice` — mit Namen an TAN-002, ohne Namen am Constraint.

Die Namenspflicht ist keine Vorgabe der Spezifikation, sondern eine Konvention dieses Modells
(der Name dient dem Leser, siehe Validierungsregel 12 im Schema). Sie steht deshalb wie ELM-001
auf `basic`. Abgeschwaecht wird nichts: `basic` laeuft in jeder Stufe mit, und `name != ""`
erfasst auch den Platzhalter `##!empty!##`, der beim Einlesen als leer gilt. Der Filter nimmt
genau die Text Annotation aus; ihr Inhalt gehoert in `text_annotation.text` (TAN-001).

Eindeutig muss der Name **nicht** sein: Die BPMN-2.0-Spezifikation fordert Eindeutigkeit nur
fuer IDs, nicht fuer Namen — zwei Tasks duerfen gleich heissen. Das Schema traegt an `name`
daher kein `UNIQUE`.

**Was sich hier nicht ausdruecken laesst: „genau eine" Zeile.** Die Regelsprache kann
`process_element` nicht zaehlen, und der Navigator liefert bei mehreren Zeilen still die
erste. Ein Element, das zwei Prozessen zugeordnet ist, bleibt damit unbemerkt — anders als bei
der Pool-Mehrdeutigkeit, die der Navigator mit einem Abbruch beantwortet.
