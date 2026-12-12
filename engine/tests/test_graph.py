from tutor_engine.graph import build_graph
from tutor_engine.models import Edge
from tutor_engine.parse_python import parse_python


def test_exact_edge_for_imported_function(tiny_graph):
    assert Edge(source="server.py::serve", target="commands.py::dispatch",
                kind="calls", certainty="exact") in tiny_graph.edges


def test_inferred_edge_for_unique_method(tiny_graph):
    assert Edge(source="commands.py::dispatch", target="store.py::Store.get",
                kind="calls", certainty="inferred") in tiny_graph.edges


def test_ambiguous_method_gives_no_edge():
    a = parse_python("a.py", "class A:\n    def run(self): pass\n")
    b = parse_python("b.py", "class B:\n    def run(self): pass\n")
    c = parse_python("c.py", "def go(x):\n    x.run()\n")
    assert [e for e in build_graph([a, b, c]).edges if e.kind == "calls"] == []
