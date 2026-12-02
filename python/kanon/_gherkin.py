"""Parsing ``.feature`` files with Cucumber's official parser into Cucumber Messages."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from gherkin.stream.gherkin_events import GherkinEvents

if TYPE_CHECKING:
    from pathlib import Path

    from gherkin.stream.source_events import Event


def parse(root: Path, uris: list[str]) -> str:
    """Parse feature files into newline-delimited Cucumber Messages.

    Args:
        root: The project root.
        uris: The files to parse, relative to the root, with ``/`` separators.

    Returns:
        One JSON envelope per line: each file's source, GherkinDocument and Pickles,
            or its parse errors.
    """
    events = GherkinEvents(GherkinEvents.Options(print_source=True, print_ast=True, print_pickles=True))
    lines: list[str] = []
    for uri in uris:
        source: Event = {
            "source": {
                "uri": uri,
                "data": (root / uri).read_text(encoding="utf-8"),
                "mediaType": "text/x.cucumber.gherkin+plain",
            }
        }
        lines.extend(json.dumps(envelope, separators=(",", ":")) for envelope in events.enum(source))
    return "\n".join(lines) + "\n"
