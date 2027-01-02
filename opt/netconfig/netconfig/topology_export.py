"""NET-11: shared diagram layouts and network-diagram export (draw.io, GraphML).

Layout and evidence are kept apart: a saved layout is only node positions
per view (``topology_layouts``), never links, devices or state. Saved
positions become every user's default positions on the topology page; a
browser's own drag positions still win until "Reset layout". Positions for
nodes no longer drawn are ignored, and new nodes keep the automatic layout.

The export selects nodes and edges with the same rules as the page (only
observed adjacency unless inferred paths are shown; unconnected inventory
hidden unless shown; stale evidence only when included) and uses the same
positions, labels and evidence styling, so the file opens as the diagram
the operator was looking at. It is a picture of saved evidence, not proof
of live connectivity.
"""
import html
import json
import time
import xml.sax.saxutils as sax

VIEWS = {"physical": "Physical (L2)", "l3": "Layer 3", "combined": "Combined"}
MAX_NODES = 2000
LIMIT = 100000.0
NODE_W, NODE_H = 140, 54


# ---------------------------------------------------------------- layouts
def saved_positions(manager, view):
    if view not in VIEWS or getattr(manager.db, "conn", None) is None:
        return {}
    return {r["node"]: (float(r["x"]), float(r["y"])) for r in manager.db.conn.execute(
        "SELECT node, x, y FROM topology_layouts WHERE view=?", (view,))}


def layout_info(manager, view):
    if getattr(manager.db, "conn", None) is None:
        return None
    row = manager.db.conn.execute(
        "SELECT COUNT(*) AS n, MAX(saved_ts) AS ts, MAX(saved_by) AS by FROM topology_layouts WHERE view=?",
        (view,)).fetchone()
    return {"nodes": row["n"], "saved_ts": row["ts"], "saved_by": row["by"]} if row and row["n"] else None


def apply_saved(manager, view, positions, width, height):
    """Overlay saved positions on the automatic ones; grow the canvas to fit."""
    saved = saved_positions(manager, view)
    if not saved:
        return positions, width, height
    out = dict(positions)
    for node in positions:
        if node in saved:
            out[node] = saved[node]
    xs = [x for x, _ in out.values()] or [0]
    ys = [y for _, y in out.values()] or [0]
    return out, max(width, int(max(xs) + 120)), max(height, int(max(ys) + 120))


def save_layout(manager, actor, view, raw, *, now=None):
    now = time.time() if now is None else float(now)
    if view not in VIEWS:
        raise ValueError("Unknown topology view.")
    try:
        data = json.loads(raw) if isinstance(raw, str) else raw
    except ValueError:
        raise ValueError("The layout is not valid JSON.") from None
    if not isinstance(data, dict) or not data or len(data) > MAX_NODES:
        raise ValueError(f"A layout holds 1-{MAX_NODES} node positions.")
    rows = []
    for node, point in data.items():
        if not isinstance(node, str) or not node or len(node) > 300 or not node.isprintable():
            raise ValueError("A layout node name is invalid.")
        try:
            x, y = float(point["x"]), float(point["y"])
        except (KeyError, TypeError, ValueError):
            raise ValueError(f"The position of {node} is invalid.") from None
        if not (-LIMIT <= x <= LIMIT and -LIMIT <= y <= LIMIT):
            raise ValueError(f"The position of {node} is out of range.")
        rows.append((view, node, round(x, 1), round(y, 1), str(actor)[:128], now))
    from .site_snmp_controller import write_transaction
    conn = manager.db.conn
    with write_transaction(conn):
        conn.execute("DELETE FROM topology_layouts WHERE view=?", (view,))
        for row in rows:
            conn.execute("INSERT INTO topology_layouts (view, node, x, y, saved_by, saved_ts) VALUES (?,?,?,?,?,?)", row)
        manager.db.audit(actor, "topology_layout_save", view, json.dumps({"nodes": len(rows)}))
    return len(rows)


def clear_layout(manager, actor, view):
    if view not in VIEWS:
        raise ValueError("Unknown topology view.")
    from .site_snmp_controller import write_transaction
    conn = manager.db.conn
    with write_transaction(conn):
        removed = conn.execute("DELETE FROM topology_layouts WHERE view=?", (view,)).rowcount
        manager.db.audit(actor, "topology_layout_clear", view, json.dumps({"nodes": removed}))
    return removed


# ---------------------------------------------------------------- diagram model
def _flag(q, name):
    return str((q.get(name) or [""])[0]).lower() in {"1", "true", "yes", "on"}


def diagram(manager, view, q):
    """Nodes, edges and positions exactly as the topology page selects them."""
    from .web_ui import _topology_canvas_edges, _topology_edge_label, _topology_layered_positions
    show_inferred, show_unconnected = _flag(q, "show_inferred"), _flag(q, "show_unconnected")
    nodes, edges = [], []
    if view == "physical":
        _, _, graph = manager.physical_topology_context()
        observed = list(graph.get("physical_edges") or [])
        inferred = list(graph.get("reachability_edges") or [])
        canvas = _topology_canvas_edges(observed + (inferred if show_inferred else []))
        connected = {str(v) for e in observed + (inferred if show_inferred else []) for v in (e.get("from"), e.get("to")) if v}
        chosen = [n for n in graph.get("nodes", []) if show_unconnected or str(n.get("device") or "") in connected]
        positions, width, height = _topology_layered_positions(chosen, canvas, "device")
        for n in chosen:
            nodes.append({"id": n["device"], "label": n["device"],
                          "sub": str(n.get("host") or n.get("sys_name") or ""), "kind": "device",
                          "state": str(n.get("state") or "UNKNOWN")})
        for e in canvas:
            kind = "observed" if e.get("evidence_kind") == "OBSERVED" else "inferred"
            edges.append({"from": e.get("from", ""), "to": e.get("to", ""), "label": _topology_edge_label(e),
                          "kind": kind, "protocol": str(e.get("protocol") or "")})
    else:
        combined = view == "combined"
        include_stale = _flag(q, "include_stale")
        show_shared = _flag(q, "show_shared_nexthops")
        graph = (manager.combined_topology_graph(include_stale=include_stale) if combined
                 else manager.l3_topology_graph(include_stale=include_stale))
        all_nodes, all_edges = list(graph.get("nodes", [])), list(graph.get("edges", []))
        shown = [e for e in all_edges if show_inferred or e.get("kind") != "FDB_PATH"]
        drawn = [e for e in shown if e.get("kind") != "DIRECTLY_CONNECTED"] if combined else shown
        canvas = _topology_canvas_edges(drawn, show_shared_nexthops=combined or show_shared)
        candidates = [n for n in all_nodes if n.get("kind") == "DEVICE"] if combined else all_nodes
        evidence = {str(v) for e in shown for v in (e.get("from"), e.get("to")) if v}
        for row in graph.get("unresolved_next_hops", []) + graph.get("ambiguous_next_hops", []):
            if row.get("device"):
                evidence.add("device:" + str(row["device"]))
        for row in graph.get("collection_status", []):
            if (int(row.get("route_count") or 0) or int(row.get("interface_count") or 0)) and row.get("device"):
                evidence.add("device:" + str(row["device"]))
        chosen = candidates if show_unconnected else [n for n in candidates if str(n.get("id") or "") in evidence]
        positions, width, height = _topology_layered_positions(chosen, canvas, "id")
        for n in chosen:
            nodes.append({"id": n["id"], "label": str(n.get("label") or n.get("device") or n["id"]),
                          "sub": str(n.get("vrf") or n.get("host") or n.get("kind") or ""),
                          "kind": str(n.get("kind") or "UNKNOWN").lower(), "state": ""})
        for e in canvas:
            kind = {"PHYSICAL_ADJACENCY": "observed", "DIRECTLY_CONNECTED": "connected",
                    "NEXT_HOP": "routing", "FDB_PATH": "inferred"}.get(str(e.get("kind") or ""), "routing")
            edges.append({"from": e.get("from", ""), "to": e.get("to", ""), "label": _topology_edge_label(e),
                          "kind": kind, "protocol": str(e.get("vrf") or "")})
    positions, width, height = apply_saved(manager, view, positions, width, height)
    ids = {n["id"] for n in nodes}
    edges = [e for e in edges if e["from"] in ids and e["to"] in ids]
    return {"view": view, "nodes": nodes, "edges": edges, "positions": positions, "width": width, "height": height}


# ---------------------------------------------------------------- formats
_STYLE = {
    "device": "rounded=1;whiteSpace=wrap;html=0;fillColor=#dae8fc;strokeColor=#6c8ebf;",
    "subnet": "ellipse;whiteSpace=wrap;html=0;fillColor=#fff2cc;strokeColor=#d6b656;",
}
_EDGE = {
    "observed": "endArrow=none;html=0;strokeWidth=2;strokeColor=#1f6f43;",
    "inferred": "endArrow=none;html=0;dashed=1;strokeColor=#b46504;",
    "connected": "endArrow=none;html=0;strokeColor=#7f6000;",
    "routing": "endArrow=classic;html=0;dashed=1;dashPattern=6 3;strokeColor=#3c78d8;",
}


def drawio(model, *, generated=None):
    generated = time.time() if generated is None else generated
    def q(v):
        return sax.quoteattr(str(v))
    index = {n["id"]: f"n{i}" for i, n in enumerate(model["nodes"], 1)}
    cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']
    stamp = time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(generated))
    caption = (f"NetConfig · {VIEWS[model['view']]} · exported {stamp}\n"
               "Saved evidence; not proof of live connectivity or forwarding.")
    cells.append(f'<mxCell id="caption" value={q(caption)} style="text;html=0;align=left;verticalAlign=top;fontSize=11;'
                 'fontColor=#666666;" vertex="1" parent="1"><mxGeometry x="10" y="-70" width="520" height="40" as="geometry"/></mxCell>')
    for n in model["nodes"]:
        x, y = model["positions"][n["id"]]
        label = n["label"] + (f"\n{n['sub']}" if n["sub"] else "")
        style = _STYLE.get(n["kind"], _STYLE["device"])
        if n.get("state") == "UNKNOWN":
            style += "dashed=1;"
        cells.append(f'<mxCell id="{index[n["id"]]}" value={q(label)} style={q(style)} vertex="1" parent="1">'
                     f'<mxGeometry x="{x - NODE_W / 2:.1f}" y="{y - NODE_H / 2:.1f}" width="{NODE_W}" height="{NODE_H}" '
                     'as="geometry"/></mxCell>')
    for i, e in enumerate(model["edges"], 1):
        cells.append(f'<mxCell id="e{i}" value={q(e["label"])} style={q(_EDGE[e["kind"]] + "fontSize=10;")} edge="1" '
                     f'parent="1" source="{index[e["from"]]}" target="{index[e["to"]]}">'
                     '<mxGeometry relative="1" as="geometry"/></mxCell>')
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<mxfile host="NetConfig" modified={q(time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(generated)))}>'
            f'<diagram name={q(VIEWS[model["view"]])} id={q("netconfig-" + model["view"])}>'
            '<mxGraphModel grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="0" '
            'pageScale="1" math="0" shadow="0"><root>' + "".join(cells) + '</root></mxGraphModel></diagram></mxfile>\n')


def graphml(model):
    def q(v):
        return sax.escape(str(v))
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<graphml xmlns="http://graphml.graphdrawing.org/xmlns" '
           'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
           'xsi:schemaLocation="http://graphml.graphdrawing.org/xmlns http://graphml.graphdrawing.org/xmlns/1.0/graphml.xsd">',
           '<key id="label" for="all" attr.name="label" attr.type="string"/>',
           '<key id="detail" for="node" attr.name="detail" attr.type="string"/>',
           '<key id="kind" for="all" attr.name="kind" attr.type="string"/>',
           '<key id="x" for="node" attr.name="x" attr.type="double"/>',
           '<key id="y" for="node" attr.name="y" attr.type="double"/>',
           '<key id="protocol" for="edge" attr.name="protocol" attr.type="string"/>',
           f'<graph id="{q(model["view"])}" edgedefault="undirected">']
    for n in model["nodes"]:
        x, y = model["positions"][n["id"]]
        out.append(f'<node id={sax.quoteattr(n["id"])}><data key="label">{q(n["label"])}</data>'
                   f'<data key="detail">{q(n["sub"])}</data><data key="kind">{q(n["kind"])}</data>'
                   f'<data key="x">{x:.1f}</data><data key="y">{y:.1f}</data></node>')
    for i, e in enumerate(model["edges"], 1):
        out.append(f'<edge id="e{i}" source={sax.quoteattr(e["from"])} target={sax.quoteattr(e["to"])}>'
                   f'<data key="label">{q(e["label"])}</data><data key="kind">{q(e["kind"])}</data>'
                   f'<data key="protocol">{q(e["protocol"])}</data></edge>')
    out += ['</graph>', '</graphml>', '']
    return "\n".join(out)


def toolbar(handler, view, sess, q):
    """Export links plus shared-layout controls for the topology page."""
    from .web import _can
    params = "&".join(f"{k}=1" for k in ("show_inferred", "show_unconnected", "include_stale", "show_shared_nexthops")
                      if _flag(q, k))
    suffix = ("&" + params) if params else ""
    links = (f'<a class="btn ghost" href="/topology-export?view={view}&amp;format=drawio{html.escape(suffix)}">Export draw.io</a>'
             f'<a class="btn ghost" href="/topology-export?view={view}&amp;format=graphml{html.escape(suffix)}">Export GraphML</a>')
    info = layout_info(handler.manager, view)
    state = (f'<span class="muted">Shared layout: {info["nodes"]} positions saved by {html.escape(info["saved_by"] or "")}.</span>'
             if info else '<span class="muted">No shared layout; automatic positions.</span>')
    forms = ""
    if _can(sess["role"], "manage_devices"):
        csrf = handler._csrf_field()
        back = html.escape("/topology?view=" + view + suffix, quote=True)
        forms = (f'<form method=post action="/topology-layout" id="topology-layout-save" style="display:inline;margin:0">{csrf}'
                 f'<input type=hidden name=view value="{view}"><input type=hidden name=back value="{back}">'
                 '<input type=hidden name=positions value=""><button class="ghost" name=action value=save>Save layout for everyone</button></form>'
                 + (f'<form method=post action="/topology-layout" style="display:inline;margin:0">{csrf}'
                    f'<input type=hidden name=view value="{view}"><input type=hidden name=back value="{back}">'
                    '<button class="ghost" name=action value=clear>Clear shared layout</button></form>' if info else ""))
    script = ('<script>(function(){var f=document.getElementById("topology-layout-save");if(!f)return;'
              'f.addEventListener("submit",function(){var out={};document.querySelectorAll("#topology-canvas .topology-node")'
              '.forEach(function(n){var x=parseFloat(n.dataset.x||n.dataset.defaultX),y=parseFloat(n.dataset.y||n.dataset.defaultY);'
              'if(isFinite(x)&&isFinite(y))out[n.dataset.node]={x:x,y:y};});f.elements.positions.value=JSON.stringify(out);});})();</script>')
    return f'<div class="topology-actions topology-diagram-export">{links}{forms}{state}</div>{script if forms else ""}'


# ---------------------------------------------------------------- web handlers
def web_export(handler, q, sess):
    view = (q.get("view") or ["physical"])[0]
    fmt = (q.get("format") or ["drawio"])[0]
    if view not in VIEWS or fmt not in ("drawio", "graphml"):
        return handler._send(handler._page("Topology", '<div class="err">Unknown view or format.</div>', sess), 400)
    model = diagram(handler.manager, view, q)
    body, ctype, ext = ((drawio(model), "application/vnd.jgraph.mxfile", "drawio") if fmt == "drawio"
                        else (graphml(model), "application/graphml+xml", "graphml"))
    return handler._send(body, 200, ctype + "; charset=utf-8",
                         headers=[("Content-Disposition", f'attachment; filename="netconfig-topology-{view}.{ext}"'),
                                  ("Cache-Control", "no-store")])


def web_layout(handler, form, sess):
    from .web import _can
    if not _can(sess["role"], "manage_devices"):
        return handler._send(handler._page("Topology", '<div class="err">Not permitted.</div>', sess), 403)
    view = (form.get("view") or [""])[0]
    back = (form.get("back") or [""])[0]
    if not back.startswith("/topology?view=") or any(c in back for c in "\r\n"):
        back = "/topology"
    try:
        if (form.get("action") or [""])[0] == "clear":
            clear_layout(handler.manager, sess["username"], view)
        else:
            save_layout(handler.manager, sess["username"], view, (form.get("positions") or [""])[0])
    except ValueError as exc:
        return handler._send(handler._page("Topology", f'<div class="err">{html.escape(str(exc))}</div>', sess), 400)
    return handler._redirect(back)
