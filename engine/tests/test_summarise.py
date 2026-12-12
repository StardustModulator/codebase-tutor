import pytest

from fakes import FakeLLM
from handlers import budget_out_after, fails_for, good_handler
from tutor_engine.llm import BudgetExceededError, InvalidResponseError
from tutor_engine.models import Citation, FileSummary, LineRange, SkippedFile, SummaryPoint
from tutor_engine.summarise import citation_problems, summarise_file, summarise_repo


def test_citation_problems_flags_bad_line(tiny_files):
    bad = Citation(path="store.py", lines=LineRange(start=900, end=901))
    assert len(citation_problems([bad], tiny_files)) == 1


def test_citation_problems_flags_unknown_path(tiny_files):
    bad = Citation(path="nope.py", lines=LineRange(start=1, end=1))
    assert len(citation_problems([bad], tiny_files)) == 1


def test_citation_problems_accepts_valid(tiny_files):
    good = Citation(path="store.py", lines=LineRange(start=1, end=3))
    assert citation_problems([good], tiny_files) == []


def test_summaries_use_haiku(tiny_snapshot, tiny_parsed, tmp_path):
    llm = FakeLLM(good_handler)
    summarise_repo(llm, tiny_snapshot, tiny_parsed, tmp_path)
    assert {c.model for c in llm.calls} == {"claude-haiku-5-5"}


def test_summary_citing_missing_lines_is_rejected(tiny_snapshot, tiny_parsed, tinyrepo):
    def handler(model, user, schema):
        point = SummaryPoint(text="x", citation=Citation(path="store.py", lines=LineRange(start=500, end=501)))
        return FileSummary(path="store.py", purpose="p", points=[point])

    file = next(f for f in tiny_snapshot.files if f.path == "store.py")
    with pytest.raises(InvalidResponseError):
        summarise_file(FakeLLM(handler), file, (tinyrepo / "store.py").read_text(), [])


def test_prompt_numbers_the_source_lines(tiny_snapshot, tiny_parsed, tmp_path):
    llm = FakeLLM(good_handler)
    summarise_repo(llm, tiny_snapshot, tiny_parsed, tmp_path)
    store_call = next(c for c in llm.calls if "File: store.py" in c.user)
    assert "   4 | class Store:" in store_call.user


def test_second_run_uses_cache(tiny_snapshot, tiny_parsed, tmp_path):
    summarise_repo(FakeLLM(good_handler), tiny_snapshot, tiny_parsed, tmp_path)
    llm = FakeLLM(good_handler)
    summaries, _ = summarise_repo(llm, tiny_snapshot, tiny_parsed, tmp_path)
    assert llm.calls == [] and len(summaries) == 3


def test_failed_file_is_skipped_not_fatal(tiny_snapshot, tiny_parsed, tmp_path):
    llm = FakeLLM(fails_for("server.py"))
    summaries, skipped = summarise_repo(llm, tiny_snapshot, tiny_parsed, tmp_path)
    assert [s.path for s in summaries] == ["commands.py", "store.py"]
    assert skipped == [SkippedFile(path="server.py", reason="summary failed")]


def test_budget_error_keeps_finished_work(tiny_snapshot, tiny_parsed, tmp_path):
    with pytest.raises(BudgetExceededError):
        summarise_repo(FakeLLM(budget_out_after(1)), tiny_snapshot, tiny_parsed, tmp_path)
    assert len(list((tmp_path / "summaries").glob("*.json"))) == 1


def test_changing_the_prompt_bypasses_old_cache(tiny_snapshot, tiny_parsed, tmp_path, monkeypatch):
    from tutor_engine import summarise

    summarise_repo(FakeLLM(good_handler), tiny_snapshot, tiny_parsed, tmp_path)
    monkeypatch.setattr(summarise, "PROMPT", summarise.PROMPT + "\nBe brief.")
    llm = FakeLLM(good_handler)
    summarise_repo(llm, tiny_snapshot, tiny_parsed, tmp_path)
    assert len(llm.calls) == 3
