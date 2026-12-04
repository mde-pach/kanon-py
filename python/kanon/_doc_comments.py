"""Doc comments, where present, match their signatures: checked by pydoclint.

Kanon configures pydoclint so that the arguments, returns and raises sections must match the
signature, and types are not repeated in docstrings. Each file is checked in the docstring
style (Google, NumPy or Sphinx) its docstrings are written in; a file whose docstrings have no
sections is checked in the style set by ``[tool.pydoclint]`` in ``pyproject.toml``.
"""

from __future__ import annotations

import ast
import re
import tomllib
from typing import TYPE_CHECKING, Any

from pydoclint.visitor import Visitor

if TYPE_CHECKING:
    from pathlib import Path

    from kanon._project import Project

KANON_OPTIONS = {
    "argTypeHintsInDocstring": False,
    "checkReturnTypes": False,
    "checkYieldTypes": False,
    "checkClassAttributes": False,
}


# The sections each style opens, as pydoclint reads them.
SECTIONS = {
    "google": re.compile(r"^\s*(Args|Arguments|Returns|Yields|Raises):\s*$", re.MULTILINE),
    "numpy": re.compile(r"^\s*(Parameters|Returns|Yields|Raises)\s*\n\s*-{3,}\s*$", re.MULTILINE),
    "sphinx": re.compile(r"^\s*:(param|returns?|raises?|yields?)\b", re.MULTILINE),
}
DOCUMENTED = (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)


def _written_style(tree: ast.Module) -> str | None:
    """The style a file's docstrings are written in: the one whose sections they open most."""
    docstrings = [
        docstring for node in ast.walk(tree) if isinstance(node, DOCUMENTED) and (docstring := ast.get_docstring(node))
    ]
    counts = {style: sum(len(pattern.findall(text)) for text in docstrings) for style, pattern in SECTIONS.items()}
    style, count = max(counts.items(), key=lambda item: item[1])
    return style if count else None


def _style(root: Path) -> str:
    try:
        configuration = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        return "numpy"
    return str(configuration.get("tool", {}).get("pydoclint", {}).get("style", "numpy"))


def check(project: Project) -> list[dict[str, Any]]:
    """Check the doc comments of every Python file in the project.

    Args:
        project: The project.

    Returns:
        Diagnostics, in the form the core reads.
    """
    configured = _style(project.root)
    diagnostics: list[dict[str, object]] = []
    for path in sorted(project.files):
        if not path.endswith((".py", ".pyi")):
            continue
        try:
            tree = ast.parse((project.root / path).read_text(encoding="utf-8"))
        except (OSError, SyntaxError, ValueError):
            continue  # the core reports syntax errors
        visitor = Visitor(style=_written_style(tree) or configured, **KANON_OPTIONS)
        visitor.visit(tree)
        diagnostics.extend(
            {
                "path": path,
                "line": violation.line or None,
                "rule": "doc-comment",
                "message": f"{violation.fullErrorCode}: {violation.msg}",
            }
            for violation in visitor.violations
        )
    return diagnostics
