"""Types of the native module, built from the core's Rust crates with PyO3."""

def feature_files(cwd: str) -> tuple[str, list[str]] | None:
    """Return the project root and its feature files, or ``None`` when no ``kanon.toml`` is found."""

def run(argv: list[str], cwd: str, messages: str, extra: str = "[]") -> tuple[int, str, str]:
    """Run a ``kanon`` command; return its exit code, standard output and standard error."""

def project(cwd: str) -> str | None:
    """Return the project as JSON, or ``None`` when no ``kanon.toml`` is found."""

def write_pages(cwd: str, report: str) -> str:
    """Write the documentation model from a finished run; return the file written."""
