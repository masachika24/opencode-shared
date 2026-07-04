"""Build a cross-session reusable file structure index.

Generates file-index.json in the same directory, containing:
- Git HEAD commit hash (for freshness check)
- Full file listing with size, mtime, 1KB SHA256 hash
- Binary/text classification
"""

import hashlib
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

EXCLUDE_DIRS = {".git", "node_modules", "__pycache__", ".pytest_cache", "htmlcov", "worktrees"}
INDEX_FILENAME = "file-index.json"


def _get_git_commit(project_root: Path) -> str:
    git_path = project_root / ".git"
    if not git_path.exists():
        return ""
    if git_path.is_file():
        first_line = git_path.read_text(encoding="utf-8").split("\n")[0].strip()
        if first_line.startswith("gitdir: "):
            git_dir = Path(first_line[8:])
            if not git_dir.is_absolute():
                git_dir = project_root / git_dir
            head_path = git_dir / "HEAD"
            ref_base = git_dir.parent.parent
        else:
            return ""
    else:
        git_dir = git_path
        head_path = git_path / "HEAD"
        ref_base = git_path
    if not head_path.exists():
        return ""
    ref = head_path.read_text(encoding="utf-8").strip()
    if ref.startswith("ref: "):
        ref_path = ref_base / ref[5:]
        if ref_path.exists():
            return ref_path.read_text(encoding="utf-8").strip()
        ref_path = git_dir / ref[5:]
        if ref_path.exists():
            return ref_path.read_text(encoding="utf-8").strip()
        return ref
    return ref


def _should_exclude(path: Path, project_root: Path) -> bool:
    parts = path.relative_to(project_root).parts
    for part in parts:
        if part in EXCLUDE_DIRS:
            return True
    return False


def _is_text(filepath: Path) -> bool:
    try:
        with open(filepath, "rb") as f:
            chunk = f.read(8192)
    except OSError:
        return False
    if b"\x00" in chunk:
        return False
    return True


def _hash_first_1kb(filepath: Path) -> str:
    try:
        with open(filepath, "rb") as f:
            chunk = f.read(1024)
        return hashlib.sha256(chunk).hexdigest()
    except OSError:
        return ""


def build_index(project_root: Path) -> dict:
    commit = _get_git_commit(project_root)
    files = []
    total_size = 0

    for filepath in sorted(project_root.rglob("*")):
        if not filepath.is_file():
            continue
        if _should_exclude(filepath, project_root):
            continue

        try:
            stat = filepath.stat()
        except OSError:
            continue

        size = stat.st_size
        file_type = "binary" if not _is_text(filepath) else "text"
        file_hash = _hash_first_1kb(filepath)

        files.append({
            "path": filepath.relative_to(project_root).as_posix(),
            "size_bytes": size,
            "modified_at": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(),
            "hash_sha256": file_hash,
            "type": file_type,
        })
        total_size += size

    return {
        "project": _get_project_name(project_root),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "git_commit": commit,
        "files": files,
        "total_files": len(files),
        "total_size_bytes": total_size,
    }


def _get_project_name(project_root: Path) -> str:
    pyproject = project_root / "pyproject.toml"
    if pyproject.exists():
        content = pyproject.read_text(encoding="utf-8")
        for line in content.split("\n"):
            line = line.strip()
            if line.startswith("name"):
                name = line.split("=", 1)[1].strip().strip('"').strip("'")
                return name
    return project_root.name


def main() -> None:
    if len(sys.argv) < 2:
        print("Error: project root path must be provided as first argument", file=sys.stderr)
        sys.exit(1)

    project_root = Path(sys.argv[1]).resolve()

    t0 = time.perf_counter()
    index = build_index(project_root)
    elapsed = time.perf_counter() - t0

    output_path = Path(INDEX_FILENAME)
    output_path.write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Index written to: {output_path}")
    print(f"Total files: {index['total_files']}")
    print(f"Total size: {index['total_size_bytes']:,} bytes")
    print(f"Elapsed: {elapsed:.3f}s")


if __name__ == "__main__":
    main()
