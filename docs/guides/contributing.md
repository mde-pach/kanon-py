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
pytest tests                  # the core's shared features, with this package's steps
kanon check                   # Kanon's checks on this repository
ruff check && ruff format --check && mypy
cargo fmt --check && cargo clippy --all-targets -- -D warnings
pytest tests --kanon-pages    # the documentation model
mkdocs serve                  # the site
```

A change to Kanon's behaviour lands in the core first. Moving the pin brings it here:

```sh
git submodule update --remote core
scripts/generate-model.sh     # the model's types, from the core's JSON Schema
git add core python/kanon/_model.py
```
