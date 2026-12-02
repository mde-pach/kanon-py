"""Runs the core's shared features, from the ``core`` submodule, against the Python package."""

from pathlib import Path

from pytest_bdd import scenarios

FEATURES = Path(__file__).resolve().parents[1] / "core" / "compatibility" / "features"

scenarios(*sorted(str(path) for path in FEATURES.glob("*.feature") if not path.stem.endswith("-typescript")))
