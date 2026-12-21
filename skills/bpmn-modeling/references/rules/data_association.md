# Elementregeln: Data Association

**Hierarchie-Ebene:** data_association (haengt direkt an bpmn_element)

**Uebergeordnete Regeln:** keine — eine Data Association ist kein Flow-Objekt, die Regeln aus
[flow_object.md](flow_object.md) gelten fuer sie nicht.

---

Eine Data Association verbindet eine Aktivitaet mit einem Datenelement und beschreibt, welche
Daten hinein- oder herausfliessen. Beide Enden liegen zwangsweise im selben Prozess: Datenfluss
ist eine prozessinterne Angelegenheit, und Datenelemente gehoeren wie Aktivitaeten ueber
`process_element` zu einem Prozess.

Erzwungen ist das nicht — `source_bpmn_element_id` und `target_bpmn_element_id` verweisen auf
`bpmn_element` und lassen jedes Element zu. DAS-001 und DAS-002 pruefen es.

---

| rule_id | level | element_type | subtype | where_clause | assertion | description | message_template | spec_reference | spec_verified | personal |
|---------|-------|-------------|---------|-------------|-----------|-------------|-----------------|----------------|---------------|----------|
| DAS-001 | basic | data_association | | | ASSERT PROCESS_OF(self) == null OR PROCESS_OF(self) == PROCESS_OF(source) | Eine Data Association und ihre Quelle muessen zum selben Prozess gehoeren. Datenfluss ueber eine Prozessgrenze hinweg ist in BPMN kein Datenfluss, sondern eine Nachricht. | Data association {element_id} has a source outside its own process | Schema v4.1, Validation Rule 11 | no | |
| DAS-002 | basic | data_association | | | ASSERT PROCESS_OF(self) == null OR PROCESS_OF(self) == PROCESS_OF(target) | Eine Data Association und ihr Ziel muessen zum selben Prozess gehoeren. Datenfluss ueber eine Prozessgrenze hinweg ist in BPMN kein Datenfluss, sondern eine Nachricht. | Data association {element_id} has a target outside its own process | Schema v4.1, Validation Rule 11 | no | |

---

## Hinweise zur Auswertung

**Warum `basic`.** Eine BPMN-XML kann diesen Verstoss nicht ausdruecken: Dort steht eine Data
Association innerhalb der Aktivitaet, zu der sie gehoert, und kann den Prozess gar nicht
verlassen. Der Mangel entsteht erst durch die relationale Darstellung, in der sie ein
freistehendes Element mit zwei Referenzen ist. Deshalb Schema statt Spezifikation als Referenz —
enthalten ist die Regel in jedem Lauf, weil `basic` in `spec_v2` aufgeht.

**Warum der Vorspann `PROCESS_OF(self) == null` steht.** Fehlt der Data Association selbst die
`process_element`-Zeile, meldet das [ELM-001](bpmn_element.md); ohne den Vorspann kaeme derselbe
Mangel hier zweimal zusaetzlich. Fuer leere Endpunkte braucht es keinen Vorspann: beide Spalten
sind NOT NULL, und die Constraint-Pruefung bricht ab, bevor eine Regel laeuft.

**Eine Typregel fehlt bewusst.** Erlaubte Endpunkte einer Data Association sind in BPMN die
ItemAware-Elemente und die Aktivitaet, an deren InputOutputSpecification sie haengt. Schema
v4.1 modelliert diese Spezifikation nicht — `data_input` und `data_output` sind gewoehnliche
Elemente ohne Bindung an eine Aktivitaet. Eine Typliste haette damit keine belastbare
Grundlage; es ist derselbe Subjektmangel wie bei den Send- und Receive-Tasks in
[message_flow.md](message_flow.md).
