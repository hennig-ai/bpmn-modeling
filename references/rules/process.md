# Prozessregeln

**Ebene:** bpmn_process (Container direkt unter dem Modell, kein bpmn_element)

**Uebergeordnete Regeln:** keine

---

Ein Prozess ist ein Behaelter, kein Element. Er hat deshalb keine Sequence Flows, an denen
sich etwas ablesen liesse — eine Prozessregel spricht immer ueber das, was der Prozess
*enthaelt*. Dafuer gibt es die Mengenform `elements OF <element_type>` mit optionalem
Subtyp nach dem Punkt:

```
COUNT(elements OF event.start) >= 1
```

Enthalten sind genau die Elemente mit einer Zeile in `process_element`. Ein Pool, der
diesen Prozess in `bpmn_process_id` nennt, gehoert **nicht** dazu: Diese Spalte benennt
den ausgefuehrten Prozess und keine Zugehoerigkeit (Schema v4.1, Validierungsregel 9).

---

| rule_id | level | element_type | subtype | where_clause | assertion | description | message_template | spec_reference | spec_verified | personal |
|---------|-------|-------------|---------|-------------|-----------|-------------|-----------------|----------------|---------------|----------|
| PRC-001 | spec_v2 | bpmn_process | | is_executable == true | COUNT(elements OF event.start) >= 1 | Jeder ausfuehrbare Prozess muss mindestens ein Start-Event besitzen, sonst gibt es keinen definierten Einstiegspunkt. | Process {element_id} has no start event | BPMN 2.0.2, Section 10.4.2 | no | |
| PRC-002 | spec_v2 | bpmn_process | | is_executable == true | COUNT(elements OF event.end) >= 1 | Jeder ausfuehrbare Prozess muss mindestens ein End-Event besitzen, sonst ist kein definierter Abschluss modelliert. | Process {element_id} has no end event | BPMN 2.0.2, Section 10.4.2 | no | |

---

## Hinweise zur Auswertung

**`{element_id}` ist hier die `bpmn_process_id`, nicht die ID eines Elements.** Container
haben einen eigenen ID-Raum: Der Prozess `001` ist nicht das Element `001`. Der
Meldungstext muss die Art deshalb selbst benennen — darum beginnt er mit „Process".

**Die Einschraenkung auf `is_executable == true` ist Absicht.** Ein nicht ausfuehrbarer
Prozess darf unvollstaendig sein; er beschreibt oft nur einen Ausschnitt oder dient als
Black-Box hinter einem Teilnehmer.

**Resolver sind in Prozessregeln nicht verfuegbar.** `POOL_OF`, `PROCESS_OF` und die
uebrigen erwarten ein `bpmn_element`. Wuerde man eine Container-ID hineinreichen, faende
der Resolver nicht etwa nichts, sondern das gleichnamige Element — die Engine bricht
deshalb ab, statt still ein falsches Ergebnis zu liefern.

**Noch nicht abgedeckt: PRC-003 (Erreichbarkeit) und PRC-004 (Fork/Join-Balance).** Beides
sind Graphauswertungen und keine Zaehlungen; eine zaehlende Regelsprache erreicht sie
nicht.
