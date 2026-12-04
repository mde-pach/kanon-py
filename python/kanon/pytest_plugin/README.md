# pytest plugin

Runs every `.feature` file of a tests folder as pytest tests, with no file to register them.
pytest loads it by itself, through the `pytest11` entry point. It blocks outgoing connections,
keeps a unit scenario to its own folder's code, and with `--kanon-pages` writes the
documentation model after a run in which every scenario passed.
