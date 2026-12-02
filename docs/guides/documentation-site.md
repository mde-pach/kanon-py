# Building the documentation site

Kanon writes the project's documentation model after a run in which every scenario passed. The
MkDocs plugin turns it into a Material for MkDocs site.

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

Every page comes from the model, so `docs_dir` points at the folder the model is written to.
The plugin turns on the Markdown extensions its pages need, adds its stylesheet, and builds
the navigation unless `mkdocs.yml` sets a `nav`. The API sections are rendered by mkdocstrings.

## Several test runs

When a project's scenarios run in more than one runner, save each run's report and join them:

```sh
pytest --kanon-report .kanon/python.json
kanon pages .kanon/python.json .kanon/typescript.json
```
