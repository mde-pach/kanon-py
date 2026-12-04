Feature: Step definitions

  A step definition is written with a Cucumber Expression. Its values go to the step's
  function in order, and its doc string or data table after them.

  Background:
    Given a project
    And step definitions in "src/shop/__tests__/unit":
      | keyword | expression                  |
      | Given   | a cart with {int} item(s)   |
      | When    | {string} is added           |
      | Then    | the cart holds {int} items  |
      | Then    | the cart is empty           |
      | Given   | the cart is empty           |
      | Given   | the prices:                 |
      | Given   | the note:                   |

  Scenario: A step with no definition fails
    Given the file "src/shop/__tests__/unit/cart.feature":
      """
      Feature: Cart
        Scenario: Removing an item
          Given a cart with 1 item
          When "Dune" is removed
      """
    When the tests run
    Then 1 scenario fails

  Scenario: Given and Then with the same text are different steps
    Given the file "src/shop/__tests__/unit/cart.feature":
      """
      Feature: Cart
        Scenario: Empty, then still empty
          Given the cart is empty
          Then the cart is empty
      """
    When the tests run
    Then 1 scenario passes
    And the steps ran:
      """
      Given the cart is empty []
      Then the cart is empty []
      """

  Scenario: Data tables and doc strings
    Given the file "src/shop/__tests__/unit/cart.feature":
      """
      Feature: Cart
        Scenario: Prices and a note
          Given the prices:
            | title | price |
            | Dune  | 10    |
          And the note:
            ```
            Gift wrap
            ```
      """
    When the tests run
    Then 1 scenario passes
    And the steps ran:
      """
      Given the prices: [[["title","price"],["Dune","10"]]]
      Given the note: ["Gift wrap"]
      """

  Scenario: Two definitions for the same step fail
    Given step definitions in "src/shop/__tests__/unit/more":
      | keyword | expression        |
      | Given   | the cart is empty |
    And the file "src/shop/__tests__/unit/cart.feature":
      """
      Feature: Cart
        Scenario: Empty
          Given the cart is empty
      """
    When the tests run
    Then 1 scenario fails

  Scenario: An async step runs on the loop of the test's async fixtures
    Given the file "src/orders/__tests__/integration/steps.py":
      """
      import asyncio
      import contextvars

      import pytest_asyncio
      from kanon import given, then

      current = contextvars.ContextVar("current", default=None)


      @pytest_asyncio.fixture
      async def loop() -> asyncio.AbstractEventLoop:
          return asyncio.get_running_loop()


      @given("an order is current")
      async def _() -> None:
          current.set("order-1")


      @then("the order is still current, on the fixtures' loop")
      async def _(loop: asyncio.AbstractEventLoop) -> None:
          assert current.get() == "order-1"
          assert asyncio.get_running_loop() is loop
      """
    And the file "src/orders/__tests__/integration/order.feature":
      """
      Feature: Order
        Scenario: The current order
          Given an order is current
          Then the order is still current, on the fixtures' loop
      """
    When the tests run
    Then 1 scenario passes
