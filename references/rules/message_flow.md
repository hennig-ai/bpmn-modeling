# Elementregeln: Message Flow

**Hierarchie-Ebene:** message_flow (haengt direkt an bpmn_element)

**Uebergeordnete Regeln:** keine — ein Message Flow ist kein Flow-Objekt,
die Regeln aus [flow_object.md](flow_object.md) gelten fuer ihn nicht.

---

Ein Message Flow verbindet zwei **Teilnehmer**, nicht zwei Schritte innerhalb eines
Prozesses. Daraus ergeben sich die beiden Kernfragen dieser Datei: Ueberquert der Flow
eine Pool-Grenze (MFL-001) und sind seine Endpunkte ueberhaupt kommunikationsfaehig
(MFL-002, MFL-003)?

Das Datenbankschema erzwingt beides nicht: `source_bpmn_element_id` und
`target_bpmn_element_id` verweisen auf `bpmn_element` und lassen damit jedes beliebige
Element zu — auch ein Gateway oder ein Data Object.

---

| rule_id | level | element_type | subtype | where_clause | assertion | description | message_template | spec_reference | spec_verified | personal |
|---------|-------|-------------|---------|-------------|-----------|-------------|-----------------|----------------|---------------|----------|
| MFL-001 | spec_v2 | message_flow | | | ASSERT POOL_OF(source) != POOL_OF(target) | Quelle und Ziel eines Message Flows muessen zu verschiedenen Pools gehoeren. Ein Element gehoert zu einem Pool, wenn es selbst der Pool ist, einer Lane des Pools zugeordnet ist oder zu dem Prozess gehoert, den der Pool referenziert. | Message flow {element_id} does not cross a pool boundary | Schema v4.1, Validation Rule 6 | no | |
| MFL-002 | spec_v2 | message_flow | | | ASSERT TYPE_OF(source) IN (pool, event, service_task, user_task, script_task, business_rule_task, subprocess, call_activity) | Quelle eines Message Flows darf nur ein Pool, ein Event oder eine Aktivitaet sein. | Message flow {element_id} has a source of a type that cannot send messages | BPMN 2.0.2 | no | |
| MFL-003 | spec_v2 | message_flow | | | ASSERT TYPE_OF(target) IN (pool, event, service_task, user_task, script_task, business_rule_task, subprocess, call_activity) | Ziel eines Message Flows darf nur ein Pool, ein Event oder eine Aktivitaet sein. | Message flow {element_id} has a target of a type that cannot receive messages | BPMN 2.0.2 | no | |
| MFL-010 | best_practice | message_flow | | | ASSERT message_definition_id != null AND message_definition_id != "" | Ein Message Flow sollte benennen, welchen Nachrichtentyp er transportiert. | Message flow {element_id} carries no message definition | BPMN 2.0.2 | no | |
| MFL-020 | spec_v2 | message_flow | | | ASSERT collaboration_id == COLLABORATION_OF(source) AND collaboration_id == COLLABORATION_OF(target) | Beide Enden eines Message Flows muessen Teilnehmer derselben Kollaboration sein, naemlich der, die der Flow selbst nennt. | Message flow {element_id} connects participants outside its own collaboration | Schema v4.1, Validation Rule 10 | no | |
| MFL-021 | basic | message_flow | | | ASSERT PROCESS_OF(self) == null | Ein Message Flow gehoert zu einer Kollaboration, nicht zu einem Prozess, und darf deshalb keinen Eintrag in process_element besitzen. | Message flow {element_id} has a process_element row but belongs to a collaboration | Schema v4.1, Validation Rule 9 | no | |

---

## Hinweise zur Auswertung

**MFL-001 greift auch in Modellen ganz ohne Pools.** Dann liefert `POOL_OF()` fuer beide
Seiten `null`, die Werte sind gleich, und die Regel meldet den Flow. Das ist beabsichtigt:
Ein Message Flow ohne Teilnehmer ueberquert keine Pool-Grenze und erfuellt Schemaregel 6
nicht. Eine zweite Regel fuer den Null-Fall gibt es deshalb bewusst nicht — der Mangel
wuerde sonst doppelt gemeldet.

**Warum die Liste in MFL-002 und MFL-003 positiv formuliert ist:** Erlaubte Endpunkte sind
in BPMN abschliessend aufgezaehlt. Eine Negativliste wuerde bei jedem neuen Elementtyp im
Schema stillschweigend zu weit werden.

**MFL-001 und MFL-020 ergaenzen einander.** MFL-001 verlangt, dass die beiden Pools
*verschieden* sind, MFL-020, dass sie in *derselben* Kollaboration liegen — und zwar in der,
die der Flow selbst nennt. MFL-020 faengt zusaetzlich den Fall ab, dass ein Endpunkt
ueberhaupt keinem Pool angehoert: dann liefert `COLLABORATION_OF` null und der Vergleich
schlaegt fehl.

**Warum MFL-021 auf `basic` steht und nicht auf `spec_v2`.** Die Regel ist aus
Validierungsregel 9 des Schemas abgeleitet, nicht aus der Spezifikation — ihre
`spec_reference` sagt es selbst. Eine BPMN-XML kann den Verstoss nicht ausdruecken: Dort steht
ein Message Flow in der Kollaboration, weil er dort geschrieben ist, und kann nicht zugleich
Prozessinhalt sein. Der Mangel entsteht erst durch die relationale Darstellung, in der
Zugehoerigkeit eine eigene Zeile ist. Die Ebene `spec_v2` soll ausschliesslich Nachweisbares
enthalten (siehe [collaboration.md](collaboration.md)), deshalb gehoert MFL-021 eine Ebene
tiefer. Am Pruefverhalten aendert das nichts, weil `basic` in `spec_v2` und `best_practice`
aufgeht. Dieselbe Begruendung gilt fuer [POL-002](pool.md) und
[ELM-001](bpmn_element.md), die dieselbe Invariante von der anderen Seite pruefen.

**Was hier nicht geprueft werden kann:** BPMN kennt Send- und Receive-Tasks mit
festgelegter Kommunikationsrichtung. Das Schema v4.1 hat dafuer keine eigenen
Blatt-Tabellen — `task_type` 'send' und 'receive' fuehren zu keinem gueltigen
`element_type`. Regeln der Art "ein Receive Task muss Ziel eines Message Flows sein"
haben damit kein Subjekt und fehlen in dieser Datei.
