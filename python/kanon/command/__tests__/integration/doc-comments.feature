Feature: Docstrings are optional, checked when present

  A function needs no docstring. One that is written is checked against the function with
  pydoclint: its arguments, returns and raises sections, in the style each file's docstrings
  are written in: Google, NumPy or Sphinx. A file whose docstrings have no sections is checked
  in the style `[tool.pydoclint]` sets in pyproject.toml.

  Background:
    Given a project

  Scenario: A Python docstring that names a missing argument fails
    Given the file "pyproject.toml":
      """
      [tool.pydoclint]
      style = "google"
      """
    And the file "src/shop/cart.py":
      """
      def total(prices: list[int]) -> int:
          \"\"\"Add up the prices.

          Args:
              amounts: The prices to add.

          Returns:
              The sum.
          \"\"\"
          return sum(prices)


      def count(items: list[str]) -> int:
          return len(items)
      """
    When I run "kanon check"
    Then the output is:
      """
      src/shop/cart.py:1: doc-comment: DOC103: Function `total`: Docstring arguments are different from function arguments. (Or could be other formatting issues: https://jsh9.github.io/pydoclint/violation_codes.html#notes-on-doc103 ). Arguments in the function signature but not in the docstring: [prices: list[int]]. Arguments in the docstring but not in the function signature: [amounts: ].
      Found 1 violation.
      """

  Scenario: A docstring is checked in the style it is written in
    Given the file "src/shop/cart.py":
      """
      def total(prices: list[int]) -> int:
          \"\"\"Add up the prices.

          Args:
              amounts: The prices to add.

          Returns:
              The sum.
          \"\"\"
          return sum(prices)
      """
    When I run "kanon check"
    Then the output is:
      """
      src/shop/cart.py:1: doc-comment: DOC103: Function `total`: Docstring arguments are different from function arguments. (Or could be other formatting issues: https://jsh9.github.io/pydoclint/violation_codes.html#notes-on-doc103 ). Arguments in the function signature but not in the docstring: [prices: list[int]]. Arguments in the docstring but not in the function signature: [amounts: ].
      Found 1 violation.
      """
