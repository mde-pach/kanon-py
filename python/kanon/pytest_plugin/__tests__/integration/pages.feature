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
