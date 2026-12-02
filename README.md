# Kanon for Python

**Documentation that can't drift from the code**, for Python projects tested with pytest.

Kanon turns every test into a Gherkin scenario kept beside the code it covers, checks the
boundaries a project sets itself, ties decision records to the scenarios that implement them,
and builds the project's documentation from a run in which every scenario passed.

This package holds the `kanon` command, the pytest plugin and the MkDocs plugin. The Rust core
they share is [mde-pach/kanon](https://github.com/mde-pach/kanon), where Kanon's concepts and
decisions are explained.

- [Getting started](docs/guides/getting-started.md)
- [Building the documentation site](docs/guides/documentation-site.md)
- [Contributing](docs/guides/contributing.md)

Not released on PyPI yet.
