"""Step definitions for the core's shared features, for Python.

Sample projects are written to a temporary folder. ``kanon`` runs in this process; the sample
project's own tests run in a separate pytest process.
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
from kanon import given, then, when
from kanon.__main__ import main
from kanon.steps import _parameter_count

if TYPE_CHECKING:
    from kanon._model import Block, FixtureLine, Inline, Page, Site, StepLine


@dataclass
class Sample:
    """A sample project and what was last run in it."""

    root: Path
    code: int = 0
    output: str = ""
    log: Path = field(init=False)
    step_files: int = 0

    def __post_init__(self) -> None:
        self.log = self.root.parent / "steps.log"

    def write(self, path: str, text: str) -> None:
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    def package(self, folder: str) -> str:
        parts = Path(folder).relative_to("src").parts
        return ".".join(parts)

    def ensure_packages(self, folder: str) -> None:
        current = self.root / "src"
        for part in Path(folder).relative_to("src").parts:
            current = current / part
            init = current / "__init__.py"
            if not init.exists():
                init.parent.mkdir(parents=True, exist_ok=True)
                init.write_text("", encoding="utf-8")


@pytest.fixture
def sample(tmp_path: Path) -> Sample:
    """An empty sample project folder."""
    root = tmp_path / "project"
    root.mkdir()
    return Sample(root)


def pytest_bdd_apply_tag(tag: str, function: object) -> bool | None:
    """Skip scenarios meant for the TypeScript packages only."""
    if tag == "typescript":
        pytest.mark.skip(reason="TypeScript only")(function)
        return True
    if tag in {"python", "fixtures"} or tag.startswith("adr-"):
        return True
    return None


@given("a project")
def _(sample: Sample) -> None:
    sample.write("kanon.toml", "")


@given("the file {string}:")
def _(path: str, docstring: str, sample: Sample) -> None:
    sample.write(path, docstring + "\n")


@given("an empty file {string}")
def _(path: str, sample: Sample) -> None:
    sample.write(path, "")


@given("the file {string} is removed")
def _(path: str, sample: Sample) -> None:
    (sample.root / path).unlink()


def _run(command: str, sample: Sample) -> None:
    arguments = shlex.split(command)
    assert arguments[0] == "kanon"
    stdout, stderr = io.StringIO(), io.StringIO()
    with contextlib.chdir(sample.root), contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        sample.code = main(arguments[1:])
    sample.output = stdout.getvalue() + stderr.getvalue()


@given("I ran {string}")
def _(command: str, sample: Sample) -> None:
    _run(command, sample)


@when("I run {string}")
def _(command: str, sample: Sample) -> None:
    _run(command, sample)


@then("the output is:")
def _(docstring: str, sample: Sample) -> None:
    assert sample.output.rstrip("\n") == docstring.rstrip("\n")


@then("the output is empty")
def _(sample: Sample) -> None:
    assert sample.output == ""


@then("it exits with code {int}")
def _(code: int, sample: Sample) -> None:
    assert sample.code == code


@then("the file {string} is:")
def _(path: str, docstring: str, sample: Sample) -> None:
    assert (sample.root / path).read_text(encoding="utf-8").rstrip("\n") == docstring.rstrip("\n")


# Running the sample project's own tests.

LOGGING = """import json
import os

from kanon import given, then, when


def _log(keyword: str, expression: str, values: list[object]) -> None:
    with open(os.environ["KANON_STEP_LOG"], "a", encoding="utf-8") as log:
        log.write(f"{keyword} {expression} {json.dumps(values, separators=(',', ':'))}\\n")
"""


def _steps_file(sample: Sample, folder: str) -> Path:
    sample.step_files += 1
    return sample.root / folder / f"steps_{sample.step_files}.py"


@given("step definitions in {string}:")
def _(folder: str, datatable: list[list[str]], sample: Sample) -> None:
    lines = [LOGGING]
    for index, (keyword, expression) in enumerate(datatable[1:]):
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
    path = _steps_file(sample, folder)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(lines), encoding="utf-8")


@given("a fixture {string} in {string} documented {string}")
def _(name: str, folder: str, doc: str, sample: Sample) -> None:
    sample.write(
        f"{folder}/fixtures_{name}.py",
        f"import pytest\n\n\n@pytest.fixture\ndef {name}() -> list[str]:\n    {doc!r}\n    return []\n",
    )


@given("a step definition {string} in {string} that uses the fixture {string}")
def _(expression: str, folder: str, fixture: str, sample: Sample) -> None:
    sample.write(
        f"{folder}/steps_{fixture}.py",
        f"from kanon import given\n\n\n@given({expression!r})\ndef _({fixture}: list[str]) -> None:\n"
        f'    """Starts from the {fixture}, still empty."""\n'
        f"    assert {fixture} == []\n",
    )


@given("a step definition {string} in {string} that connects to {string}")
def _(expression: str, folder: str, host: str, sample: Sample) -> None:
    _steps_file(sample, folder).parent.mkdir(parents=True, exist_ok=True)
    sample.write(
        f"{folder}/steps_{sample.step_files}.py",
        "import socket\n\nfrom kanon import when\n\n\n"
        f"@when({expression!r})\n"
        "def _() -> None:\n"
        f"    with socket.create_connection(({host!r}, 80), timeout=1):\n"
        "        pass\n",
    )


@given("a step definition {string} in {string} that connects to a local server")
def _(expression: str, folder: str, sample: Sample) -> None:
    _steps_file(sample, folder)
    sample.write(
        f"{folder}/steps_{sample.step_files}.py",
        "import socket\n\nfrom kanon import when\n\n\n"
        f"@when({expression!r})\n"
        "def _() -> None:\n"
        "    with socket.socket() as server:\n"
        '        server.bind(("127.0.0.1", 0))\n'
        "        server.listen()\n"
        '        with socket.create_connection(("127.0.0.1", server.getsockname()[1]), timeout=1):\n'
        "            pass\n",
    )


@given("code in {string} that calls code in {string}")
def _(caller: str, callee: str, sample: Sample) -> None:
    sample.ensure_packages(callee)
    sample.write(f"{callee}/rates.py", "def rate() -> int:\n    return 2\n")
    sample.write(
        f"{caller}/cart.py",
        f"from {sample.package(callee)} import rates\n\n\n"
        "def price(count: int) -> int:\n    return count * rates.rate()\n",
    )


@given("a step definition {string} in {string} that calls the code in {string}")
def _(expression: str, folder: str, code: str, sample: Sample) -> None:
    _steps_file(sample, folder)
    sample.write(
        f"{folder}/steps_{sample.step_files}.py",
        f"from kanon import when\nfrom {sample.package(code)} import cart\n\n\n"
        f"@when({expression!r})\n"
        "def _() -> None:\n"
        "    assert cart.price(2) == 4\n",
    )


@given("a step definition {string} in {string} that calls the code in {string} with {string} replaced")
def _(expression: str, folder: str, code: str, replaced: str, sample: Sample) -> None:  # noqa: ARG001
    # The sample's cart reaches the replaced folder as `cart.rates`.
    _steps_file(sample, folder)
    sample.write(
        f"{folder}/steps_{sample.step_files}.py",
        "from unittest import mock\n\n"
        f"from kanon import when\nfrom {sample.package(code)} import cart\n\n\n"
        f"@when({expression!r})\n"
        "def _() -> None:\n"
        '    with mock.patch.object(cart, "rates", mock.Mock(rate=lambda: 3)):\n'
        "        assert cart.price(2) == 6\n",
    )


def _test_run(sample: Sample, *options: str) -> None:
    sample.log.write_text("", encoding="utf-8")
    environment = {**os.environ, "KANON_STEP_LOG": str(sample.log)}
    completed = subprocess.run(
        [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-q", *options],
        cwd=sample.root,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )
    sample.code = completed.returncode
    sample.output = completed.stdout + completed.stderr


@when("the tests run")
def _(sample: Sample) -> None:
    _test_run(sample)


@when("the tests run and pages are written")
def _(sample: Sample) -> None:
    _test_run(sample, "--kanon-pages")


def _count(sample: Sample, outcome: str) -> int:
    found = re.search(rf"(\d+) {outcome}", sample.output.splitlines()[-1] if sample.output else "")
    return int(found.group(1)) if found else 0


@then("{int} scenario(s) pass(es)")
def _(count: int, sample: Sample) -> None:
    assert (_count(sample, "passed"), _count(sample, "failed")) == (count, 0), sample.output


@then("{int} scenario(s) fail(s)")
def _(count: int, sample: Sample) -> None:
    assert _count(sample, "failed") == count, sample.output


@then("{int} scenario(s) fail(s) because an outgoing connection was blocked")
def _(count: int, sample: Sample) -> None:
    assert _count(sample, "failed") == count, sample.output
    assert "SocketConnectBlockedError" in sample.output or "SocketBlockedError" in sample.output, sample.output


@then("{int} scenario(s) fail(s) because it ran code from {string}")
def _(count: int, folder: str, sample: Sample) -> None:
    assert _count(sample, "failed") == count, sample.output
    assert f"A unit scenario ran code from another folder: {folder}/" in sample.output, sample.output


@then("the steps ran:")
def _(docstring: str, sample: Sample) -> None:
    assert sample.log.read_text(encoding="utf-8").rstrip("\n") == docstring.rstrip("\n")


def _model(sample: Sample) -> Site:
    site: Site = json.loads((sample.root / ".kanon" / "pages.json").read_text(encoding="utf-8"))
    return site


def _page(sample: Sample, title: str) -> Page:
    pages = [page for page in _model(sample)["pages"] if page["title"] == title]
    assert len(pages) == 1, sorted(page["title"] for page in _model(sample)["pages"])
    return pages[0]


def _plain(inlines: list[Inline]) -> str:
    out = []
    for inline in inlines:
        if inline["type"] == "value":
            out.append(f"[{inline['text']}]")
        elif inline["type"] == "placeholder":
            out.append(f"<{inline['name']}>")
        elif inline["type"] == "link":
            out.append(_plain(inline["text"]))
        else:
            out.append(inline["text"])
    return "".join(out)


def _step_lines(steps: list[StepLine]) -> list[str]:
    lines: list[str] = []
    for step in steps:
        lines.append(f"{step['keyword']} {_plain(step['text'])}")
        argument = step.get("argument")
        if argument and argument["type"] == "doc_string":
            lines.extend("    " + line for line in argument["content"].split("\n"))
        elif argument:
            lines.extend("    | " + " | ".join(row) + " |" for row in argument["rows"])
    return lines


def _fixture_lines(items: list[FixtureLine], depth: int = 0) -> list[str]:
    lines: list[str] = []
    for item in items:
        library = item.get("library")
        summary = item.get("summary")
        text = f"{item['name']} ({library})" if library else item["name"]
        lines.append("  " * depth + f"- {text}" + (f": {summary}" if summary else ""))
        lines.extend(_fixture_lines(item["children"], depth + 1))
    return lines


@then("the page {string} shows the scenario {string}:")
def _(title: str, name: str, docstring: str, sample: Sample) -> None:
    blocks = _page(sample, title)["blocks"]
    for index, block in enumerate(blocks):
        if block["type"] == "heading" and _plain(block["text"]) == name:
            steps = next(b for b in blocks[index + 1 :] if b["type"] == "steps")
            assert steps["type"] == "steps"
            assert "\n".join(_step_lines(steps["steps"])) == docstring.rstrip("\n")
            return
    message = f"no scenario {name!r} on {title}"
    raise AssertionError(message)


@then("the page {string} shows the text {string}")
def _(title: str, text: str, sample: Sample) -> None:
    blocks = _page(sample, title)["blocks"]
    assert any(block["type"] == "markdown" and text in block["text"] for block in blocks), blocks


def _entries(sample: Sample, title: str) -> list[tuple[str, str | None]]:
    """What a page lists: its entries and cards, and its linked headings with the summary under them."""
    blocks = _page(sample, title)["blocks"]
    found: list[tuple[str, str | None]] = []
    for index, block in enumerate(blocks):
        if block["type"] in {"entries", "cards"}:
            found.extend((_plain(item["title"]), item.get("summary")) for item in block["items"])
        elif block["type"] == "heading" and block["level"] == 2 and block["text"][0]["type"] == "link":
            following = [b for b in blocks[index + 1 : index + 3] if b["type"] == "markdown"]
            found.append((_plain(block["text"]), following[0]["text"] if following else None))
    return found


@then("the page {string} lists {string}")
def _(title: str, name: str, sample: Sample) -> None:
    entries = _entries(sample, title)
    assert any(entry == name for entry, _ in entries), entries


@then("the page {string} lists {string}: {string}")
def _(title: str, name: str, summary: str, sample: Sample) -> None:
    entries = _entries(sample, title)
    assert (name, summary) in entries, entries


@then("the page {string} says how it is tested:")
def _(title: str, docstring: str, sample: Sample) -> None:
    blocks = _page(sample, title)["blocks"]
    index = next(i for i, block in enumerate(blocks) if block["type"] == "heading" and block["id"] == "how-it-s-tested")
    paragraph = blocks[index + 1]
    assert paragraph["type"] == "paragraph", paragraph
    lines = [_plain(paragraph["text"])]
    following = blocks[index + 2] if index + 2 < len(blocks) else None
    if following is not None and following["type"] == "fixtures":
        lines.extend(_fixture_lines(following["items"]))
    assert "\n".join(lines) == docstring.rstrip("\n")


def _implementation_after(blocks: list[Block], index: int) -> str:
    following = blocks[index + 1] if index + 1 < len(blocks) else None
    assert following is not None, "no implementation"
    assert following["type"] == "implementation", following
    return following["code"]


@then("the step definition {string} shows its code, without its doc comment")
def _(expression: str, sample: Sample) -> None:
    for page in _model(sample)["pages"]:
        for index, block in enumerate(page["blocks"]):
            if block["type"] == "definition" and block["expression"] == expression:
                code = _implementation_after(page["blocks"], index)
                doc = block.get("doc")
                assert expression in code, code
                assert doc, "the step definition has no doc comment"
                assert doc not in code, code
                return
    message = f"no step definition {expression!r}"
    raise AssertionError(message)


@then("the page {string} shows its code, without its doc comment")
def _(title: str, sample: Sample) -> None:
    blocks = _page(sample, title)["blocks"]
    doc = next(block["text"] for block in blocks if block["type"] == "markdown")
    code = next(block["code"] for block in blocks if block["type"] == "implementation")
    assert title in code, code
    assert doc not in code, code


@then("the decision list shows:")
def _(docstring: str, sample: Sample) -> None:
    lines: list[str] = []
    for block in _page(sample, "Decisions")["blocks"]:
        if block["type"] == "decision":
            lines.append(" · ".join([_plain(block["title"]), *(_plain(item) for item in block["meta"])]))
            summary = block.get("summary")
            if summary:
                lines.append(summary)
    assert "\n".join(lines) == docstring.rstrip("\n")


@then("the page {string} lists the scenario {string} from {string}")
def _(title: str, name: str, source: str, sample: Sample) -> None:
    blocks = _page(sample, title)["blocks"]
    for index, block in enumerate(blocks):
        if block["type"] == "heading" and _plain(block["text"]) == source:
            links = blocks[index + 1]
            assert links["type"] == "links", links
            assert any(_plain(item) == name for item in links["items"]), links
            return
    message = f"no scenarios from {source!r} on {title}"
    raise AssertionError(message)


@when("the documentation site is built")
def _(sample: Sample) -> None:
    config = "site_name: Shop\ndocs_dir: .kanon\ntheme:\n  name: material\nplugins:\n  - search\n  - kanon\n"
    sample.write("mkdocs.yml", config)
    completed = subprocess.run(
        [sys.executable, "-m", "mkdocs", "build", "--strict", "--quiet"],
        cwd=sample.root,
        capture_output=True,
        text=True,
        check=False,
        env={**os.environ, "DISABLE_MKDOCS_2_WARNING": "true", "NO_MKDOCS_2_WARNING": "1"},
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr


@then("the site's page {string} reads {string}")
def _(title: str, text: str, sample: Sample) -> None:
    folder = _page(sample, title)["id"].removesuffix("/index").removesuffix("index")
    page = sample.root / "site" / folder / "index.html"
    content = re.sub(r"<[^>]+>", " ", page.read_text(encoding="utf-8"))
    assert text in content, content[:2000]


@when("the tests of {string} run and save their report as {string}")
def _(path: str, name: str, sample: Sample) -> None:
    _test_run(sample, path, "--kanon-report", name)


@then("no pages are written")
def _(sample: Sample) -> None:
    assert not (sample.root / ".kanon" / "pages.json").exists(), sample.output
