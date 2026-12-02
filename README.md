# Kanon for Python

The `kanon` distribution on PyPI: the `kanon` command and the pytest plugin of [Kanon](https://github.com/mde-pach/kanon), documentation that can't drift from the code.

The Rust core is the [kanon](https://github.com/mde-pach/kanon) repository, pinned here as a Git submodule at `core/`. Clone with `git clone --recurse-submodules`.

## Develop

```
uv venv .venv
uv pip install --python .venv/bin/python maturin --group docs
VIRTUAL_ENV=$PWD/.venv .venv/bin/maturin develop
.venv/bin/pytest compatibility
```
