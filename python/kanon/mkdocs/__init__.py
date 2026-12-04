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
from mkdocs.plugins import BasePlugin, event_priority
from mkdocs.structure.files import File, Files

from kanon._project import load

if TYPE_CHECKING:
    from mkdocs.config.defaults import MkDocsConfig

    from kanon._model import (
        Block,
        Entry,
        Generated,
        Inline,
        NavItem,
        Page,
        Site,
        SourceCode,
        StepArgument,
        StepDetail,
        StepLine,
        Target,
    )

STYLESHEET = "assets/kanon.css"
SCRIPT = "assets/kanon.js"
CODE_LINKS = re.compile(r"<!-- kanon-links (.*?) -->(.*?</code>)", re.DOTALL)
EXTENSIONS = (
    "attr_list",
    "md_in_html",
    "admonition",
    "tables",
    "pymdownx.details",
    "pymdownx.highlight",
    "pymdownx.superfences",
    "pymdownx.inlinehilite",
    "toc",
)
# Material's light and dark schemes, switched by the reader, following their system at first:
# a project's own palette replaces them.
PALETTE = [
    {
        "media": "(prefers-color-scheme: light)",
        "scheme": "default",
        "primary": "indigo",
        "accent": "indigo",
        "toggle": {"icon": "material/brightness-7", "name": "Switch to dark mode"},
    },
    {
        "media": "(prefers-color-scheme: dark)",
        "scheme": "slate",
        "primary": "indigo",
        "accent": "indigo",
        "toggle": {"icon": "material/brightness-4", "name": "Switch to light mode"},
    },
]
# Material's features the site is laid out with: tabs for its sections, each section's page
# opening it, the navigation expanded, and code to copy.
FEATURES = (
    "navigation.instant",
    "navigation.instant.progress",
    "navigation.tracking",
    "navigation.tabs",
    "navigation.expand",
    "navigation.indexes",
    "navigation.top",
    "navigation.footer",
    "search.suggest",
    "search.highlight",
    "content.code.copy",
    "toc.follow",
)
MARKDOWN_SPECIAL = "\\`*_[]<>#|{}"
FORMAT = 3
ROLES = "kanon.mkdocs.roles:SphinxRoles"
TEMPLATES = Path(__file__).parent / "templates"
# How mkdocstrings documents a folder's code, as the code reference was reviewed: the signature
# heads each name, its types link, and the source is one tab away.
API_OPTIONS = {
    "heading_level": 3,
    "show_root_heading": False,
    "members_order": "source",
    "group_by_category": False,
    "docstring_section_style": "list",
    "separate_signature": True,
    "show_signature_annotations": True,
    "signature_crossrefs": True,
    "merge_init_into_class": True,
    "show_source": True,
    "show_bases": True,
    "show_labels": False,
    "show_symbol_type_heading": True,
    "show_symbol_type_toc": True,
    # The page's title names the module already.
    "show_root_toc_entry": False,
}


def _configure_mkdocstrings(config: MkDocsConfig) -> None:
    """Set mkdocstrings' defaults for Kanon's pages: its templates, the code's folder, which names are shown.

    Args:
        config: The MkDocs configuration.
    """
    mkdocstrings = config.plugins.get("mkdocstrings")
    if mkdocstrings is None:
        return
    # Kanon's templates lay the code out; Python's own documentation is linked from types.
    if not mkdocstrings.config.get("custom_templates"):
        mkdocstrings.config["custom_templates"] = str(TEMPLATES)
    python = mkdocstrings.config["handlers"].setdefault("python", {})
    # The code is where kanon.toml says it is.
    project = load(str(Path(config.config_file_path).parent))
    if project is not None:
        python.setdefault("paths", [str(project.root / project.source)])
    python.setdefault("inventories", ["https://docs.python.org/3/objects.inv"])
    options = python.setdefault("options", {})
    # Every name the filters keep is documented, with a docstring or without: a page
    # that left out the undocumented ones would not show all the code it is about.
    options.setdefault("show_if_no_docstring", True)
    # mkdocstrings' own filters, and `__all__`, which lists names rather than being one.
    options.setdefault("filters", ["!^_[^_]", "!^__all__$"])
    # Docstrings written for Sphinx name objects with roles: shown as code, and linked.
    extensions = options.setdefault("extensions", [])
    if ROLES not in extensions:
        extensions.append(ROLES)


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

    # Before mkdocstrings reads its own configuration, so that it finds Kanon's templates.
    @event_priority(50)
    def on_config(self, config: MkDocsConfig) -> MkDocsConfig:
        """Load the model, turn on the extensions and features its pages need, and set the navigation.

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
        config.mdx_configs.setdefault("toc", {}).setdefault("permalink", True)
        features = config.theme.get("features") or []
        config.theme["features"] = [*features, *(feature for feature in FEATURES if feature not in features)]
        if not config.theme.get("palette"):
            config.theme["palette"] = PALETTE
        config.extra_css.append(STYLESHEET)
        config.extra_javascript.append(SCRIPT)
        if not config.nav:
            config.nav = [_nav_item(item) for item in site["nav"]]
        _configure_mkdocstrings(config)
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
        api = "mkdocstrings" in config.plugins
        for page in self.site["pages"]:
            content = _render(page, api=api, generated=self.site["generated"])
            files.append(File.generated(config, page["id"] + ".md", content=content))
        css = (Path(__file__).parent / "kanon.css").read_text(encoding="utf-8")
        files.append(File.generated(config, STYLESHEET, content=css))
        script = (Path(__file__).parent / "kanon.js").read_text(encoding="utf-8")
        files.append(File.generated(config, SCRIPT, content=script))
        return files

    def on_page_content(self, html_text: str, **_: object) -> str:
        """Make the names a code block links to into links, once Pygments has highlighted it.

        Args:
            html_text: The page's HTML.

        Returns:
            The HTML, with those names linked.
        """
        return CODE_LINKS.sub(_link_names, html_text)

    # After mkdocs-autorefs, which writes the links to other projects' documentation.
    @event_priority(-100)
    def on_post_page(self, output: str, *, config: MkDocsConfig, **_: object) -> str:
        """Open the links that leave the site in a new tab.

        Args:
            output: The page's HTML.
            config: The site's configuration, whose `site_url` says which links stay on the site.

        Returns:
            The HTML, with each link to another site opening in a new tab.
        """
        return _external_links(output, config.site_url or "")


EXTERNAL_LINK = re.compile(r'<a (?![^>]*\btarget=)([^>]*\bhref="(https?://[^"]+)")')


def _external_links(html_text: str, site_url: str) -> str:
    """Open the links that leave the site in a new tab, as `target="_blank"` does.

    Args:
        html_text: The page's HTML.
        site_url: The site's own address: links under it stay in the tab.

    Returns:
        The HTML, with each link to another site opening in a new tab.
    """

    def new_tab(match: re.Match[str]) -> str:
        if site_url and match.group(2).startswith(site_url):
            return match.group(0)
        return f'<a target="_blank" rel="noopener" {match.group(1)}'

    return EXTERNAL_LINK.sub(new_tab, html_text)


def _link_names(match: re.Match[str]) -> str:
    data = json.loads(html.unescape(match.group(1)))
    code = match.group(2)
    # The decorators and signature: up to the end of the first `def` or `class` line. The body follows.
    found = [i for i in (code.find('<span class="k">def</span>'), code.find('<span class="k">class</span>')) if i >= 0]
    end = code.find("\n", min(found)) if found else -1
    parts = ["", code[:end], code[end:]] if end >= 0 else ["", "", code]
    for link in data["links"]:
        name = re.escape(link["name"])
        anchor = f'<a class="kanon-{link["kind"]}" href="{html.escape(link["href"])}">{link["name"]}</a>'
        pattern = re.compile(rf'<span class="(?:n|nd|nb)">{name}</span>')
        for index in [1] if link["signature_only"] else [1, 2]:
            parts[index] = pattern.sub(anchor, parts[index])
    code = "".join(parts)
    for name in data["defines"]:
        for quote in ('"', "&quot;", "'", "&#39;"):
            token = f"{quote}{name}{quote}"
            code = code.replace(f">{token}</span>", f'><span class="kanon-defines">{token}</span></span>')
    return code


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
    # Angle brackets become entities: Markdown keeps a backslash before them.
    entities = {"<": "&lt;", ">": "&gt;"}
    return "".join(entities.get(char) or ("\\" + char if char in MARKDOWN_SPECIAL else char) for char in text)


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
                # Highlighted, so it is not mistaken for the step's bold keyword. Markdown still
                # reads inside a span, so the text is escaped for it too.
                out.append(f'<span class="kanon-value">{_escape(inline["text"])}</span>')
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
                out.append(f'<span class="kanon-value">{html.escape(inline["text"])}</span>')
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
        # A data table reads as a list, like the steps: its first row names the columns, as
        # Cucumber's tables do, and each other row is an item. Empty cells are left out.
        rows = argument["rows"]
        if not rows:
            return ""
        items = "".join("- " + " · ".join(_code(cell) for cell in row if cell) + "\n" for row in rows[1:])
        names = " · ".join(_escape(cell) for cell in rows[0] if cell)
        body = f"{names}\n{{: .kanon-label }}\n\n{items}"
    return "\n" + _indent(body, 4) + "\n"


def _steps(page_id: str, steps: list[StepLine]) -> str:
    # Every item is followed by a blank line, so every step list is spaced alike, with doc
    # strings or without.
    out = []
    for step in steps:
        detail = step.get("detail")
        if detail:
            out.append(_step_detail(page_id, step, detail))
            continue
        text = _inlines(page_id, step["text"])
        out.append(f"- **{_escape(step['keyword'])}** {text}\n{_argument(step.get('argument'))}\n")
    return "".join(out)


def _fence(code: str, language: str) -> str:
    fence = "`" * max([3, *(len(run) + 1 for run in re.findall(r"`+", code))])
    return f"{fence}{language}\n{code}\n{fence}"


def _source(page_id: str, source: SourceCode) -> str:
    # The names that lead elsewhere are linked once Pygments has highlighted the code.
    links = [{**link, "href": _html_link(page_id, link["target"])} for link in source["links"]]
    data = html.escape(json.dumps({"links": links, "defines": source["defines"]}))
    out = f"<!-- kanon-links {data} -->\n\n{_fence(source['code'], source['language'])}\n\n"
    where = source.get("source")
    if where:
        out += f"{_code(where)}\n{{: .kanon-meta .kanon-source }}\n\n"
    return out


def _step_detail(page_id: str, step: StepLine, detail: StepDetail) -> str:
    # The step stays one line; opening it shows the step definition that ran it.
    summary = f"<strong>{html.escape(step['keyword'])}</strong> {_html_inlines(page_id, step['text'])}"
    doc = detail.get("doc")
    body = (doc.strip() + "\n\n" if doc else "") + _source(page_id, detail["code"])
    anchor = f' id="{step["id"]}"' if step.get("id") else ""
    out = f'<details class="kanon-step"{anchor} markdown>\n<summary>{summary}</summary>\n\n{body}</details>\n\n'
    argument = _argument(step.get("argument"))
    if argument:
        out += f'<div class="kanon-step-argument" markdown>\n{argument.replace(chr(10) + "    ", chr(10))}\n</div>\n\n'
    return out


def _entries(page_id: str, items: list[Entry]) -> str:
    out = []
    for item in items:
        summary = item.get("summary")
        line = f"- **{_inlines(page_id, item['title'])}**"
        out.append(line + (f"  \n  {summary}\n" if summary else "\n"))
    return "".join(out) + "\n"


def _block(page: Page, block: Block, *, api: bool) -> str:  # noqa: C901, PLR0911, PLR0912  # one case per block type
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
            return block["text"].strip() + "\n\n"
        case "label":
            return f"{_escape(block['text'])}\n{{: .kanon-label }}\n\n"
        case "steps":
            return _steps(page_id, block["steps"])
        case "paragraph":
            return _inlines(page_id, block["text"]) + "\n\n"
        case "examples":
            # A list, like a step's data table: the header names the columns, each row is an item.
            names = " · ".join(_escape(cell) for cell in block["header"])
            items = "".join("- " + " · ".join(_code(cell) for cell in row) + "\n" for row in block["rows"])
            return f"{_escape(block['title'])} ({names})\n{{: .kanon-label }}\n\n{items}\n"
        case "entries":
            return _entries(page_id, block["items"])
        case "api":
            if not api:
                return ""
            options = "".join(f"      {key}: {json.dumps(value)}\n" for key, value in API_OPTIONS.items())
            return "".join(
                f"::: {module['name']}\n    options:\n{options}\n"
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
        case "code":
            return _source(page_id, block["code"])
        case "links":
            return "".join(f"- {_inlines(page_id, item)}\n" for item in block["items"]) + "\n"
        case unknown:
            assert_never(unknown)


def _render(page: Page, *, api: bool, generated: Generated) -> str:
    """Render one page of the model as Markdown for Material for MkDocs.

    Args:
        page: The page, as in ``pages.json``.
        api: Whether mkdocstrings renders the Python API sections.
        generated: When and from which commit the site was generated, for the page's last line.

    Returns:
        The page's Markdown.
    """
    out = "" if page["kind"] in {"home", "document"} else f"# {_escape(page['title'])}\n\n"
    if page["kind"] == "home":
        # The home page has no sidebar, as Material lays out a landing page: its tab holds only it.
        out = "---\nhide:\n  - navigation\n---\n\n" + out
    blocks = page["blocks"]
    for index, block in enumerate(blocks):
        following = blocks[index + 1] if index + 1 < len(blocks) else None
        # An API section this renderer does not document is left out with its heading.
        api_heading = block["type"] == "heading" and following is not None and following["type"] == "api"
        empty_api = following is not None and following["type"] == "api" and not _block(page, following, api=api)
        if api_heading and empty_api:
            continue
        out += _block(page, block, api=api)
    return out + _provenance(page, generated)


def _provenance(page: Page, generated: Generated) -> str:
    commit = generated.get("commit")
    commit_url = generated.get("commit_url")
    line = f"Generated on {generated['date']}"
    if commit:
        shown = _code(commit)
        line += f" from commit [{shown}]({commit_url})" if commit_url else f" from commit {shown}"
    source = page.get("source")
    # A Feature's page shows its file at the top already.
    if source and page["kind"] != "feature":
        source_url = page.get("source_url")
        shown = _code(source)
        line += f" · source [{shown}]({source_url})" if source_url else f" · source {shown}"
    return "\n---\n\n" + line + "\n{: .kanon-meta }\n"
