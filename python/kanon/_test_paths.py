"""pytest collects every scenario: its ``testpaths`` setting leaves out no tests folder.

pytest reads its settings from the first of its configuration files at the project's root; when
``testpaths`` is set there, a plain ``pytest`` collects only those folders, and scenarios
anywhere else would silently never run.
"""

from __future__ import annotations

import configparser
import tomllib
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Callable

    from kanon._project import Project


def _toml(path: Path, *keys: str) -> dict[str, Any] | None:
    try:
        table: Any = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        return None
    for key in keys:
        table = table.get(key) if isinstance(table, dict) else None
    return table if isinstance(table, dict) else None


def _ini(path: Path, section: str) -> dict[str, Any] | None:
    parser = configparser.ConfigParser(interpolation=None)
    try:
        parser.read(path, encoding="utf-8")
    except (OSError, configparser.Error):
        return None
    return dict(parser[section]) if parser.has_section(section) else None


def _settings(root: Path) -> tuple[str, dict[str, Any]] | None:
    """Pytest's settings and the file they come from, found as pytest finds them."""
    places: tuple[tuple[str, Callable[[Path], dict[str, Any] | None]], ...] = (
        ("pytest.toml", lambda path: _toml(path, "pytest")),
        (".pytest.toml", lambda path: _toml(path, "pytest")),
        ("pytest.ini", lambda path: _ini(path, "pytest") or {}),
        (".pytest.ini", lambda path: _ini(path, "pytest") or {}),
        ("pyproject.toml", lambda path: _toml(path, "tool", "pytest", "ini_options") or _toml(path, "tool", "pytest")),
        ("tox.ini", lambda path: _ini(path, "pytest")),
        ("setup.cfg", lambda path: _ini(path, "tool:pytest")),
    )
    for name, read in places:
        path = root / name
        if path.is_file() and (settings := read(path)) is not None:
            return name, settings
    return None


def _line(path: Path) -> int | None:
    for number, text in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if text.lstrip().startswith("testpaths"):
            return number
    return None


def check(project: Project) -> list[dict[str, Any]]:
    """Report the tests folders pytest's ``testpaths`` leaves out.

    Args:
        project: The project.

    Returns:
        Diagnostics, in the form the core reads.
    """
    found = _settings(project.root)
    if found is None:
        return []
    name, settings = found
    value = settings.get("testpaths")
    if not value:
        return []
    testpaths = value.split() if isinstance(value, str) else [str(each) for each in value]
    covered = [match.resolve() for pattern in testpaths for match in project.root.glob(pattern)]
    folders = sorted({_tests_folder(path, project.tests) for path, place in project.files.items() if place is not None})
    left_out = [
        folder
        for folder in folders
        if not any((project.root / folder).resolve().is_relative_to(path) for path in covered)
    ]
    return [
        {
            "path": name,
            "line": _line(project.root / name),
            "rule": "testpaths",
            "message": f"pytest's testpaths ({' '.join(testpaths)}) leaves out {folder}: "
            "its scenarios don't run with a plain pytest.",
        }
        for folder in left_out
    ]


def _tests_folder(path: str, tests: str) -> str:
    """The tests folder a file sits in."""
    parts = PurePosixPath(path).parts
    return PurePosixPath(*parts[: parts.index(tests) + 1]).as_posix()
