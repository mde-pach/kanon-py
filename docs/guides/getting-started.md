# Getting started

## Install

Kanon is not on PyPI yet. Install it from its repository; the first install builds its Rust
core, which takes a few minutes and needs [Rust](https://rustup.rs):

```sh
pip install "kanon @ git+https://github.com/mde-pach/kanon-py"
```

It needs Python 3.11 or later; pytest comes with it. The pytest plugin stays off in a project
without a `kanon.toml`.

## Declare the project

Kanon reads `kanon.toml` at the project's root. An empty file is enough; its defaults are on
the [Configuration](https://mde-pach.github.io/kanon/docs/guides/configuration) page. A
project whose code is not in `src/` says where it is:

```toml
source = "app"
```

## Write a scenario

Scenarios live in a `__tests__` folder beside the code they cover. Its `unit/` or
`integration/` subfolder sets their level. Every `.py` file in that subfolder, and every one
directly in `__tests__/`, holds step definitions and fixtures for its scenarios; `conftest.py`
works as pytest has it.

```text
src/shop/
├── cart.py
└── __tests__/
    └── unit/
        ├── cart.feature
        └── steps.py
```

```gherkin
Feature: Cart
  Scenario: A new cart is empty
    Given a new cart
    Then the cart holds 0 items
```

Steps use Cucumber Expressions. The values an expression matches go to the step function's
first parameters, in order; the other parameters are pytest fixtures. A step's data table and
doc string arrive as pytest-bdd's `datatable` and `docstring` parameters.

```python
from kanon import given, then

from shop.cart import Cart


@given("a new cart", target_fixture="cart")
def _() -> Cart:
    return Cart()


@then("the cart holds {int} items")
def _(count: int, cart: Cart) -> None:
    assert len(cart) == count
```

## Run

```sh
pytest
kanon check
```

pytest runs every scenario. A unit scenario runs only its own folder's code, not its
subfolders' or any other folder's, and opens no network connection; an integration scenario may
connect to the project's own hosts, `local_hosts` in `kanon.toml`.

When the code under test calls another folder, the unit scenario replaces that code: injected
where the code takes it as an argument, patched where it does not. Here `shop/cart.py` imports
`shop.pricing.rates`, which the step patches with pytest's `monkeypatch`:

```python
import pytest
from kanon import given

from shop import cart


@given("prices are fixed")
def _(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cart, "rates", lambda item: 2)
```

`kanon check` checks the folders, the imports of steps, the decision records, the links and the
doc comments, in the docstring style set by `[tool.pydoclint]` in `pyproject.toml`. It prints
one line per violation and exits with 1 when it finds any. To adopt Kanon in an existing
project, `kanon baseline` records today's violations; `kanon check` then fails only on new ones.
The [kanon command](https://mde-pach.github.io/kanon/docs/guides/command) page describes every
command.

Each rule, with its exact messages, is shown by the scenarios on the
[Shared features](../../core/compatibility/features/README.md) page.
