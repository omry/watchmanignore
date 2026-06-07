#!/usr/bin/env python3
"""Generate conservative Watchman ignore_dirs from .gitignore files."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Iterable


DEFAULT_PRUNE_DIRS = {
    ".git",
    ".hg",
    ".sl",
    ".nox",
    ".tox",
    "node_modules",
    "__pycache__",
}


def _strip_comment(line: str) -> str:
    if not line:
        return line
    if line.startswith("#"):
        return ""

    result = []
    escaped = False
    for char in line:
        if escaped:
            result.append(char)
            escaped = False
            continue
        if char == "\\":
            escaped = True
            continue
        if char == "#":
            break
        result.append(char)
    if escaped:
        result.append("\\")
    return "".join(result).strip()


def _is_simple_directory_pattern(pattern: str, gitignore: Path) -> bool:
    if not pattern or pattern.startswith("!"):
        return False
    if any(token in pattern for token in ("*", "?", "[")):
        return False
    if pattern.endswith("/"):
        return True
    candidate = pattern.lstrip("/")
    return (gitignore.parent / candidate).is_dir()


def _normalize_ignore_dir(gitignore: Path, repo_root: Path, pattern: str) -> str | None:
    pattern = pattern.strip()
    if pattern.startswith("!"):
        return None
    pattern = pattern.rstrip("/")
    pattern = pattern.lstrip("/")
    if not pattern or pattern == "." or ".." in Path(pattern).parts:
        return None

    base = gitignore.parent
    path = (base / pattern).resolve()
    try:
        rel = path.relative_to(repo_root.resolve())
    except ValueError:
        return None
    return rel.as_posix()


def parse_gitignore(gitignore: Path, repo_root: Path) -> list[str]:
    ignore_dirs: list[str] = []
    for raw_line in gitignore.read_text(encoding="utf-8").splitlines():
        line = _strip_comment(raw_line.strip())
        if not _is_simple_directory_pattern(line, gitignore):
            continue
        ignore_dir = _normalize_ignore_dir(gitignore, repo_root, line)
        if ignore_dir is not None:
            ignore_dirs.append(ignore_dir)
    return ignore_dirs


def discover_gitignores(repo_root: Path, prune_dirs: set[str]) -> Iterable[Path]:
    for current, dirnames, filenames in os.walk(repo_root):
        dirnames[:] = [name for name in dirnames if name not in prune_dirs]
        if ".gitignore" in filenames:
            yield Path(current) / ".gitignore"


def build_config(repo_root: Path, gitignores: Iterable[Path]) -> dict[str, list[str]]:
    ignore_dirs: set[str] = set()
    for gitignore in gitignores:
        ignore_dirs.update(parse_gitignore(gitignore, repo_root))
    return {"ignore_dirs": sorted(ignore_dirs)}


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Generate a conservative .watchmanconfig from simple directory "
            "entries in .gitignore files."
        )
    )
    parser.add_argument(
        "repo",
        nargs="?",
        default=".",
        type=Path,
        help="Repository root to scan. Defaults to the current directory.",
    )
    parser.add_argument(
        "--gitignore",
        action="append",
        type=Path,
        help="Specific .gitignore file to read. Can be repeated.",
    )
    parser.add_argument(
        "--discover-nested",
        action="store_true",
        help=(
            "Discover nested .gitignore files. This can be slow before "
            "Watchman ignores are configured."
        ),
    )
    parser.add_argument(
        "--prune-dir",
        action="append",
        default=[],
        help="Directory name to skip while discovering .gitignore files.",
    )
    parser.add_argument(
        "--write",
        action="store_true",
        help="Write .watchmanconfig instead of printing JSON to stdout.",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Exit non-zero if .watchmanconfig differs from generated output.",
    )
    args = parser.parse_args()

    repo_root = args.repo.resolve()
    if args.gitignore:
        gitignores = [path.resolve() for path in args.gitignore]
    elif not args.discover_nested:
        gitignores = [repo_root / ".gitignore"]
    else:
        prune_dirs = DEFAULT_PRUNE_DIRS | set(args.prune_dir)
        gitignores = list(discover_gitignores(repo_root, prune_dirs))

    config = build_config(repo_root, gitignores)
    rendered = json.dumps(config, indent=2, sort_keys=True) + "\n"
    output_path = repo_root / ".watchmanconfig"

    if args.check:
        current = output_path.read_text(encoding="utf-8") if output_path.exists() else ""
        if current != rendered:
            print(f"{output_path} differs from generated config")
            return 1
        return 0

    if args.write:
        output_path.write_text(rendered, encoding="utf-8")
        print(f"Wrote {output_path}")
        return 0

    print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
