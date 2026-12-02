# Building the documentation site

Kanon writes the project's documentation model after a run in which every scenario passed. The
MkDocs plugin turns it into a [Material for MkDocs](https://squidfunk.github.io/mkdocs-material/)
site.

```sh
pip install "kanon[mkdocs] @ git+https://github.com/mde-pach/kanon-py"
pytest --kanon-pages      # writes .kanon/pages.json, only if every scenario passed
mkdocs build
```

A minimal `mkdocs.yml`:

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
extensions its pages need, adds its stylesheet, and builds the navigation unless `mkdocs.yml`
sets a `nav`. The `mkdocstrings` line renders the Python API sections; without it they are
left out.

A project whose scenarios also run in a TypeScript runner joins both runs: see
[a project in both languages](https://mde-pach.github.io/kanon/docs/guides/packages/#a-project-in-both-languages).
