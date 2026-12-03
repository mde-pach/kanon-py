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


@given("an empty file {string}")
def _(path: str, sample: Sample) -> None:
    sample.write(path, "")


@given("the file {string} is removed")
def _(path: str, sample: Sample) -> None:
    sample.remove(path)


@given("I ran {string}")
def _(command: str, sample: Sample) -> None:
    sample.run(command)


@given("step definitions in {string}:")
def _(folder: str, datatable: list[list[str]], sample: Sample) -> None:
    sample.add_steps(folder, datatable[1:])


@when("I run {string}")
def _(command: str, sample: Sample) -> None:
    sample.run(command)


@when("the tests of {string} run and save their report as {string}")
def _(path: str, name: str, sample: Sample) -> None:
    sample.run_tests(path, "--kanon-report", name)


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


@then("the page {string} shows the scenario {string}:")
def _(title: str, name: str, docstring: str, sample: Sample) -> None:
    assert sample.scenario_lines(title, name) == docstring.rstrip("\n")
