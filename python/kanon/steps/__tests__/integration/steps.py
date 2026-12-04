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


@given("step definitions in {string}:")
def _(folder: str, datatable: list[list[str]], sample: Sample) -> None:
    sample.add_steps(folder, datatable[1:])


@when("the tests run")
def _(sample: Sample) -> None:
    sample.run_tests()


@then("{int} scenario(s) pass(es)")
def _(count: int, sample: Sample) -> None:
    assert (sample.count("passed"), sample.count("failed")) == (count, 0), sample.output


@then("{int} scenario(s) fail(s)")
def _(count: int, sample: Sample) -> None:
    assert sample.count("failed") == count, sample.output


@then("the steps ran:")
def _(docstring: str, sample: Sample) -> None:
    assert sample.steps_ran().rstrip("\n") == docstring.rstrip("\n")
