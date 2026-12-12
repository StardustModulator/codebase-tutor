from builders import valid_plan
from tutor_engine.llm import Ledger
from tutor_engine.models import SkippedFile, Usage
from tutor_engine.render import render_markdown


def test_render_orders_stages_and_shows_toy(tiny_graph, tinyrepo):
    md = render_markdown(valid_plan(), tiny_graph, [], Ledger(5), tinyrepo)
    assert md.index("Stage 0") < md.index("Stage 1") < md.index("Stage 2")
    assert valid_plan().toy.code in md


def test_render_shows_cited_code(tiny_graph, tinyrepo):
    md = render_markdown(valid_plan(), tiny_graph, [], Ledger(5), tinyrepo)
    assert "store.py lines 1-2" in md and "import time" in md


def test_render_lists_skipped_files_and_spend(tiny_graph, tinyrepo):
    ledger = Ledger(5)
    ledger.record(Usage(model="claude-sonnet-5-5", input_tokens=1, output_tokens=1,
                        cache_read_tokens=0, cost_usd=1.25))
    md = render_markdown(valid_plan(), tiny_graph, [SkippedFile(path="x.py", reason="does not parse")],
                         ledger, tinyrepo)
    assert "x.py: does not parse" in md and "1.25 USD" in md
