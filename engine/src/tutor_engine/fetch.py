import hashlib
import shutil
from pathlib import Path

import git

from tutor_engine.models import SkippedFile, Snapshot, SourceFile

SKIP_DIRS = {
    ".git",
    "node_modules",
    "vendor",
    "third_party",
    "dist",
    "build",
    "__pycache__",
    ".venv",
    "venv",
    "site-packages",
    ".tox",
}
MAX_FILE_BYTES = 200_000
MAX_SOURCE_LINES = 300_000


class RepoTooLargeError(Exception):
    def __init__(self, line_count: int):
        super().__init__(
            f"{line_count} source lines is over the cap of {MAX_SOURCE_LINES}; "
            f"pick one directory with --subdir"
        )
        self.line_count = line_count


class NoSourceFilesError(Exception):
    pass


class SubdirNotFoundError(Exception):
    pass


def scan_files(root: Path, subdir: str | None = None) -> tuple[list[SourceFile], list[SkippedFile]]:
    files: list[SourceFile] = []
    skipped: list[SkippedFile] = []
    start = root / subdir if subdir else root
    for path in sorted(start.rglob("*.py")):
        rel = path.relative_to(root)
        if any(part in SKIP_DIRS for part in rel.parts[:-1]) or not path.is_file():
            continue
        data = path.read_bytes()
        if len(data) > MAX_FILE_BYTES:
            skipped.append(SkippedFile(path=rel.as_posix(), reason=f"over {MAX_FILE_BYTES} bytes"))
            continue
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            skipped.append(SkippedFile(path=rel.as_posix(), reason="not utf-8"))
            continue
        files.append(
            SourceFile(
                path=rel.as_posix(),
                language="python",
                line_count=len(text.splitlines()),
                sha256=hashlib.sha256(data).hexdigest(),
            )
        )
    return files, skipped


def _normalise_subdir(root: Path, subdir: str) -> str | None:
    base = root.resolve()
    target = (base / subdir).resolve()
    if not target.is_dir() or not target.is_relative_to(base):
        raise SubdirNotFoundError(f"{subdir} is not a directory in the repository")
    return None if target == base else target.relative_to(base).as_posix()


def clone_snapshot(
    repo: str, workdir: Path, ref: str | None = None, subdir: str | None = None
) -> Snapshot:
    local = Path(repo).expanduser()
    source = local.resolve().as_uri() if local.exists() else repo
    name = repo.rstrip("/").removesuffix(".git").rsplit("/", 1)[-1]
    dest = workdir / "repos" / name
    if dest.exists():
        shutil.rmtree(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if ref is None:
        cloned = git.Repo.clone_from(source, dest, depth=1)
    else:
        cloned = git.Repo.clone_from(source, dest)
        cloned.git.checkout(ref)
    if subdir is not None:
        subdir = _normalise_subdir(dest, subdir)
    files, skipped = scan_files(dest, subdir)
    if not files:
        where = f"{repo} under {subdir}" if subdir else repo
        raise NoSourceFilesError(f"no Python source files found in {where}")
    total = sum(f.line_count for f in files)
    if total > MAX_SOURCE_LINES:
        raise RepoTooLargeError(total)
    return Snapshot(
        repo=repo,
        commit=cloned.head.commit.hexsha,
        root=dest,
        files=files,
        skipped=skipped,
        subdir=subdir,
    )
