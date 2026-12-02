# Getting started

## Install

Kanon is not on PyPI yet. Install it from its repository, which needs a Rust toolchain:

```sh
pip install "kanon @ git+https://github.com/mde-pach/kanon-py"
```

It brings pytest, pytest-bdd and the official Gherkin parser with it.

## Declare the project

Kanon reads `kanon.toml` at the project's root. An empty file is enough: every setting has a
default.

```toml
source = "src"
```

## Write a scenario

Scenarios live in a `__tests__` folder beside the code they cover. Its `unit/` or
`integration/` subfolder sets their level.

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
first parameters, in order; the other parameters are pytest fixtures.

```python
from kanon import given, then

from shop.cart import Cart


@given("a new cart", target_fixture="cart")
def _():
    return Cart()


@then("the cart holds {int} items")
def _(count, cart):
    assert len(cart) == count
```

## Run

```sh
pytest            # runs every scenario, with network blocked and unit scenarios isolated
kanon check       # checks the layout, the imports, the decision records and the links
```

`kanon check` prints one line per violation and exits with 1 when it finds any. To adopt Kanon
in an existing project, `kanon baseline` records today's violations; `kanon check` then fails
only on new ones.

What each rule does, with its exact messages, is shown by the scenarios in the
[Reference](../../core/compatibility/features/README.md).
