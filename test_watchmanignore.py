from pathlib import Path

from watchmanignore import build_config, parse_gitignore


def test_parse_simple_directory_entries(tmp_path: Path) -> None:
    (tmp_path / ".nox").mkdir()
    (tmp_path / "foo").mkdir()
    (tmp_path / "foo" / "bar").mkdir()
    (tmp_path / "escaped#dir").mkdir()
    gitignore = tmp_path / ".gitignore"
    gitignore.write_text(
        "\n".join(
            [
                "# comment",
                ".nox",
                "build/",
                "/outputs/",
                "*.pyc",
                "!build/keep",
                "foo/bar",
                "escaped\\#dir/",
            ]
        ),
        encoding="utf-8",
    )

    assert parse_gitignore(gitignore, tmp_path) == [
        ".nox",
        "build",
        "outputs",
        "foo/bar",
        "escaped#dir",
    ]


def test_nested_gitignore_paths_are_relative_to_repo(tmp_path: Path) -> None:
    nested = tmp_path / "website"
    nested.mkdir()
    gitignore = nested / ".gitignore"
    gitignore.write_text("node_modules/\nbuild/\n", encoding="utf-8")

    assert parse_gitignore(gitignore, tmp_path) == [
        "website/node_modules",
        "website/build",
    ]


def test_build_config_sorts_and_deduplicates(tmp_path: Path) -> None:
    (tmp_path / ".nox").mkdir()
    (tmp_path / "build").mkdir()
    first = tmp_path / ".gitignore"
    first.write_text("build/\n.nox\n", encoding="utf-8")
    second = tmp_path / "docs"
    second.mkdir()
    second_gitignore = second / ".gitignore"
    second_gitignore.write_text("build/\n", encoding="utf-8")

    assert build_config(tmp_path, [first, second_gitignore]) == {
        "ignore_dirs": [".nox", "build", "docs/build"]
    }


def test_bare_file_patterns_are_not_treated_as_directories(tmp_path: Path) -> None:
    (tmp_path / "build").mkdir()
    (tmp_path / "TODO.txt").write_text("later\n", encoding="utf-8")
    gitignore = tmp_path / ".gitignore"
    gitignore.write_text("build\nTODO.txt\n.coverage\n", encoding="utf-8")

    assert parse_gitignore(gitignore, tmp_path) == ["build"]
