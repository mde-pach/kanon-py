"""The MkDocs plugin: renders Kanon's documentation model for Material for MkDocs.

How to set it up is in the guide [Building the documentation site](https://mde-pach.github.io/kanon-py/docs/guides/documentation-site/).
"""

from __future__ import annotations

import html
import json
import posixpath
import re
from pathlib import Path
from typing import TYPE_CHECKING, Any, assert_never

from mkdocs.config import config_options
from mkdocs.config.base import Config
from mkdocs.exceptions import PluginError
from mkdocs.plugins import BasePlugin
from mkdocs.structure.files import File, Files

from kanon._project import load

if TYPE_CHECKING:
    from mkdocs.config.defaults import MkDocsConfig

    from kanon._model import Block, Inline, NavItem, Page, Site, StepArgument, StepLine, Target

STYLESHEET = "assets/kanon.css"
EXTENSIONS = ("attr_list", "md_in_html", "admonition", "pymdownx.details", "pymdownx.superfences")
MARKDOWN_SPECIAL = "\\`*_[]<>#|{}"
FORMAT = 1
README_LINK = re.compile(r"\]\(([^)#\s]+)(#[^)\s]*)?\)")


class KanonConfig(Config):  # type: ignore[no-untyped-call]  # MkDocs' Config is untyped
    """The plugin's options."""

    pages: config_options.Optional[str] = config_options.Optional(config_options.Type(str))
    """The model to render. Defaults to ``pages.json`` in the project's ``[docs] output`` folder."""


class KanonPlugin(BasePlugin[KanonConfig]):  # type: ignore[no-untyped-call]  # as above
    """Adds the pages of Kanon's documentation model to an MkDocs site."""

    def __init__(self) -> None:
        # No model yet: it is read when MkDocs loads its configuration.
        self.site: Site | None = None

    def _model_path(self, config: MkDocsConfig) -> Path:
        if self.config.pages:
            return Path(config.config_file_path).parent / self.config.pages
        project = load(str(Path(config.config_file_path).parent))
        if project is None:
            message = "kanon: no kanon.toml found for this site"
            raise PluginError(message)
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
            message = f"kanon: {path} does not exist: run the tests with --kanon-pages first"
            raise PluginError(message)
        site: Site = json.loads(path.read_text(encoding="utf-8"))
        if site["format"] != FORMAT:
            message = f"kanon: {path} is in a format this plugin does not read"
            raise PluginError(message)
        self.site = site
        for extension in EXTENSIONS:
            if extension not in config.markdown_extensions:
                config.markdown_extensions.append(extension)
        config.extra_css.append(STYLESHEET)
        if not config.nav:
            config.nav = [_nav_item(item) for item in site["nav"]]
        return config

    def on_files(self, files: Files, config: MkDocsConfig) -> Files:
        """Add every page of the model, and the stylesheet.

        Args:
            files: The site's files.
            config: The MkDocs configuration.

        Returns:
            The files, with the model's pages.
        """
        if self.site is None:
            return files
        # Every page comes from the model: Markdown left in docs_dir is not part of the site,
        # and neither are Kanon's own files there (the model, run reports).
        for file in list(files):
            if file.is_documentation_page() or file.src_uri.endswith(".json"):
                files.remove(file)
        ids = {page["id"] for page in self.site["pages"]}
        api = "mkdocstrings" in config.plugins
        for page in self.site["pages"]:
            content = _render(page, ids, api=api)
            files.append(File.generated(config, page["id"] + ".md", content=content))
        css = (Path(__file__).parent / "kanon.css").read_text(encoding="utf-8")
        files.append(File.generated(config, STYLESHEET, content=css))
        return files


def _nav_item(item: NavItem) -> dict[str, Any]:
    title = item["title"] + (" (superseded)" if item["muted"] else "")
    page = item.get("page")
    children = [_nav_item(child) for child in item["children"]]
    if page and children:
        return {title: [page + ".md", *children]}
    if page:
        return {title: page + ".md"}
    return {title: children}


def _escape(text: str) -> str:
    return "".join("\\" + char if char in MARKDOWN_SPECIAL else char for char in text)


def _code(text: str) -> str:
    runs = re.findall(r"`+", text)
    fence = "`" * (max((len(run) for run in runs), default=0) + 1)
    return f"{fence} {text} {fence}" if "`" in text else f"{fence}{text}{fence}"


def _served_folder(page_id: str) -> str:
    """Return the folder MkDocs serves a page from, with directory URLs."""
    if page_id == "index":
        return ""
    return page_id.removesuffix("/index")


def _with_anchor(url: str, anchor: str | None) -> str:
    return url + (f"#{anchor}" if anchor else "")


def _markdown_link(page_id: str, target: Target) -> str:
    match target["type"]:
        case "url":
            return target["url"]
        case "anchor":
            return "#" + target["anchor"]
        case "page":
            path = posixpath.relpath(target["page"] + ".md", posixpath.dirname(page_id + ".md") or ".")
            return _with_anchor(path, target.get("anchor"))


def _html_link(page_id: str, target: Target) -> str:
    match target["type"]:
        case "url":
            return target["url"]
        case "anchor":
            return "#" + target["anchor"]
        case "page":
            path = posixpath.relpath(_served_folder(target["page"]) or ".", _served_folder(page_id) or ".")
            return _with_anchor("./" if path == "." else path + "/", target.get("anchor"))


def _placeholder(name: str) -> str:
    # Written with its angle brackets, as in the Outline and in doc strings.
    return f'<span class="kanon-placeholder">&lt;{html.escape(name)}&gt;</span>'


def _inlines(page_id: str, inlines: list[Inline], *, in_link: bool = False) -> str:
    out = []
    for inline in inlines:
        match inline["type"]:
            case "text":
                out.append(_escape(inline["text"]))
            case "code":
                out.append(_code(inline["text"]))
            case "value":
                out.append(f"**{_escape(inline['text'])}**")
            case "placeholder":
                out.append(_placeholder(inline["name"]))
            case "link":
                text = _inlines(page_id, inline["text"], in_link=True)
                out.append(text if in_link else f"[{text}]({_markdown_link(page_id, inline['target'])})")
    return "".join(out)


def _html_inlines(page_id: str, inlines: list[Inline]) -> str:
    out = []
    for inline in inlines:
        match inline["type"]:
            case "text":
                out.append(html.escape(inline["text"]))
            case "code":
                out.append(f"<code>{html.escape(inline['text'])}</code>")
            case "value":
                out.append(f"<strong>{html.escape(inline['text'])}</strong>")
            case "placeholder":
                out.append(_placeholder(inline["name"]))
            case "link":
                href = html.escape(_html_link(page_id, inline["target"]))
                out.append(f'<a href="{href}">{_html_inlines(page_id, inline["text"])}</a>')
    return "".join(out)


def _meta(page_id: str, items: list[list[Inline]]) -> str:
    line = " · ".join(_inlines(page_id, item) for item in items)
    return f"{line}\n{{: .kanon-meta }}\n\n"


def _indent(text: str, spaces: int) -> str:
    pad = " " * spaces
    return "\n".join(pad + line if line else line for line in text.split("\n"))


def _argument(argument: StepArgument | None) -> str:
    if argument is None:
        return ""
    if argument["type"] == "doc_string":
        # An empty doc string is shown as an empty block, so the step does not look cut short.
        language = argument.get("media_type") or "text"
        body = f"```{language}\n{argument['content']}\n```"
    else:
        rows = argument["rows"]
        widths = [max(len(row[index]) for row in rows) for index in range(len(rows[0]))] if rows else []
        lines = ["| " + " | ".join(cell.ljust(widths[i]) for i, cell in enumerate(row)) + " |" for row in rows]
        body = "```gherkin\n" + "\n".join(lines) + "\n```"
    return "\n" + _indent(body, 4) + "\n"


def _steps(page_id: str, steps: list[StepLine]) -> str:
    # Every item is followed by a blank line, so every step list is spaced alike, with doc
    # strings or without.
    out = []
    for step in steps:
        text = _inlines(page_id, step["text"])
        definition = step.get("definition")
        if definition:
            text = f"[{text}](#{definition})"
        out.append(f"- **{_escape(step['keyword'])}** {text}\n{_argument(step.get('argument'))}\n")
    return "".join(out)


def _readme_links(page_id: str, text: str, ids: set[str]) -> str:
    """Point links to a README at the page it gives a title to: Home, or its folder's page."""

    def replace(match: re.Match[str]) -> str:
        target, anchor = match.group(1), match.group(2) or ""
        if "://" in target or not target.endswith("README.md"):
            return match.group(0)
        here = posixpath.dirname(page_id)
        folder = posixpath.dirname(posixpath.normpath(posixpath.join(here, target)))
        page = "index" if folder in {"", "."} else folder + "/index"
        if page not in ids:
            return match.group(0)
        return f"]({posixpath.relpath(page + '.md', here or '.')}{anchor})"

    return README_LINK.sub(replace, text)


def _definition_heading(anchor: str, keyword: str, title: str) -> str:
    # HTML, so the table of contents leaves step and fixture definitions out.
    return f'<h3 id="{anchor}"><span class="kanon-keyword">{html.escape(keyword)}</span> {title}</h3>\n\n'


def _definition(page_id: str, heading: str, meta: list[list[Inline]], doc: str | None) -> str:
    out = heading + (_meta(page_id, meta) if meta else "")
    return out + (doc.strip() + "\n\n" if doc else "")


def _used_by(items: list[list[Inline]]) -> list[Inline]:
    joined: list[Inline] = [{"type": "text", "text": "Used by "}]
    for index, item in enumerate(items):
        if index:
            joined.append({"type": "text", "text": ", "})
        joined.extend(item)
    return joined


def _block(page_id: str, block: Block, ids: set[str], *, api: bool) -> str:  # noqa: C901, PLR0911, PLR0912  # one case per block type
    match block["type"]:
        case "heading":
            level, anchor, text = block["level"], block["id"], block["text"]
            if block["toc"]:
                return f"{'#' * level} {_inlines(page_id, text)} {{: #{anchor} }}\n\n"
            # HTML, so the table of contents leaves it out.
            return f'<h{level} id="{anchor}">{_html_inlines(page_id, text)}</h{level}>\n\n'
        case "meta":
            return _meta(page_id, block["items"])
        case "markdown":
            return _readme_links(page_id, block["text"].strip(), ids) + "\n\n"
        case "label":
            return f"{_escape(block['text'])}\n{{: .kanon-label }}\n\n"
        case "steps":
            return _steps(page_id, block["steps"])
        case "examples":
            title = block["title"].replace('"', '\\"')
            rows = "    <!-- -->\n\n".join(_indent(_steps(page_id, row), 4) + "\n" for row in block["rows"])
            return f'??? example "{title}"\n\n{rows}'
        case "definition":
            code = f"<code>{html.escape(block['expression'])}</code>"
            heading = _definition_heading(block["id"], block["keyword"], code)
            return _definition(page_id, heading, block["meta"], block.get("doc"))
        case "fixture":
            heading = _definition_heading(block["id"], "fixture", html.escape(block["name"]))
            out = _definition(page_id, heading, block["meta"], block.get("doc"))
            return out + (_meta(page_id, [_used_by(block["used_by"])]) if block["used_by"] else "")
        case "api":
            if not api:
                return ""
            return "".join(
                f"::: {module['name']}\n    options:\n      heading_level: 3\n\n"
                for module in block["modules"]
                if module["language"] == "python"
            )
        case "decision":
            section = f"## {_inlines(page_id, block['title'])} {{: #{block['id']} }}\n\n"
            section += _meta(page_id, block["meta"])
            summary = block.get("summary")
            section += (summary + "\n\n") if summary else ""
            if block["superseded"]:
                return f'<div class="kanon-superseded" markdown>\n\n{section}</div>\n\n'
            return section
        case "links":
            return "".join(f"- {_inlines(page_id, item)}\n" for item in block["items"]) + "\n"
        case unknown:
            assert_never(unknown)


def _render(page: Page, ids: set[str], *, api: bool) -> str:
    """Render one page of the model as Markdown for Material for MkDocs.

    Args:
        page: The page, as in ``pages.json``.
        ids: Every page id of the site, to point README links at their pages.
        api: Whether mkdocstrings renders the Python API sections.

    Returns:
        The page's Markdown.
    """
    out = "" if page["kind"] in {"home", "document"} else f"# {_escape(page['title'])}\n\n"
    blocks = page["blocks"]
    for index, block in enumerate(blocks):
        following = blocks[index + 1] if index + 1 < len(blocks) else None
        # An API section this renderer does not document is left out with its heading.
        api_heading = block["type"] == "heading" and block["id"] == "api"
        empty_api = (
            following is not None and following["type"] == "api" and not _block(page["id"], following, ids, api=api)
        )
        if api_heading and empty_api:
            continue
        out += _block(page["id"], block, ids, api=api)
    return out
