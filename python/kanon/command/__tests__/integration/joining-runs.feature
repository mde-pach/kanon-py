Feature: Joining runs

  kanon pages writes the documentation model from the reports of several runs, such as
  a project whose scenarios run in more than one runner.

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

  Scenario: Pages from several runs
    A project whose scenarios run in more than one runner joins their reports.

    Given the file "src/shop/__tests__/unit/cart.feature":
      """
      @adr-0001
      Feature: Cart
        Scenario: A new cart is empty
          Given a new cart
          Then the cart holds 0 items
      """
    And the file "src/shop/__tests__/unit/order.feature":
      """
      Feature: Order
        Scenario: A new order is empty
          Given a new cart
          Then the cart holds 0 items
      """
    When the tests of "src/shop/__tests__/unit/cart.feature" run and save their report as "cart.json"
    And the tests of "src/shop/__tests__/unit/order.feature" run and save their report as "order.json"
    And I run "kanon pages cart.json order.json"
    Then the output is:
      """
      Wrote .kanon/pages.json.
      """
    And the page "Cart" shows the scenario "A new cart is empty":
      """
      Given a new cart
      Then the cart holds [0] items
      """
    And the page "Order" shows the scenario "A new order is empty":
      """
      Given a new cart
      Then the cart holds [0] items
      """
