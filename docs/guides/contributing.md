# Contributing

This repository holds the Python package. The Rust core is a Git submodule at `core/`, pinned
to a commit of [mde-pach/kanon](https://github.com/mde-pach/kanon).

```sh
git clone --recurse-submodules https://github.com/mde-pach/kanon-py
cd kanon-py
uv venv .venv
uv pip install --python .venv/bin/python maturin -e ".[mkdocs]" --group docs
VIRTUAL_ENV=$PWD/.venv .venv/bin/maturin develop
```

Then:

```sh
.venv/bin/pytest compatibility                # the core's shared features, with this package's steps
.venv/bin/kanon check                         # Kanon's checks on this repository
.venv/bin/pytest compatibility --kanon-pages  # the documentation model
.venv/bin/mkdocs serve                        # the site
```

A change to the core lands in the core first. Moving the pin brings it here:

```sh
git -C core pull origin main
git add core
```
