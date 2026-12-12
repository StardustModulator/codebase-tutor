import tree_sitter_python
from pydantic import BaseModel
from tree_sitter import Language, Node, Parser

from tutor_engine.models import LineRange, Symbol

_PARSER = Parser(Language(tree_sitter_python.language()))
MODULE_QUALNAME = "<module>"


class RawCall(BaseModel):
    caller: str
    callee_text: str
    line: int


class Import(BaseModel):
    module: str
    names: list[str]
    line: int


class RawBase(BaseModel):
    class_id: str
    base_text: str


class ParsedFile(BaseModel):
    path: str
    symbols: list[Symbol]
    calls: list[RawCall]
    imports: list[Import]
    bases: list[RawBase] = []


class ParseError(Exception):
    pass


def _text(node: Node) -> str:
    return node.text.decode("utf-8")


def _docstring(body: Node | None) -> str | None:
    if body is None or not body.named_children:
        return None
    first = body.named_children[0]
    if first.type == "expression_statement" and first.named_children:
        inner = first.named_children[0]
        if inner.type == "string":
            return _text(inner).strip("\"'").strip()
    return None


def parse_python(path: str, source: str) -> ParsedFile:
    tree = _PARSER.parse(source.encode("utf-8"))
    root = tree.root_node
    if root.has_error:
        raise ParseError(f"{path} does not parse")
    line_count = max(1, len(source.splitlines()))
    module = Symbol(
        kind="module",
        name=path.rsplit("/", 1)[-1].removesuffix(".py"),
        qualname=MODULE_QUALNAME,
        path=path,
        lines=LineRange(start=1, end=line_count),
        docstring=_docstring(root),
    )
    parsed = ParsedFile(path=path, symbols=[module], calls=[], imports=[])

    def visit(node: Node, scope: list[str], owner: Symbol, in_class: bool) -> None:
        outer = node
        if node.type == "decorated_definition":
            node = node.child_by_field_name("definition")
        if node.type in ("function_definition", "class_definition"):
            name = _text(node.child_by_field_name("name"))
            is_class = node.type == "class_definition"
            symbol = Symbol(
                kind="class" if is_class else ("method" if in_class else "function"),
                name=name,
                qualname=".".join(scope + [name]),
                path=path,
                lines=LineRange(start=outer.start_point[0] + 1, end=outer.end_point[0] + 1),
                docstring=_docstring(node.child_by_field_name("body")),
            )
            parsed.symbols.append(symbol)
            if is_class:
                supers = node.child_by_field_name("superclasses")
                for base in supers.named_children if supers else []:
                    if base.type in ("identifier", "attribute"):
                        parsed.bases.append(RawBase(class_id=symbol.id, base_text=_text(base)))
            body = node.child_by_field_name("body")
            for child in node.children:
                if body is not None and child.id == body.id:
                    for statement in body.children:
                        visit(statement, scope + [name], symbol, is_class)
                else:
                    visit(child, scope + [name], symbol, False)
            return
        if node.type == "call":
            parsed.calls.append(
                RawCall(
                    caller=owner.id,
                    callee_text=_text(node.child_by_field_name("function")),
                    line=node.start_point[0] + 1,
                )
            )
        elif node.type == "import_statement":
            for item in node.named_children:
                target = item.child_by_field_name("name") if item.type == "aliased_import" else item
                parsed.imports.append(Import(module=_text(target), names=[], line=node.start_point[0] + 1))
        elif node.type == "import_from_statement":
            module_node = node.child_by_field_name("module_name")
            names = []
            for item in node.children_by_field_name("name"):
                target = item.child_by_field_name("name") if item.type == "aliased_import" else item
                names.append(_text(target))
            parsed.imports.append(
                Import(module=_text(module_node), names=names, line=node.start_point[0] + 1)
            )
        for child in node.children:
            visit(child, scope, owner, False)

    for child in root.children:
        visit(child, [], module, False)
    return parsed
