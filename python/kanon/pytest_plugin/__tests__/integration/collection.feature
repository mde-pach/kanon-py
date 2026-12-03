Feature: Every test is a Gherkin scenario

  Every .feature file in a __tests__ folder is collected and run, one test per
  scenario, with no file to register it in.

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

  Scenario: A feature file runs without being registered
    Given the file "src/shop/__tests__/unit/cart.feature":
      """
      Feature: Cart
        Scenario: Adding an item
          Given a cart with 1 item
          When "Dune" is added
          Then the cart holds 2 items
      """
    When the tests run
    Then 1 scenario passes
    And the steps ran:
      """
      Given a cart with {int} item(s) [1]
      When {string} is added ["Dune"]
      Then the cart holds {int} items [2]
      """

  Scenario: Background, Rule and Scenario Outline
    Given the file "src/shop/__tests__/unit/cart.feature":
      """
      Feature: Cart
        Background:
          Given a cart with 1 item

        Rule: adding keeps what was there
          Scenario Outline: Adding <title>
            When "<title>" is added
            Then the cart holds 2 items

            Examples:
              | title |
              | Dune  |
              | Emma  |
      """
    When the tests run
    Then 2 scenarios pass
    And the steps ran:
      """
      Given a cart with {int} item(s) [1]
      When {string} is added ["Dune"]
      Then the cart holds {int} items [2]
      Given a cart with {int} item(s) [1]
      When {string} is added ["Emma"]
      Then the cart holds {int} items [2]
      """

  Scenario: Keywords in another language
    Given the file "src/shop/__tests__/unit/panier.feature":
      """
      # language: fr
      Fonctionnalité: Panier
        Scénario: Ajouter un livre
          Soit a cart with 1 item
          Quand "Dune" is added
          Alors the cart holds 2 items
      """
    When the tests run
    Then 1 scenario passes
