# Elementregeln: Exclusive Gateway (XOR)

**Hierarchie-Ebene:** gateway / subtype: exclusive

**Uebergeordnete Regeln:** Es gelten zusaetzlich die Regeln aus [flow_object.md](flow_object.md)

---

| rule_id | level | element_type | subtype | where_clause | assertion | description | message_template | spec_reference | spec_verified | personal |
|---------|-------|-------------|---------|-------------|-----------|-------------|-----------------|----------------|---------------|----------|
| XOR-001 | spec_v2 | gateway | exclusive | gateway_direction == diverging | COUNT(outgoing_flows) >= 2 | Ein Exclusive Gateway mit gateway_direction=diverging muss mindestens 2 ausgehende Sequence Flows haben. | Gateway {element_id} has less than 2 outgoing sequence flows | | no | |
| XOR-002 | spec_v2 | gateway | exclusive | gateway_direction == converging | COUNT(incoming_flows) >= 2 | Ein Exclusive Gateway mit gateway_direction=converging muss mindestens 2 eingehende Sequence Flows haben. | Gateway {element_id} has less than 2 incoming sequence flows | | no | |
| XOR-003 | spec_v2 | gateway | exclusive | gateway_direction == diverging | FOR_EACH outgoing_flows: is_default == true OR condition_expression != null | Bei einem divergierenden Exclusive Gateway muessen alle ausgehenden Sequence Flows (ausser dem optionalen Default Flow) eine Condition Expression haben. | Sequence Flow {flow_id} on Gateway {element_id} missing condition expression | | no | |
| XOR-004 | best_practice | gateway | exclusive | gateway_direction == diverging | EXISTS outgoing_flows: is_default == true | Ein divergierendes Exclusive Gateway sollte einen Default Flow haben, um sicherzustellen, dass immer mindestens ein Pfad genommen wird. | Gateway {element_id} has no default flow | | no | |
| XOR-005 | spec_v2 | gateway | exclusive | gateway_direction == diverging | FOR_EACH outgoing_flows: is_default != true OR condition_expression == null | Der Default Flow eines divergierenden Exclusive Gateways darf keine Condition Expression tragen. Er ist definitionsgemaess der Zweig, der genommen wird, wenn keine Bedingung zutrifft — eine eigene Bedingung widerspricht dieser Rolle. | Sequence Flow {flow_id} on Gateway {element_id} is the default flow but carries a condition expression | BPMN 2.0.2 | no | |

---

## Hinweise zur Auswertung

**XOR-005 ist das Gegenstueck zu XOR-003, nicht dessen Wiederholung.** XOR-003 verlangt, dass
*jeder* Zweig entweder eine Bedingung traegt oder der Default ist — es faengt den Zweig ohne
beides ab. XOR-005 faengt den Zweig mit *beidem* ab. Beide zusammen erzwingen die Trennung:
genau eine der zwei Eigenschaften je Zweig.

**Warum die Assertion negativ formuliert ist.** `is_default != true OR condition_expression ==
null` liest sich als Implikation „ist es der Default, dann ohne Bedingung". Die Regelsprache
kennt keinen Implikationsoperator, und eine Assertion erlaubt nur *einen* Kombinator — gemischtes
AND/OR ist nicht parsierbar. Die Umformung nach `NOT a OR b` ist deshalb die einzige Schreibweise,
die hier zum Ziel fuehrt, und dieselbe Form nutzt XOR-003 bereits mit umgekehrten Vorzeichen.

**Was XOR-005 nicht leistet: die Konsistenz mit `gateway.default_flow`.** Das Schema fuehrt den
Default an zwei Stellen — als Spalte `default_flow` am Gateway und als `is_default` am Sequence
Flow. Beide koennen auseinanderlaufen: Ein Gateway kann Flow A benennen, waehrend Flow B markiert
ist. XOR-005 trifft den praktisch haeufigsten Fall davon, weil der falsch benannte Fluss in der
Regel der bedingte ist. Der allgemeine Abgleich `default_flow == <der markierte Fluss>` bleibt
offen: Die Assertion muesste innerhalb der `FOR_EACH`-Iteration ein Attribut des *aeusseren*
Elements lesen, und `_resolve_attribute` liefert dort ausschliesslich Attribute des aktuellen
Flusses.

**Keine Regel gegen `is_default` an der falschen Quelle.** Ein Sequence Flow kann `is_default =
true` tragen, obwohl seine Quelle gar kein verzweigendes Gateway ist — ein Zwischenereignis
etwa, oder ein konvergierendes Gateway. Aus Sicht dieser Datei ist der Fall unsichtbar, denn
die Regeln hier selektieren Gateways: Ein Fluss, dessen Quelle kein Gateway ist, wird von
keiner `outgoing_flows`-Iteration erfasst. Die Regel gehoerte nach
[sequence_flow.md](sequence_flow.md) und braucht dort ein Attribut des Quellelements
(`gateway_direction`), das die Resolver-Liste nicht hergibt — `TYPE_OF` liefert nur den
`element_type`. Siehe bpmn-lib Issue zur Erweiterung der Resolver.
