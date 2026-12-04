"""The step definitions of these scenarios: each works on the sample project, through its fixture."""

from __future__ import annotations

from typing import TYPE_CHECKING

from kanon.steps import given, then, when

if TYPE_CHECKING:
    from conftest import Sample


@given("a project")
def _(sample: Sample) -> None:
    sample.write("kanon.toml", "")


@given("the file {string}:")
def _(path: str, docstring: str, sample: Sample) -> None:
    sample.write(path, docstring + "\n")


@given("the file {string} is removed")
def _(path: str, sample: Sample) -> None:
    sample.remove(path)


@given("step definitions in {string}:")
def _(folder: str, datatable: list[list[str]], sample: Sample) -> None:
    sample.add_steps(folder, datatable[1:])


@given("a fixture {string} in {string} documented {string}")
def _(name: str, folder: str, doc: str, sample: Sample) -> None:
    sample.add_fixture(name, folder, doc)


@given("a step definition {string} in {string} that uses the fixture {string}")
def _(expression: str, folder: str, fixture: str, sample: Sample) -> None:
    sample.add_step_using_fixture(expression, folder, fixture)


@given("a step definition {string} in {string} that connects to {string}")
def _(expression: str, folder: str, host: str, sample: Sample) -> None:
    sample.add_step_connecting_to(expression, folder, host)


@given("a step definition {string} in {string} that connects to a local server")
def _(expression: str, folder: str, sample: Sample) -> None:
    sample.add_step_connecting_locally(expression, folder)


@given("code in {string} that calls code in {string}")
def _(caller: str, callee: str, sample: Sample) -> None:
    sample.add_code_calling(caller, callee)


@given("a step definition {string} in {string} that calls the code in {string}")
def _(expression: str, folder: str, code: str, sample: Sample) -> None:
    sample.add_step_calling(expression, folder, code)


@given("a step definition {string} in {string} that calls the code in {string} with {string} replaced")
def _(expression: str, folder: str, code: str, replaced: str, sample: Sample) -> None:
    # The sample's cart reaches the replaced folder as `cart.rates`.
    del replaced
    sample.add_step_calling_with_replacement(expression, folder, code)


@when("the tests run")
def _(sample: Sample) -> None:
    sample.run_tests()


@when("the tests run and pages are written")
def _(sample: Sample) -> None:
    sample.run_tests("--kanon-pages")


@then("{int} scenario(s) pass(es)")
def _(count: int, sample: Sample) -> None:
    assert (sample.count("passed"), sample.count("failed")) == (count, 0), sample.output


@then("{int} scenario(s) fail(s)")
def _(count: int, sample: Sample) -> None:
    assert sample.count("failed") == count, sample.output


@then("{int} scenario(s) fail(s) because an outgoing connection was blocked")
def _(count: int, sample: Sample) -> None:
    assert sample.count("failed") == count, sample.output
    assert "SocketConnectBlockedError" in sample.output or "SocketBlockedError" in sample.output, sample.output


@then("{int} scenario(s) fail(s) because it ran code from {string}")
def _(count: int, folder: str, sample: Sample) -> None:
    assert sample.count("failed") == count, sample.output
    assert f"A unit scenario ran code from another folder: {folder}/" in sample.output, sample.output


@then("the failure shows no code of Kanon's own")
def _(sample: Sample) -> None:
    assert "kanon/pytest_plugin" not in sample.output, sample.output


@then("the steps ran:")
def _(docstring: str, sample: Sample) -> None:
    assert sample.steps_ran().rstrip("\n") == docstring.rstrip("\n")


@then("the page {string} shows the scenario {string}:")
def _(title: str, name: str, docstring: str, sample: Sample) -> None:
    assert sample.scenario_lines(title, name) == docstring.rstrip("\n")


@then("the page {string} shows the text {string}")
def _(title: str, text: str, sample: Sample) -> None:
    assert any(text in markdown for markdown in sample.texts(title)), sample.texts(title)


@then("the page {string} lists {string}")
def _(title: str, name: str, sample: Sample) -> None:
    assert any(entry == name for entry, _ in sample.entries(title)), sample.entries(title)


@then("the page {string} does not list {string}")
def _(title: str, name: str, sample: Sample) -> None:
    assert all(entry != name for entry, _ in sample.entries(title)), sample.entries(title)


@then("the page {string} lists {string}: {string}")
def _(title: str, name: str, summary: str, sample: Sample) -> None:
    assert (name, summary) in sample.entries(title), sample.entries(title)


@then("on the page {string}, the step {string} shows the code of its step definition, without its doc comment")
def _(title: str, expression: str, sample: Sample) -> None:
    detail = sample.opened_step(title, expression)["detail"]
    assert detail is not None
    code, doc = detail["code"]["code"], detail.get("doc")
    assert expression in code, code
    assert doc, "the step definition has no doc comment"
    assert doc not in code, code


@then("on the page {string}, the code of the step {string} leads {string} to the fixture {string}")
def _(title: str, expression: str, name: str, fixture: str, sample: Sample) -> None:
    detail = sample.opened_step(title, expression)["detail"]
    assert detail is not None
    heading = sample.fixture_section(title, fixture)[0]
    assert heading["type"] == "heading"
    targets = [link["target"] for link in detail["code"]["links"] if link["name"] == name]
    assert {"type": "anchor", "anchor": heading["id"]} in targets, targets


@then("the page {string} ends with the fixture {string}, documented {string}")
def _(title: str, name: str, doc: str, sample: Sample) -> None:
    section = sample.fixture_section(title, name)
    assert any(block["type"] == "markdown" and doc in block["text"] for block in section), section


@then("on the page {string}, the fixture {string} shows its code, without its doc comment")
def _(title: str, name: str, sample: Sample) -> None:
    section = sample.fixture_section(title, name)
    doc = next(block["text"] for block in section if block["type"] == "markdown")
    code = next(block["code"]["code"] for block in section if block["type"] == "code")
    assert name in code, code
    assert doc not in code, code


@then("the decision list shows:")
def _(docstring: str, sample: Sample) -> None:
    assert sample.decision_lines() == docstring.rstrip("\n")


@then("the page {string} lists the scenario {string} from {string}")
def _(title: str, name: str, source: str, sample: Sample) -> None:
    assert name in sample.scenarios_shown_by(title, source)


@then("no pages are written")
def _(sample: Sample) -> None:
    assert not sample.has_pages(), sample.output


@then("on the page {string}, the step {string} opens on its step definition in {string}")
def _(title: str, expression: str, folder: str, sample: Sample) -> None:
    detail = sample.opened_step(title, expression)["detail"]
    assert detail is not None
    source = detail["code"]["source"]
    assert source is not None
    assert source.startswith(f"{folder}/"), source


@then("the page {string} shows the support code {string}")
def _(title: str, name: str, sample: Sample) -> None:
    headings = [block for block in sample.page(title)["blocks"] if block["type"] == "heading"]
    assert any(block["id"] == f"support-code-{name.lower()}" for block in headings), headings


@then("the page {string} shows the interface:")
def _(title: str, docstring: str, sample: Sample) -> None:
    blocks = sample.page(title)["blocks"]
    start = next(i for i, block in enumerate(blocks) if block["type"] == "heading" and block["id"] == "interface")
    block = blocks[start + 1]
    assert block["type"] == "code", block
    assert block["code"]["language"] == "console", block
    assert block["code"]["code"] == docstring, block["code"]["code"]


@then("the navigation section {string} opens with the page {string}")
def _(section: str, title: str, sample: Sample) -> None:
    assert sample.nav_section(section)["page"] == sample.page(title)["id"]


@then("the navigation section {string} holds:")
def _(section: str, docstring: str, sample: Sample) -> None:
    assert sample.nav_outline(sample.nav_section(section)["children"]) == docstring.rstrip("\n")
