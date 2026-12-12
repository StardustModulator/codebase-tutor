import pytest

from tutor_engine.parse_python import ParseError, parse_python


def test_parse_extracts_symbols(tinyrepo):
    parsed = parse_python("store.py", (tinyrepo / "store.py").read_text())
    names = {s.qualname for s in parsed.symbols if s.kind != "module"}
    assert names == {"Store", "Store.__init__", "Store.get", "Store.set", "Store.expire"}


def test_parse_records_line_ranges():
    parsed = parse_python("a.py", "def f():\n    return 1\n")
    f = next(s for s in parsed.symbols if s.name == "f")
    assert (f.lines.start, f.lines.end) == (1, 2)


def test_parse_error_raises():
    with pytest.raises(ParseError):
        parse_python("a.py", "def f(:\n")


def test_methods_are_marked_as_methods(tinyrepo):
    parsed = parse_python("store.py", (tinyrepo / "store.py").read_text())
    kinds = {s.qualname: s.kind for s in parsed.symbols}
    assert kinds["Store.get"] == "method" and kinds["Store"] == "class"
