# Kollaborationsregeln

**Ebene:** collaboration (Container direkt unter dem Modell, kein bpmn_element)

**Uebergeordnete Regeln:** keine

---

Eine Kollaboration beschreibt das Zusammenspiel von Teilnehmern. Enthalten sind genau die
Elemente, die sie in ihrer eigenen Spalte `collaboration_id` nennen — Pools und Message
Flows (Schema v4.1, Validierungsregel 9). Gezaehlt wird mit derselben Mengenform wie bei
Prozessregeln:

```
COUNT(elements OF pool) >= 2
```

---

| rule_id | level | element_type | subtype | where_clause | assertion | description | message_template | spec_reference | spec_verified | personal |
|---------|-------|-------------|---------|-------------|-----------|-------------|-----------------|----------------|---------------|----------|
| COL-001 | best_practice | collaboration | | | COUNT(elements OF pool) >= 2 | Eine Kollaboration beschreibt das Zusammenspiel mehrerer Teilnehmer. Mit einem einzigen Pool beschreibt sie nichts, was ein einfacher Prozess nicht auch beschreiben wuerde. | Collaboration {element_id} has fewer than two participants | BPMN 2.0.2 | no | |

---

## Hinweise zur Auswertung

**Warum `best_practice` und nicht `spec_v2`:** Dass eine Kollaboration mindestens zwei
Teilnehmer haben *muss*, ist der Spezifikation nicht nachgewiesen. Ein einzelner Teilnehmer
ist ein Modellierungsgeruch, kein belegter Spec-Verstoss — und die Ebene `spec_v2` soll
ausschliesslich Nachweisbares enthalten.

**Warum es keine Regel „mindestens ein Message Flow" gibt.** Sie waere redundant:
Eine Kollaboration mit mehreren Teilnehmern und ohne Message Flows meldet bereits
[POL-001](pool.md) — und zwar pro Teilnehmer, was den Fund genauer verortet als eine
Meldung an der Kollaboration. Bleibt der Fall mit einem einzigen Teilnehmer, und den
meldet COL-001. Eine dritte Regel wuerde denselben Mangel nur ein weiteres Mal ausgeben.

**Was sich hier nicht ausdruecken laesst:** Dass zwei Pools *derselben* Kollaboration
nicht denselben Prozess referenzieren duerfen. Die Regelsprache kann zaehlen, aber nicht
auf Verschiedenheit pruefen. Der Navigator faengt den Fall ab und bricht mit einer
Mehrdeutigkeitsmeldung ab, sobald die Pool-Zuordnung eines Elements gebraucht wird.
