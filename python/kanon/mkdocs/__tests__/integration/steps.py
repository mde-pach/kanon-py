"""The step definitions of these scenarios: each works on the sample project, through its fixture."""

from __future__ import annotations

import re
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


@when("the tests run and pages are written")
def _(sample: Sample) -> None:
    sample.run_tests("--kanon-pages")


@when("the documentation site is built")
def _(sample: Sample) -> None:
    sample.build_site()


@then("the site's page {string} reads {string}")
def _(title: str, text: str, sample: Sample) -> None:
    assert text in sample.site_page(title)


@then("the site's page {string} shows {string} as code, linked to {string}")
def _(title: str, name: str, identifier: str, sample: Sample) -> None:
    html = sample.site_html(title)
    link = re.compile(rf'<a [^>]*href="[^"]*#{re.escape(identifier)}"[^>]*><code>{re.escape(name)}</code></a>')
    assert link.search(html), html
