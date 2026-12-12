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
        super().__init__(f"{line_count} source lines is over the cap of {MAX_SOURCE_LINES}")
        self.line_count = line_count


class NoSourceFilesError(Exception):
    pass


def scan_files(root: Path) -> tuple[list[SourceFile], list[SkippedFile]]:
    files: list[SourceFile] = []
    skipped: list[SkippedFile] = []
    for path in sorted(root.rglob("*.py")):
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


def clone_snapshot(repo: str, workdir: Path, ref: str | None = None) -> Snapshot:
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
    files, skipped = scan_files(dest)
    if not files:
        raise NoSourceFilesError(f"no Python source files found in {repo}")
    total = sum(f.line_count for f in files)
    if total > MAX_SOURCE_LINES:
        raise RepoTooLargeError(total)
    return Snapshot(repo=repo, commit=cloned.head.commit.hexsha, root=dest, files=files, skipped=skipped)
