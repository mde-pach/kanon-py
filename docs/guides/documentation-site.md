# Building the documentation site

Kanon writes the project's documentation model after a run in which every scenario passed. The
MkDocs plugin turns it into a [Material for MkDocs](https://squidfunk.github.io/mkdocs-material/)
site.

```sh
pip install "kanon[mkdocs] @ git+https://github.com/mde-pach/kanon-py"
pytest --kanon-pages      # writes .kanon/pages.json, only if every scenario passed
mkdocs build
```

The `mkdocs` extra brings Material for MkDocs and mkdocstrings' Python handler. A minimal
`mkdocs.yml`:

```yaml
site_name: My project
docs_dir: .kanon
theme:
  name: material
plugins:
  - search
  - kanon
  - mkdocstrings
```

Every page comes from the model, so `docs_dir` is the folder the model is written to, which
holds nothing else to publish: add `.kanon/` to `.gitignore`. The plugin turns on the Markdown
extensions its pages need and the Material features the site is laid out with (tabs, section
pages, the expanded navigation, code copying), adds its stylesheet, and builds the navigation
unless `mkdocs.yml` sets a `nav`. Without a `palette` in `mkdocs.yml`, the site has Material's
light and dark schemes, which the reader switches. Each folder's code shows every name
mkdocstrings' `filters` keep, with a docstring or without, and leaves out `__all__`; a project's own mkdocstrings options
replace these. The `mkdocstrings` line documents each folder's code, found in the `source` folder of
`kanon.toml` and laid out by Kanon's own templates; without it the Code sections are left out.

## What the site contains

- **Home**: the project's `README.md`.
- **Guides**: the project's own Markdown documents, listed in `kanon.toml`, and opened by
  `docs/index.md` when the project has one:

  ```toml
  [docs]
  include = ["docs/guides"]
  ```

- **Entry points**: each entry point declared in `kanon.toml` (`[[entrypoint]]`), with its
  features. A project without entry points has no such section.
- **Internals**: the other folders with code or scenarios, nested as on disk, each opening with
  its README and ending with its code. A folder holding several modules gives each one a page.
- **A page per feature**: its scenarios, each step opening on the step definition that ran it,
  then the fixtures and support code they use.
- **Decisions**, when the project records them, and **About these docs**.

[The generated documentation](https://mde-pach.github.io/kanon/docs/concepts/documentation)
explains each part.

A project whose scenarios also run in a TypeScript runner joins both runs: see
[a project in both languages](https://mde-pach.github.io/kanon/docs/guides/packages).
