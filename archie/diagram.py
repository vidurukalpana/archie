"""Turns a Design into diagram text: Graphviz for the app, Mermaid for the export.

Both are built from the same cleaned data, so they always show the same diagram.
"""

from archie.models import Design


def _key(name: str) -> str:
    """Matches names that differ only in case or spaces, e.g. 'Exam server '."""
    return " ".join(name.lower().split())


def _clean(design: Design) -> tuple[dict[str, tuple[str, str]], list[tuple[str, str, str]]]:
    """Return {name key: (node id, label)} and drawable (source id, target id, label)."""
    nodes = {}
    for component in design.components:
        key = _key(component.name)
        if key not in nodes:
            nodes[key] = (f"c{len(nodes) + 1}", component.name.strip())

    edges = []
    seen = set()
    for connection in design.connections:
        source, target = _key(connection.source), _key(connection.target)
        if source not in nodes or target not in nodes or source == target:
            continue
        if (source, target) in seen:
            continue
        seen.add((source, target))
        edges.append((nodes[source][0], nodes[target][0], connection.label.strip()))
    return nodes, edges


def _one_line(text: str) -> str:
    return " ".join(text.split())


def to_graphviz(design: Design) -> str:
    def quote(text: str) -> str:
        return '"' + _one_line(text).replace("\\", "\\\\").replace('"', '\\"') + '"'

    nodes, edges = _clean(design)
    lines = [
        "digraph design {",
        "  rankdir=TB;",
        '  node [shape=box, style="rounded,filled", fillcolor="#E9F5ED", color="#B9D3C3", '
        'fontcolor="#15251C", fontname="Arial", margin="0.25,0.15"];',
        '  edge [color="#1B6B43", fontcolor="#56665C", fontname="Arial", fontsize=11];',
    ]
    for node_id, label in nodes.values():
        lines.append(f"  {node_id} [label={quote(label)}];")
    for source, target, label in edges:
        attributes = f" [label={quote(label)}]" if label else ""
        lines.append(f"  {source} -> {target}{attributes};")
    lines.append("}")
    return "\n".join(lines)


def to_mermaid(design: Design) -> str:
    def quote(text: str) -> str:
        return '"' + _one_line(text).replace('"', "#quot;") + '"'

    nodes, edges = _clean(design)
    lines = ["flowchart LR"]
    for node_id, label in nodes.values():
        lines.append(f"    {node_id}[{quote(label)}]")
    for source, target, label in edges:
        arrow = f"-->|{quote(label)}|" if label else "-->"
        lines.append(f"    {source} {arrow} {target}")
    return "\n".join(lines)
