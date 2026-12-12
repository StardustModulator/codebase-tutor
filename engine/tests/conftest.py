import shutil
from pathlib import Path

import git
import pytest

FIXTURE = Path(__file__).parent / "fixtures" / "tinyrepo"


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def make_git_repo(path: Path) -> Path:
    repo = git.Repo.init(path)
    with repo.config_writer() as cfg:
        cfg.set_value("user", "name", "t")
        cfg.set_value("user", "email", "t@example.com")
    repo.git.add(A=True)
    repo.git.commit("-m", "initial", "--allow-empty")
    return path


@pytest.fixture
def tinyrepo() -> Path:
    return FIXTURE


@pytest.fixture
def git_tinyrepo(tmp_path_factory) -> Path:
    path = tmp_path_factory.mktemp("src") / "tinyrepo"
    shutil.copytree(FIXTURE, path)
    return make_git_repo(path)


@pytest.fixture
def git_nested_repo(tmp_path_factory) -> Path:
    path = tmp_path_factory.mktemp("src") / "nestedrepo"
    shutil.copytree(FIXTURE, path / "pkg" / "core")
    (path / "pkg" / "core" / "README.md").rename(path / "README.md")
    write(path / "tools" / "extra.py", "a = 1\n")
    write(path / "docs" / "guide.md", "words only\n")
    return make_git_repo(path)


@pytest.fixture
def git_empty_repo(tmp_path_factory) -> Path:
    path = tmp_path_factory.mktemp("src") / "emptyrepo"
    write(path / "README.md", "nothing here\n")
    return make_git_repo(path)


@pytest.fixture
def tiny_parsed(tinyrepo):
    from tutor_engine.parse_python import parse_python

    return [parse_python(p.name, p.read_text()) for p in sorted(tinyrepo.glob("*.py"))]


@pytest.fixture
def tiny_graph(tiny_parsed):
    from tutor_engine.graph import build_graph

    return build_graph(tiny_parsed)


class _Usage:
    input_tokens = 1000
    output_tokens = 100
    cache_read_input_tokens = 0
    cache_creation_input_tokens = 0


class _Block:
    type = "text"

    def __init__(self, text):
        self.text = text


class _Reply:
    usage = _Usage()

    def __init__(self, text):
        self.content = [_Block(text)] if text else []
        self.stop_reason = "end_turn" if text else "max_tokens"


class _Stream:
    def __init__(self, reply):
        self.reply = reply

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def get_final_message(self):
        return self.reply


class StubClient:
    def __init__(self):
        self.replies: list[str] = []
        self.requests: list[dict] = []
        self.used: list[str] = []
        self.messages = self

    def create(self, **params):
        self.used.append("create")
        self.requests.append(params)
        return _Reply(self.replies[len(self.requests) - 1])

    def stream(self, **params):
        self.used.append("stream")
        self.requests.append(params)
        return _Stream(_Reply(self.replies[len(self.requests) - 1]))


@pytest.fixture
def stub_client():
    return StubClient()


@pytest.fixture
def tiny_snapshot(tinyrepo):
    from tutor_engine.fetch import scan_files
    from tutor_engine.models import Snapshot

    files, skipped = scan_files(tinyrepo)
    return Snapshot(repo="tinyrepo", commit="0" * 40, root=tinyrepo, files=files, skipped=skipped)


@pytest.fixture
def tiny_files(tiny_snapshot):
    return {f.path: f for f in tiny_snapshot.files}


@pytest.fixture
def git_repo_with_broken_file(tmp_path_factory) -> Path:
    path = tmp_path_factory.mktemp("src") / "brokenrepo"
    shutil.copytree(FIXTURE, path)
    write(path / "broken.py", "def f(:\n")
    return make_git_repo(path)


@pytest.fixture
def fake_llm_patch(monkeypatch):
    from fakes import FakeLLM
    from handlers import good_handler
    from tutor_engine import cli
    from tutor_engine.llm import Ledger

    llm = FakeLLM(good_handler)
    monkeypatch.setattr(cli, "make_llm", lambda max_usd: (llm, Ledger(max_usd)))
    return llm
