"""Element type mapping from MD-based types to BPMN 2.0 XML tag names."""

from basic_framework.proc_frame import log_and_raise


ELEMENT_TYPE_MAPPING: dict[str, str] = {
    "service_task": "serviceTask",
    "user_task": "userTask",
    "script_task": "scriptTask",
    "business_rule_task": "businessRuleTask",
    "call_activity": "callActivity",
    "subprocess": "subProcess",
    # A <bpmn:dataObject> has no diagram shape: bpmn.io draws only the
    # dataObjectReference pointing to it, so a plain dataObject and every data
    # association connected to it stayed invisible. The reference is what a modeller
    # sees and what the data associations name as source or target.
    "data_object": "dataObjectReference",
    "text_annotation": "textAnnotation",
    "data_store": "dataStoreReference",
    # data_input/data_output are standalone process elements in this schema.
    # BPMN would place them inside an activity's <ioSpecification>, which requires
    # knowing the owning activity. Exporting them as dataObjectReference keeps them
    # at process level so the data associations referencing them stay resolvable.
    "data_input": "dataObjectReference",
    "data_output": "dataObjectReference",
}

# Element types that live inside a process but are not flow nodes. They are handled
# by dedicated exporter code paths, not by resolve_xml_tag().
#
# pool and message_flow are deliberately absent: since schema v4.1 they belong to a
# collaboration and have no process_element row, so get_process_elements() never
# returns them. Should one show up anyway, the data violates validation rule 9 and
# resolve_xml_tag() reports it instead of the element being silently dropped.
NON_FLOW_ELEMENT_TYPES: frozenset[str] = frozenset({
    "sequence_flow",     # emitted as <bpmn:sequenceFlow> from flow metadata
    "data_association",  # emitted as dataInput/dataOutputAssociation on carriers
    "association",       # emitted as <bpmn:association> with source/target refs
    "lane",              # emitted as <bpmn:lane> in <bpmn:laneSet>
})

EVENT_TYPE_MAPPING: dict[str, str] = {
    "start": "startEvent",
    "end": "endEvent",
    "intermediate_catch": "intermediateCatchEvent",
    "intermediate_throw": "intermediateThrowEvent",
    "boundary": "boundaryEvent",
}

GATEWAY_TYPE_MAPPING: dict[str, str] = {
    "exclusive": "exclusiveGateway",
    "parallel": "parallelGateway",
    "inclusive": "inclusiveGateway",
    "event_based": "eventBasedGateway",
    "complex": "complexGateway",
}


def resolve_xml_tag(element_type: str, subtype: str | None) -> str:
    """Resolve an MD element type (and optional subtype) to its BPMN 2.0 XML tag name.

    Args:
        element_type: The element type from the MD process model.
        subtype: The subtype for events and gateways (e.g. "start", "exclusive").

    Returns:
        The BPMN 2.0 XML tag name.
    """
    if element_type == "event":
        if subtype is None:
            log_and_raise(ValueError(f"subtype is required for element_type 'event'"))
        if subtype not in EVENT_TYPE_MAPPING:
            log_and_raise(ValueError(
                f"Unknown event subtype '{subtype}'. "
                f"Valid subtypes: {list(EVENT_TYPE_MAPPING.keys())}"
            ))
        return EVENT_TYPE_MAPPING[subtype]

    if element_type == "gateway":
        if subtype is None:
            log_and_raise(ValueError(f"subtype is required for element_type 'gateway'"))
        if subtype not in GATEWAY_TYPE_MAPPING:
            log_and_raise(ValueError(
                f"Unknown gateway subtype '{subtype}'. "
                f"Valid subtypes: {list(GATEWAY_TYPE_MAPPING.keys())}"
            ))
        return GATEWAY_TYPE_MAPPING[subtype]

    if element_type not in ELEMENT_TYPE_MAPPING:
        log_and_raise(ValueError(
            f"Unknown element_type '{element_type}'. "
            f"Valid types: {list(ELEMENT_TYPE_MAPPING.keys())}"
        ))
    return ELEMENT_TYPE_MAPPING[element_type]
