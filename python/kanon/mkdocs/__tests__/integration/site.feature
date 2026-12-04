Feature: The documentation site

  The site shows the pages of the documentation model.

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

  Scenario: The documentation site shows the pages
    Given the file "src/shop/__tests__/unit/cart.feature":
      """
      @adr-0001
      Feature: Cart
        Scenario: A new cart is empty
          Given a new cart
          Then the cart holds 0 items
      """
    When the tests run and pages are written
    And the documentation site is built
    Then the site's page "Cart" reads "A new cart is empty"
    And the site's page "0001 Carts start empty" reads "Chosen option"

  Scenario: Each module of a folder with several has its own page
    Given the file "src/shop/__tests__/unit/cart.feature":
      """
      @adr-0001
      Feature: Cart
        Scenario: A new cart is empty
          Given a new cart
          Then the cart holds 0 items
      """
    And the file "src/shop/__init__.py":
      ```
      """The shop."""
      ```
    And the file "src/shop/basket.py":
      ```
      """Baskets: what a customer picks."""


      def empty() -> list[str]:
          """Return an empty basket."""
          return []
      ```
    And the file "src/shop/receipt.py":
      ```
      """Receipts: what a customer paid."""
      ```
    When the tests run and pages are written
    And the documentation site is built
    Then the site's page "shop" reads "Baskets: what a customer picks."
    And the site's page "basket.py" reads "Return an empty basket."
    And the site's page "receipt.py" reads "Receipts: what a customer paid."

  Scenario: A docstring's Sphinx roles show as code, linked to what they name
    Given the file "src/shop/__tests__/unit/cart.feature":
      """
      @adr-0001
      Feature: Cart
        Scenario: A new cart is empty
          Given a new cart
          Then the cart holds 0 items
      """
    And the file "src/shop/__init__.py":
      ```
      """The shop."""
      ```
    And the file "src/shop/basket.py":
      ```
      """Baskets: what a customer picks."""


      class Basket:
          """What a customer picks."""


      def empty() -> Basket:
          """Return an empty :class:`Basket`, as :func:`~shop.receipt.total` expects."""
          return Basket()
      ```
    And the file "src/shop/receipt.py":
      ```
      """Receipts: what a customer paid."""


      def total() -> int:
          """Add up a receipt."""
          return 0
      ```
    When the tests run and pages are written
    And the documentation site is built
    Then the site's page "basket.py" shows "Basket" as code, linked to "shop.basket.Basket"
    And the site's page "basket.py" shows "total" as code, linked to "shop.receipt.total"
