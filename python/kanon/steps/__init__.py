"""Step definitions written with Cucumber Expressions, for pytest-bdd.

``given``, ``when`` and ``then`` take a Cucumber Expression. The values it matches are passed
to the step function's first parameters, in order, as Cucumber does. The
remaining parameters are pytest fixtures; ``datatable`` and ``docstring`` are pytest-bdd's.

A step function may be ``async def``. It runs on the event loop pytest-asyncio gives the test,
the loop its async fixtures run on, and what it sets in context variables stays set for the
next steps, as pytest-asyncio does for its async fixtures.
"""

from __future__ import annotations

import contextvars
import functools
import inspect
from collections.abc import Callable  # noqa: TC003  # used at run time by the dataclass
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any, ParamSpec, TypeVar, cast

import pytest_bdd
from cucumber_expressions.expression import CucumberExpression
from cucumber_expressions.parameter_type_registry import ParameterTypeRegistry
from pytest_bdd.parsers import StepParser

if TYPE_CHECKING:
    import pytest

P = ParamSpec("P")
T = TypeVar("T")

PARAMETER_TYPES = ParameterTypeRegistry()
SPECIAL_ARGUMENTS = ("datatable", "docstring")
REGISTER = {"Given": pytest_bdd.given, "When": pytest_bdd.when, "Then": pytest_bdd.then}


@dataclass
class _StepDefinition:
    """A step definition as Kanon records it, for Cucumber Messages and the pages."""

    id: str
    keyword: str
    expression: str
    file: str
    line: int
    fixtures: list[str]
    doc: str | None
    function: Callable[..., Any] = field(repr=False)

    def match(self, text: str) -> list[Any] | None:
        """Match a step's text against the expression.

        Args:
            text: The step text.

        Returns:
            The matched arguments, or ``None`` when the text does not match.
        """
        arguments: list[Any] | None = CucumberExpression(self.expression, PARAMETER_TYPES).match(text)
        return arguments


_DEFINITIONS: list[_StepDefinition] = []


class _CucumberExpressionParser(StepParser):
    """A pytest-bdd step parser for Cucumber Expressions.

    Args:
        expression: A Cucumber Expression.
        names: The step function's parameters that receive the matched values, in order.
    """

    def __init__(self, expression: str, names: list[str]) -> None:
        super().__init__(expression)
        self.expression = CucumberExpression(expression, PARAMETER_TYPES)
        self.names = names

    def parse_arguments(self, name: str) -> dict[str, Any] | None:
        """Return the matched values, named after the step function's parameters.

        Args:
            name: The step text.

        Returns:
            The values keyed by parameter name, or ``None`` when the text does not match.
        """
        arguments = self.expression.match(name)
        if arguments is None:
            return None
        return {key: argument.value for key, argument in zip(self.names, arguments, strict=False)}

    def is_matching(self, name: str) -> bool:
        """Tell whether the step text matches the expression.

        Args:
            name: The step text.

        Returns:
            Whether it matches.
        """
        return self.expression.match(name) is not None


def _on_test_loop(function: Callable[..., Any]) -> Callable[..., Any]:
    """Wrap an async step function so that pytest-bdd, which calls steps synchronously, can run it.

    Args:
        function: The ``async def`` step function.

    Returns:
        A function with the same parameters, and ``request``, that runs it on the test's loop.
    """
    signature = inspect.signature(function)
    asks_request = "request" in signature.parameters

    @functools.wraps(function)
    def run(*args: object, **kwargs: object) -> object:
        request = cast("pytest.FixtureRequest", kwargs["request"] if asks_request else kwargs.pop("request"))
        scope = request.config.getini("asyncio_default_test_loop_scope") or "function"
        # pytest-asyncio's runner for the test: the one its async fixtures run on. It has no
        # public name, so a step reaches it as pytest-asyncio's own fixtures do.
        runner = request.getfixturevalue(f"_{scope}_scoped_runner")
        context = contextvars.copy_context()
        result = runner.run(function(*args, **kwargs), context=context)
        _keep_context(context, request)
        return result

    if not asks_request:
        request = inspect.Parameter("request", inspect.Parameter.POSITIONAL_OR_KEYWORD)
        run.__signature__ = signature.replace(  # type: ignore[attr-defined]
            parameters=[*signature.parameters.values(), request]
        )
    return run


def _keep_context(context: contextvars.Context, request: pytest.FixtureRequest) -> None:
    """Set in the test's context what a step set in its own, until the test ends."""
    current = contextvars.copy_context()
    tokens = [
        variable.set(value)
        for variable, value in context.items()
        if variable not in current or current[variable] is not value
    ]

    def reset() -> None:
        for token in reversed(tokens):
            token.var.reset(token)

    if tokens:
        request.addfinalizer(reset)


def _parameter_count(expression: str) -> int:
    return len(CucumberExpression(expression, PARAMETER_TYPES).tree_regexp.group_builder.children)


def _define(keyword: str, expression: str, target_fixture: str | None) -> Callable[[Callable[P, T]], Callable[P, T]]:
    def decorator(function: Callable[P, T]) -> Callable[P, T]:
        parameters = [
            name
            for name, parameter in inspect.signature(function).parameters.items()
            if parameter.kind in (parameter.POSITIONAL_ONLY, parameter.POSITIONAL_OR_KEYWORD)
        ]
        count = _parameter_count(expression)
        values = [name for name in parameters if name not in SPECIAL_ARGUMENTS][:count]
        _DEFINITIONS.append(
            _StepDefinition(
                id=f"step-definition-{len(_DEFINITIONS)}",
                keyword=keyword,
                expression=expression,
                file=str(Path(inspect.getsourcefile(function) or "").resolve()),
                line=inspect.getsourcelines(function)[1],
                fixtures=[name for name in parameters if name not in values and name not in SPECIAL_ARGUMENTS],
                doc=inspect.getdoc(function),
                function=function,
            )
        )
        step = _on_test_loop(function) if inspect.iscoroutinefunction(function) else function
        _DEFINITIONS[-1].function = step
        register = REGISTER[keyword]
        parser = _CucumberExpressionParser(expression, values)
        return register(parser, target_fixture=target_fixture, stacklevel=2)(step)

    return decorator


def given(expression: str, target_fixture: str | None = None) -> Callable[[Callable[P, T]], Callable[P, T]]:
    """Define a Given step.

    Args:
        expression: A Cucumber Expression.
        target_fixture: A fixture the step's return value replaces, as in pytest-bdd.

    Returns:
        The decorator.
    """
    return _define("Given", expression, target_fixture)


def when(expression: str, target_fixture: str | None = None) -> Callable[[Callable[P, T]], Callable[P, T]]:
    """Define a When step.

    Args:
        expression: A Cucumber Expression.
        target_fixture: A fixture the step's return value replaces, as in pytest-bdd.

    Returns:
        The decorator.
    """
    return _define("When", expression, target_fixture)


def then(expression: str, target_fixture: str | None = None) -> Callable[[Callable[P, T]], Callable[P, T]]:
    """Define a Then step.

    Args:
        expression: A Cucumber Expression.
        target_fixture: A fixture the step's return value replaces, as in pytest-bdd.

    Returns:
        The decorator.
    """
    return _define("Then", expression, target_fixture)
