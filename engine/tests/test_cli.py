import json

import git
from typer.testing import CliRunner

from fakes import FakeLLM
from handlers import budget_out_after, good_handler, plans_under
from tutor_engine import cli, fetch
from tutor_engine.cli import app, estimate_usd, run_ingest
from tutor_engine.llm import Ledger
from tutor_engine.models import CoursePlan


def test_ingest_writes_all_outputs(git_tinyrepo, tmp_path):
    course_dir = run_ingest(str(git_tinyrepo), tmp_path, FakeLLM(good_handler), Ledger(5))
    names = {p.name for p in course_dir.iterdir()}
    assert names == {"course.json", "graph.json", "summaries.json", "course.md", "report.json"}
    CoursePlan.model_validate_json((course_dir / "course.json").read_text())


def test_unparseable_file_is_reported(git_repo_with_broken_file, tmp_path):
    course_dir = run_ingest(str(git_repo_with_broken_file), tmp_path, FakeLLM(good_handler), Ledger(5))
    report = json.loads((course_dir / "report.json").read_text())
    assert {"path": "broken.py", "reason": "does not parse"} in report["skipped"]


def test_ingest_subdir_gets_its_own_course_dir(git_nested_repo, tmp_path):
    commit = git.Repo(git_nested_repo).head.commit.hexsha[:8]
    whole = run_ingest(str(git_nested_repo), tmp_path, FakeLLM(plans_under("pkg/core/")), Ledger(5))
    part = run_ingest(
        str(git_nested_repo), tmp_path, FakeLLM(plans_under("pkg/core/")), Ledger(5), subdir="pkg/core"
    )
    assert whole.name == f"nestedrepo-{commit}"
    assert part.name == f"nestedrepo-{commit}-pkg-core"


def test_ingest_subdir_tells_the_planner_its_scope(git_nested_repo, tmp_path):
    def plan_prompt(subdir):
        llm = FakeLLM(plans_under("pkg/core/"))
        run_ingest(str(git_nested_repo), tmp_path, llm, Ledger(5), subdir=subdir)
        return next(c.user for c in llm.calls if c.model == "claude-sonnet-5-5")

    assert "Scope: only the directory pkg/core/" in plan_prompt("pkg/core")
    assert "Scope:" not in plan_prompt(None)


def test_estimate_is_positive(tiny_snapshot):
    assert estimate_usd(tiny_snapshot) > 0


def test_cli_estimate_prints_lines_and_cost(git_tinyrepo, tmp_path):
    result = CliRunner().invoke(app, ["estimate", str(git_tinyrepo), "--out", str(tmp_path)])
    assert result.exit_code == 0 and "3 files" in result.output and "USD" in result.output


def test_cli_estimate_subdir_counts_only_that_directory(git_nested_repo, tmp_path):
    result = CliRunner().invoke(
        app, ["estimate", str(git_nested_repo), "--subdir", "pkg/core", "--out", str(tmp_path)]
    )
    assert result.exit_code == 0 and "3 files" in result.output


def test_cli_missing_subdir_exits_2_and_names_it(git_nested_repo, tmp_path):
    result = CliRunner().invoke(
        app, ["estimate", str(git_nested_repo), "--subdir", "pkg/absent", "--out", str(tmp_path)]
    )
    assert result.exit_code == 2
    assert "Cannot build a course" in result.output and "pkg/absent" in result.output


def test_cli_subdir_without_python_says_which_directory(git_nested_repo, tmp_path):
    result = CliRunner().invoke(
        app, ["estimate", str(git_nested_repo), "--subdir", "docs", "--out", str(tmp_path)]
    )
    assert result.exit_code == 2 and "under docs" in result.output


def test_cli_over_the_line_cap_points_to_subdir(git_tinyrepo, tmp_path, monkeypatch):
    monkeypatch.setattr(fetch, "MAX_SOURCE_LINES", 5)
    result = CliRunner().invoke(app, ["estimate", str(git_tinyrepo), "--out", str(tmp_path)])
    assert result.exit_code == 2 and "--subdir" in result.output


def test_cli_empty_repo_exits_2_and_calls_nothing(git_empty_repo, tmp_path, fake_llm_patch):
    result = CliRunner().invoke(app, ["ingest", str(git_empty_repo), "--out", str(tmp_path)])
    assert result.exit_code == 2 and fake_llm_patch.calls == []


def test_cli_ingest_subdir_summarises_only_that_directory(git_nested_repo, tmp_path, monkeypatch):
    llm = FakeLLM(plans_under("pkg/core/"))
    monkeypatch.setattr(cli, "make_llm", lambda m: (llm, Ledger(m)))
    result = CliRunner().invoke(
        app, ["ingest", str(git_nested_repo), "--subdir", "pkg/core", "--out", str(tmp_path)]
    )
    assert result.exit_code == 0
    summarised = sorted(c.user.splitlines()[0] for c in llm.calls if c.model == "claude-haiku-5-5")
    assert summarised == [
        "File: pkg/core/commands.py",
        "File: pkg/core/server.py",
        "File: pkg/core/store.py",
    ]


def test_cli_missing_key_exits_2_with_message(git_tinyrepo, tmp_path, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    result = CliRunner().invoke(app, ["ingest", str(git_tinyrepo), "--out", str(tmp_path)])
    assert result.exit_code == 2 and "ANTHROPIC_API_KEY" in result.output


def test_cli_budget_stop_then_rerun_resumes(git_tinyrepo, tmp_path, monkeypatch):
    monkeypatch.setattr(cli, "make_llm", lambda m: (FakeLLM(budget_out_after(2)), Ledger(m)))
    first = CliRunner().invoke(app, ["ingest", str(git_tinyrepo), "--out", str(tmp_path)])
    assert first.exit_code == 3 and "--max-usd" in first.output
    assert list(tmp_path.glob("*/report.json"))
    llm = FakeLLM(good_handler)
    monkeypatch.setattr(cli, "make_llm", lambda m: (llm, Ledger(m)))
    second = CliRunner().invoke(app, ["ingest", str(git_tinyrepo), "--out", str(tmp_path)])
    assert second.exit_code == 0
    assert len([c for c in llm.calls if c.model == "claude-haiku-5-5"]) == 1


def test_cli_api_failure_exits_5_and_says_rerun(git_tinyrepo, tmp_path, monkeypatch):
    import anthropic

    def handler(model, user, schema):
        raise anthropic.APIConnectionError(request=None)

    monkeypatch.setattr(cli, "make_llm", lambda m: (FakeLLM(handler), Ledger(m)))
    result = CliRunner().invoke(app, ["ingest", str(git_tinyrepo), "--out", str(tmp_path)])
    assert result.exit_code == 5 and "Run the same command again" in result.output


def test_cli_cut_off_plan_exits_4_and_names_the_output_limit(git_tinyrepo, tmp_path, monkeypatch):
    from tutor_engine.llm import TruncatedResponseError
    from tutor_engine.models import CoursePlan

    def handler(model, user, schema):
        if schema is CoursePlan:
            raise TruncatedResponseError("cut off")
        return good_handler(model, user, schema)

    monkeypatch.setattr(cli, "make_llm", lambda m: (FakeLLM(handler), Ledger(m)))
    result = CliRunner().invoke(app, ["ingest", str(git_tinyrepo), "--out", str(tmp_path)])
    assert result.exit_code == 4 and "output limit" in result.output
