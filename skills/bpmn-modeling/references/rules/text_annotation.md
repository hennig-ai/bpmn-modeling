# Elementregeln: Text Annotation

**Hierarchie-Ebene:** text_annotation (haengt direkt an bpmn_element)

**Uebergeordnete Regeln:** keine — eine Text Annotation ist ein Artefakt und kein
Flow-Objekt, die Regeln aus [flow_object.md](flow_object.md) gelten fuer sie nicht.

---

Eine Text Annotation ist in BPMN 2.0 ein **Artefakt**: `tTextAnnotation` erweitert
`tArtifact`, das seinerseits von `tBaseElement` abgeleitet ist. Daraus folgen die beiden
Eigenheiten, die diese Datei regelt.

**Erstens hat eine Text Annotation kein `name`-Attribut.** Weder `tArtifact` noch
`tBaseElement` deklarieren eines. Ihr einziger Inhaltstraeger ist das Kindelement
`<bpmn:text>`, das aus der Spalte `text_annotation.text` befuellt wird. Die Spalte
`bpmn_element.name` steht zwar auch fuer eine Annotation zur Verfuegung, hat aber kein
BPMN-Gegenstueck und wird vom Export **nicht** ausgegeben (TAN-001). Ein Modell, das den
Inhalt nur in `name` ablegt, erzeugt eine leere Annotation im Diagramm.

**Zweitens ist eine Text Annotation kein Flow Node.** `<bpmn:flowNodeRef>` einer Lane darf
sie deshalb nicht auffuehren (TAN-010). Ihre Lane ergibt sich stattdessen aus dem Element,
mit dem sie ueber eine Association verbunden ist; ohne diese Verbindung hat der Export
keinen Anhaltspunkt, wohin er sie zeichnen soll (TAN-011).

---

| rule_id | level | element_type | subtype | where_clause | assertion | description | message_template | spec_reference | spec_verified | personal |
|---------|-------|-------------|---------|-------------|-----------|-------------|-----------------|----------------|---------------|----------|
| TAN-001 | spec_v2 | text_annotation | | | ASSERT text != null AND text != "" | Der Inhalt einer Text Annotation gehoert in die Spalte `text`; sie wird als `<bpmn:text>` exportiert und ist der einzige Inhaltstraeger, den BPMN 2.0 fuer eine Annotation kennt. | Text annotation {element_id} has no text | BPMN 2.0.2, tTextAnnotation | no | |
| TAN-002 | best_practice | text_annotation | | | ASSERT name == null OR name == "" | `tTextAnnotation` besitzt kein `name`-Attribut. Ein Name wird nicht exportiert und geht verloren; der Inhalt gehoert vollstaendig in `text`. | Text annotation {element_id} carries a name, which BPMN 2.0 cannot represent | BPMN 2.0.2, tArtifact | no | |
| TAN-011 | best_practice | text_annotation | | | COUNT(associations) >= 1 | Eine Text Annotation ohne Association hat keinen Bezugspunkt: sie laesst sich weder fachlich zuordnen noch im Diagramm sinnvoll platzieren. | Text annotation {element_id} is not associated with any element | BPMN 2.0.2 | no | |
| TAN-012 | best_practice | text_annotation | | | COUNT(associations) <= 1 | Eine Text Annotation sollte genau ein Element kommentieren. Mehrere Associations machen unklar, worauf sich der Hinweis bezieht, und der Export platziert sie an nur einem davon. | Text annotation {element_id} is associated with more than one element | BPMN 2.0.2 | no | |

---

<!-- TAN-010 deaktiviert: die Assertion braucht den Resolver LANE_OF(self), den
     die Rule-Engine von bpmn_lib 4.1.1 nicht kennt (bekannt sind POOL_OF, TYPE_OF,
     PROCESS_OF, COLLABORATION_OF, EXPECTED_MESSAGE_OF, POOL_MESSAGE_FLOW_COUNT,
     COLLABORATION_POOL_COUNT). Beim Laden des Regelkatalogs bricht die Syntaxpruefung
     sonst den gesamten Export ab. Zeile unveraendert wieder aktivieren, sobald ein
     Lane-Resolver existiert:
| TAN-010 | spec_v2 | text_annotation | | | ASSERT LANE_OF(self) == null | Eine Text Annotation ist ein Artefakt, kein Flow Node, und darf deshalb keiner Lane zugeordnet werden — `<bpmn:flowNodeRef>` nimmt ausschliesslich Flow Nodes auf. | Text annotation {element_id} is assigned to a lane but is not a flow node | BPMN 2.0.2, tLane | no | |
-->

## Hinweise zur Auswertung

**TAN-010 ist zurzeit deaktiviert.** Ihre Assertion `LANE_OF(self) == null` setzt einen
Lane-Resolver voraus, den die Rule-Engine von `bpmn_lib` (4.1.1) nicht anbietet. Da die
Engine den Regelkatalog beim Laden syntaktisch prueft, wuerde die Regel nicht nur selbst
scheitern, sondern jeden Export abbrechen. Die Zeile steht als Kommentar unter der
Regeltabelle und kann unveraendert reaktiviert werden, sobald der Resolver existiert:
dann zurueck in die Tabelle verschieben. Bis dahin ist eine Lane-Zuordnung einer Text
Annotation nicht automatisch pruefbar.

**Kein Kommentar zwischen Tabellenzeilen.** Bis Skill-Version 5.1 stand der Kommentar mit
TAN-010 mitten in der Tabelle. Der Markdown-Parser las die Zeilen danach als zweite
Tabelle unter derselben Ueberschrift und verwarf sie: TAN-011 und TAN-012 wurden nie
geladen. Seit bpmn-lib 5.1.0 bricht das Laden des Katalogs in so einem Fall ab.

**TAN-011 und TAN-012 zaehlen die Menge `associations`.** Sie enthaelt jede Association,
deren Quelle oder Ziel die Text Annotation ist, und zaehlt jede einmal — dieselbe
Bedeutung wie die fruehere Schreibweise `COUNT(association WHERE source == self OR
target == self)`, die die Regelsprache nie verstanden hat. Die Menge gibt es ab
bpmn-lib 5.1.0.

**TAN-001 und TAN-002 gehoeren zusammen.** TAN-001 verlangt den Inhalt dort, wo BPMN ihn
erwartet; TAN-002 meldet den haeufigen Fehler, ihn zusaetzlich oder stattdessen in `name`
abzulegen. TAN-002 ist als `best_practice` eingestuft, weil ein gefuelltes `name` das
Modell nicht ungueltig macht — die Information geht nur beim Export verloren.

**Warum TAN-011 keine spec_v2-Regel ist.** BPMN erlaubt eine freistehende Text Annotation
ohne Association ausdruecklich. Fuer den Export ist sie aber wertlos: ohne Bezugselement
kennt das Auto-Layout weder ihre Lane noch ihre Spalte und setzt sie in ein eigenes Band
unterhalb der Lanes. Das ist gueltiges, aber unbrauchbares Diagramm.

**TAN-012 betrifft nur die Zeichnung, nicht die Gueltigkeit.** Mehrere Associations sind
BPMN-konform. Das Auto-Layout waehlt dann eine der Verbindungen als Anker und zeichnet die
Annotation dort; die uebrigen Kanten laufen quer durchs Diagramm.

**Grenzfall Association auf ein Kollaborations-Element.** Zeigt die Association einer
Annotation auf einen Message Flow oder einen Pool, liegt ihr Bezugspunkt ausserhalb des
Prozesses. Die Referenz ist gueltig und aufloesbar, aber das Auto-Layout kann die Kante
nicht routen und meldet das beim Export. Eine eigene Regel gibt es dafuer nicht — der Fall
ist BPMN-konform und wird bewusst nur als Hinweis gefuehrt.
