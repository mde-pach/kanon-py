# Contributing

This repository holds the Python package. The Rust core is a Git submodule at `core/`, pinned
to a commit of [mde-pach/kanon](https://github.com/mde-pach/kanon). It needs Rust and
[uv](https://docs.astral.sh/uv/).

```sh
git clone --recurse-submodules https://github.com/mde-pach/kanon-py
cd kanon-py
uv venv
source .venv/bin/activate
uv pip install maturin --group dev --group docs
maturin develop
```

Then:

```sh
pytest                        # the scenarios beside each entry point
kanon check                   # Kanon's checks on this repository
ruff check && ruff format --check && mypy
cargo fmt --check && cargo clippy --all-targets -- -D warnings
pytest --kanon-pages          # the documentation model
mkdocs serve                  # the site
```

Each entry point (the pytest plugin, the step keywords, the `kanon` command and the MkDocs
plugin) has its scenarios in its folder's `__tests__/integration/`: they use the package as its
users do. The steps of every folder work on one sample project, the `sample` fixture of the root
`conftest.py`.

A change to the core lands there first. Moving the pin brings it here, and this package's
scenarios say what it changes for the package's users:

```sh
git submodule update --remote core
scripts/generate-model.sh     # the model's types, from the core's JSON Schema
git add core python/kanon/_model.py
```
