# Getting started

## Install

Kanon is not on PyPI yet. Install it from its repository; the first install builds its Rust
core, which takes a few minutes and needs [Rust](https://rustup.rs):

```sh
pip install "kanon @ git+https://github.com/mde-pach/kanon-py"
```

It needs Python 3.11 or later, and brings pytest, pytest-bdd, pytest-asyncio, pytest-socket,
coverage, pydoclint, and Cucumber's `gherkin-official` and `cucumber-expressions`.

## How it fits with pytest

Kanon is a pytest plugin, built on [pytest-bdd](https://pytest-bdd.readthedocs.io/):

- It turns on in a project with a `kanon.toml`, and stays off without one.
- It collects every `.feature` file in a tests folder by itself: there is no `scenarios()` call
  to write.
- Steps are defined with `kanon.given`, `kanon.when` and `kanon.then`, which take
  [Cucumber Expressions](https://github.com/cucumber/cucumber-expressions) such as
  `the cart holds {int} items`, in place of pytest-bdd's own decorators and parsers.
- Your existing `test_*.py` tests keep running as before, in any folder. They are not part of
  the documentation, and like every test they can't reach a host outside the project's
  `local_hosts`.

## Declare the project

Kanon reads `kanon.toml` at the project's root. An empty file is enough; its defaults are on
the [Configuration](https://mde-pach.github.io/kanon/docs/guides/configuration) page. A
project whose code is not in `src/` says where it is:

```toml
source = "app"
```

## Write a scenario

Scenarios live in a `__tests__` folder beside the code they cover. Its `unit/` or
`integration/` subfolder sets their level. Every `.py` file in that subfolder, whatever its
name, and every one directly in `__tests__/`, holds step definitions and fixtures for its
scenarios; `conftest.py` works as pytest has it.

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

The values an expression matches go to the step function's first parameters, in order; the
other parameters are pytest fixtures. A step passes what it builds to the next ones through a
fixture, with `target_fixture`. A step's data table and doc string arrive as the `datatable`
and `docstring` parameters.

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

### Async steps

A step function may be `async def`. It runs on the event loop
[pytest-asyncio](https://pytest-asyncio.readthedocs.io/) gives the test, the one its async
fixtures run on, and what it sets in context variables stays set for the steps after it. A
step that opens a request scope, a session or a transaction leaves it open for the next ones.

```python
import pytest_asyncio
from kanon import given, then

from shop.cart import Cart
from shop.store import Store


@pytest_asyncio.fixture
async def store() -> Store:
    return await Store.open()


@given("a cart in the store", target_fixture="cart")
async def _(store: Store) -> Cart:
    return await store.new_cart()
```

## Run

```sh
pytest
kanon check
```

pytest runs every scenario, and your other tests. A unit scenario runs only its own folder's
code, not its subfolders' or any other folder's: Kanon records the code each unit scenario
runs, with per-test coverage, and fails one that ran another folder's code, so unit runs are
slower than plain pytest. A unit scenario opens no network connection; an integration scenario
may connect to the project's own hosts, `local_hosts` in `kanon.toml`.

`pytest --kanon-pages` also writes the documentation model, and `pytest --kanon-report PATH`
saves the run's report for [`kanon pages`](https://mde-pach.github.io/kanon/docs/guides/command#kanon-pages).
Pages are written only when the run passed, and cover only the scenarios that ran: a run with
`-k` documents what it selected. Kanon has not been tried with pytest-xdist yet.

## Replace another folder's code

When the code under test calls another folder, the unit scenario replaces that code: injected
where the code takes it as an argument, patched where it does not. Here the cart prices its
items with the `pricing` folder:

```python
# src/shop/pricing/rates.py
def rate(item: str) -> int:
    return LIST_PRICES[item]
```

```python
# src/shop/cart.py
from shop.pricing import rates


def price(items: list[str]) -> int:
    return sum(rates.rate(item) for item in items)
```

A unit scenario of `src/shop` replaces `rates` with pytest's `monkeypatch`, so that only the
cart's own code runs:

```python
import pytest
from kanon import given

from shop import cart


@given("every item costs 2")
def _(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cart.rates, "rate", lambda item: 2)
```

An integration scenario of `src/shop` runs the real `pricing` instead.

## Check the project

`kanon check` checks the folders, the imports of steps, the decision records, the links, the
doc comments, in the docstring style each file is written in, and that pytest's `testpaths`
leaves out no tests folder. It prints
one line per violation and exits with 1 when it finds any. Run it in CI beside `pytest`.

To adopt Kanon in an existing project, `kanon baseline` records today's violations;
`kanon check` then fails only on new ones. The
[kanon command](https://mde-pach.github.io/kanon/docs/guides/command) page describes every
command, and [Checks and the baseline](https://mde-pach.github.io/kanon/docs/concepts/checks)
every rule.
