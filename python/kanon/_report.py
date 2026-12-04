"""The run as Cucumber Messages, and what pytest knows of steps and fixtures, for the pages."""

from __future__ import annotations

import functools
import importlib.metadata
import inspect
import json
import time
from dataclasses import asdict, dataclass, field
from pathlib import PurePosixPath
from typing import TYPE_CHECKING, Any, TypeAlias

from kanon._gherkin import parse
from kanon.steps import _DEFINITIONS, _StepDefinition

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping, Sequence

    import pytest
    from pytest_bdd.parser import Step

    from kanon._project import Project

# Cucumber Messages, as JSON objects: Kanon passes them through and reads a few fields.
Message: TypeAlias = dict[str, Any]
Pickle: TypeAlias = Message


@dataclass
class PickleIndex:
    """Finds the pickle and pickle step that pytest-bdd is running."""

    envelopes: list[Message]
    pickles: dict[tuple[str, int, tuple[str, ...]], Pickle] = field(default_factory=dict)
    step_lines: dict[str, int] = field(default_factory=dict)

    @classmethod
    def build(cls, project: Project) -> PickleIndex:
        """Parse every feature file in the project with the official parser.

        Args:
            project: The project.

        Returns:
            The index.
        """
        uris = sorted(path for path in project.files if path.endswith(".feature"))
        text = parse(project.root, uris)
        index = cls(envelopes=[json.loads(line) for line in text.splitlines() if line])
        scenarios: dict[str, int] = {}
        rows: dict[str, tuple[str, ...]] = {}
        for envelope in index.envelopes:
            document = envelope.get("gherkinDocument")
            if document and document.get("feature"):
                _walk(document["feature"], scenarios, rows, index.step_lines)
        for envelope in index.envelopes:
            pickle = envelope.get("pickle")
            if pickle:
                ids = pickle["astNodeIds"]
                values = rows.get(ids[1], ()) if len(ids) > 1 else ()
                index.pickles[(pickle["uri"], scenarios.get(ids[0], 0), values)] = pickle
        return index

    def pickle(self, uri: str, line: int, example: dict[str, object]) -> Pickle | None:
        """Find a pickle by its file, its scenario's line and its example row.

        Args:
            uri: The feature file, relative to the root.
            line: The scenario's line.
            example: The example row's values, by column.

        Returns:
            The pickle, or ``None``.
        """
        return self.pickles.get((uri, line, tuple(str(value) for value in example.values())))

    def pickle_step(self, pickle: Pickle, line: int) -> Message | None:
        """Find a pickle step by the line of the step it comes from.

        Args:
            pickle: The pickle.
            line: The step's line in the feature file.

        Returns:
            The pickle step, or ``None``.
        """
        for step in pickle["steps"]:
            if self.step_lines.get(step["astNodeIds"][0]) == line:
                found: Message = step
                return found
        return None


def _walk(node: Message, scenarios: dict[str, int], rows: dict[str, tuple[str, ...]], steps: dict[str, int]) -> None:
    for child in node.get("children", []):
        for key in ("background", "scenario"):
            item = child.get(key)
            if not item:
                continue
            for step in item.get("steps", []):
                steps[step["id"]] = step["location"]["line"]
            if key == "scenario":
                scenarios[item["id"]] = item["location"]["line"]
                for examples in item.get("examples", []):
                    for row in examples.get("tableBody", []):
                        rows[row["id"]] = tuple(cell["value"] for cell in row["cells"])
        if child.get("rule"):
            _walk(child["rule"], scenarios, rows, steps)


def _uri(envelope: Message) -> str | None:
    for key in ("source", "gherkinDocument", "pickle"):
        if key in envelope:
            return str(envelope[key]["uri"])
    if "parseError" in envelope:
        uri = envelope["parseError"]["source"].get("uri")
        return None if uri is None else str(uri)
    return None


def _timestamp() -> dict[str, int]:
    now = time.time_ns()
    return {"seconds": now // 1_000_000_000, "nanos": now % 1_000_000_000}


@dataclass
class Fixture:
    """A fixture as the pages show it."""

    name: str
    path: str | None
    line: int | None
    scope: str
    uses: list[str]
    doc: str | None
    library: str | None
    library_docs: str | None


@functools.cache
def _distributions() -> Mapping[str, list[str]]:
    # Reading every installed package's metadata takes about half a second: once per run.
    return importlib.metadata.packages_distributions()


def _library(module_name: str) -> tuple[str | None, str | None]:
    top = module_name.split(".", 1)[0]
    distributions = _distributions().get(top, [top])
    name = distributions[0] if distributions else top
    try:
        metadata = importlib.metadata.metadata(name)
    except importlib.metadata.PackageNotFoundError:
        return name, None
    urls = {}
    for entry in metadata.get_all("Project-URL") or []:
        label, _, url = entry.partition(",")
        urls[label.strip().lower()] = url.strip()
    for label in ("documentation", "docs", "homepage"):
        if label in urls:
            return name, urls[label]
    home = metadata.get_all("Home-page")
    return name, home[0] if home else None


class Report:
    """Collects the run while pytest runs.

    Args:
        project: The project, whose feature files are parsed before anything runs.
    """

    def __init__(self, project: Project) -> None:
        self.project = project
        self.index = PickleIndex.build(project)
        self.used: dict[str, _StepDefinition] = {}
        self.test_cases: dict[str, Message] = {}
        self.finished: list[Message] = []
        # The fixtures steps used, by name and file: folders may each define one of the same name.
        self.fixtures: dict[tuple[str, str | None], Fixture] = {}
        # The feature files this session collected or ran: the report covers only those.
        self.uris: set[str] = set()

    def definition(self, function: Callable[..., object]) -> _StepDefinition | None:
        """Find Kanon's record of a step function.

        Args:
            function: The function pytest-bdd calls.

        Returns:
            The definition, or ``None`` for a step not defined with Kanon's decorators.
        """
        for definition in _DEFINITIONS:
            if definition.function is function:
                return definition
        return None

    def step(self, pickle: Pickle, step: Step, function: Callable[..., object] | None, status: str) -> None:
        """Record a step's outcome.

        Args:
            pickle: The pickle being run.
            step: pytest-bdd's step.
            function: The step function, or ``None`` when no definition was found.
            status: A Cucumber TestStepResult status.
        """
        pickle_step = self.index.pickle_step(pickle, step.line_number)
        if pickle_step is None:
            return
        case = self.test_cases.setdefault(
            pickle["id"], {"id": f"test-case-{pickle['id']}", "pickleId": pickle["id"], "testSteps": []}
        )
        test_step: Message = {"id": f"test-step-{pickle_step['id']}", "pickleStepId": pickle_step["id"]}
        definition = self.definition(function) if function is not None else None
        if definition is not None:
            self.used[definition.id] = definition
            test_step["stepDefinitionIds"] = [definition.id]
            arguments = definition.match(pickle_step["text"]) or []
            test_step["stepMatchArgumentsLists"] = [
                {
                    "stepMatchArguments": [
                        {
                            "group": {"start": argument.group.start, "value": argument.group.value, "children": []},
                            "parameterTypeName": argument.parameter_type.name,
                        }
                        for argument in arguments
                    ]
                }
            ]
        case["testSteps"].append(test_step)
        self.finished.append(
            {
                "testCaseStartedId": f"started-{pickle['id']}",
                "testStepId": test_step["id"],
                "testStepResult": {"status": status, "duration": {"seconds": 0, "nanos": 0}},
                "timestamp": _timestamp(),
            }
        )

    def fixture(self, name: str, definitions: Callable[[str], Sequence[pytest.FixtureDef[Any]] | None]) -> None:
        """Record a fixture a step uses, and the fixtures it depends on.

        Args:
            name: The fixture's name.
            definitions: Finds a name's fixture definitions for the test, as pytest does: the
                last is the one the test gets.
        """
        candidates = definitions(name) if name != "request" else None
        if not candidates:
            return
        definition = candidates[-1]
        function = definition.func
        source = inspect.getsourcefile(function)
        # The project's own fixtures are in its files, a root conftest.py included; an installed
        # package is a library, even inside the project folder.
        relative = self.project.relative(source) if source else None
        if relative is not None and "site-packages" in PurePosixPath(relative).parts:
            relative = None
        library, docs = (None, None) if relative else _library(function.__module__)
        if library == "pytest":
            # pytest documents each of its fixtures at its own anchor.
            docs = f"https://docs.pytest.org/en/stable/reference/reference.html#std-fixture-{name}"
        if (name, relative) in self.fixtures:
            return
        uses = [argument for argument in definition.argnames if argument != "request"]
        self.fixtures[name, relative] = Fixture(
            name=name,
            path=relative,
            line=inspect.getsourcelines(function)[1] if relative else None,
            scope=definition.scope,
            uses=uses,
            doc=inspect.getdoc(function) if relative else None,
            library=library,
            library_docs=docs,
        )
        if relative:
            for dependency in uses:
                self.fixture(dependency, definitions)

    def json(self, *, success: bool) -> str:
        """Build the run report the core reads.

        Args:
            success: Whether the whole run passed.

        Returns:
            The report as JSON.
        """
        envelopes = [envelope for envelope in self.index.envelopes if _uri(envelope) in self.uris]
        for definition in self.used.values():
            uri = self.project.relative(definition.file)
            envelopes.append(
                {
                    "stepDefinition": {
                        "id": definition.id,
                        "pattern": {"source": definition.expression, "type": "CUCUMBER_EXPRESSION"},
                        "sourceReference": {"uri": uri, "location": {"line": definition.line}},
                    }
                }
            )
        for case in self.test_cases.values():
            envelopes.append({"testCase": case})
            envelopes.append(
                {
                    "testCaseStarted": {
                        "attempt": 0,
                        "id": f"started-{case['pickleId']}",
                        "testCaseId": case["id"],
                        "timestamp": _timestamp(),
                    }
                }
            )
        envelopes.extend({"testStepFinished": finished} for finished in self.finished)
        envelopes.append({"testRunFinished": {"success": success, "timestamp": _timestamp()}})
        steps = [
            {
                "step_definition_id": definition.id,
                "keyword": definition.keyword,
                "fixtures": definition.fixtures,
                "doc": definition.doc,
            }
            for definition in self.used.values()
        ]
        fixtures = [asdict(fixture) for fixture in self.fixtures.values()]
        messages = "\n".join(json.dumps(envelope, separators=(",", ":")) for envelope in envelopes)
        return json.dumps({"messages": messages, "steps": steps, "fixtures": fixtures})
