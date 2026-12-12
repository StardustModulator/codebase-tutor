from tutor_engine.models import CodeGraph, Edge, Symbol
from tutor_engine.parse_python import MODULE_QUALNAME, ParsedFile


def _module_name(path: str) -> str:
    parts = path.removesuffix(".py").split("/")
    if parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)


def _resolve_module(module: str, importer: str, by_name: dict[str, str]) -> str | None:
    if module.startswith("."):
        level = len(module) - len(module.lstrip("."))
        base = importer.split("/")[:-1]
        base = base[: len(base) - (level - 1)] if level > 1 else base
        module = ".".join(base + [p for p in module.lstrip(".").split(".") if p])
    if module in by_name:
        return by_name[module]
    matches = [path for name, path in by_name.items() if name.endswith("." + module)]
    return matches[0] if len(matches) == 1 else None


def build_graph(parsed: list[ParsedFile]) -> CodeGraph:
    symbols: list[Symbol] = [s for f in parsed for s in f.symbols]
    by_name = {_module_name(f.path): f.path for f in parsed}
    top_level: dict[str, dict[str, str]] = {
        f.path: {s.qualname: s.id for s in f.symbols if "." not in s.qualname and s.kind != "module"}
        for f in parsed
    }
    methods: dict[str, list[str]] = {}
    for s in symbols:
        if s.kind == "method":
            methods.setdefault(s.name, []).append(s.id)

    edges: list[Edge] = []
    seen: set[tuple[str, str, str]] = set()

    def add(source: str, target: str, kind: str, certainty: str) -> None:
        key = (source, target, kind)
        if key not in seen and source != target:
            seen.add(key)
            edges.append(Edge(source=source, target=target, kind=kind, certainty=certainty))

    for f in parsed:
        names = dict(top_level[f.path])
        modules: dict[str, str] = {}
        for imp in f.imports:
            target = _resolve_module(imp.module, f.path, by_name)
            if target is None:
                continue
            add(f"{f.path}::{MODULE_QUALNAME}", f"{target}::{MODULE_QUALNAME}", "imports", "exact")
            if imp.names:
                for name in imp.names:
                    if name in top_level[target]:
                        names[name] = top_level[target][name]
            else:
                modules[imp.module] = target

        def resolve_bare(text: str) -> str | None:
            if "." not in text:
                return names.get(text)
            prefix, _, last = text.rpartition(".")
            if prefix in modules:
                return top_level[modules[prefix]].get(last)
            return None

        for call in f.calls:
            target = resolve_bare(call.callee_text)
            if target is not None:
                add(call.caller, target, "calls", "exact")
            elif "." in call.callee_text:
                candidates = methods.get(call.callee_text.rpartition(".")[2], [])
                if len(candidates) == 1:
                    add(call.caller, candidates[0], "calls", "inferred")
        for base in f.bases:
            target = resolve_bare(base.base_text)
            if target is not None:
                add(base.class_id, target, "inherits", "exact")
    return CodeGraph(symbols=symbols, edges=edges)
