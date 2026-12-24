from archie.diagram import to_graphviz, to_mermaid
from archie.models import Design


def design(components: list[str], connections: list[tuple[str, str]]) -> Design:
    return Design(
        components=[{"name": name, "responsibility": "x"} for name in components],
        connections=[{"source": s, "target": t, "label": "data"} for s, t in connections],
    )


def test_special_characters_are_escaped():
    d = design(['Exam "Live" Server'], [])
    assert 'label="Exam \\"Live\\" Server"' in to_graphviz(d)
    assert 'c1["Exam #quot;Live#quot; Server"]' in to_mermaid(d)


def test_invalid_connections_are_dropped():
    d = design(["Web UI", "Database"], [("Web UI", "Cache"), ("Database", "Database")])
    assert "->" not in to_graphviz(d)
    assert "-->" not in to_mermaid(d)


def test_duplicate_connections_are_drawn_once():
    d = design(["Web UI", "Database"], [("Web UI", "Database"), ("web ui", "Database ")])
    assert to_graphviz(d).count("c1 -> c2") == 1
    assert to_mermaid(d).count("c1 -->") == 1
