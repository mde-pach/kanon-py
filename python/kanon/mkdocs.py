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

    from kanon._model import (
        Block,
        Entry,
        FixtureLine,
        Generated,
        Inline,
        NavItem,
        Page,
        Site,
        StepArgument,
        StepLine,
        Target,
    )

STYLESHEET = "assets/kanon.css"
EXTENSIONS = (
    "attr_list",
    "md_in_html",
    "admonition",
    "tables",
    "pymdownx.details",
    "pymdownx.highlight",
    "pymdownx.superfences",
)
MARKDOWN_SPECIAL = "\\`*_[]<>#|{}"
FORMAT = 2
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
            content = _render(page, ids, api=api, generated=self.site["generated"])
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
            text = f"[{text}]({_markdown_link(page_id, definition)})"
        out.append(f"- **{_escape(step['keyword'])}** {text}\n{_argument(step.get('argument'))}\n")
    return "".join(out)


def _readme_links(page: Page, text: str, ids: set[str]) -> str:
    """Point links to a README at the page it opens: Home, or its folder's area page."""
    page_id = page["id"]
    source = page.get("source")
    base = posixpath.dirname(source) if source else posixpath.dirname(page_id)

    def replace(match: re.Match[str]) -> str:
        target, anchor = match.group(1), match.group(2) or ""
        if "://" in target or not target.endswith("README.md"):
            return match.group(0)
        folder = posixpath.dirname(posixpath.normpath(posixpath.join(base, target)))
        if folder in {"", "."}:
            candidates = ["index"]
        else:
            candidates = [f"how-its-built/{folder}/index", f"what-it-does/{folder}/index", f"{folder}/index"]
        found = next((candidate for candidate in candidates if candidate in ids), None)
        if found is None:
            return match.group(0)
        return f"]({posixpath.relpath(found + '.md', posixpath.dirname(page_id) or '.')}{anchor})"

    return README_LINK.sub(replace, text)


def _entries(page_id: str, items: list[Entry]) -> str:
    out = []
    for item in items:
        summary = item.get("summary")
        line = f"- **{_inlines(page_id, item['title'])}**"
        out.append(line + (f"  \n  {summary}\n" if summary else "\n"))
    return "".join(out) + "\n"


def _cards(page_id: str, items: list[Entry]) -> str:
    # Material's grid cards: a list inside a "grid cards" block.
    body = "".join(
        f"-   **{_inlines(page_id, item['title'])}**\n\n"
        + (f"    {item['summary']}\n\n" if item.get("summary") else "")
        for item in items
    )
    return f'<div class="grid cards" markdown>\n\n{body}</div>\n\n'


def _fixture_list(page_id: str, items: list[FixtureLine], depth: int = 0) -> str:
    out = []
    for item in items:
        name = _code(item["name"])
        target = item.get("target")
        text = f"[{name}]({_markdown_link(page_id, target)})" if target else name
        library = item.get("library")
        summary = item.get("summary")
        line = (
            "    " * depth
            + f"- {text}"
            + (f" ({_escape(library)})" if library else "")
            + (f": {summary}" if summary else "")
        )
        out.append(line + "\n" + _fixture_list(page_id, item["children"], depth + 1))
    return "".join(out)


def _table(header: list[str], rows: list[list[str]]) -> str:
    def row(cells: list[str]) -> str:
        # A cell may hold a line break (Gherkin's \n): it stays inside its cell.
        return "| " + " | ".join(_escape(cell).replace("\n", "<br>") for cell in cells) + " |\n"

    return row(header) + "| " + " | ".join("---" for _ in header) + " |\n" + "".join(row(cells) for cells in rows)


def _definition_heading(anchor: str, keyword: str, title: str) -> str:
    # HTML, so the table of contents leaves step and fixture definitions out.
    return f'<h3 id="{anchor}"><span class="kanon-keyword">{html.escape(keyword)}</span> {title}</h3>\n\n'


def _definition(page_id: str, heading: str, meta: list[list[Inline]], doc: str | None) -> str:
    out = heading + (_meta(page_id, meta) if meta else "")
    return out + (doc.strip() + "\n\n" if doc else "")


def _block(page: Page, block: Block, ids: set[str], *, api: bool) -> str:  # noqa: C901, PLR0911, PLR0912  # one case per block type
    page_id = page["id"]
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
            return _readme_links(page, block["text"].strip(), ids) + "\n\n"
        case "label":
            return f"{_escape(block['text'])}\n{{: .kanon-label }}\n\n"
        case "steps":
            return _steps(page_id, block["steps"])
        case "paragraph":
            return _inlines(page_id, block["text"]) + "\n\n"
        case "implementation":
            # Collapsed, as mkdocstrings shows source code; Pygments highlights it.
            fence = "`" * max([3, *(len(run) + 1 for run in re.findall(r"`+", block["code"]))])
            body = _indent(f"{fence}{block['language']}\n{block['code']}\n{fence}", 4)
            return f'??? quote "Implementation"\n\n{body}\n\n'
        case "examples":
            return f"{_escape(block['title'])}\n{{: .kanon-label }}\n\n" + _table(block["header"], block["rows"]) + "\n"
        case "entries":
            return _entries(page_id, block["items"])
        case "cards":
            return _cards(page_id, block["items"])
        case "fixtures":
            return _fixture_list(page_id, block["items"]) + "\n"
        case "definition":
            code = f"<code>{html.escape(block['expression'])}</code>"
            heading = _definition_heading(block["id"], block["keyword"], code)
            return _definition(page_id, heading, block["meta"], block.get("doc"))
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


def _render(page: Page, ids: set[str], *, api: bool, generated: Generated) -> str:
    """Render one page of the model as Markdown for Material for MkDocs.

    Args:
        page: The page, as in ``pages.json``.
        ids: Every page id of the site, to point README links at their pages.
        api: Whether mkdocstrings renders the Python API sections.
        generated: When and from which commit the site was generated, for the page's last line.

    Returns:
        The page's Markdown.
    """
    out = "" if page["kind"] in {"home", "document"} else f"# {_escape(page['title'])}\n\n"
    blocks = page["blocks"]
    for index, block in enumerate(blocks):
        following = blocks[index + 1] if index + 1 < len(blocks) else None
        # An API section this renderer does not document is left out with its heading.
        api_heading = block["type"] == "heading" and block["id"] == "api"
        empty_api = following is not None and following["type"] == "api" and not _block(page, following, ids, api=api)
        if api_heading and empty_api:
            continue
        out += _block(page, block, ids, api=api)
    return out + _provenance(page, generated)


def _provenance(page: Page, generated: Generated) -> str:
    parts = [f"Generated on {generated['date']}"]
    commit = generated.get("commit")
    if commit:
        parts[0] += f" from commit {_code(commit)}"
    source = page.get("source")
    if source:
        parts.append(f"source {_code(source)}")
    return "\n---\n\n" + " · ".join(parts) + "\n{: .kanon-meta }\n"
