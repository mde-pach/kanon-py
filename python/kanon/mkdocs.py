"""The MkDocs plugin: renders Kanon's documentation model for MkDocs Material.

Add it to ``mkdocs.yml``:

```yaml
plugins:
  - search
  - kanon
```

After a passing run (``pytest --kanon-pages``), the plugin reads ``.kanon/pages.json`` and adds
every page of the model to the site, with its navigation, unless ``mkdocs.yml`` sets a ``nav``.
Python API sections are rendered by mkdocstrings, when its plugin is in ``mkdocs.yml`` too;
without it they are left out.
"""

from __future__ import annotations

import html
import json
import posixpath
import re
from pathlib import Path
from typing import Any

from mkdocs.config import config_options
from mkdocs.config.base import Config
from mkdocs.config.defaults import MkDocsConfig
from mkdocs.exceptions import PluginError
from mkdocs.plugins import BasePlugin
from mkdocs.structure.files import File, Files

from kanon._project import load

STYLESHEET = "assets/kanon.css"
EXTENSIONS = ("attr_list", "md_in_html", "admonition", "pymdownx.details", "pymdownx.superfences")
MARKDOWN_SPECIAL = "\\`*_[]<>#|{}"


class KanonConfig(Config):
    """The plugin's options."""

    pages = config_options.Optional(config_options.Type(str))
    """The model to render. Defaults to ``pages.json`` in the project's ``[docs] output`` folder."""


class KanonPlugin(BasePlugin[KanonConfig]):
    """Adds the pages of Kanon's documentation model to an MkDocs site."""

    def __init__(self) -> None:
        self.site: dict[str, Any] = {}

    def _model_path(self, config: MkDocsConfig) -> Path:
        if self.config.pages:
            return Path(config.config_file_path).parent / self.config.pages
        project = load(str(Path(config.config_file_path).parent))
        if project is None:
            raise PluginError("kanon: no kanon.toml found for this site")
        return project.root / project.output / "pages.json"

    def on_config(self, config: MkDocsConfig) -> MkDocsConfig:
        """Load the model, turn on the Markdown extensions it needs, and set the navigation.

        Args:
            config: The MkDocs configuration.

        Returns:
            The configuration.

        Raises:
            PluginError: When no passing run wrote the model.
        """
        path = self._model_path(config)
        if not path.is_file():
            raise PluginError(f"kanon: {path} does not exist: run the tests with --kanon-pages first")
        self.site = json.loads(path.read_text(encoding="utf-8"))
        if self.site.get("format") != 1:
            raise PluginError(f"kanon: {path} is in a format this plugin does not read")
        for extension in EXTENSIONS:
            if extension not in config.markdown_extensions:
                config.markdown_extensions.append(extension)
        config.extra_css.append(STYLESHEET)
        if not config.nav:
            config.nav = [_nav_item(item) for item in self.site["nav"]]
        return config

    def on_files(self, files: Files, config: MkDocsConfig) -> Files:
        """Add every page of the model, and the stylesheet.

        Args:
            files: The site's files.
            config: The MkDocs configuration.

        Returns:
            The files, with the model's pages.
        """
        ids = {page["id"] for page in self.site["pages"]}
        # Every page comes from the model: Markdown left in docs_dir is not part of the site,
        # and neither are Kanon's own files there (the model, run reports).
        for file in list(files):
            if file.is_documentation_page() or file.src_uri.endswith(".json"):
                files.remove(file)
        for page in self.site["pages"]:
            uri = page["id"] + ".md"
            files.append(File.generated(config, uri, content=render(page, ids, api="mkdocstrings" in config.plugins)))
        css = (Path(__file__).parent / "kanon.css").read_text(encoding="utf-8")
        files.append(File.generated(config, STYLESHEET, content=css))
        return files


def _nav_item(item: dict[str, Any]) -> Any:
    title = item["title"] + (" (superseded)" if item.get("muted") else "")
    page = item.get("page")
    children = [_nav_item(child) for child in item.get("children", [])]
    if page and children:
        return {title: [page + ".md", *children]}
    if page:
        return {title: page + ".md"}
    return {title: children}


# Rendering.


def _escape(text: str) -> str:
    return "".join("\\" + char if char in MARKDOWN_SPECIAL else char for char in text)


def _code(text: str) -> str:
    fence = "`" * (max((len(run) for run in _backtick_runs(text)), default=0) + 1)
    return f"{fence} {text} {fence}" if "`" in text else f"{fence}{text}{fence}"


def _backtick_runs(text: str) -> list[str]:
    runs, current = [], ""
    for char in text:
        if char == "`":
            current += char
        elif current:
            runs.append(current)
            current = ""
    if current:
        runs.append(current)
    return runs


def _served_folder(page_id: str) -> str:
    """The folder MkDocs serves a page from, with directory URLs."""
    if page_id == "index":
        return ""
    if page_id.endswith("/index"):
        return page_id[: -len("/index")]
    return page_id


def _markdown_link(page_id: str, target: dict[str, Any]) -> str:
    if target["type"] == "url":
        return target["url"]
    if target["type"] == "anchor":
        return "#" + target["anchor"]
    path = posixpath.relpath(target["page"] + ".md", posixpath.dirname(page_id + ".md") or ".")
    return path + ("#" + target["anchor"] if target.get("anchor") else "")


def _html_link(page_id: str, target: dict[str, Any]) -> str:
    if target["type"] == "url":
        return target["url"]
    if target["type"] == "anchor":
        return "#" + target["anchor"]
    here = _served_folder(page_id) or "."
    there = _served_folder(target["page"]) or "."
    path = posixpath.relpath(there, here)
    url = "./" if path == "." else path + "/"
    return url + ("#" + target["anchor"] if target.get("anchor") else "")


def _inlines(page_id: str, inlines: list[dict[str, Any]], *, in_link: bool = False) -> str:
    out = []
    for inline in inlines:
        kind = inline["type"]
        if kind == "text":
            out.append(_escape(inline["text"]))
        elif kind == "code":
            out.append(_code(inline["text"]))
        elif kind == "value":
            out.append(f"**{_escape(inline['text'])}**")
        elif kind == "placeholder":
            out.append(f'<span class="kanon-placeholder">{html.escape(inline["name"])}</span>')
        elif kind == "link" and not in_link:
            text = _inlines(page_id, inline["text"], in_link=True)
            out.append(f"[{text}]({_markdown_link(page_id, inline['target'])})")
        else:
            out.append(_inlines(page_id, inline["text"], in_link=True))
    return "".join(out)


def _html_inlines(page_id: str, inlines: list[dict[str, Any]]) -> str:
    out = []
    for inline in inlines:
        kind = inline["type"]
        if kind == "code":
            out.append(f"<code>{html.escape(inline['text'])}</code>")
        elif kind == "link":
            text = _html_inlines(page_id, inline["text"])
            out.append(f'<a href="{html.escape(_html_link(page_id, inline["target"]))}">{text}</a>')
        elif kind == "placeholder":
            out.append(f'<span class="kanon-placeholder">{html.escape(inline["name"])}</span>')
        elif kind == "value":
            out.append(f"<strong>{html.escape(inline['text'])}</strong>")
        else:
            out.append(html.escape(inline["text"]))
    return "".join(out)


def _meta(page_id: str, items: list[list[dict[str, Any]]]) -> str:
    line = " · ".join(_inlines(page_id, item) for item in items)
    return f"{line}\n{{: .kanon-meta }}\n\n"


def _indent(text: str, spaces: int) -> str:
    pad = " " * spaces
    return "\n".join(pad + line if line else line for line in text.split("\n"))


def _argument(argument: dict[str, Any] | None) -> str:
    if not argument:
        return ""
    if argument["type"] == "doc_string" and not argument["content"]:
        return ""
    if argument["type"] == "doc_string":
        language = argument.get("media_type") or "text"
        body = f"```{language}\n{argument['content']}\n```"
    else:
        rows = argument["rows"]
        widths = [max(len(row[index]) for row in rows) for index in range(len(rows[0]))] if rows else []
        lines = ["| " + " | ".join(cell.ljust(widths[i]) for i, cell in enumerate(row)) + " |" for row in rows]
        body = "```gherkin\n" + "\n".join(lines) + "\n```"
    # Inside the list item, and followed by a blank line so the next step stays an item.
    return "\n" + _indent(body, 4) + "\n\n"


def _steps(page_id: str, steps: list[dict[str, Any]]) -> str:
    out = []
    for step in steps:
        text = _inlines(page_id, step["text"])
        if step.get("definition"):
            text = f"[{text}](#{step['definition']})"
        out.append(f"- **{_escape(step['keyword'])}** {text}\n{_argument(step.get('argument'))}")
    return "".join(out) + "\n"


LINK = re.compile(r"\]\(([^)#\s]+)(#[^)\s]*)?\)")


def _readme_links(page_id: str, text: str, ids: set[str]) -> str:
    """Point links to a README at the page it gives a title to: Home, or its folder's page."""

    def replace(match: re.Match[str]) -> str:
        target, anchor = match.group(1), match.group(2) or ""
        if "://" in target or not target.endswith("README.md"):
            return match.group(0)
        here = posixpath.dirname(page_id)
        resolved = posixpath.normpath(posixpath.join(here, target))
        folder = posixpath.dirname(resolved)
        page = "index" if folder in ("", ".") else folder + "/index"
        if page not in ids:
            return match.group(0)
        return f"]({posixpath.relpath(page + '.md', here or '.')}{anchor})"

    return LINK.sub(replace, text)


def _block(page_id: str, block: dict[str, Any], ids: set[str], api: bool) -> str:  # noqa: C901, PLR0911
    kind = block["type"]
    if kind == "heading":
        level = block["level"]
        if block["toc"]:
            return f"{'#' * level} {_inlines(page_id, block['text'])} {{: #{block['id']} }}\n\n"
        # HTML, so the table of contents leaves it out.
        return f'<h{level} id="{block["id"]}">{_html_inlines(page_id, block["text"])}</h{level}>\n\n'
    if kind == "meta":
        return _meta(page_id, block["items"])
    if kind == "markdown":
        return _readme_links(page_id, block["text"].strip(), ids) + "\n\n"
    if kind == "label":
        return f"{_escape(block['text'])}\n{{: .kanon-label }}\n\n"
    if kind == "steps":
        return _steps(page_id, block["steps"])
    if kind == "examples":
        title = block["title"].replace('"', '\\"')
        rows = "    <!-- -->\n\n".join(_indent(_steps(page_id, row), 4) + "\n" for row in block["rows"])
        return f'??? example "{title}"\n\n{rows}'
    if kind == "definition":
        heading = (
            f'<h3 id="{block["id"]}"><span class="kanon-keyword">{html.escape(block["keyword"])}</span> '
            f"<code>{html.escape(block['expression'])}</code></h3>\n\n"
        )
        out = heading + (_meta(page_id, block["meta"]) if block["meta"] else "")
        return out + (block["doc"].strip() + "\n\n" if block.get("doc") else "")
    if kind == "fixture":
        heading = (
            f'<h3 id="{block["id"]}"><span class="kanon-keyword">fixture</span> '
            f"{html.escape(block['name'])}</h3>\n\n"
        )
        out = heading + (_meta(page_id, block["meta"]) if block["meta"] else "")
        out += block["doc"].strip() + "\n\n" if block.get("doc") else ""
        if block["used_by"]:
            out += _meta(page_id, [[{"type": "text", "text": "Used by "}, *_join(block["used_by"])]])
        return out
    if kind == "api":
        if not api:
            return ""
        return "".join(
            f"::: {module['name']}\n    options:\n      heading_level: 3\n\n"
            for module in block["modules"]
            if module["language"] == "python"
        )
    if kind == "decision":
        section = f"## {_inlines(page_id, block['title'])} {{: #{block['id']} }}\n\n"
        section += _meta(page_id, block["meta"])
        section += (block["summary"] + "\n\n") if block.get("summary") else ""
        if block["superseded"]:
            return f'<div class="kanon-superseded" markdown>\n\n{section}</div>\n\n'
        return section
    if kind == "links":
        return "".join(f"- {_inlines(page_id, item)}\n" for item in block["items"]) + "\n"
    return ""


def _join(items: list[list[dict[str, Any]]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for index, item in enumerate(items):
        if index:
            out.append({"type": "text", "text": ", "})
        out.extend(item)
    return out


def render(page: dict[str, Any], ids: set[str] | None = None, *, api: bool = True) -> str:
    """Render one page of the model as Markdown for MkDocs Material.

    Args:
        page: The page, as in ``pages.json``.
        ids: Every page id of the site, to point README links at their pages.
        api: Whether mkdocstrings renders the Python API sections.

    Returns:
        The page's Markdown.
    """
    out = ""
    if page["kind"] not in ("home", "document"):
        out = f"# {_escape(page['title'])}\n\n"
    blocks = page["blocks"]
    # An API section whose modules this renderer does not document is left out with its heading.
    rendered = []
    for index, block in enumerate(blocks):
        following = blocks[index + 1] if index + 1 < len(blocks) else None
        if block["type"] == "heading" and block["id"] == "api" and following and following["type"] == "api":
            if not _block(page["id"], following, ids or set(), api):
                continue
        rendered.append(_block(page["id"], block, ids or set(), api))
    return out + "".join(rendered)
