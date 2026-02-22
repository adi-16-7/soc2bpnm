from typing import List, Optional
from .model import Node, SequenceFlow, ProcessModel


def _el_id(prefix: str, n: int) -> str:
    return f"{prefix}_{n}"


def from_steps(steps: List[dict], title: Optional[str] = None) -> ProcessModel:
    nodes: List[Node] = []
    flows: List[SequenceFlow] = []
    nid = 1
    fid = 1
    start = Node(id=_el_id("StartEvent", nid), name=(title or "Process started"), type="startEvent")
    nid += 1
    nodes.append(start)
    last_ids: List[str] = [start.id]
    for s in steps:
        if s["kind"] == "task":
            task = Node(id=_el_id("Task", nid), name=s["text"], type="task")
            nid += 1
            nodes.append(task)
            for src in last_ids:
                flows.append(SequenceFlow(id=_el_id("Flow", fid), source_id=src, target_id=task.id))
                fid += 1
            last_ids = [task.id]
        elif s["kind"] == "decision":
            gw = Node(id=_el_id("ExclusiveGateway", nid), name=s["text"], type="exclusiveGateway")
            nid += 1
            nodes.append(gw)
            for src in last_ids:
                flows.append(SequenceFlow(id=_el_id("Flow", fid), source_id=src, target_id=gw.id))
                fid += 1
            meta = s.get("meta") or {}
            yes_task = Node(id=_el_id("Task", nid), name=meta.get("yes") or "Yes path", type="task")
            nid += 1
            no_task = Node(id=_el_id("Task", nid), name=meta.get("no") or "No path", type="task")
            nid += 1
            nodes.extend([yes_task, no_task])
            flows.append(SequenceFlow(id=_el_id("Flow", fid), source_id=gw.id, target_id=yes_task.id, name="Yes"))
            fid += 1
            flows.append(SequenceFlow(id=_el_id("Flow", fid), source_id=gw.id, target_id=no_task.id, name="No"))
            fid += 1
            last_ids = [yes_task.id, no_task.id]
        else:
            pass
    end = Node(id=_el_id("EndEvent", nid), name=(title or "Process completed"), type="endEvent")
    nid += 1
    nodes.append(end)
    for src in last_ids:
        flows.append(SequenceFlow(id=_el_id("Flow", fid), source_id=src, target_id=end.id))
        fid += 1
    return ProcessModel(nodes=nodes, flows=flows)


def to_bpmn_xml(model: ProcessModel) -> str:
    defs_open = (
        '<bpmn:definitions xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
        'xmlns:bpmn="http://www.omg.org/spec/BPMN/20100524/MODEL" '
        'xmlns:bpmndi="http://www.omg.org/spec/BPMN/20100524/DI" '
        'xmlns:dc="http://www.omg.org/spec/DD/20100524/DC" '
        'xmlns:di="http://www.omg.org/spec/DD/20100524/DI" '
        'id="Definitions_1" targetNamespace="http://example.com/bpmn" >'
    )
    proc_open = '<bpmn:process id="Process_1" isExecutable="false">'
    parts: List[str] = [defs_open, proc_open]
    for n in model.nodes:
        if n.type == "startEvent":
            parts.append(f'<bpmn:startEvent id="{n.id}" name="{_esc(n.name)}" />')
        elif n.type == "endEvent":
            parts.append(f'<bpmn:endEvent id="{n.id}" name="{_esc(n.name)}" />')
        elif n.type == "task":
            parts.append(f'<bpmn:task id="{n.id}" name="{_esc(n.name)}" />')
        elif n.type == "exclusiveGateway":
            parts.append(f'<bpmn:exclusiveGateway id="{n.id}" name="{_esc(n.name)}" />')
    for f in model.flows:
        name_attr = f' name="{_esc(f.name)}"' if f.name else ""
        parts.append(
            f'<bpmn:sequenceFlow id="{f.id}" sourceRef="{f.source_id}" targetRef="{f.target_id}"{name_attr} />'
        )
    parts.append('</bpmn:process>')

    layout = _simple_layout(model)
    parts.append('<bpmndi:BPMNDiagram id="BPMNDiagram_1">')
    parts.append('<bpmndi:BPMNPlane id="BPMNPlane_1" bpmnElement="Process_1">')
    for n in model.nodes:
        x, y, w, h = layout["nodes"][n.id]
        parts.append(
            f'<bpmndi:BPMNShape id="BPMNShape_{n.id}" bpmnElement="{n.id}"><dc:Bounds x="{x}" y="{y}" width="{w}" height="{h}"/></bpmndi:BPMNShape>'
        )
    for f in model.flows:
        wp = layout["edges"][f.id]
        parts.append(f'<bpmndi:BPMNEdge id="BPMNEdge_{f.id}" bpmnElement="{f.id}">')
        for (wx, wy) in wp:
            parts.append(f'<di:waypoint x="{wx}" y="{wy}"/>')
        parts.append('</bpmndi:BPMNEdge>')
    parts.append('</bpmndi:BPMNPlane>')
    parts.append('</bpmndi:BPMNDiagram>')
    parts.append('</bpmn:definitions>')
    return "\n".join(parts)


def _simple_layout(model: ProcessModel):
    preds = {n.id: [] for n in model.nodes}
    succs = {n.id: [] for n in model.nodes}
    for f in model.flows:
        preds[f.target_id].append(f.source_id)
        succs[f.source_id].append(f.target_id)
    # levels by longest path from start
    start_ids = [n.id for n in model.nodes if n.type == "startEvent"]
    level = {nid: 0 for nid in preds.keys()}
    visited = set()
    stack = start_ids[:]
    while stack:
        u = stack.pop(0)
        visited.add(u)
        for v in succs.get(u, []):
            level[v] = max(level.get(v, 0), level.get(u, 0) + 1)
            if v not in visited:
                stack.append(v)
    columns = {}
    for nid, lv in level.items():
        columns.setdefault(lv, []).append(nid)
    # assign positions
    x_spacing = 180
    y_spacing = 120
    sizes = {}
    for n in model.nodes:
        if n.type in ("startEvent", "endEvent"):
            sizes[n.id] = (36, 36)
        elif n.type == "exclusiveGateway":
            sizes[n.id] = (50, 50)
        else:
            sizes[n.id] = (120, 70)
    positions = {}
    for lv in sorted(columns.keys()):
        nodes_in_col = columns[lv]
        nodes_in_col.sort()
        total_height = (len(nodes_in_col) - 1) * y_spacing
        y0 = 100 - total_height / 2
        for i, nid in enumerate(nodes_in_col):
            w, h = sizes[nid]
            x = 100 + lv * x_spacing
            y = y0 + i * y_spacing
            positions[nid] = (x, y, w, h)
    # helpers for docking on shape edges
    def bounds(nid):
        x, y, w, h = positions[nid]
        return x, y, w, h
    def center(nid):
        x, y, w, h = positions[nid]
        return (x + w / 2, y + h / 2)
    def left_point(nid):
        x, y, w, h = positions[nid]
        return (x, y + h / 2)
    def right_point(nid):
        x, y, w, h = positions[nid]
        return (x + w, y + h / 2)
    def top_point(nid):
        x, y, w, h = positions[nid]
        return (x + w / 2, y)
    def bottom_point(nid):
        x, y, w, h = positions[nid]
        return (x + w / 2, y + h)

    # determine level per node for routing direction
    # reuse previous computation
    lvl = {}
    for lv in sorted(columns.keys()):
        for nid in columns[lv]:
            lvl[nid] = lv

    # precompute predecessor order to offset approaching target
    order_in = {nid: preds.get(nid, []) for nid in preds.keys()}

    edges = {}
    for f in model.flows:
        s = f.source_id
        t = f.target_id
        sxr, syr = right_point(s)
        txl, tyl = left_point(t)

        # default approach Y to target center with slight offset for multiple incoming edges
        incoming_list = order_in.get(t, [])
        try:
            idx = incoming_list.index(s)
        except ValueError:
            idx = 0
        m = max(1, len(incoming_list))
        offset = (idx - (m - 1) / 2.0) * 12.0
        target_y = tyl + offset

        # decide routing based on levels
        if lvl.get(t, 0) > lvl.get(s, 0):
            # orthogonal: right from source, turn midway, then into target left
            mid_x = (sxr + txl) / 2.0
            wp = [(sxr, syr), (mid_x, syr), (mid_x, target_y), (txl, target_y)]
        elif lvl.get(t, 0) == lvl.get(s, 0):
            # same column: route around using a small horizontal detour
            detour = max(40.0, (x_spacing / 2.0))
            mid_x = max(sxr, txl) + detour
            wp = [(sxr, syr), (mid_x, syr), (mid_x, target_y), (txl, target_y)]
        else:
            # backward edge: leave from top or bottom depending on relative position
            cx_s = center(s)[1]
            cx_t = center(t)[1]
            if cx_t < cx_s:
                spt = top_point(s)
                detour_y = spt[1] - 40.0
            else:
                spt = bottom_point(s)
                detour_y = spt[1] + 40.0
            mid_x = min(spt[0], txl) - 40.0
            wp = [spt, (spt[0], detour_y), (mid_x, detour_y), (mid_x, target_y), (txl, target_y)]

        edges[f.id] = wp

    return {"nodes": positions, "edges": edges}


def _esc(s: str) -> str:
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )
