"""Auto-layout for BPMN diagrams with pool/lane support.

Computes element positions and generates BPMNShape/BPMNEdge diagram interchange
elements. Supports both flat processes and processes with pools and lanes.

Uses center coordinates (cx, cy) internally and converts to top-left (x, y)
for dc:Bounds output.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from collections import defaultdict, deque
from dataclasses import dataclass, field
from math import ceil

from basic_framework.proc_frame import log_and_raise, log_msg

BPMN_NS: str = "http://www.omg.org/spec/BPMN/20100524/MODEL"
BPMNDI_NS: str = "http://www.omg.org/spec/BPMN/20100524/DI"
DC_NS: str = "http://www.omg.org/spec/DD/20100524/DC"
DI_NS: str = "http://www.omg.org/spec/DD/20100524/DI"

# Element dimensions
TASK_W: int = 120
TASK_H: int = 80
GATEWAY_SIZE: int = 50
EVENT_SIZE: int = 36

# Spacing between element centers
H_SPACING: int = 190
V_SPACING: int = 120

# Simple layout (no pools/lanes)
SIMPLE_START_X: int = 100
SIMPLE_CENTER_Y: float = 250.0

# Pool / Lane geometry
POOL_HEADER_W: int = 30
LANE_HEADER_W: int = 30
POOL_MARGIN_X: int = 50
POOL_MARGIN_Y: int = 50
LANE_PAD_Y: int = 50
ELEMENT_PAD_X: int = 60
MIN_LANE_H: int = 150

# Vertical gap between stacked pools of one collaboration
POOL_GAP: int = 60
# Width of a pool that draws no process: a black-box participant
BLACKBOX_POOL_W: int = 600

# Minimum vertical gap between two shapes stacked in one band. Chosen so that two
# task-sized shapes end up exactly V_SPACING apart, centre to centre.
MIN_ELEMENT_GAP_Y: int = V_SPACING - TASK_H

# Text annotation box. The width is fixed and the height grows with the text, so a
# multi-sentence annotation stays readable instead of overflowing its box.
ANNOTATION_TAG: str = "textAnnotation"
ANNOTATION_W: int = 200
ANNOTATION_CHARS_PER_LINE: int = 30
ANNOTATION_LINE_H: int = 14
ANNOTATION_MIN_H: int = 30
ANNOTATION_PAD_Y: int = 10

# Edge routing
BACK_EDGE_MARGIN: int = 60
VERTICAL_OFFSET_THRESHOLD: int = 30

EVENT_TAGS: frozenset[str] = frozenset({
    "startEvent", "endEvent", "intermediateThrowEvent",
    "intermediateCatchEvent", "boundaryEvent",
})
GATEWAY_TAGS: frozenset[str] = frozenset({
    "exclusiveGateway", "parallelGateway", "inclusiveGateway",
    "eventBasedGateway", "complexGateway",
})

# Data elements with a shape of their own. Like a text annotation they carry no
# sequence flow; they inherit column and lane from the element they are connected to.
DATA_OBJECT_TAG: str = "dataObjectReference"
DATA_STORE_TAG: str = "dataStoreReference"
DATA_TAGS: frozenset[str] = frozenset({DATA_OBJECT_TAG, DATA_STORE_TAG})
DATA_OBJECT_W: int = 36
DATA_OBJECT_H: int = 50
DATA_STORE_SIZE: int = 50

DATA_INPUT_ASSOCIATION_TAG: str = "dataInputAssociation"
DATA_OUTPUT_ASSOCIATION_TAG: str = "dataOutputAssociation"

# Tags without a shape of their own. A <bpmn:dataObject> is drawn only through a
# dataObjectReference; the laneSet is drawn from the lane infos.
SKIP_TAGS: frozenset[str] = frozenset({"dataObject", "laneSet"})


@dataclass
class PoolLayoutInfo:
    """Pool information needed for diagram layout."""

    xml_id: str
    name: str


@dataclass
class LaneLayoutInfo:
    """Lane information needed for diagram layout and for the <bpmn:lane> element."""

    xml_id: str
    name: str
    element_xml_ids: list[str] = field(default_factory=list)
    documentation: str | None = None


@dataclass
class ParsedProcess:
    """Everything the layout needs to read from one <bpmn:process> element.

    Text annotations and data elements stay in `elements` because they are drawn
    like any other shape; `annotation_ids` and `data_ids` mark them so they can
    inherit position and lane from the element they are connected to instead of
    being laid out as flow nodes.
    """

    elements: dict[str, dict[str, str | int]]
    flows: list[dict[str, str]]
    attachments: dict[str, str]
    associations: list[dict[str, str]] = field(default_factory=list)
    annotation_ids: set[str] = field(default_factory=set)
    # source/target in reading direction: data element -> activity for an input,
    # activity -> data element for an output.
    data_associations: list[dict[str, str]] = field(default_factory=list)
    data_ids: set[str] = field(default_factory=set)


@dataclass
class PoolBlock:
    """One participant of a collaboration together with the process it carries out.

    A block without process_xml_id is a black-box participant: it is drawn as an
    empty pool because no process describes its internals.
    """

    participant_xml_id: str
    process_xml_id: str | None
    lane_infos: list[LaneLayoutInfo] = field(default_factory=list)


@dataclass
class MessageFlowLayoutInfo:
    """A message flow to be drawn between two pools of one collaboration."""

    xml_id: str
    source_xml_id: str
    target_xml_id: str
    is_named: bool


class BpmnAutoLayout:
    """Computes layout positions and generates BPMN DI elements for a process.

    Supports both flat processes (no pools/lanes) and processes with
    pool and lane structures. Uses a BFS-based layered layout algorithm
    with left-to-right flow direction.
    """

    def generate_diagram(
        self,
        root: ET.Element,
        process_id: str,
        pool_info: PoolLayoutInfo | None = None,
        lane_infos: list[LaneLayoutInfo] | None = None,
    ) -> None:
        """Add a BPMNDiagram element with auto-layout to the definitions root.

        Args:
            root: The <bpmn:definitions> root element.
            process_id: The id attribute of the <bpmn:process> element.
            pool_info: Pool information if the process has a pool.
            lane_infos: Lane information if the process has lanes.
        """
        process_elem: ET.Element | None = root.find(f"{{{BPMN_NS}}}process")
        if process_elem is None:
            return

        parsed: ParsedProcess = self._parse_process(process_elem)

        if not parsed.elements:
            return

        positions: dict[str, tuple[float, float]]
        lane_bounds: list[tuple[float, float, float, float]] | None
        pool_bounds: tuple[float, float, float, float] | None
        positions, lane_bounds, pool_bounds = self._layout_block(
            parsed, lane_infos, pool_info is not None,
        )

        self._build_diagram_xml(
            root, process_id, parsed, positions,
            pool_info, lane_infos, lane_bounds, pool_bounds,
        )

    def _parse_process(self, process_elem: ET.Element) -> ParsedProcess:
        """Read layout-relevant information from a <bpmn:process> element.

        Args:
            process_elem: The <bpmn:process> element to read.

        Returns:
            The parsed shapes, sequence flows, boundary attachments and associations.
        """
        elements: dict[str, dict[str, str | int]] = {}
        flows: list[dict[str, str]] = []
        attachments: dict[str, str] = {}
        associations: list[dict[str, str]] = []
        annotation_ids: set[str] = set()
        data_associations: list[dict[str, str]] = []
        data_ids: set[str] = set()

        for child in process_elem:
            tag: str = child.tag.replace(f"{{{BPMN_NS}}}", "")
            elem_id: str | None = child.get("id")
            if elem_id is None:
                continue

            # An association is a connection, not a shape: it needs an edge, and
            # without one bpmn.io drops it silently on import.
            if tag == "association":
                assoc_src: str | None = child.get("sourceRef")
                assoc_tgt: str | None = child.get("targetRef")
                if assoc_src is not None and assoc_tgt is not None:
                    associations.append({
                        "id": elem_id, "source": assoc_src, "target": assoc_tgt,
                    })
                continue

            if tag == "boundaryEvent":
                attached_to: str | None = child.get("attachedToRef")
                if attached_to is None:
                    log_and_raise(ValueError(
                        f"Boundary event '{elem_id}' has no attachedToRef; cannot place it"
                    ))
                attachments[elem_id] = str(attached_to)

            if tag == "sequenceFlow":
                src: str | None = child.get("sourceRef")
                tgt: str | None = child.get("targetRef")
                if src is not None and tgt is not None:
                    name_attr: str | None = child.get("name")
                    flow_name: str = name_attr if name_attr is not None else ""
                    flows.append({
                        "id": elem_id, "source": src, "target": tgt, "name": flow_name,
                    })
                continue

            if tag in SKIP_TAGS:
                continue

            data_associations.extend(self._parse_data_associations(child, elem_id))

            w: int
            h: int
            if tag == ANNOTATION_TAG:
                annotation_ids.add(elem_id)
                w, h = self._get_annotation_size(child)
            else:
                if tag in DATA_TAGS:
                    data_ids.add(elem_id)
                w, h = self._get_element_size(tag)
            elements[elem_id] = {"tag": tag, "w": w, "h": h}

        return ParsedProcess(
            elements=elements,
            flows=flows,
            attachments=attachments,
            associations=associations,
            annotation_ids=annotation_ids,
            data_associations=data_associations,
            data_ids=data_ids,
        )

    def _parse_data_associations(
        self, carrier: ET.Element, carrier_id: str,
    ) -> list[dict[str, str]]:
        """Read the data associations an activity or event carries as children.

        Args:
            carrier: The activity or event element.
            carrier_id: Its id attribute.

        Returns:
            One entry per association with id, source and target in reading
            direction (data element -> carrier for an input, the reverse for an output).
        """
        result: list[dict[str, str]] = []
        for child in carrier:
            tag: str = child.tag.replace(f"{{{BPMN_NS}}}", "")
            if tag not in (DATA_INPUT_ASSOCIATION_TAG, DATA_OUTPUT_ASSOCIATION_TAG):
                continue

            # The exporter writes the id of every data association; without one the
            # edge could not reference it, so a missing id is an exporter defect.
            association_id: str | None = child.get("id")
            if association_id is None:
                log_and_raise(ValueError(
                    f"{tag} of '{carrier_id}' has no id; its edge cannot reference it"
                ))

            is_input: bool = tag == DATA_INPUT_ASSOCIATION_TAG
            ref_tag: str = "sourceRef" if is_input else "targetRef"
            ref_elem: ET.Element | None = child.find(f"{{{BPMN_NS}}}{ref_tag}")
            if ref_elem is None or ref_elem.text is None or ref_elem.text.strip() == "":
                log_and_raise(ValueError(
                    f"{tag} '{association_id}' of '{carrier_id}' has no {ref_tag}"
                ))
            data_id: str = ref_elem.text.strip()

            if is_input:
                result.append({"id": str(association_id), "source": data_id, "target": carrier_id})
            else:
                result.append({"id": str(association_id), "source": carrier_id, "target": data_id})

        return result

    def _get_annotation_size(self, annotation_elem: ET.Element) -> tuple[int, int]:
        """Return (width, height) for a text annotation, sized to its text.

        Args:
            annotation_elem: The <bpmn:textAnnotation> element.

        Returns:
            Tuple of (width, height).
        """
        text_elem: ET.Element | None = annotation_elem.find(f"{{{BPMN_NS}}}text")
        text: str = ""
        if text_elem is not None and text_elem.text is not None:
            text = text_elem.text

        lines: int = max(1, ceil(len(text) / ANNOTATION_CHARS_PER_LINE))
        height: int = max(
            ANNOTATION_MIN_H, lines * ANNOTATION_LINE_H + ANNOTATION_PAD_Y
        )
        return (ANNOTATION_W, height)

    def _resolve_artifact_anchors(
        self, parsed: ParsedProcess,
    ) -> dict[str, str]:
        """Map each text annotation and data element to the element it belongs to.

        The artifact then inherits that element's layer and lane. Without an anchor
        it stays unassigned and is placed in the band below the lanes.

        Args:
            parsed: The parsed process.

        Returns:
            Map of artifact id to anchor element id.
        """
        anchors: dict[str, str] = self._resolve_data_anchors(parsed)
        for association in parsed.associations:
            source: str = association["source"]
            target: str = association["target"]

            annotation_id: str
            anchor_id: str
            if source in parsed.annotation_ids and target not in parsed.annotation_ids:
                annotation_id, anchor_id = source, target
            elif target in parsed.annotation_ids and source not in parsed.annotation_ids:
                annotation_id, anchor_id = target, source
            else:
                continue

            # The anchor may live in the collaboration (a message flow, say), in
            # which case this process cannot position the annotation next to it.
            if anchor_id in parsed.elements:
                anchors[annotation_id] = anchor_id

        return anchors

    def _resolve_data_anchors(self, parsed: ParsedProcess) -> dict[str, str]:
        """Map each data element to the first activity or event reading or writing it.

        Args:
            parsed: The parsed process.

        Returns:
            Map of data element id to anchor element id.
        """
        anchors: dict[str, str] = {}
        for data_association in parsed.data_associations:
            source: str = data_association["source"]
            target: str = data_association["target"]

            data_id: str
            anchor_id: str
            if source in parsed.data_ids:
                data_id, anchor_id = source, target
            elif target in parsed.data_ids:
                data_id, anchor_id = target, source
            else:
                continue

            # The first connection decides; a data element shared by several
            # activities sits next to the earliest one in document order.
            if data_id in anchors:
                continue

            # A boundary event is moved onto its host's border after the layout, so
            # its own layer says nothing about where it ends up. The host does.
            if anchor_id in parsed.attachments:
                anchor_id = parsed.attachments[anchor_id]

            if anchor_id in parsed.elements:
                anchors[data_id] = anchor_id

        return anchors

    def _layout_block(
        self,
        parsed: ParsedProcess,
        lane_infos: list[LaneLayoutInfo] | None,
        has_pool: bool,
    ) -> tuple[
        dict[str, tuple[float, float]],
        list[tuple[float, float, float, float]] | None,
        tuple[float, float, float, float] | None,
    ]:
        """Lay out one process, optionally wrapped in a pool with lanes.

        Args:
            parsed: The parsed process.
            lane_infos: Lane definitions, or None if the pool has no lanes.
            has_pool: Whether the process is drawn inside a pool.

        Returns:
            Tuple of (positions, lane_bounds, pool_bounds); the bounds are None
            when no pool or no lanes are present.
        """
        positions: dict[str, tuple[float, float]]
        lane_bounds: list[tuple[float, float, float, float]] | None = None
        pool_bounds: tuple[float, float, float, float] | None = None

        anchors: dict[str, str] = self._resolve_artifact_anchors(parsed)

        if lane_infos is not None and len(lane_infos) > 0:
            positions, lane_bounds, pool_bounds = self._compute_positions_with_lanes(
                parsed, lane_infos, anchors,
            )
        else:
            positions = self._compute_positions_simple(parsed, anchors)
            # A pool without lanes still needs bounds: the plane declares itself as
            # the collaboration, so a participant without BPMNShape renders empty.
            if has_pool:
                positions, pool_bounds = self._fit_pool_around_positions(
                    parsed.elements, positions,
                )

        # After all shifting: a boundary event sits on the border of its activity,
        # not at the layer the flow-based layout would give it.
        if parsed.attachments:
            self._place_boundary_events(parsed.elements, positions, parsed.attachments)

        return positions, lane_bounds, pool_bounds

    def generate_collaboration_diagram(
        self,
        root: ET.Element,
        collaboration_xml_id: str,
        pool_blocks: list[PoolBlock],
        message_flows: list[MessageFlowLayoutInfo],
    ) -> None:
        """Add a BPMNDiagram for a collaboration with vertically stacked pools.

        Each participant is laid out independently and then shifted downwards, so
        that message flow edges can be routed between pools in one coordinate space.

        Args:
            root: The <bpmn:definitions> root element.
            collaboration_xml_id: The id of the <bpmn:collaboration> element.
            pool_blocks: The participants in drawing order, top to bottom.
            message_flows: Message flows to draw between the pools.
        """
        diagram: ET.Element = ET.SubElement(root, f"{{{BPMNDI_NS}}}BPMNDiagram")
        diagram.set("id", f"BPMNDiagram_{collaboration_xml_id}")

        plane: ET.Element = ET.SubElement(diagram, f"{{{BPMNDI_NS}}}BPMNPlane")
        plane.set("id", f"BPMNPlane_{collaboration_xml_id}")
        plane.set("bpmnElement", collaboration_xml_id)

        all_elements: dict[str, dict[str, str | int]] = {}
        all_positions: dict[str, tuple[float, float]] = {}
        participant_bounds: dict[str, tuple[float, float, float, float]] = {}

        y_offset: float = 0.0

        for block in pool_blocks:
            process_elem: ET.Element | None = None
            if block.process_xml_id is not None:
                process_elem = self._find_process(root, block.process_xml_id)

            parsed: ParsedProcess = ParsedProcess({}, [], {})
            if process_elem is not None:
                parsed = self._parse_process(process_elem)
            elements: dict[str, dict[str, str | int]] = parsed.elements

            # A black-box participant, or a process without drawable elements, is
            # still a participant and needs a pool shape of its own.
            if not elements:
                bounds: tuple[float, float, float, float] = (
                    float(POOL_MARGIN_X), POOL_MARGIN_Y + y_offset,
                    float(BLACKBOX_POOL_W), float(MIN_LANE_H),
                )
                participant_bounds[block.participant_xml_id] = bounds
                self._add_horizontal_shape(plane, block.participant_xml_id, bounds)
                y_offset += MIN_LANE_H + POOL_GAP
                continue

            positions: dict[str, tuple[float, float]]
            lane_bounds: list[tuple[float, float, float, float]] | None
            pool_bounds: tuple[float, float, float, float] | None
            positions, lane_bounds, pool_bounds = self._layout_block(
                parsed, block.lane_infos, True,
            )

            if pool_bounds is None:
                log_and_raise(ValueError(
                    f"Participant '{block.participant_xml_id}' has no pool bounds"
                ))

            shifted_positions: dict[str, tuple[float, float]] = {
                eid: (cx, cy + y_offset) for eid, (cx, cy) in positions.items()
            }
            shifted_pool: tuple[float, float, float, float] = (
                pool_bounds[0], pool_bounds[1] + y_offset, pool_bounds[2], pool_bounds[3],
            )

            self._add_horizontal_shape(plane, block.participant_xml_id, shifted_pool)

            if lane_bounds is not None:
                for lane, lane_box in zip(block.lane_infos, lane_bounds):
                    self._add_horizontal_shape(plane, lane.xml_id, (
                        lane_box[0], lane_box[1] + y_offset, lane_box[2], lane_box[3],
                    ))

            self._add_element_shapes(plane, elements, shifted_positions)
            self._add_edges(plane, elements, shifted_positions, parsed.flows)
            self._add_association_edges(
                plane, elements, shifted_positions, parsed.associations,
            )
            self._add_association_edges(
                plane, elements, shifted_positions, parsed.data_associations,
            )

            all_elements.update(elements)
            all_positions.update(shifted_positions)
            participant_bounds[block.participant_xml_id] = shifted_pool

            # Elements that belong to no lane are placed below the pool, so the next
            # pool must clear the actual extent, not just the pool box.
            block_bottom: float = shifted_pool[1] + shifted_pool[3]
            for eid, (_, cy) in shifted_positions.items():
                block_bottom = max(
                    block_bottom, cy + float(int(elements[eid]["h"])) / 2,
                )
            y_offset = block_bottom - POOL_MARGIN_Y + POOL_GAP

        self._add_message_flow_edges(
            plane, message_flows, all_elements, all_positions, participant_bounds,
        )

    def _find_process(self, root: ET.Element, process_xml_id: str) -> ET.Element:
        """Find a <bpmn:process> element by its id attribute.

        Args:
            root: The <bpmn:definitions> root element.
            process_xml_id: The id to look for.

        Returns:
            The matching process element.
        """
        for process_elem in root.findall(f"{{{BPMN_NS}}}process"):
            if process_elem.get("id") == process_xml_id:
                return process_elem
        log_and_raise(ValueError(
            f"No <bpmn:process> with id '{process_xml_id}' in this definitions element"
        ))

    def _add_message_flow_edges(
        self,
        plane: ET.Element,
        message_flows: list[MessageFlowLayoutInfo],
        all_elements: dict[str, dict[str, str | int]],
        all_positions: dict[str, tuple[float, float]],
        participant_bounds: dict[str, tuple[float, float, float, float]],
    ) -> None:
        """Add BPMNEdge elements for message flows between pools.

        Message flows run vertically between stacked pools, so they are routed with
        a Z-shape: out of one pool, across, into the other.

        Args:
            plane: The BPMNPlane to add the edges to.
            message_flows: The message flows to draw.
            all_elements: Element info across all pools.
            all_positions: Element positions across all pools.
            participant_bounds: Pool bounds per participant id.
        """
        for message_flow in message_flows:
            sx: float
            sy: float
            sw: float
            sh: float
            sx, sy, sw, sh = self._resolve_anchor(
                message_flow.source_xml_id, all_elements, all_positions, participant_bounds,
            )
            tx: float
            ty: float
            tw: float
            th: float
            tx, ty, tw, th = self._resolve_anchor(
                message_flow.target_xml_id, all_elements, all_positions, participant_bounds,
            )

            edge: ET.Element = ET.SubElement(plane, f"{{{BPMNDI_NS}}}BPMNEdge")
            edge.set("id", f"{message_flow.xml_id}_di")
            edge.set("bpmnElement", message_flow.xml_id)

            if ty >= sy:
                y1: float = sy + sh / 2
                y2: float = ty - th / 2
            else:
                y1 = sy - sh / 2
                y2 = ty + th / 2
            mid_y: float = (y1 + y2) / 2

            self._add_waypoint(edge, sx, y1)
            if abs(tx - sx) > 1:
                self._add_waypoint(edge, sx, mid_y)
                self._add_waypoint(edge, tx, mid_y)
            self._add_waypoint(edge, tx, y2)

            if message_flow.is_named:
                self._add_edge_label(edge, ((sx + tx) / 2, mid_y))

    def _resolve_anchor(
        self,
        xml_id: str,
        all_elements: dict[str, dict[str, str | int]],
        all_positions: dict[str, tuple[float, float]],
        participant_bounds: dict[str, tuple[float, float, float, float]],
    ) -> tuple[float, float, float, float]:
        """Resolve a message flow endpoint to (cx, cy, w, h).

        An endpoint is either a flow node inside a pool or a participant itself,
        the latter being how a message to a black-box pool is modelled.

        Args:
            xml_id: The endpoint's XML id.
            all_elements: Element info across all pools.
            all_positions: Element positions across all pools.
            participant_bounds: Pool bounds per participant id.

        Returns:
            Tuple of (center x, center y, width, height).
        """
        if xml_id in all_positions:
            cx: float
            cy: float
            cx, cy = all_positions[xml_id]
            return (
                cx, cy,
                float(int(all_elements[xml_id]["w"])),
                float(int(all_elements[xml_id]["h"])),
            )

        if xml_id in participant_bounds:
            x: float
            y: float
            w: float
            h: float
            x, y, w, h = participant_bounds[xml_id]
            return (x + w / 2, y + h / 2, w, h)

        log_and_raise(ValueError(
            f"Message flow endpoint '{xml_id}' is neither a positioned element nor "
            f"a participant of this collaboration"
        ))

    def _get_element_size(self, tag: str) -> tuple[int, int]:
        """Return (width, height) for a BPMN element based on its XML tag."""
        if tag in EVENT_TAGS:
            return (EVENT_SIZE, EVENT_SIZE)
        if tag in GATEWAY_TAGS:
            return (GATEWAY_SIZE, GATEWAY_SIZE)
        if tag == DATA_OBJECT_TAG:
            return (DATA_OBJECT_W, DATA_OBJECT_H)
        if tag == DATA_STORE_TAG:
            return (DATA_STORE_SIZE, DATA_STORE_SIZE)
        return (TASK_W, TASK_H)

    def _assign_layers(
        self,
        elements: dict[str, dict[str, str | int]],
        flows: list[dict[str, str]],
        anchors: dict[str, str],
    ) -> dict[str, int]:
        """Assign BFS layer indices to elements.

        Uses BFS from start nodes (startEvent or elements with no predecessors).
        Detects back-edges for cycle awareness.

        Args:
            elements: Map of element_id to element info dict.
            flows: List of flow dicts with source/target.
            anchors: Map of annotation id to the element it annotates.

        Returns:
            Map of element_id to layer index.
        """
        successors: dict[str, list[str]] = defaultdict(list)
        predecessors: dict[str, list[str]] = defaultdict(list)
        for f in flows:
            src: str = f["source"]
            tgt: str = f["target"]
            if src in elements and tgt in elements:
                successors[src].append(tgt)
                predecessors[tgt].append(src)

        start_nodes: list[str] = [
            eid for eid, el in elements.items()
            if el["tag"] == "startEvent"
            or (not predecessors[eid] and el["tag"] != "endEvent")
        ]
        if not start_nodes:
            start_nodes = [next(iter(elements))]

        layers: dict[str, int] = {}
        visited: set[str] = set()
        queue: deque[str] = deque()

        for s in start_nodes:
            layers[s] = 0
            visited.add(s)
            queue.append(s)

        while queue:
            node: str = queue.popleft()
            for succ in successors[node]:
                if succ not in visited:
                    layers[succ] = layers[node] + 1
                    visited.add(succ)
                    queue.append(succ)

        max_layer: int = max(layers.values(), default=0)
        for eid in elements:
            if eid not in layers:
                max_layer += 1
                layers[eid] = max_layer

        # An annotation or data element carries no sequence flow and would otherwise
        # be treated as a start node on layer 0. It belongs into the column of the
        # element it is connected to.
        for artifact_id, anchor_id in anchors.items():
            if artifact_id in layers and anchor_id in layers:
                layers[artifact_id] = layers[anchor_id]

        return layers

    def _compute_positions_simple(
        self,
        parsed: ParsedProcess,
        anchors: dict[str, str],
    ) -> dict[str, tuple[float, float]]:
        """Compute center positions for a flat process (no lanes).

        Args:
            parsed: The parsed process.
            anchors: Map of annotation id to the element it annotates.

        Returns:
            Map of element_id to (cx, cy) center position.
        """
        layers: dict[str, int] = self._assign_layers(
            parsed.elements, parsed.flows, anchors,
        )

        layer_groups: dict[int, list[str]] = defaultdict(list)
        for eid, layer in layers.items():
            layer_groups[layer].append(eid)

        positions: dict[str, tuple[float, float]] = {}
        for layer_idx in sorted(layer_groups.keys()):
            group: list[str] = layer_groups[layer_idx]
            cx: float = SIMPLE_START_X + layer_idx * H_SPACING
            heights: list[float] = [
                float(int(parsed.elements[eid]["h"])) for eid in group
            ]
            total: float = sum(heights) + MIN_ELEMENT_GAP_Y * (len(group) - 1)
            top: float = SIMPLE_CENTER_Y - total / 2
            for eid, height in zip(group, heights):
                positions[eid] = (cx, top + height / 2)
                top += height + MIN_ELEMENT_GAP_Y

        return positions

    def _place_boundary_events(
        self,
        elements: dict[str, dict[str, str | int]],
        positions: dict[str, tuple[float, float]],
        attachments: dict[str, str],
    ) -> None:
        """Move boundary events onto the bottom border of their host activity.

        Modifies positions in place. Boundary events have no incoming sequence flow,
        so the layered layout would otherwise treat them as start nodes.

        Args:
            elements: Map of element_id to element info.
            positions: Map of element_id to (cx, cy); updated in place.
            attachments: Map of boundary event id to host activity id.
        """
        for event_id, host_id in attachments.items():
            if host_id not in positions:
                log_and_raise(ValueError(
                    f"Boundary event '{event_id}' is attached to '{host_id}', "
                    f"which has no position in this diagram"
                ))

            host_cx: float
            host_cy: float
            host_cx, host_cy = positions[host_id]
            host_w: float = float(int(elements[host_id]["w"]))
            host_h: float = float(int(elements[host_id]["h"]))

            # Offset right of centre so several boundary events stay distinguishable
            # and the shape straddles the lower edge like bpmn.io draws it.
            positions[event_id] = (host_cx + host_w / 4, host_cy + host_h / 2)

    def _fit_pool_around_positions(
        self,
        elements: dict[str, dict[str, str | int]],
        positions: dict[str, tuple[float, float]],
    ) -> tuple[dict[str, tuple[float, float]], tuple[float, float, float, float]]:
        """Wrap a pool around a lane-less layout and normalise to the pool margins.

        Shifts the whole layout so the pool's top-left corner sits at
        (POOL_MARGIN_X, POOL_MARGIN_Y), matching the lane-based layout instead of
        producing negative coordinates.

        Callers guarantee a non-empty element set, so positions is non-empty too:
        every element receives a layer and every layer member receives a position.

        Args:
            elements: Map of element_id to element info.
            positions: Map of element_id to (cx, cy) center position.

        Returns:
            Tuple of (shifted positions, pool bounds as (x, y, w, h)).
        """
        min_x: float = min(cx - float(int(elements[eid]["w"])) / 2
                           for eid, (cx, _) in positions.items())
        max_x: float = max(cx + float(int(elements[eid]["w"])) / 2
                           for eid, (cx, _) in positions.items())
        min_y: float = min(cy - float(int(elements[eid]["h"])) / 2
                           for eid, (_, cy) in positions.items())
        max_y: float = max(cy + float(int(elements[eid]["h"])) / 2
                           for eid, (_, cy) in positions.items())

        pool_w: float = (max_x - min_x) + POOL_HEADER_W + 2 * ELEMENT_PAD_X
        pool_h: float = max((max_y - min_y) + 2 * LANE_PAD_Y, float(MIN_LANE_H))

        # Offset that moves the derived pool origin onto the standard margins
        dx: float = POOL_MARGIN_X - (min_x - POOL_HEADER_W - ELEMENT_PAD_X)
        dy: float = POOL_MARGIN_Y - (min_y - LANE_PAD_Y)
        shifted: dict[str, tuple[float, float]] = {
            eid: (cx + dx, cy + dy) for eid, (cx, cy) in positions.items()
        }

        return shifted, (float(POOL_MARGIN_X), float(POOL_MARGIN_Y), pool_w, pool_h)

    def _compute_positions_with_lanes(
        self,
        parsed: ParsedProcess,
        lane_infos: list[LaneLayoutInfo],
        anchors: dict[str, str],
    ) -> tuple[
        dict[str, tuple[float, float]],
        list[tuple[float, float, float, float]],
        tuple[float, float, float, float],
    ]:
        """Compute positions with lane-aware layout.

        Elements are positioned within their assigned lane's vertical band.
        Pool and lane bounds are computed for diagram shapes.

        Args:
            parsed: The parsed process.
            lane_infos: Lane definitions with element assignments.
            anchors: Map of annotation id to the element it annotates.

        Returns:
            Tuple of (positions, lane_bounds, pool_bounds) where:
            - positions: element_id -> (cx, cy)
            - lane_bounds: list of (x, y, w, h) for each lane
            - pool_bounds: (x, y, w, h) for the pool
        """
        elements: dict[str, dict[str, str | int]] = parsed.elements
        layers: dict[str, int] = self._assign_layers(elements, parsed.flows, anchors)
        max_layer: int = max(layers.values(), default=0)

        # Build per-lane element sets (intersect with actual elements)
        lane_element_sets: list[set[str]] = []
        for lane in lane_infos:
            lane_element_sets.append(set(lane.element_xml_ids) & set(elements.keys()))

        # A text annotation or data element is not a flow node, so <bpmn:flowNodeRef>
        # must not list it and lane.element_xml_ids never will. It still belongs into
        # the lane of the element it is connected to.
        for artifact_id, anchor_id in anchors.items():
            if artifact_id not in elements:
                continue
            for lane_elems in lane_element_sets:
                if anchor_id in lane_elems:
                    lane_elems.add(artifact_id)
                    break

        all_assigned: set[str] = set()
        for lane_elems in lane_element_sets:
            all_assigned |= lane_elems
        unassigned: set[str] = set(elements.keys()) - all_assigned

        lane_heights: list[float] = [
            self._band_height(lane_elems, layers, elements)
            for lane_elems in lane_element_sets
        ]

        # Elements the lanes do not claim still belong to this process and therefore
        # inside this pool. They get an unnamed band below the lanes; placing them
        # outside would put flow nodes of one participant beyond its own pool.
        unassigned_band_h: float = 0.0
        if unassigned:
            unassigned_band_h = self._band_height(unassigned, layers, elements)

        # Pool and lane geometry
        element_area_w: float = (max_layer + 1) * H_SPACING + ELEMENT_PAD_X * 2
        pool_w: float = POOL_HEADER_W + LANE_HEADER_W + element_area_w
        pool_h: float = sum(lane_heights) + unassigned_band_h
        pool_x: float = float(POOL_MARGIN_X)
        pool_y: float = float(POOL_MARGIN_Y)

        lane_bounds: list[tuple[float, float, float, float]] = []
        current_y: float = pool_y
        for lane_height in lane_heights:
            lane_bounds.append((
                pool_x + POOL_HEADER_W, current_y, pool_w - POOL_HEADER_W, lane_height,
            ))
            current_y += lane_height

        pool_bounds: tuple[float, float, float, float] = (pool_x, pool_y, pool_w, pool_h)

        # Position elements within their lanes
        elem_start_x: float = pool_x + POOL_HEADER_W + LANE_HEADER_W + ELEMENT_PAD_X

        positions: dict[str, tuple[float, float]] = {}
        for lane_idx, lane_elems in enumerate(lane_element_sets):
            _, lane_y, _, lane_height = lane_bounds[lane_idx]
            self._place_in_band(
                lane_elems, layers, positions, elements,
                elem_start_x, lane_y, lane_height,
            )

        if unassigned:
            self._place_in_band(
                unassigned, layers, positions, elements, elem_start_x,
                pool_y + sum(lane_heights), unassigned_band_h,
            )

        return positions, lane_bounds, pool_bounds

    def _band_height(
        self,
        element_ids: set[str],
        layers: dict[str, int],
        elements: dict[str, dict[str, str | int]],
    ) -> float:
        """Return the height a horizontal band needs for the given elements.

        Reserves the actual height of every shape, so a tall text annotation widens
        its lane instead of overlapping its neighbours.

        Args:
            element_ids: Elements to fit into the band.
            layers: Map of element_id to layer index.
            elements: Map of element_id to element info.

        Returns:
            The band height, never below MIN_LANE_H.
        """
        if not element_ids:
            return float(MIN_LANE_H)

        # V_SPACING per element rather than the minimum gap: the extra slack is what
        # keeps a lane from looking cramped, and matches the previous geometry.
        layer_extent: dict[int, float] = defaultdict(float)
        for element_id in element_ids:
            layer_extent[layers[element_id]] += (
                float(int(elements[element_id]["h"])) + V_SPACING
            )

        needed: float = max(layer_extent.values()) - V_SPACING + 2 * LANE_PAD_Y
        return max(float(MIN_LANE_H), needed)

    def _place_in_band(
        self,
        element_ids: set[str],
        layers: dict[str, int],
        positions: dict[str, tuple[float, float]],
        elements: dict[str, dict[str, str | int]],
        start_x: float,
        band_y: float,
        band_h: float,
    ) -> None:
        """Position elements inside one horizontal band, by layer. Updates positions.

        Stacks the elements of a layer by their actual height, so shapes of different
        size keep a constant gap instead of overlapping.

        Args:
            element_ids: Elements to place.
            layers: Map of element_id to layer index.
            positions: Map of element_id to (cx, cy); updated in place.
            elements: Map of element_id to element info.
            start_x: Center x of layer 0.
            band_y: Top edge of the band.
            band_h: Height of the band.
        """
        layer_groups: dict[int, list[str]] = defaultdict(list)
        for element_id in element_ids:
            layer_groups[layers[element_id]].append(element_id)

        band_cy: float = band_y + band_h / 2
        available: float = band_h - 2 * LANE_PAD_Y

        for layer_idx, group in layer_groups.items():
            cx: float = start_x + layer_idx * H_SPACING
            # Sorted so the output does not depend on set iteration order
            ordered: list[str] = sorted(group)
            heights: list[float] = [
                float(int(elements[element_id]["h"])) for element_id in ordered
            ]
            gaps: int = len(ordered) - 1

            gap: float = float(MIN_ELEMENT_GAP_Y)
            if gaps > 0 and sum(heights) + gap * gaps > available:
                gap = max(0.0, (available - sum(heights)) / gaps)

            top: float = band_cy - (sum(heights) + gap * gaps) / 2
            for element_id, height in zip(ordered, heights):
                positions[element_id] = (cx, top + height / 2)
                top += height + gap

    def _build_diagram_xml(
        self,
        root: ET.Element,
        process_id: str,
        parsed: ParsedProcess,
        positions: dict[str, tuple[float, float]],
        pool_info: PoolLayoutInfo | None,
        lane_infos: list[LaneLayoutInfo] | None,
        lane_bounds: list[tuple[float, float, float, float]] | None,
        pool_bounds: tuple[float, float, float, float] | None,
    ) -> None:
        """Build the BPMNDiagram XML subtree and append it to root.

        Generates pool/lane shapes, element shapes with labels and markers,
        and edges with waypoints and labels.
        """
        diagram: ET.Element = ET.SubElement(root, f"{{{BPMNDI_NS}}}BPMNDiagram")
        diagram.set("id", f"BPMNDiagram_{process_id}")

        plane: ET.Element = ET.SubElement(diagram, f"{{{BPMNDI_NS}}}BPMNPlane")
        plane.set("id", f"BPMNPlane_{process_id}")

        if pool_info is not None:
            plane.set("bpmnElement", "Collaboration_1")
        else:
            plane.set("bpmnElement", process_id)

        # Pool shape
        if pool_info is not None and pool_bounds is not None:
            self._add_horizontal_shape(plane, pool_info.xml_id, pool_bounds)

        # Lane shapes
        if lane_infos is not None and lane_bounds is not None:
            for lane, bounds in zip(lane_infos, lane_bounds):
                self._add_horizontal_shape(plane, lane.xml_id, bounds)

        # Element shapes
        self._add_element_shapes(plane, parsed.elements, positions)

        # Edges
        self._add_edges(plane, parsed.elements, positions, parsed.flows)
        self._add_association_edges(
            plane, parsed.elements, positions, parsed.associations,
        )
        self._add_association_edges(
            plane, parsed.elements, positions, parsed.data_associations,
        )

    def _add_horizontal_shape(
        self,
        plane: ET.Element,
        xml_id: str,
        bounds_tuple: tuple[float, float, float, float],
    ) -> None:
        """Add a horizontal BPMNShape (pool or lane) to the diagram plane."""
        x: float
        y: float
        w: float
        h: float
        x, y, w, h = bounds_tuple

        shape: ET.Element = ET.SubElement(plane, f"{{{BPMNDI_NS}}}BPMNShape")
        shape.set("id", f"{xml_id}_di")
        shape.set("bpmnElement", xml_id)
        shape.set("isHorizontal", "true")

        bounds: ET.Element = ET.SubElement(shape, f"{{{DC_NS}}}Bounds")
        bounds.set("x", f"{x:.0f}")
        bounds.set("y", f"{y:.0f}")
        bounds.set("width", f"{w:.0f}")
        bounds.set("height", f"{h:.0f}")

    def _add_element_shapes(
        self,
        plane: ET.Element,
        elements: dict[str, dict[str, str | int]],
        positions: dict[str, tuple[float, float]],
    ) -> None:
        """Add BPMNShape elements for all positioned process elements."""
        for eid, el in elements.items():
            if eid not in positions:
                continue

            cx: float
            cy: float
            cx, cy = positions[eid]
            w: int = int(el["w"])
            h: int = int(el["h"])
            x: float = cx - w / 2
            y: float = cy - h / 2
            tag: str = str(el["tag"])

            shape: ET.Element = ET.SubElement(plane, f"{{{BPMNDI_NS}}}BPMNShape")
            shape.set("id", f"{eid}_di")
            shape.set("bpmnElement", eid)

            if tag in GATEWAY_TAGS:
                shape.set("isMarkerVisible", "true")

            bounds: ET.Element = ET.SubElement(shape, f"{{{DC_NS}}}Bounds")
            bounds.set("x", f"{x:.0f}")
            bounds.set("y", f"{y:.0f}")
            bounds.set("width", str(w))
            bounds.set("height", str(h))

            # Label below shape for events, gateways and data elements (task labels
            # are inside)
            if tag in EVENT_TAGS or tag in GATEWAY_TAGS or tag in DATA_TAGS:
                label: ET.Element = ET.SubElement(shape, f"{{{BPMNDI_NS}}}BPMNLabel")
                label_x: float = (x - 10) if w < 40 else x
                label_w: int = 80 if w < 40 else w
                label_bounds: ET.Element = ET.SubElement(label, f"{{{DC_NS}}}Bounds")
                label_bounds.set("x", f"{label_x:.0f}")
                label_bounds.set("y", f"{y + h + 5:.0f}")
                label_bounds.set("width", str(label_w))
                label_bounds.set("height", "27")

    def _add_edges(
        self,
        plane: ET.Element,
        elements: dict[str, dict[str, str | int]],
        positions: dict[str, tuple[float, float]],
        flows: list[dict[str, str]],
    ) -> None:
        """Add BPMNEdge elements with routed waypoints and optional labels."""
        for flow in flows:
            src: str = flow["source"]
            tgt: str = flow["target"]
            if src not in positions or tgt not in positions:
                continue

            sx: float
            sy: float
            sx, sy = positions[src]
            tx: float
            ty: float
            tx, ty = positions[tgt]
            sw: int = int(elements[src]["w"])
            sh: int = int(elements[src]["h"])
            tw: int = int(elements[tgt]["w"])
            th: int = int(elements[tgt]["h"])

            edge: ET.Element = ET.SubElement(plane, f"{{{BPMNDI_NS}}}BPMNEdge")
            edge.set("id", f"{flow['id']}_di")
            edge.set("bpmnElement", flow["id"])

            label_pos: tuple[float, float]
            if tx < sx - 20:
                label_pos = self._route_back_edge(edge, sx, sy, sw, sh, tx, ty, tw, th)
            elif abs(ty - sy) > VERTICAL_OFFSET_THRESHOLD:
                label_pos = self._route_offset_edge(edge, sx, sy, sw, sh, tx, ty, tw, th)
            else:
                label_pos = self._route_forward_edge(edge, sx, sy, sw, sh, tx, ty, tw, th)

            # Edge label for named flows
            flow_name: str = flow["name"]
            if flow_name:
                self._add_edge_label(edge, label_pos)

    def _add_association_edges(
        self,
        plane: ET.Element,
        elements: dict[str, dict[str, str | int]],
        positions: dict[str, tuple[float, float]],
        associations: list[dict[str, str]],
    ) -> None:
        """Add BPMNEdge elements for associations and data associations.

        Without an edge bpmn.io does not draw the connection at all, leaving the
        text annotation or data element floating unconnected. Waypoints run from
        source to target, so a data association's arrow points in reading direction.

        Args:
            plane: The BPMNPlane to add the edges to.
            elements: Map of element_id to element info.
            positions: Map of element_id to (cx, cy).
            associations: The associations to draw.
        """
        for association in associations:
            source: str = association["source"]
            target: str = association["target"]

            # An endpoint outside this process - a message flow of the collaboration,
            # say - has no position here, so the edge cannot be routed. The model is
            # valid BPMN, so this must not abort the export, but the association will
            # be missing from the diagram and that has to be visible. Logged at error
            # level because the export runs with logging.ERROR by default.
            if source not in positions or target not in positions:
                log_msg(
                    f"Association '{association['id']}' connects '{source}' and "
                    f"'{target}'; at least one endpoint is not positioned in this "
                    f"process, so the association is not drawn",
                    is_error=True,
                )
                continue

            sx: float
            sy: float
            tx: float
            ty: float
            sx, sy = positions[source]
            tx, ty = positions[target]

            edge: ET.Element = ET.SubElement(plane, f"{{{BPMNDI_NS}}}BPMNEdge")
            edge.set("id", f"{association['id']}_di")
            edge.set("bpmnElement", association["id"])

            # A straight line between the two borders: an association is short and
            # needs no routing, unlike a sequence flow crossing the diagram.
            start: tuple[float, float] = self._border_point(
                sx, sy, float(int(elements[source]["w"])),
                float(int(elements[source]["h"])), tx, ty,
            )
            end: tuple[float, float] = self._border_point(
                tx, ty, float(int(elements[target]["w"])),
                float(int(elements[target]["h"])), sx, sy,
            )
            self._add_waypoint(edge, start[0], start[1])
            self._add_waypoint(edge, end[0], end[1])

    def _border_point(
        self, cx: float, cy: float, w: float, h: float, tx: float, ty: float,
    ) -> tuple[float, float]:
        """Return where the line from (cx, cy) towards (tx, ty) leaves the box.

        Args:
            cx: Box center x.
            cy: Box center y.
            w: Box width.
            h: Box height.
            tx: Target x the line points at.
            ty: Target y the line points at.

        Returns:
            The intersection point on the box border.
        """
        dx: float = tx - cx
        dy: float = ty - cy
        if dx == 0.0 and dy == 0.0:
            return (cx, cy)

        # Scale the direction vector until it hits the nearer of the two box edges
        scales: list[float] = []
        if dx != 0.0:
            scales.append((w / 2) / abs(dx))
        if dy != 0.0:
            scales.append((h / 2) / abs(dy))
        scale: float = min(scales)

        return (cx + dx * scale, cy + dy * scale)

    def _add_waypoint(self, edge: ET.Element, x: float, y: float) -> None:
        """Add a di:waypoint to an edge element."""
        wp: ET.Element = ET.SubElement(edge, f"{{{DI_NS}}}waypoint")
        wp.set("x", f"{x:.0f}")
        wp.set("y", f"{y:.0f}")

    def _route_forward_edge(
        self,
        edge: ET.Element,
        sx: float, sy: float, sw: int, _sh: int,
        tx: float, ty: float, tw: int, _th: int,
    ) -> tuple[float, float]:
        """Route a straight left-to-right edge: source right -> target left.

        Returns:
            (label_x, label_y) center position for an optional edge label.
        """
        x1: float = sx + sw / 2
        x2: float = tx - tw / 2
        self._add_waypoint(edge, x1, sy)
        self._add_waypoint(edge, x2, ty)
        return ((x1 + x2) / 2, (sy + ty) / 2 - 10)

    def _route_back_edge(
        self,
        edge: ET.Element,
        sx: float, sy: float, _sw: int, sh: int,
        tx: float, ty: float, _tw: int, th: int,
    ) -> tuple[float, float]:
        """Route a back-edge (loop) below the elements with 4 waypoints.

        Returns:
            (label_x, label_y) center position for an optional edge label.
        """
        route_y: float = max(sy + sh / 2, ty + th / 2) + BACK_EDGE_MARGIN
        self._add_waypoint(edge, sx, sy + sh / 2)
        self._add_waypoint(edge, sx, route_y)
        self._add_waypoint(edge, tx, route_y)
        self._add_waypoint(edge, tx, ty + th / 2)
        # Label centered on the horizontal bottom segment
        return ((sx + tx) / 2, route_y - 10)

    def _route_offset_edge(
        self,
        edge: ET.Element,
        sx: float, sy: float, sw: int, _sh: int,
        tx: float, ty: float, tw: int, _th: int,
    ) -> tuple[float, float]:
        """Route an edge with vertical offset using a Z-shaped 4-waypoint path.

        Returns:
            (label_x, label_y) center position for an optional edge label.
        """
        mid_x: float = (sx + sw / 2 + tx - tw / 2) / 2
        self._add_waypoint(edge, sx + sw / 2, sy)
        self._add_waypoint(edge, mid_x, sy)
        self._add_waypoint(edge, mid_x, ty)
        self._add_waypoint(edge, tx - tw / 2, ty)
        # Label next to the vertical segment
        return (mid_x + 10, (sy + ty) / 2)

    def _add_edge_label(
        self,
        edge: ET.Element,
        label_pos: tuple[float, float],
    ) -> None:
        """Add a BPMNLabel to a named edge at the given position."""
        lx: float
        ly: float
        lx, ly = label_pos
        label: ET.Element = ET.SubElement(edge, f"{{{BPMNDI_NS}}}BPMNLabel")
        label_bounds: ET.Element = ET.SubElement(label, f"{{{DC_NS}}}Bounds")
        label_bounds.set("x", f"{lx - 30:.0f}")
        label_bounds.set("y", f"{ly - 7:.0f}")
        label_bounds.set("width", "60")
        label_bounds.set("height", "14")
