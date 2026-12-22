"""Core BPMN XML exporter - generates BPMN 2.0 XML files from process model data.

Supports pools (collaboration/participant) and lanes (laneSet/lane) in addition
to standard BPMN flow elements. Produces XML compatible with bpmn.io.
"""

import re
import xml.etree.ElementTree as ET
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from basic_framework.proc_frame import log_msg, log_and_raise
from bpmn_lib.navigator import BPMNHierarchyNavigator, OutgoingSequenceFlowInfo
from element_type_mapping import resolve_xml_tag, NON_FLOW_ELEMENT_TYPES
from bpmn_auto_layout import (
    BpmnAutoLayout, LaneLayoutInfo, PoolBlock, MessageFlowLayoutInfo,
    BPMNDI_NS, DC_NS, DI_NS,
)
from node_layout_engine import NodeLayoutEngine

BPMN_NAMESPACE: str = "http://www.omg.org/spec/BPMN/20100524/MODEL"
XSI_NAMESPACE: str = "http://www.w3.org/2001/XMLSchema-instance"
TARGET_NAMESPACE: str = "http://bpmn.io/schema/bpmn"

# XML id prefix per element type, keyed by the element_type of the referenced
# element. Every cross-reference is built through _element_xml_id(), so a type
# missing here would be referenced as "Element_<id>" while being emitted under its
# own prefix - an IDREF that no importer can resolve.
# data_object/data_input/data_output share one prefix because all three are exported
# as <bpmn:dataObjectReference>; see ELEMENT_TYPE_MAPPING for the reasons.
XML_ID_PREFIXES: dict[str, str] = {
    "data_object": "DataObject_",
    "data_input": "DataObject_",
    "data_output": "DataObject_",
    "data_store": "DataStore_",
    "pool": "Participant_",
    "lane": "Lane_",
    "sequence_flow": "Flow_",
    "message_flow": "MessageFlow_",
    "association": "Association_",
    "data_association": "DataAssociation_",
}
DEFAULT_XML_ID_PREFIX: str = "Element_"

# Attributes holding an IDREF to another element, checked by _validate_references().
REFERENCE_ATTRIBUTES: frozenset[str] = frozenset({
    "sourceRef", "targetRef", "attachedToRef", "default",
    "messageRef", "processRef", "bpmnElement",
})

# Child elements whose text content is an IDREF. sourceRef/targetRef appear both as
# attribute (association, sequence flow) and as child element (data association).
REFERENCE_TEXT_TAGS: frozenset[str] = frozenset({
    "flowNodeRef", "incoming", "outgoing", "sourceRef", "targetRef",
})

ACTIVITY_ELEMENT_TYPES: frozenset[str] = frozenset({
    "service_task", "user_task", "script_task", "business_rule_task",
    "call_activity", "subprocess",
})

# Only activities and events may carry dataInput/dataOutputAssociation. The
# navigator resolves data_association in both directions, so asking a data
# element for its associations would yield the reverse relation.
DATA_ASSOCIATION_CARRIER_TYPES: frozenset[str] = (
    ACTIVITY_ELEMENT_TYPES | frozenset({"event"})
)

ASSOCIATION_DIRECTION_MAPPING: dict[str, str] = {
    "none": "None",
    "one": "One",
    "both": "Both",
}


@dataclass
class PoolRow:
    """A pool participating in a collaboration.

    process_id is None for a black-box participant: the pool names no process,
    so nothing is known about its internals.
    """

    element_id: str
    name: str
    process_id: str | None


class BpmnXmlExporter:
    """Exports BPMN process model data to BPMN 2.0 XML files."""

    def __init__(self, navigator: BPMNHierarchyNavigator, layout_mode: str) -> None:
        self._navigator: BPMNHierarchyNavigator = navigator
        self._auto_layout: BpmnAutoLayout = BpmnAutoLayout()
        self._node_layout: NodeLayoutEngine = NodeLayoutEngine(layout_mode)
        self._message_definition_ids: list[str] = self._query_message_definitions()
        self._event_message_refs: dict[str, str] = self._query_event_message_refs()
        # _element_xml_id() is called for every reference; caching spares the
        # navigator one element_type lookup per call.
        self._xml_id_cache: dict[str, str] = {}
        ET.register_namespace("bpmn", BPMN_NAMESPACE)
        ET.register_namespace("xsi", XSI_NAMESPACE)
        ET.register_namespace("bpmndi", BPMNDI_NS)
        ET.register_namespace("dc", DC_NS)
        ET.register_namespace("di", DI_NS)

    def export(self, output_dir: Path) -> list[Path]:
        """Export the model to BPMN XML files in the given directory.

        One file per collaboration, holding all its participants and message flows,
        plus one file per process that no pool refers to.

        Args:
            output_dir: Directory where .bpmn files will be written.

        Returns:
            List of paths to the created files.
        """
        if not output_dir.is_dir():
            log_and_raise(FileNotFoundError(f"Output directory does not exist: {output_dir}"))

        # Resolve the layouter before writing anything, so that layout_mode 'node'
        # on a machine without Node.js fails before leaving half an export behind.
        self._node_layout.is_active()

        processes: dict[str, tuple[str, bool]] = self._query_processes()
        pools_by_collaboration: dict[str, list[PoolRow]] = self._query_pools_by_collaboration()
        written_files: list[Path] = []

        for collaboration_id, collaboration_name in self._query_collaborations():
            pools: list[PoolRow] = pools_by_collaboration[collaboration_id]
            if len(pools) == 0:
                log_and_raise(ValueError(
                    f"Collaboration {collaboration_id} has no pool; nothing to draw"
                ))
            root: ET.Element = self._build_collaboration_xml(
                collaboration_id, collaboration_name, pools, processes,
            )
            written_files.append(self._write_file(
                root, output_dir, collaboration_id, collaboration_name,
            ))

        # A process carried out by a participant is already contained in that
        # collaboration's file; only the remaining ones get a file of their own.
        referenced: set[str] = {
            pool.process_id
            for pools in pools_by_collaboration.values()
            for pool in pools
            if pool.process_id is not None
        }

        for process_id, (process_name, is_executable) in processes.items():
            if process_id in referenced:
                continue
            root = self._build_standalone_process_xml(process_id, process_name, is_executable)
            written_files.append(self._write_file(root, output_dir, process_id, process_name))

        # The layout written above is complete on its own. When Node.js is available,
        # its coordinates are replaced by bpmn-auto-layout, which routes edges around
        # obstacles instead of straight through them - in one Node.js run for all files.
        self._node_layout.apply_all(written_files)

        return written_files

    def layout_announcement(self) -> str:
        """Returns which layouter produced the diagrams of the last export.

        Returns:
            The announcement line, empty before the first file was written.
        """
        return self._node_layout.announcement()

    def _write_file(
        self, root: ET.Element, output_dir: Path, id_prefix: str, name: str,
    ) -> Path:
        """Write one definitions tree to a file named after its container.

        Args:
            root: The <bpmn:definitions> root element.
            output_dir: Target directory.
            id_prefix: The container id, used as filename prefix.
            name: The container name, sanitized into the filename.

        Returns:
            The path written.
        """
        file_path: Path = output_dir / f"{id_prefix}_{self._sanitize_name(name)}.bpmn"
        self._validate_references(root, file_path)
        ET.indent(root)
        ET.ElementTree(root).write(str(file_path), encoding="UTF-8", xml_declaration=True)
        log_msg(f"Exported: {file_path}")
        return file_path

    def _create_definitions_root(self, definitions_id: str) -> ET.Element:
        """Create a <bpmn:definitions> root with the message declarations.

        Message declarations are definitions-level root elements and must precede
        the BPMNDiagram. They are shared by message events and message flows.

        The declarations are emitted without a name. bpmn-js draws two texts at a
        message flow: its own label from the message flow's name, plus the name of
        the referenced message next to the envelope marker (see the bpmn:MessageFlow
        handler in BpmnRenderer). With both names filled - and in this model they
        say nearly the same thing - the two overlap on the diagram. Leaving the name
        off the message keeps the message flow's own label as the single caption,
        which is the one every BPMN tool renders. The messageRef references stay
        intact, so a message shared between a message flow and a message event still
        ties the two together.

        Args:
            definitions_id: The id for the definitions element.

        Returns:
            The root element.
        """
        root: ET.Element = ET.Element(f"{{{BPMN_NAMESPACE}}}definitions")
        root.set("id", definitions_id)
        root.set("targetNamespace", TARGET_NAMESPACE)
        root.set("exporter", "process_this_bpmn_export")

        for message_def_id in self._message_definition_ids:
            message_elem: ET.Element = ET.SubElement(root, f"{{{BPMN_NAMESPACE}}}message")
            message_elem.set("id", f"Message_{message_def_id}")

        return root

    def _build_standalone_process_xml(
        self, process_id: str, process_name: str, is_executable: bool
    ) -> ET.Element:
        """Build the XML tree for a process that is not a participant anywhere.

        Such a process has no pool, and therefore no lanes either, since
        lane.pool_id is mandatory.

        Args:
            process_id: The process ID.
            process_name: The human-readable process name.
            is_executable: Whether the process is executable.

        Returns:
            The root <bpmn:definitions> element.
        """
        root: ET.Element = self._create_definitions_root(f"Definitions_{process_id}")
        self._add_process_element(root, process_id, process_name, is_executable, None)
        self._auto_layout.generate_diagram(root, f"Process_{process_id}", None, None)
        return root

    def _build_collaboration_xml(
        self,
        collaboration_id: str,
        collaboration_name: str,
        pools: list[PoolRow],
        processes: dict[str, tuple[str, bool]],
    ) -> ET.Element:
        """Build the XML tree for one collaboration with all its participants.

        Args:
            collaboration_id: The collaboration ID.
            collaboration_name: The collaboration name.
            pools: The pools participating in this collaboration.
            processes: Map of process_id to (name, is_executable).

        Returns:
            The root <bpmn:definitions> element.
        """
        collaboration_xml_id: str = f"Collaboration_{collaboration_id}"
        root: ET.Element = self._create_definitions_root(
            f"Definitions_{collaboration_xml_id}"
        )

        collab: ET.Element = ET.SubElement(root, f"{{{BPMN_NAMESPACE}}}collaboration")
        collab.set("id", collaboration_xml_id)
        collab.set("name", collaboration_name)

        for pool in pools:
            participant: ET.Element = ET.SubElement(
                collab, f"{{{BPMN_NAMESPACE}}}participant"
            )
            participant.set("id", self._element_xml_id(pool.element_id))
            self._add_documentation(participant, pool.element_id)
            participant.set("name", pool.name)
            if pool.process_id is not None:
                participant.set("processRef", f"Process_{pool.process_id}")

        message_flows: list[MessageFlowLayoutInfo] = self._add_message_flows_xml(
            collab, collaboration_id,
        )

        # Processes are siblings of the collaboration, not children of it
        pool_blocks: list[PoolBlock] = []
        for pool in pools:
            lane_infos: list[LaneLayoutInfo] = self._query_lanes_for_pool(pool.element_id)
            process_xml_id: str | None = None

            if pool.process_id is not None:
                if pool.process_id not in processes:
                    log_and_raise(ValueError(
                        f"Pool {pool.element_id} refers to unknown process "
                        f"'{pool.process_id}'"
                    ))
                process_name: str
                is_executable: bool
                process_name, is_executable = processes[pool.process_id]
                self._add_process_element(
                    root, pool.process_id, process_name, is_executable, lane_infos,
                )
                process_xml_id = f"Process_{pool.process_id}"

            pool_blocks.append(PoolBlock(
                participant_xml_id=self._element_xml_id(pool.element_id),
                process_xml_id=process_xml_id,
                lane_infos=lane_infos,
            ))

        self._auto_layout.generate_collaboration_diagram(
            root, collaboration_xml_id, pool_blocks, message_flows,
        )
        return root

    def _add_process_element(
        self,
        root: ET.Element,
        process_id: str,
        process_name: str,
        is_executable: bool,
        lane_infos: list[LaneLayoutInfo] | None,
    ) -> None:
        """Append a fully populated <bpmn:process> to the definitions root.

        Args:
            root: The <bpmn:definitions> root element.
            process_id: The process ID.
            process_name: The human-readable process name.
            is_executable: Whether the process is executable.
            lane_infos: Lanes of the pool carrying this process, if any.
        """
        process_id_str: str = str(process_id)

        process_elem: ET.Element = ET.SubElement(root, f"{{{BPMN_NAMESPACE}}}process")
        process_elem.set("id", f"Process_{process_id}")
        process_elem.set("name", process_name)
        process_elem.set("isExecutable", str(is_executable).lower())

        # Add laneSet if lanes exist
        if lane_infos is not None and len(lane_infos) > 0:
            lane_set: ET.Element = ET.SubElement(process_elem, f"{{{BPMN_NAMESPACE}}}laneSet")
            lane_set.set("id", f"LaneSet_{process_id}")
            for lane in lane_infos:
                lane_elem: ET.Element = ET.SubElement(lane_set, f"{{{BPMN_NAMESPACE}}}lane")
                lane_elem.set("id", lane.xml_id)
                lane_elem.set("name", lane.name)
                # tLane orders documentation before flowNodeRef
                if lane.documentation is not None:
                    doc: ET.Element = ET.SubElement(
                        lane_elem, f"{{{BPMN_NAMESPACE}}}documentation"
                    )
                    doc.text = str(lane.documentation)
                for elem_xml_id in lane.element_xml_ids:
                    flow_node_ref: ET.Element = ET.SubElement(
                        lane_elem, f"{{{BPMN_NAMESPACE}}}flowNodeRef"
                    )
                    flow_node_ref.text = elem_xml_id

        # First pass: collect flow metadata
        element_ids: list[str] = self._navigator.get_process_elements(process_id_str)
        flow_names: dict[str, str] = {}
        element_entries: list[tuple[str, str]] = []
        collected_flows: list[tuple[str, OutgoingSequenceFlowInfo]] = []
        default_flows: dict[str, str] = {}
        association_ids: list[str] = []

        for element_id in element_ids:
            element_type: str = self._navigator.get_element_attribute(element_id, "element_type")

            if element_type == "sequence_flow":
                name = self._navigator.get_element_attribute(element_id, "name")
                if name is not None:
                    flow_names[str(element_id)] = str(name)
                continue

            if element_type == "association":
                association_ids.append(element_id)
                continue

            # message_flow, data_association, pool and lane are emitted elsewhere
            # or not at all; see NON_FLOW_ELEMENT_TYPES for the per-type reason.
            if element_type in NON_FLOW_ELEMENT_TYPES:
                continue

            element_entries.append((element_id, element_type))

            for flow_info in self._navigator.get_outgoing_sequence_flows(element_id):
                collected_flows.append((element_id, flow_info))
                if flow_info.is_default is True:
                    default_flows[element_id] = self._element_xml_id(
                        str(flow_info.sequence_flow_id)
                    )

        # Second pass: create XML elements
        for element_id, element_type in element_entries:
            elem: ET.Element = self._create_element_xml(element_id, element_type)

            if element_type == "gateway" and element_id in default_flows:
                elem.set("default", default_flows[element_id])

            process_elem.append(elem)

        # Sequence flows
        for source_element_id, flow_info in collected_flows:
            self._add_sequence_flow_xml(process_elem, source_element_id, flow_info, flow_names)

        # Associations (artifact to element, e.g. text annotation to gateway)
        for association_id in association_ids:
            self._add_association_xml(process_elem, association_id)

    def _query_processes(self) -> dict[str, tuple[str, bool]]:
        """Query all processes of the model.

        Returns:
            Map of process_id to (name, is_executable).
        """
        table = self._navigator.get_table("bpmn_process")
        iterator = table.create_iterator()
        processes: dict[str, tuple[str, bool]] = {}
        while not iterator.is_empty():
            process_id: str = str(iterator.value("bpmn_process_id"))
            processes[process_id] = (
                str(iterator.value("name")), bool(iterator.value("is_executable")),
            )
            iterator.pp()
        return processes

    def _query_collaborations(self) -> list[tuple[str, str]]:
        """Query all collaborations of the model.

        A collaboration is a container below the model, not a bpmn_element, so it
        is read straight from its table rather than through the navigator.

        Returns:
            List of (collaboration_id, name).
        """
        table = self._navigator.get_table("collaboration")
        iterator = table.create_iterator()
        collaborations: list[tuple[str, str]] = []
        while not iterator.is_empty():
            collaboration_id: str = str(iterator.value("collaboration_id"))
            name = iterator.value("name")
            if name is None:
                log_and_raise(ValueError(
                    f"Collaboration {collaboration_id} has no name"
                ))
            collaborations.append((collaboration_id, str(name)))
            iterator.pp()
        return collaborations

    def _query_pools_by_collaboration(self) -> dict[str, list[PoolRow]]:
        """Group all pools by the collaboration they participate in.

        Returns:
            Map of collaboration_id to its pools. Missing keys yield an empty list.
        """
        table = self._navigator.get_table("pool")
        iterator = table.create_iterator()
        pools: dict[str, list[PoolRow]] = defaultdict(list)
        while not iterator.is_empty():
            pool_element_id: str = str(iterator.value("bpmn_element_id"))
            collaboration_id: str = str(iterator.value("collaboration_id"))
            name = self._navigator.get_element_attribute(pool_element_id, "name")
            if name is None:
                log_and_raise(ValueError(
                    f"Pool element {pool_element_id} has no name attribute"
                ))

            # bpmn_process_id names the process a participant carries out; without it
            # the participant is a black box (schema v4.1, validation rule 9)
            raw_process_id = iterator.value("bpmn_process_id")
            process_id: str | None = None
            if raw_process_id is not None:
                process_id = str(raw_process_id)

            pools[collaboration_id].append(PoolRow(
                element_id=pool_element_id, name=str(name), process_id=process_id,
            ))
            iterator.pp()
        return pools

    def _add_message_flows_xml(
        self, collaboration_element: ET.Element, collaboration_id: str,
    ) -> list[MessageFlowLayoutInfo]:
        """Add <bpmn:messageFlow> children for one collaboration.

        A message flow endpoint is either a flow node or a pool; the latter is how
        a message to a black-box participant is modelled.

        Args:
            collaboration_element: The <bpmn:collaboration> parent element.
            collaboration_id: The collaboration whose message flows to emit.

        Returns:
            Layout information for the emitted message flows.
        """
        table = self._navigator.get_table("message_flow")
        iterator = table.create_iterator()
        layout_infos: list[MessageFlowLayoutInfo] = []

        while not iterator.is_empty():
            if str(iterator.value("collaboration_id")) != collaboration_id:
                iterator.pp()
                continue

            element_id: str = str(iterator.value("bpmn_element_id"))
            source_id: str = str(iterator.value("source_bpmn_element_id"))
            target_id: str = str(iterator.value("target_bpmn_element_id"))
            xml_id: str = self._element_xml_id(element_id)

            flow_elem: ET.Element = ET.SubElement(
                collaboration_element, f"{{{BPMN_NAMESPACE}}}messageFlow"
            )
            flow_elem.set("id", xml_id)
            self._add_documentation(flow_elem, element_id)
            name = self._navigator.get_element_attribute(element_id, "name")
            if name is not None:
                flow_elem.set("name", str(name))
            flow_elem.set("sourceRef", self._element_xml_id(source_id))
            flow_elem.set("targetRef", self._element_xml_id(target_id))

            # The message carried by the flow; without it the <bpmn:message>
            # declaration would sit unreferenced in the file.
            raw_message_def_id = iterator.value("message_definition_id")
            if raw_message_def_id is not None:
                flow_elem.set("messageRef", f"Message_{raw_message_def_id}")

            layout_infos.append(MessageFlowLayoutInfo(
                xml_id=xml_id,
                source_xml_id=self._element_xml_id(source_id),
                target_xml_id=self._element_xml_id(target_id),
                is_named=name is not None,
            ))
            iterator.pp()

        return layout_infos

    def _query_lanes_for_pool(self, pool_element_id: str) -> list[LaneLayoutInfo]:
        """Query lanes and their element assignments for a given pool.

        Args:
            pool_element_id: The bpmn_element_id of the pool.

        Returns:
            List of LaneLayoutInfo with element assignments.
        """
        # Build lane_bpmn_id -> [element_bpmn_ids] from lane_element table
        lane_element_table = self._navigator.get_table("lane_element")
        le_iter = lane_element_table.create_iterator()
        lane_to_elements: dict[str, list[str]] = defaultdict(list)
        while not le_iter.is_empty():
            lane_bpmn_id: str = str(le_iter.value("lane_bpmn_element_id"))
            elem_bpmn_id: str = str(le_iter.value("bpmn_element_id"))
            lane_to_elements[lane_bpmn_id].append(elem_bpmn_id)
            le_iter.pp()

        # Get lanes belonging to this pool
        lane_table = self._navigator.get_table("lane")
        lane_iter = lane_table.create_iterator()
        lane_infos: list[LaneLayoutInfo] = []
        while not lane_iter.is_empty():
            if str(lane_iter.value("pool_id")) == pool_element_id:
                lane_bpmn_id = str(lane_iter.value("bpmn_element_id"))
                name = self._navigator.get_element_attribute(lane_bpmn_id, "name")
                if name is None:
                    log_and_raise(ValueError(
                        f"Lane element {lane_bpmn_id} has no name attribute"
                    ))
                element_bpmn_ids: list[str] = lane_to_elements[lane_bpmn_id]
                element_xml_ids: list[str] = [
                    self._element_xml_id(eid) for eid in element_bpmn_ids
                ]
                lane_infos.append(LaneLayoutInfo(
                    xml_id=self._element_xml_id(lane_bpmn_id),
                    name=str(name),
                    element_xml_ids=element_xml_ids,
                    documentation=self._navigator.get_element_attribute(
                        lane_bpmn_id, "documentation"
                    ),
                ))
            lane_iter.pp()

        return lane_infos

    def _create_element_xml(self, element_id: str, element_type: str) -> ET.Element:
        """Create an XML element for a BPMN element.

        Handles subtype resolution, gateway direction, incoming/outgoing refs,
        multi-instance characteristics, and data associations.

        Args:
            element_id: The element's unique ID.
            element_type: The element type from the process model.

        Returns:
            The created XML element.
        """
        subtype: str | None = None
        if element_type == "event":
            subtype = self._navigator.get_element_attribute(element_id, "event_type")
        elif element_type == "gateway":
            subtype = self._navigator.get_element_attribute(element_id, "gateway_type")

        xml_tag: str = resolve_xml_tag(element_type, subtype)
        elem: ET.Element = ET.Element(f"{{{BPMN_NAMESPACE}}}{xml_tag}")
        elem.set("id", self._element_xml_id(element_id))

        # tBaseElement puts documentation first, ahead of every other child
        self._add_documentation(elem, element_id)

        name: str | None = self._navigator.get_element_attribute(element_id, "name")

        # A text annotation carries its content in a <bpmn:text> child. tTextAnnotation
        # derives from tArtifact and thus has no name attribute at all, so any name in
        # the model has no BPMN counterpart and is deliberately dropped.
        if element_type == "text_annotation":
            self._add_annotation_text(elem, element_id)
        # Gateway: only label decision gateways (diverging exclusive/inclusive/event-based).
        # Parallel gateways and all converging gateways carry no decision —
        # their symbol already communicates their purpose.
        elif element_type == "gateway":
            direction = self._navigator.get_element_attribute(element_id, "gateway_direction")
            if direction is not None:
                elem.set("gatewayDirection", str(direction).capitalize())
            is_decision_gateway: bool = (
                subtype in ("exclusive", "inclusive", "event_based")
                and str(direction).lower() == "diverging"
            )
            if name is not None and is_decision_gateway:
                elem.set("name", name)
        elif name is not None:
            elem.set("name", name)

        is_boundary_event: bool = element_type == "event" and subtype == "boundary"
        if is_boundary_event:
            self._set_attached_to_ref(elem, element_id)

        incoming_flows = self._navigator.get_incoming_sequence_flows(element_id)

        # A boundary event is triggered by its activity, not reached by a flow, so it
        # must carry no <incoming> (rule BND-005). Incoming flows in the data would be
        # dropped silently here, which would hide a modelling error.
        if is_boundary_event and len(incoming_flows) > 0:
            log_and_raise(ValueError(
                f"Boundary event {element_id} has {len(incoming_flows)} incoming "
                f"sequence flow(s); a boundary event must not be targeted by a flow"
            ))

        for flow_info in incoming_flows:
            incoming: ET.Element = ET.SubElement(elem, f"{{{BPMN_NAMESPACE}}}incoming")
            incoming.text = self._element_xml_id(str(flow_info.sequence_flow_id))

        for outgoing_info in self._navigator.get_outgoing_sequence_flows(element_id):
            outgoing: ET.Element = ET.SubElement(elem, f"{{{BPMN_NAMESPACE}}}outgoing")
            outgoing.text = self._element_xml_id(str(outgoing_info.sequence_flow_id))

        if element_type in ACTIVITY_ELEMENT_TYPES:
            self._add_multi_instance_characteristics(elem, element_id)

        if element_type in DATA_ASSOCIATION_CARRIER_TYPES:
            self._add_data_associations(elem, element_id)

        # Event definitions come last: the BPMN XSD sequence for catch/throw events
        # places eventDefinition after incoming/outgoing and data associations.
        if element_type == "event":
            self._add_message_event_definition(elem, element_id)

        return elem

    def _element_xml_id(self, element_id: str) -> str:
        """Return the XML id used for an element, derived from its element type.

        A single place for id construction so that references (data associations,
        associations, sequence flows) always match the id of the emitted element.

        Args:
            element_id: The element's unique ID.

        Returns:
            The XML id, e.g. "Element_003", "Flow_031" or "DataObject_031".
        """
        if element_id in self._xml_id_cache:
            return self._xml_id_cache[element_id]

        element_type: str = self._navigator.get_element_attribute(element_id, "element_type")

        prefix: str
        if element_type in XML_ID_PREFIXES:
            prefix = XML_ID_PREFIXES[element_type]
        else:
            prefix = DEFAULT_XML_ID_PREFIX

        xml_id: str = f"{prefix}{element_id}"
        self._xml_id_cache[element_id] = xml_id
        return xml_id

    def _add_documentation(self, xml_element: ET.Element, element_id: str) -> None:
        """Add <bpmn:documentation> as the first child, if the model supplies one.

        tBaseElement declares documentation as the first entry of its sequence, so
        this must be called before any other child is appended.

        Args:
            xml_element: The XML element to document.
            element_id: The element's unique ID.
        """
        documentation = self._navigator.get_element_attribute(element_id, "documentation")
        if documentation is None:
            return

        doc_elem: ET.Element = ET.SubElement(
            xml_element, f"{{{BPMN_NAMESPACE}}}documentation"
        )
        doc_elem.text = str(documentation)

    def _add_annotation_text(self, xml_element: ET.Element, element_id: str) -> None:
        """Add the <bpmn:text> child that carries a text annotation's content.

        Args:
            xml_element: The <bpmn:textAnnotation> element.
            element_id: The text annotation's unique ID.
        """
        text = self._navigator.get_element_attribute(element_id, "text")
        if text is None:
            log_and_raise(ValueError(
                f"Text annotation {element_id} has no text; <bpmn:text> is the only "
                f"content carrier BPMN 2.0 defines for a text annotation"
            ))

        text_elem: ET.Element = ET.SubElement(xml_element, f"{{{BPMN_NAMESPACE}}}text")
        text_elem.text = str(text)

    def _validate_references(self, root: ET.Element, file_path: Path) -> None:
        """Fail if any IDREF in the tree points to an id that is not declared.

        bpmn.io reports a dangling reference only on import, long after the export
        has silently succeeded. Checking the closed reference graph here turns that
        into a build error at the point where the cause still is visible.

        Args:
            root: The <bpmn:definitions> root element.
            file_path: The file being written, for the error message.
        """
        declared: set[str] = set()
        for elem in root.iter():
            elem_id: str | None = elem.get("id")
            if elem_id is not None:
                declared.add(elem_id)

        dangling: list[str] = []
        for elem in root.iter():
            tag: str = elem.tag.rpartition("}")[2]

            for attribute_name in REFERENCE_ATTRIBUTES:
                value: str | None = elem.get(attribute_name)
                if value is not None and value not in declared:
                    dangling.append(f"<{tag} {attribute_name}=\"{value}\">")

            if tag in REFERENCE_TEXT_TAGS and elem.text is not None:
                referenced: str = elem.text.strip()
                if referenced != "" and referenced not in declared:
                    dangling.append(f"<{tag}>{referenced}</{tag}>")

        if len(dangling) > 0:
            log_and_raise(ValueError(
                f"{file_path.name} contains {len(dangling)} unresolvable reference(s): "
                f"{', '.join(dangling)}"
            ))

    def _add_data_associations(self, xml_element: ET.Element, element_id: str) -> None:
        """Add dataInputAssociation/dataOutputAssociation for a carrier element.

        Args:
            xml_element: The activity or event XML element to add associations to.
            element_id: The carrier element's unique ID.
        """
        # Every association carries the id of its data_association row. Without an
        # id no BPMNEdge can reference it: the built-in layouter could not draw it,
        # and bpmn-auto-layout wrote bpmnElement="undefined", which bpmn.io reports
        # as an unresolvable reference on import.
        for input_info in self._navigator.get_data_input_associations(element_id):
            assoc: ET.Element = ET.SubElement(
                xml_element, f"{{{BPMN_NAMESPACE}}}dataInputAssociation"
            )
            assoc.set("id", self._element_xml_id(input_info.data_association_id))
            source: ET.Element = ET.SubElement(assoc, f"{{{BPMN_NAMESPACE}}}sourceRef")
            source.text = self._element_xml_id(input_info.data_element_id)

        for output_info in self._navigator.get_data_output_associations(element_id):
            assoc = ET.SubElement(
                xml_element, f"{{{BPMN_NAMESPACE}}}dataOutputAssociation"
            )
            assoc.set("id", self._element_xml_id(output_info.data_association_id))
            target: ET.Element = ET.SubElement(assoc, f"{{{BPMN_NAMESPACE}}}targetRef")
            target.text = self._element_xml_id(output_info.data_element_id)

    def _set_attached_to_ref(self, xml_element: ET.Element, element_id: str) -> None:
        """Set attachedToRef on a boundary event from its attachment column.

        The attribute is mandatory for <bpmn:boundaryEvent>, so a missing attachment
        cannot be exported as valid BPMN (schema v4.1 validation rule 8, BND-001).

        Args:
            xml_element: The boundary event XML element.
            element_id: The boundary event's unique ID.
        """
        attached_to = self._navigator.get_element_attribute(
            element_id, "attached_to_bpmn_element_id"
        )
        if attached_to is None:
            log_and_raise(ValueError(
                f"Boundary event {element_id} has no attached_to_bpmn_element_id; "
                f"attachedToRef is mandatory for a boundary event"
            ))

        xml_element.set("attachedToRef", self._element_xml_id(str(attached_to)))

    def _add_message_event_definition(self, xml_element: ET.Element, element_id: str) -> None:
        """Add <bpmn:messageEventDefinition> if the event is message-based.

        Args:
            xml_element: The event XML element.
            element_id: The event element's unique ID.
        """
        definition_type = self._navigator.get_element_attribute(
            element_id, "event_definition_type"
        )
        if definition_type != "message":
            return

        if element_id not in self._event_message_refs:
            log_and_raise(ValueError(
                f"Event {element_id} has event_definition_type 'message' but no "
                f"message_event_definition row references it"
            ))

        message_def_id: str = self._event_message_refs[element_id]
        definition: ET.Element = ET.SubElement(
            xml_element, f"{{{BPMN_NAMESPACE}}}messageEventDefinition"
        )
        definition.set("id", f"MessageEventDefinition_{element_id}")
        definition.set("messageRef", f"Message_{message_def_id}")

    def _add_association_xml(self, process_element: ET.Element, element_id: str) -> None:
        """Add a <bpmn:association> connecting an artifact to a BPMN element.

        Args:
            process_element: The <bpmn:process> parent element.
            element_id: The association element's unique ID.
        """
        source_id = self._navigator.get_element_attribute(element_id, "source_bpmn_element_id")
        target_id = self._navigator.get_element_attribute(element_id, "target_bpmn_element_id")
        if source_id is None or target_id is None:
            log_and_raise(ValueError(
                f"Association {element_id} is missing source or target reference"
            ))

        assoc: ET.Element = ET.SubElement(process_element, f"{{{BPMN_NAMESPACE}}}association")
        assoc.set("id", self._element_xml_id(element_id))
        self._add_documentation(assoc, element_id)
        assoc.set("sourceRef", self._element_xml_id(str(source_id)))
        assoc.set("targetRef", self._element_xml_id(str(target_id)))

        direction = self._navigator.get_element_attribute(element_id, "association_direction")
        if direction is not None:
            if str(direction) not in ASSOCIATION_DIRECTION_MAPPING:
                log_and_raise(ValueError(
                    f"Unknown association_direction '{direction}' for element {element_id}. "
                    f"Valid values: {list(ASSOCIATION_DIRECTION_MAPPING.keys())}"
                ))
            assoc.set("associationDirection", ASSOCIATION_DIRECTION_MAPPING[str(direction)])

    def _query_message_definitions(self) -> list[str]:
        """Query the ids of all message definitions.

        The name is validated but not returned: it is deliberately left out of the
        export, see _create_definitions_root().

        Returns:
            The message_definition_id of every declared message.
        """
        table = self._navigator.get_table("message_definition")
        iterator = table.create_iterator()
        message_definition_ids: list[str] = []
        while not iterator.is_empty():
            message_def_id: str = str(iterator.value("message_definition_id"))
            name = iterator.value("name")
            if name is None:
                log_and_raise(ValueError(
                    f"message_definition {message_def_id} has no name"
                ))
            message_definition_ids.append(message_def_id)
            iterator.pp()
        return message_definition_ids

    def _query_event_message_refs(self) -> dict[str, str]:
        """Map message-based events to their message definition.

        Joins the event table (event_id to bpmn_element_id) with
        message_event_definition (event_id to message_definition_id).

        Returns:
            Map of bpmn_element_id to message_definition_id.
        """
        event_table = self._navigator.get_table("event")
        event_iter = event_table.create_iterator()
        event_to_element: dict[str, str] = {}
        while not event_iter.is_empty():
            event_to_element[str(event_iter.value("event_id"))] = str(
                event_iter.value("bpmn_element_id")
            )
            event_iter.pp()

        med_table = self._navigator.get_table("message_event_definition")
        med_iter = med_table.create_iterator()
        element_to_message: dict[str, str] = {}
        while not med_iter.is_empty():
            event_id: str = str(med_iter.value("event_id"))
            if event_id not in event_to_element:
                log_and_raise(ValueError(
                    f"message_event_definition references unknown event_id '{event_id}'"
                ))
            element_to_message[event_to_element[event_id]] = str(
                med_iter.value("message_definition_id")
            )
            med_iter.pp()

        return element_to_message

    def _add_multi_instance_characteristics(
        self, xml_element: ET.Element, element_id: str
    ) -> None:
        """Add multiInstanceLoopCharacteristics if the element is multi-instance.

        Args:
            xml_element: The parent XML element to add the characteristics to.
            element_id: The element's unique ID.
        """
        is_multi_instance_raw: str | bool | None = self._navigator.get_element_attribute(
            element_id, "is_multi_instance"
        )
        if is_multi_instance_raw is None or str(is_multi_instance_raw).lower() != "true":
            return

        loop_type: str = self._navigator.get_element_attribute(element_id, "loop_type")
        if loop_type == "multi_instance_parallel":
            is_sequential: str = "false"
        elif loop_type == "multi_instance_sequential":
            is_sequential = "true"
        else:
            log_and_raise(ValueError(f"Unknown loop_type: {loop_type} for element {element_id}"))

        ET.SubElement(
            xml_element, f"{{{BPMN_NAMESPACE}}}multiInstanceLoopCharacteristics"
        ).set("isSequential", is_sequential)

    def _add_sequence_flow_xml(
        self,
        process_element: ET.Element,
        source_element_id: str,
        flow_info: OutgoingSequenceFlowInfo,
        flow_names: dict[str, str],
    ) -> None:
        """Add a standalone <bpmn:sequenceFlow> element to the process.

        Args:
            process_element: The <bpmn:process> parent element.
            source_element_id: The source element's ID.
            flow_info: The outgoing sequence flow information.
            flow_names: Map of sequence_flow_id to flow name.
        """
        flow_elem: ET.Element = ET.SubElement(
            process_element, f"{{{BPMN_NAMESPACE}}}sequenceFlow"
        )
        flow_elem.set("id", self._element_xml_id(str(flow_info.sequence_flow_id)))
        self._add_documentation(flow_elem, str(flow_info.sequence_flow_id))
        flow_elem.set("sourceRef", self._element_xml_id(source_element_id))
        flow_elem.set("targetRef", self._element_xml_id(str(flow_info.target_element_id)))

        # Only label conditional flows and default flows (BPMN best practice:
        # regular flows are self-explanatory, labels would just add clutter)
        has_condition: bool = flow_info.condition_expression is not None
        is_default: bool = flow_info.is_default is True
        if has_condition or is_default:
            sf_id_str: str = str(flow_info.sequence_flow_id)
            if sf_id_str in flow_names:
                flow_elem.set("name", flow_names[sf_id_str])

        if has_condition:
            condition: ET.Element = ET.SubElement(
                flow_elem, f"{{{BPMN_NAMESPACE}}}conditionExpression"
            )
            condition.set(f"{{{XSI_NAMESPACE}}}type", "bpmn:tFormalExpression")
            condition.text = flow_info.condition_expression

    def _sanitize_name(self, name: str) -> str:
        """Sanitize a process name for use as a filename.

        Args:
            name: The original process name.

        Returns:
            A sanitized filename-safe string.
        """
        result: str = re.sub(r"[^a-zA-Z0-9_-]", "_", name)
        result = re.sub(r"_+", "_", result)
        result = result.strip("_")
        return result
