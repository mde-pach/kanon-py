Feature: Pages come only from a passing run

  After a run in which every scenario passed, the documentation model is written to
  .kanon/pages.json, for the documentation site.

  Background:
    Given a project
    And the file "docs/decisions/0001-carts-start-empty.md":
      """
      ---
      status: accepted
      date: 2026-12-01
      ---

      # Carts start empty

      ## Context and Problem Statement

      What does a new cart hold?

      ## Considered Options

      * Nothing
      * A welcome gift

      ## Decision Outcome

      Chosen option: "Nothing", because a customer adds what they want.
      """
    And step definitions in "src/shop/__tests__/unit":
      | keyword | expression                 |
      | Given   | a new cart                 |
      | Then    | the cart holds {int} items |
      | Then    | the receipt reads:         |

  Scenario: A passing run writes the pages
    Given the file "src/shop/__tests__/unit/cart.feature":
      """
      @adr-0001
      Feature: Cart
        A cart holds what a customer picked.

        Scenario: A new cart is empty
          Given a new cart
          Then the cart holds 0 items
          And the receipt reads:
            ```
            Nothing yet
            ```
      """
    When the tests run and pages are written
    Then 1 scenario passes
    And the page "Cart" shows the scenario "A new cart is empty":
      """
      Given a new cart
      Then the cart holds [0] items
      And the receipt reads:
          Nothing yet
      """
    And the page "Cart" shows the text "A cart holds what a customer picked."
    And the decision list shows:
      """
      0001 Carts start empty · Accepted · 2026-12-01
      Chosen option: "Nothing", because a customer adds what they want.
      """
    And the page "0001 Carts start empty" lists the scenario "A new cart is empty" from "Cart"

  Scenario: Areas list their features, with the first sentence of each README
    Given the file "src/shop/README.md":
      """
      # Shop

      Sells what the customers picked. It keeps a cart per customer.
      """
    And the file "src/shop/__tests__/unit/cart.feature":
      """
      Feature: Cart
        A cart holds what a customer picked. It starts empty.

        Scenario: A new cart is empty
          Given a new cart
          Then the cart holds 0 items
      """
    When the tests run and pages are written
    Then the page "Internals" lists "Shop": "Sells what the customers picked."
    And the page "Shop" lists "Cart": "A cart holds what a customer picked."
    And the page "Shop" shows the text "It keeps a cart per customer."

  Scenario: Entry points say what the system does
    Given the file "kanon.toml":
      """
      [[entrypoint]]
      name = "Shop front"
      path = "src/front"
      """
    And step definitions in "src/front/__tests__/integration":
      | keyword | expression          |
      | When    | a customer checks out |
      | Then    | the order is placed   |
    And the file "src/front/__tests__/integration/checkout.feature":
      """
      Feature: Checkout
        A customer pays for their cart.

        Scenario: Checking out places the order
          When a customer checks out
          Then the order is placed
      """
    When the tests run and pages are written
    Then the page "Entry points" lists "Shop front"
    And the page "Shop front" lists "Checkout": "A customer pays for their cart."

  Scenario: A Feature shows the step definitions and fixtures its scenarios use
    A step opens on the code of the step definition that ran it. The page ends with the
    fixtures its scenarios use, and in a step definition's first line, a fixture's name
    leads there.

    Given a fixture "basket" in "src/shop/__tests__/unit" documented "A new, empty basket. It has no owner."
    And a step definition "an empty basket" in "src/shop/__tests__/unit" that uses the fixture "basket"
    And the file "src/shop/__tests__/unit/basket.feature":
      """
      Feature: Basket
        Scenario: A basket starts empty
          Given an empty basket
      """
    When the tests run and pages are written
    Then 1 scenario passes
    And on the page "Basket", the step "an empty basket" shows the code of its step definition, without its doc comment
    And on the page "Basket", the code of the step "an empty basket" leads "basket" to the fixture "basket"
    And the page "Basket" ends with the fixture "basket", documented "A new, empty basket. It has no owner."
    And on the page "Basket", the fixture "basket" shows its code, without its doc comment

  Scenario: Each step opens on its own step definition
    Given step definitions in "src/front/__tests__/unit":
      | keyword | expression      |
      | When    | a customer pays |
    And the file "src/front/__tests__/unit/payment.feature":
      """
      Feature: Payment
        Scenario: Paying
          When a customer pays
      """
    And the file "src/shop/__tests__/unit/cart.feature":
      """
      Feature: Cart
        Scenario: A new cart is empty
          Given a new cart
      """
    When the tests run and pages are written
    Then 2 scenarios pass
    And on the page "Payment", the step "a customer pays" opens on its step definition in "src/front/__tests__/unit"
    And on the page "Cart", the step "a new cart" opens on its step definition in "src/shop/__tests__/unit"

  Scenario: A fixture of the project's root conftest.py is the project's own
    Given the file "conftest.py":
      ```
      import pytest


      class Shelf:
          """Books on a shelf, none yet."""

          def __init__(self) -> None:
              self.books: list[str] = []


      @pytest.fixture
      def shelf() -> list[str]:
          """An empty shelf's books."""
          return Shelf().books
      ```
    And a step definition "an empty shelf" in "src/shop/__tests__/unit" that uses the fixture "shelf"
    And the file "src/shop/__tests__/unit/shelf.feature":
      """
      Feature: Shelf
        Scenario: A shelf starts empty
          Given an empty shelf
      """
    When the tests run and pages are written
    Then 1 scenario passes
    And the page "Shelf" ends with the fixture "shelf", documented "An empty shelf's books."
    And the page "Shelf" shows the support code "Shelf"

  Scenario: Folders may each define a fixture of the same name
    Given a fixture "basket" in "src/shop/__tests__/unit" documented "The shop's basket."
    And a step definition "an empty basket" in "src/shop/__tests__/unit" that uses the fixture "basket"
    And the file "src/shop/__tests__/unit/basket.feature":
      """
      Feature: Basket
        Scenario: A basket starts empty
          Given an empty basket
      """
    And a fixture "basket" in "src/front/__tests__/unit" documented "The front's basket."
    And a step definition "a front basket" in "src/front/__tests__/unit" that uses the fixture "basket"
    And the file "src/front/__tests__/unit/front.feature":
      """
      Feature: Front
        Scenario: The front basket starts empty
          Given a front basket
      """
    When the tests run and pages are written
    Then 2 scenarios pass
    And the page "Basket" ends with the fixture "basket", documented "The shop's basket."
    And the page "Front" ends with the fixture "basket", documented "The front's basket."

  Scenario: Both levels of a folder may define a fixture of the same name
    Given a fixture "basket" in "src/shop/__tests__/unit" documented "An empty basket."
    And a step definition "an empty basket" in "src/shop/__tests__/unit" that uses the fixture "basket"
    And the file "src/shop/__tests__/unit/basket.feature":
      """
      Feature: Basket
        Scenario: A basket starts empty
          Given an empty basket
      """
    And a fixture "basket" in "src/shop/__tests__/integration" documented "A basket in the real shop."
    And a step definition "a basket in the shop" in "src/shop/__tests__/integration" that uses the fixture "basket"
    And the file "src/shop/__tests__/integration/shop.feature":
      """
      Feature: Shop
        Scenario: The shop's basket starts empty
          Given a basket in the shop
      """
    When the tests run and pages are written
    Then 2 scenarios pass
    And the page "Basket" ends with the fixture "basket", documented "An empty basket."
    And the page "Shop" ends with the fixture "basket", documented "A basket in the real shop."

  Scenario: An entry point may be a file
    Given the file "kanon.toml":
      """
      [[entrypoint]]
      name = "Shop"
      path = "src/shop"

      [[entrypoint]]
      name = "shop command"
      path = "src/shop/cli.py"
      """
    And the file "src/shop/__init__.py":
      """
      """
    And the file "src/shop/cli.py":
      """
      \"\"\"The shop's command line.\"\"\"
      """
    And the file "src/shop/cart.py":
      """
      \"\"\"Carts.\"\"\"
      """
    And step definitions in "src/shop/__tests__/integration":
      | keyword | expression            |
      | When    | a customer checks out |
      | When    | the shop is listed    |
    And the file "src/shop/__tests__/integration/cli.feature":
      """
      Feature: Listing
        Scenario: Listing the shop
          When the shop is listed
      """
    And the file "src/shop/__tests__/integration/checkout.feature":
      """
      Feature: Checkout
        Scenario: Checking out
          When a customer checks out
      """
    When the tests run and pages are written
    Then the page "Entry points" lists "shop command"
    And the page "shop command" shows the text "The shop's command line."
    And the page "shop command" lists "Listing"
    And the page "Shop" lists "Checkout"
    And the page "Shop" does not list "Listing"

  Scenario: An entry point's interface command shows what it prints
    Given the file "kanon.toml":
      """
      [[entrypoint]]
      name = "Shop front"
      path = "src/front"
      interface_docs = "echo Usage: shop"
      """
    And step definitions in "src/front/__tests__/integration":
      | keyword | expression            |
      | When    | a customer checks out |
    And the file "src/front/__tests__/integration/checkout.feature":
      """
      Feature: Checkout
        Scenario: Checking out
          When a customer checks out
      """
    When the tests run and pages are written
    Then the page "Shop front" shows the interface:
      """
      $ echo Usage: shop
      Usage: shop
      """

  Scenario: A failing run writes no pages
    Given the file "src/shop/__tests__/unit/cart.feature":
      """
      @adr-0001
      Feature: Cart
        Scenario: A new cart is empty
          Given a new cart
          Then the cart is gone
      """
    When the tests run and pages are written
    Then 1 scenario fails
    And no pages are written

  Scenario: The README is the home page, and the hand-written documents are the guides
    Given the file "README.md":
      """
      # Corner shop

      Sells what the customers picked.
      """
    And the file "docs/index.md":
      """
      # Using the shop

      Start with [getting started](getting-started.md).
      """
    And the file "docs/getting-started.md":
      """
      # Getting started
      """
    And the file "docs/howto/refunds.md":
      """
      # Refunds
      """
    And the file "kanon.toml":
      """
      [docs]
      include = ["docs/getting-started.md", "docs/howto"]
      """
    And the file "src/shop/__tests__/unit/cart.feature":
      """
      Feature: Cart

        Scenario: A new cart is empty
          Given a new cart
          Then the cart holds 0 items
      """
    When the tests run and pages are written
    Then the page "Corner shop" shows the text "Sells what the customers picked."
    And the navigation section "Guides" opens with the page "Using the shop"
    And the navigation section "Guides" holds:
      """
      Getting started
      Howto
        Refunds
      """
    And the page "Using the shop" shows the text "[getting started](../getting-started.md)"
