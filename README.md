# Kanon for Python

**Documentation that can't drift from the code**, for Python projects tested with pytest.

## Why

A README or a wiki page says how a system behaves, and stays right only while someone remembers
to update it. Kanon builds a project's documentation only from what is checked: examples that
run as tests, and rules that fail when they are broken. When the code changes and a description
no longer holds, a test fails instead of a page quietly going stale.

## What you get

- **Tests that read as documentation.** Every test is a Gherkin scenario, kept beside the code
  it covers, and run by pytest through pytest-bdd.
- **Boundaries that are checked.** A unit scenario runs only its own folder's code, no test
  reaches a service the project doesn't run, and `kanon check` checks the layout, the imports of
  steps, the decision records, the links and the docstrings.
- **A documentation site, generated from a passing run**, with Material for MkDocs: the
  project's entry points and its internals, each feature with its scenarios and the step
  definitions and fixtures they use, each folder's code, and the decision records, when there
  are any.

## How it works

- **Folder**: Kanon's unit of code is a folder: the files directly in it. Its subfolders are
  other folders, with their own scenarios. See
  [Tests folders and levels](https://mde-pach.github.io/kanon/docs/concepts/tests-folders).
- **Scenarios and levels**: each folder keeps its scenarios in a `__tests__` folder beside its
  code. A **unit** scenario runs the folder's own code, with every other folder replaced; an
  **integration** scenario runs it with the real code around it. See
  [Isolation](https://mde-pach.github.io/kanon/docs/concepts/isolation).
- **Entry point**: a folder the outside world calls into, such as a command or an HTTP API,
  declared in `kanon.toml`. Its scenarios use the system as its users do. See
  [Entry points](https://mde-pach.github.io/kanon/docs/concepts/entry-points).
- **Area**: in the generated documentation, a folder with code or scenarios, opening with its
  README. See [The generated documentation](https://mde-pach.github.io/kanon/docs/concepts/documentation).

## What it asks of a project

- Tests are written as scenarios, in `__tests__/unit/` and `__tests__/integration/` folders
  beside the code. Plain pytest tests keep running, but they are not part of the documentation.
- A unit scenario replaces code from other folders, and no test calls a service the project
  doesn't run itself: there are no end-to-end tests against outside systems.
- Decision records, if the project keeps them, are in MADR format, recorded once accepted, and
  each is shown by at least one scenario.
- An existing project adopts it gradually: `kanon baseline` records today's violations, and
  only new ones fail.

## Status

Not released on PyPI yet, and no licence is chosen yet. It needs Python 3.11 or later, and Rust
to install it from its repository. What each concept means, and why, is explained on
[Kanon's site](https://mde-pach.github.io/kanon/).

This site is kanon-py documented by Kanon itself. Each entry point's scenarios use the package as
its users do, so the pages of the `kanon` command show each rule at work, with its exact
messages.

Start with [Getting started](docs/guides/getting-started.md).
