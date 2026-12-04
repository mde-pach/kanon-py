"""Sphinx roles in docstrings, as mkdocstrings cross-references.

A docstring written for Sphinx names objects with roles such as ``:class:`Cache``` or
``:meth:`~shop.Cart.add```. Markdown has no roles, so mkdocstrings shows them as written. This
Griffe extension turns each into what Sphinx shows: the name as code, linked to the object's
documentation when the site or one of its inventories documents it.
"""

from __future__ import annotations

import html
import re
from typing import TYPE_CHECKING

import griffe

if TYPE_CHECKING:
    from griffe import GriffeLoader, Object

# `:class:`Cart``, `:py:meth:`~shop.Cart.add``, `:func:`a title <shop.total>``.
ROLE = re.compile(
    r":(?:py:)?(?:class|meth|func|attr|mod|obj|exc|data|const|type|method|function|attribute"
    r"|module|exception):`(?P<body>[^`]+)`"
)
TITLED = re.compile(r"(?P<title>.+?)\s*<(?P<target>[^>]+)>")


def _path(obj: Object, target: str) -> str:
    """The full path of the object a role names, as Sphinx finds it: in scope, else as written."""
    first, _, rest = target.lstrip(".").partition(".")
    try:
        found = obj.resolve(first)
    except griffe.NameResolutionError:
        return target.lstrip(".")
    return f"{found}.{rest}" if rest else found


def roles_to_references(text: str, obj: Object) -> str:
    """Replace every Sphinx role in a docstring with a cross-reference.

    Args:
        text: The docstring.
        obj: The object it documents, whose scope names are resolved in.

    Returns:
        The docstring, each role shown as code, and linked when its object is documented.
    """

    def replace(match: re.Match[str]) -> str:
        body = match["body"].strip()
        titled = TITLED.fullmatch(body)
        target = titled["target"] if titled else body.lstrip("~")
        shown = titled["title"] if titled else target.rsplit(".", 1)[-1] if body.startswith("~") else target
        # An optional reference, as mkdocstrings writes for the names in signatures: a link
        # when the site or an inventory documents the object, the name as code otherwise.
        path = html.escape(_path(obj, target.rstrip("()")), quote=True)
        return f'<autoref identifier="{path}" optional><code>{html.escape(shown)}</code></autoref>'

    return ROLE.sub(replace, text)


class SphinxRoles(griffe.Extension):
    """Turn Sphinx roles in docstrings into mkdocstrings cross-references."""

    def on_object(self, *, obj: Object, loader: GriffeLoader, **kwargs: object) -> None:  # noqa: ARG002
        """Rewrite an object's docstring once every object is loaded.

        Args:
            obj: The object.
            loader: Griffe's loader.
            **kwargs: What Griffe adds in later versions.
        """
        if obj.docstring is not None:
            obj.docstring.value = roles_to_references(obj.docstring.value, obj)
