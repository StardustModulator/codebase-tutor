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
