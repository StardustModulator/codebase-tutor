import pytest

from conftest import write
from tutor_engine import fetch
from tutor_engine.fetch import (
    NoSourceFilesError,
    RepoTooLargeError,
    SubdirNotFoundError,
    clone_snapshot,
    scan_files,
)
from tutor_engine.models import SkippedFile


def test_scan_finds_python_files(tinyrepo):
    files, skipped = scan_files(tinyrepo)
    assert [f.path for f in files] == ["commands.py", "server.py", "store.py"]


def test_scan_skips_vendored_dirs(tmp_path):
    write(tmp_path / "node_modules/x.py", "a = 1\n")
    write(tmp_path / "main.py", "a = 1\n")
    files, _ = scan_files(tmp_path)
    assert [f.path for f in files] == ["main.py"]


def test_scan_subdir_keeps_only_that_directory_with_repo_paths(tmp_path):
    write(tmp_path / "pkg/engine/trainer.py", "a = 1\n")
    write(tmp_path / "pkg/engine_old/trainer.py", "a = 1\n")
    write(tmp_path / "pkg/nn/layers.py", "a = 1\n")
    write(tmp_path / "main.py", "a = 1\n")
    files, _ = scan_files(tmp_path, "pkg/engine")
    assert [f.path for f in files] == ["pkg/engine/trainer.py"]


def test_scan_reports_non_utf8(tmp_path):
    (tmp_path / "bad.py").write_bytes(b"\xff\xfe\x00")
    files, skipped = scan_files(tmp_path)
    assert files == []
    assert skipped == [SkippedFile(path="bad.py", reason="not utf-8")]


def test_scan_reports_oversized(tmp_path):
    write(tmp_path / "big.py", "x = 1\n" * 40_000)
    _, skipped = scan_files(tmp_path)
    assert skipped[0].reason == "over 200000 bytes"


def test_clone_local_repo_records_commit(git_tinyrepo, tmp_path):
    snap = clone_snapshot(str(git_tinyrepo), tmp_path)
    assert len(snap.commit) == 40 and len(snap.files) == 3


def test_clone_with_subdir_keeps_only_that_directory(git_nested_repo, tmp_path):
    snap = clone_snapshot(str(git_nested_repo), tmp_path, subdir="pkg/core")
    assert [f.path for f in snap.files] == [
        "pkg/core/commands.py",
        "pkg/core/server.py",
        "pkg/core/store.py",
    ]
    assert snap.subdir == "pkg/core"


def test_clone_with_subdir_counts_only_that_directory_against_the_cap(git_nested_repo, tmp_path, monkeypatch):
    monkeypatch.setattr(fetch, "MAX_SOURCE_LINES", 5)
    snap = clone_snapshot(str(git_nested_repo), tmp_path, subdir="tools")
    assert [f.path for f in snap.files] == ["tools/extra.py"]


@pytest.mark.parametrize("subdir", ["missing", "tools/extra.py", "..", "/tmp"])
def test_clone_refuses_a_subdir_that_is_not_a_directory_in_the_repo(git_nested_repo, tmp_path, subdir):
    with pytest.raises(SubdirNotFoundError):
        clone_snapshot(str(git_nested_repo), tmp_path, subdir=subdir)


@pytest.mark.parametrize(
    "given, stored", [("pkg/core/", "pkg/core"), ("./pkg/core", "pkg/core"), (".", None)]
)
def test_clone_stores_the_subdir_in_one_spelling(git_nested_repo, tmp_path, given, stored):
    snap = clone_snapshot(str(git_nested_repo), tmp_path, subdir=given)
    assert snap.subdir == stored


def test_clone_raises_when_no_source(git_empty_repo, tmp_path):
    with pytest.raises(NoSourceFilesError):
        clone_snapshot(str(git_empty_repo), tmp_path)


def test_clone_raises_over_cap(git_tinyrepo, tmp_path, monkeypatch):
    monkeypatch.setattr(fetch, "MAX_SOURCE_LINES", 5)
    with pytest.raises(RepoTooLargeError):
        clone_snapshot(str(git_tinyrepo), tmp_path)
