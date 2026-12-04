"""The types of the documentation model, generated from the JSON Schema of the core by datamodel-code-generator."""

from __future__ import annotations

from typing import Literal, NotRequired, TypeAlias, TypedDict


class Generated(TypedDict):
    """
    When and from what the site was generated, for the line every page ends with.
    """

    date: str
    """
    The day the pages were written, `YYYY-MM-DD`.
    """
    commit: NotRequired[str | None]
    """
    The commit checked out, when the project is a Git repository.
    """
    commit_url: NotRequired[str | None]
    """
    That commit in the repository's web view, when its remote is known.
    """


PageKind: TypeAlias = Literal[
    'home',
    'document',
    'entry_points',
    'internals',
    'entry_point',
    'area',
    'feature',
    'module',
    'by_tag',
    'decisions',
    'decision',
    'about',
]


class MarkdownBlock(TypedDict):
    """
    Hand-written Markdown (a README, a custom document, a record's body, a doc comment,
    a Feature's description), included as written.
    """

    type: Literal['markdown']
    text: str


class LabelBlock(TypedDict):
    """
    A short label above a list of steps, such as "Background".
    """

    type: Literal['label']
    text: str


class ExamplesBlock(TypedDict):
    """
    One Examples block of a Scenario Outline: its title, and its table as Gherkin has it.
    """

    type: Literal['examples']
    title: str
    header: list[str]
    rows: list[list[str]]


class TextInline(TypedDict):
    """
    A piece of text in a line.
    """

    type: Literal['text']
    text: str


class CodeInline(TypedDict):
    """
    A piece of text in a line.
    """

    type: Literal['code']
    text: str


class ValueInline(TypedDict):
    """
    A value a step matched, shown emphasised.
    """

    type: Literal['value']
    text: str


class PlaceholderInline(TypedDict):
    """
    A Scenario Outline's `<column>`.
    """

    type: Literal['placeholder']
    name: str


class PageTarget(TypedDict):
    """
    Another page, or a place on it.
    """

    type: Literal['page']
    page: str
    anchor: NotRequired[str | None]


class AnchorTarget(TypedDict):
    """
    A place on the same page.
    """

    type: Literal['anchor']
    anchor: str


class UrlTarget(TypedDict):
    """
    Another site.
    """

    type: Literal['url']
    url: str


Target: TypeAlias = PageTarget | AnchorTarget | UrlTarget
"""
Where a link goes.
"""


class DocStringArgument(TypedDict):
    """
    A step's doc string or data table.
    """

    type: Literal['doc_string']
    content: str
    media_type: NotRequired[str | None]


class DataTableArgument(TypedDict):
    """
    A step's doc string or data table.
    """

    type: Literal['data_table']
    rows: list[list[str]]


StepArgument: TypeAlias = DocStringArgument | DataTableArgument
"""
A step's doc string or data table.
"""


CodeLinkKind: TypeAlias = Literal['fixture', 'support', 'concept']


class ApiModule(TypedDict):
    """
    A module or file whose doc comments the API section shows.
    """

    language: str
    """
    `python` or `typescript`.
    """
    name: str
    """
    The Python module (`shop.cart`) or the file, relative to the project root.
    """
    path: str
    """
    The file, relative to the project root.
    """


class NavItem(TypedDict):
    """
    The navigation: sections and pages, in order.
    """

    title: str
    page: NotRequired[str | None]
    """
    The page it opens, if any; a section without one only groups its children.
    """
    children: list[NavItem]
    muted: bool
    """
    Shown greyed out, as superseded decision records are.
    """


class ApiBlock(TypedDict):
    """
    The folder's code, documented by the language's documentation tool.
    """

    type: Literal['api']
    modules: list[ApiModule]


class CodeLink(TypedDict):
    """
    A name in source code that leads to where it is defined.
    """

    name: str
    """
    The name as the code writes it, such as `cart` or `@given`.
    """
    kind: CodeLinkKind
    signature_only: bool
    """
    Linked only in the function's first line, not where its body uses it.
    """
    target: Target


class SourceCode(TypedDict):
    """
    Source code shown on a page, with the names in it that lead elsewhere.
    """

    language: str
    """
    `python` or `typescript`.
    """
    code: str
    source: NotRequired[str | None]
    """
    Its file and line, shown under it.
    """
    links: list[CodeLink]
    defines: list[str]
    """
    Fixture names it defines, such as pytest-bdd's `target_fixture`, highlighted where they
    are written.
    """


class CodeBlock(TypedDict):
    """
    Source code, such as a fixture's, with its file and line under it.
    """

    type: Literal['code']
    code: SourceCode


class StepDetail(TypedDict):
    """
    The step definition a step ran, shown when the step is opened.
    """

    doc: NotRequired[str | None]
    code: SourceCode


class Site(TypedDict):
    """
    The whole site.
    """

    format: int
    """
    Version of this format. It changes when the model changes in a way renderers must follow.
    """
    generated: Generated
    """
    When and from what the site was generated.
    """
    pages: list[Page]
    nav: list[NavItem]


class Page(TypedDict):
    """
    One page.
    """

    id: str
    """
    The page's path without extension, relative to the site root: `index`, `docs/guide`,
    `src/shop/index`, `docs/decisions/0001-carts-start-empty`. Hand-written pages keep the
    path of their source file, so their relative links keep working.
    """
    title: str
    kind: PageKind
    source: NotRequired[str | None]
    """
    The file the page mostly comes from, relative to the project root.
    """
    source_url: NotRequired[str | None]
    """
    That file in the repository's web view, at the commit checked out.
    """
    blocks: list[Block]


class HeadingBlock(TypedDict):
    """
    A heading. `toc` is false for headings the page's table of contents leaves out.
    """

    type: Literal['heading']
    level: int
    id: str
    text: list[Inline]
    toc: bool


class MetaBlock(TypedDict):
    """
    One line of facts, shown smaller than the text, its items separated by " · ".
    """

    type: Literal['meta']
    items: list[list[Inline]]


class ParagraphBlock(TypedDict):
    """
    A paragraph of generated text.
    """

    type: Literal['paragraph']
    text: list[Inline]


class StepsBlock(TypedDict):
    """
    Steps, one per line.
    """

    type: Literal['steps']
    steps: list[StepLine]


class EntriesBlock(TypedDict):
    """
    A list of pages or places, each with a one-line summary.
    """

    type: Literal['entries']
    items: list[Entry]


class DecisionBlock(TypedDict):
    """
    One entry of the decision list.
    """

    type: Literal['decision']
    id: str
    title: list[Inline]
    meta: list[list[Inline]]
    summary: NotRequired[str | None]
    superseded: bool


class LinksBlock(TypedDict):
    """
    A list of links, such as the scenarios tagged with a decision.
    """

    type: Literal['links']
    items: list[list[Inline]]


Block: TypeAlias = (
    HeadingBlock
    | MetaBlock
    | MarkdownBlock
    | LabelBlock
    | ParagraphBlock
    | StepsBlock
    | ExamplesBlock
    | EntriesBlock
    | CodeBlock
    | ApiBlock
    | DecisionBlock
    | LinksBlock
)
"""
A block of a page, in reading order.
"""


class LinkInline(TypedDict):
    """
    A piece of text in a line.
    """

    type: Literal['link']
    text: list[Inline]
    target: Target


Inline: TypeAlias = (
    TextInline | CodeInline | ValueInline | PlaceholderInline | LinkInline
)
"""
A piece of text in a line.
"""


class StepLine(TypedDict):
    """
    One step of a scenario.
    """

    keyword: str
    """
    The keyword as written: `Given`, `And`, `Soit`.
    """
    text: list[Inline]
    argument: NotRequired[StepArgument | None]
    detail: NotRequired[StepDetail | None]
    """
    The step definition that ran it, when the run reports one.
    """
    id: NotRequired[str | None]
    """
    Its anchor, so a later step's code can lead to it.
    """


class Entry(TypedDict):
    """
    One item of a list of entries.
    """

    title: list[Inline]
    summary: NotRequired[str | None]
    """
    A sentence the project wrote about it, such as the first one of its README.
    """
