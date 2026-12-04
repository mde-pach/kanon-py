"""The sample project every scenario of this package works on, shared by every tests folder.

A scenario writes a small project to a temporary folder, runs what the package offers on it (the
``kanon`` command, pytest with the plugin, MkDocs with the plugin) and reads what came out.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import re
import shlex
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from kanon._model import Block, Inline, NavItem, Page, Site, StepLine

# The steps a sample project's step definitions log, so a scenario can check what ran.
LOGGING = """import json
import os

from kanon import given, then, when


def _log(keyword: str, expression: str, values: list[object]) -> None:
    with open(os.environ["KANON_STEP_LOG"], "a", encoding="utf-8") as log:
        log.write(f"{keyword} {expression} {json.dumps(values, separators=(',', ':'))}\\n")
"""


def plain(inlines: list[Inline]) -> str:
    """A line of the model as text: matched values in brackets, Outline columns in angle brackets."""
    out = []
    for inline in inlines:
        if inline["type"] == "value":
            out.append(f"[{inline['text']}]")
        elif inline["type"] == "placeholder":
            out.append(f"<{inline['name']}>")
        elif inline["type"] == "link":
            out.append(plain(inline["text"]))
        else:
            out.append(inline["text"])
    return "".join(out)


@dataclass
class Sample:
    """A sample project, and what was last run in it."""

    root: Path
    code: int = 0
    output: str = ""
    log: Path = field(init=False)
    step_files: int = 0

    def __post_init__(self) -> None:
        """Keep the step log beside the project, so the project's own files stay as written."""
        self.log = self.root.parent / "steps.log"

    # Writing the project.

    def write(self, path: str, text: str) -> None:
        """Write a file of the project, creating its folders."""
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    def remove(self, path: str) -> None:
        """Remove a file of the project."""
        (self.root / path).unlink()

    def _package(self, folder: str) -> str:
        return ".".join(Path(folder).relative_to("src").parts)

    def _ensure_packages(self, folder: str) -> None:
        current = self.root / "src"
        for part in Path(folder).relative_to("src").parts:
            current = current / part
            init = current / "__init__.py"
            if not init.exists():
                init.parent.mkdir(parents=True, exist_ok=True)
                init.write_text("", encoding="utf-8")

    def _steps_file(self, folder: str) -> str:
        self.step_files += 1
        return f"{folder}/steps_{self.step_files}.py"

    def add_steps(self, folder: str, rows: list[list[str]]) -> None:
        """Write step definitions, one per row (keyword, expression), that log the values they receive."""
        from kanon.steps import _parameter_count  # noqa: PLC0415  # the expression's values, as Kanon counts them

        lines = [LOGGING]
        for index, (keyword, expression) in enumerate(rows):
            names = [f"value_{n}" for n in range(_parameter_count(expression))]
            typed = [f"{name}: object" for name in names]
            parameters = ", ".join([*typed, "datatable: list[list[str]] | None = None", "docstring: str | None = None"])
            lines.append(
                f"\n@{keyword.lower()}({expression!r})\n"
                f"def step_{index}({parameters}) -> None:\n"
                f"    values: list[object] = [{', '.join(names)}]\n"
                "    values += [argument for argument in (datatable, docstring) if argument is not None]\n"
                f"    _log({keyword!r}, {expression!r}, values)\n"
            )
        self.write(self._steps_file(folder), "".join(lines))

    def add_fixture(self, name: str, folder: str, doc: str) -> None:
        """Write a fixture returning an empty list, documented with ``doc``."""
        self.write(
            f"{folder}/fixtures_{name}.py",
            f"import pytest\n\n\n@pytest.fixture\ndef {name}() -> list[str]:\n    {doc!r}\n    return []\n",
        )

    def add_step_using_fixture(self, expression: str, folder: str, fixture: str) -> None:
        """Write a documented step definition that receives a fixture."""
        self.write(
            f"{folder}/steps_{fixture}.py",
            f"from kanon import given\n\n\n@given({expression!r})\ndef _({fixture}: list[str]) -> None:\n"
            f'    """Starts from the {fixture}, still empty."""\n'
            f"    assert {fixture} == []\n",
        )

    def add_step_connecting_to(self, expression: str, folder: str, host: str) -> None:
        """Write a step definition that opens a connection to a host."""
        self.write(
            self._steps_file(folder),
            "import socket\n\nfrom kanon import when\n\n\n"
            f"@when({expression!r})\n"
            "def _() -> None:\n"
            f"    with socket.create_connection(({host!r}, 80), timeout=1):\n"
            "        pass\n",
        )

    def add_step_connecting_locally(self, expression: str, folder: str) -> None:
        """Write a step definition that starts a local server and connects to it."""
        self.write(
            self._steps_file(folder),
            "import socket\n\nfrom kanon import when\n\n\n"
            f"@when({expression!r})\n"
            "def _() -> None:\n"
            "    with socket.socket() as server:\n"
            '        server.bind(("127.0.0.1", 0))\n'
            "        server.listen()\n"
            '        with socket.create_connection(("127.0.0.1", server.getsockname()[1]), timeout=1):\n'
            "            pass\n",
        )

    def add_code_calling(self, caller: str, callee: str) -> None:
        """Write a cart in one folder whose price uses a rate from another."""
        self._ensure_packages(callee)
        self.write(f"{callee}/rates.py", "def rate() -> int:\n    return 2\n")
        self.write(
            f"{caller}/cart.py",
            f"from {self._package(callee)} import rates\n\n\n"
            "def price(count: int) -> int:\n    return count * rates.rate()\n",
        )

    def add_step_calling(self, expression: str, folder: str, code: str) -> None:
        """Write a step definition that prices a cart with the folder's real code."""
        self.write(
            self._steps_file(folder),
            f"from kanon import when\nfrom {self._package(code)} import cart\n\n\n"
            f"@when({expression!r})\n"
            "def _() -> None:\n"
            "    assert cart.price(2) == 4\n",
        )

    def add_step_calling_with_replacement(self, expression: str, folder: str, code: str) -> None:
        """Write a step definition that prices a cart with the other folder's rate replaced."""
        self.write(
            self._steps_file(folder),
            "from unittest import mock\n\n"
            f"from kanon import when\nfrom {self._package(code)} import cart\n\n\n"
            f"@when({expression!r})\n"
            "def _() -> None:\n"
            '    with mock.patch.object(cart, "rates", mock.Mock(rate=lambda: 3)):\n'
            "        assert cart.price(2) == 6\n",
        )

    # Running what the package offers.

    def run(self, command: str) -> None:
        """Run the ``kanon`` command in the project, in this process."""
        from kanon.command import main  # noqa: PLC0415  # the command, as the package installs it

        arguments = shlex.split(command)
        assert arguments[0] == "kanon", command
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.chdir(self.root), contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            self.code = main(arguments[1:])
        self.output = stdout.getvalue() + stderr.getvalue()

    def run_tests(self, *options: str) -> None:
        """Run the project's tests with pytest, in a process of their own."""
        self.log.write_text("", encoding="utf-8")
        completed = subprocess.run(
            [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-q", *options],
            cwd=self.root,
            env={**os.environ, "KANON_STEP_LOG": str(self.log)},
            capture_output=True,
            text=True,
            check=False,
        )
        self.code = completed.returncode
        self.output = completed.stdout + completed.stderr

    def count(self, outcome: str) -> int:
        """How many tests the last run reports as ``passed`` or ``failed``."""
        found = re.search(rf"(\d+) {outcome}", self.output.splitlines()[-1] if self.output else "")
        return int(found.group(1)) if found else 0

    def steps_ran(self) -> str:
        """What the sample's step definitions logged."""
        return self.log.read_text(encoding="utf-8")

    def build_site(self) -> None:
        """Build the project's site with MkDocs and the plugin, failing on any warning."""
        config = (
            "site_name: Shop\ndocs_dir: .kanon\ntheme:\n  name: material\nplugins:\n  - search\n  - kanon\n"
            "  - mkdocstrings:\n      handlers:\n        python:\n          paths: [src]\n"
        )
        self.write("mkdocs.yml", config)
        completed = subprocess.run(
            [sys.executable, "-m", "mkdocs", "build", "--strict", "--quiet"],
            cwd=self.root,
            capture_output=True,
            text=True,
            check=False,
            env={**os.environ, "DISABLE_MKDOCS_2_WARNING": "true", "NO_MKDOCS_2_WARNING": "1"},
        )
        assert completed.returncode == 0, completed.stdout + completed.stderr

    def site_page(self, title: str) -> str:
        """The text of a page of the built site."""
        return re.sub(r"<[^>]+>", " ", self.site_html(title))

    def site_html(self, title: str) -> str:
        """The HTML of a page of the built site."""
        folder = self.page(title)["id"].removesuffix("/index").removesuffix("index")
        return (self.root / "site" / folder / "index.html").read_text(encoding="utf-8")

    # Reading the documentation model.

    def has_pages(self) -> bool:
        """Whether the run wrote the documentation model."""
        return (self.root / ".kanon" / "pages.json").exists()

    def model(self) -> Site:
        """The documentation model the run wrote."""
        site: Site = json.loads((self.root / ".kanon" / "pages.json").read_text(encoding="utf-8"))
        return site

    def page(self, title: str) -> Page:
        """The one page with this title."""
        pages = [page for page in self.model()["pages"] if page["title"] == title]
        assert len(pages) == 1, sorted(page["title"] for page in self.model()["pages"])
        return pages[0]

    def nav_section(self, title: str) -> NavItem:
        """The section of the site's navigation with this title."""
        sections = [item for item in self.model()["nav"] if item["title"] == title]
        assert len(sections) == 1, [item["title"] for item in self.model()["nav"]]
        return sections[0]

    def nav_outline(self, items: list[NavItem], depth: int = 0) -> str:
        """Navigation items, one title per line, each indented under its section."""
        return "\n".join(
            line
            for item in items
            for line in ["  " * depth + item["title"], self.nav_outline(item["children"], depth + 1)]
            if line
        )

    def scenario_lines(self, title: str, name: str) -> str:
        """A scenario's steps on a page, one per line, with their doc strings and data tables."""
        blocks = self.page(title)["blocks"]
        for index, block in enumerate(blocks):
            if block["type"] == "heading" and plain(block["text"]) == name:
                steps = next(b for b in blocks[index + 1 :] if b["type"] == "steps")
                assert steps["type"] == "steps"
                return "\n".join(_step_lines(steps["steps"]))
        message = f"no scenario {name!r} on {title}"
        raise AssertionError(message)

    def texts(self, title: str) -> list[str]:
        """The hand-written Markdown of a page."""
        return [block["text"] for block in self.page(title)["blocks"] if block["type"] == "markdown"]

    def entries(self, title: str) -> list[tuple[str, str | None]]:
        """What a page lists, with each entry's summary."""
        return [
            (plain(item["title"]), item.get("summary"))
            for block in self.page(title)["blocks"]
            if block["type"] == "entries"
            for item in block["items"]
        ]

    def opened_step(self, title: str, expression: str) -> StepLine:
        """The step of a page whose text is the expression, with the step definition it opens on."""
        for block in self.page(title)["blocks"]:
            if block["type"] == "steps":
                for step in block["steps"]:
                    if plain(step["text"]) == expression and step.get("detail"):
                        return step
        message = f"no step {expression!r} with its step definition on {title}"
        raise AssertionError(message)

    def fixture_section(self, title: str, name: str) -> list[Block]:
        """The blocks of a fixture at the end of a page: its heading's, up to the next heading."""
        blocks = self.page(title)["blocks"]
        start = next(i for i, block in enumerate(blocks) if block["type"] == "heading" and block["id"] == "fixtures")
        for index in range(start + 1, len(blocks)):
            block = blocks[index]
            if block["type"] == "heading" and block["text"] and plain(block["text"][:1]) == name:
                end = next((i for i in range(index + 1, len(blocks)) if blocks[i]["type"] == "heading"), len(blocks))
                return blocks[index:end]
        message = f"no fixture {name!r} at the end of {title}"
        raise AssertionError(message)

    def decision_lines(self) -> str:
        """The decision list: each record's title and status line, then its chosen option."""
        lines: list[str] = []
        for block in self.page("Decisions")["blocks"]:
            if block["type"] == "decision":
                lines.append(" · ".join([plain(block["title"]), *(plain(item) for item in block["meta"])]))
                summary = block.get("summary")
                if summary:
                    lines.append(summary)
        return "\n".join(lines)

    def scenarios_shown_by(self, title: str, source: str) -> list[str]:
        """The scenarios a decision's page lists from one Feature."""
        blocks = self.page(title)["blocks"]
        for index, block in enumerate(blocks):
            if block["type"] == "heading" and plain(block["text"]) == source:
                links = blocks[index + 1]
                assert links["type"] == "links", links
                return [plain(item) for item in links["items"]]
        message = f"no scenarios from {source!r} on {title}"
        raise AssertionError(message)


def _step_lines(steps: list[StepLine]) -> list[str]:
    """Each step as a line, its doc string or data table indented under it."""
    lines: list[str] = []
    for step in steps:
        lines.append(f"{step['keyword']} {plain(step['text'])}")
        argument = step.get("argument")
        if argument and argument["type"] == "doc_string":
            lines.extend("    " + line for line in argument["content"].split("\n"))
        elif argument:
            lines.extend("    | " + " | ".join(row) + " |" for row in argument["rows"])
    return lines


@pytest.fixture
def sample(tmp_path: Path) -> Sample:
    """An empty sample project, in a temporary folder removed after the scenario."""
    root = tmp_path / "project"
    root.mkdir()
    return Sample(root)
