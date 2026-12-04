"""The ``kanon`` command."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from kanon import _doc_comments as doc_comments
from kanon import _kanon
from kanon import _test_paths as test_paths
from kanon._gherkin import parse
from kanon._project import load

COMMANDS_THAT_CHECK = ("check", "baseline")


def main(argv: list[str] | None = None) -> int:
    """Run ``kanon`` with the given arguments and return its exit code.

    Args:
        argv: The arguments, without the program name. Defaults to ``sys.argv[1:]``.

    Returns:
        The exit code: 0 when nothing is found, 1 for violations, 2 for errors.
    """
    arguments = sys.argv[1:] if argv is None else argv
    cwd = str(Path.cwd())
    found = _kanon.feature_files(cwd)
    messages = parse(Path(found[0]), found[1]) if found else ""
    extra: list[dict[str, object]] = []
    project = load(cwd)
    if project is not None and arguments[:1] and arguments[0] in COMMANDS_THAT_CHECK:
        extra = doc_comments.check(project) + test_paths.check(project)
    code, stdout, stderr = _kanon.run(arguments, cwd, messages, json.dumps(extra))
    sys.stdout.write(stdout)
    sys.stderr.write(stderr)
    return code
