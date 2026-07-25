# Elementregeln: Pool

**Hierarchie-Ebene:** pool (haengt direkt an bpmn_element)

**Uebergeordnete Regeln:** keine

---

| rule_id | level | element_type | subtype | where_clause | assertion | description | message_template | spec_reference | spec_verified | personal |
|---------|-------|-------------|---------|-------------|-----------|-------------|-----------------|----------------|---------------|----------|
| POL-001 | best_practice | pool | | | ASSERT POOL_COUNT() < 2 OR POOL_MESSAGE_FLOW_COUNT(self) >= 1 | In einem Modell mit mehreren Pools sollte jeder Pool an mindestens einem Message Flow beteiligt sein — direkt oder ueber ein enthaltenes Element. Ein Teilnehmer, der mit niemandem kommuniziert, ist fast immer ein vergessener Pfeil. | Pool {element_id} exchanges no messages although the model has several pools | BPMN 2.0.2 | no | |

---

## Hinweise zur Auswertung

**Der Vorspann `POOL_COUNT() < 2` ist notwendig, nicht kosmetisch.** Ein Modell mit einem
einzigen Pool hat voellig zu Recht keine Message Flows — ohne diese Bedingung wuerde die
Regel bei jedem normalen Ein-Teilnehmer-Prozess anschlagen und die Ebene `best_practice`
unbrauchbar machen.

**Beteiligung zaehlt indirekt.** `POOL_MESSAGE_FLOW_COUNT` zaehlt jeden Message Flow, bei
dem Quelle *oder* Ziel zu diesem Pool gehoert. Ein Pool gilt damit auch dann als beteiligt,
wenn nicht er selbst, sondern eine Aktivitaet in einer seiner Lanes sendet oder empfaengt.
