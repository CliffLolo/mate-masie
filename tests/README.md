# Tests

- `./tests/run` plays the scenarios in `docs/test-plan.md` as real Claude Code sessions against the plugin in `solution/`, in a fresh fixture project outside this repo, and checks the result with code. `./tests/run --help` lists the options; `--count` prints how many model sessions a run needs without running anything.
- `scenarios.py` holds the scenarios (numbered as in the test plan), `fixtures.py` builds the fixture projects, `results/` holds the last results, including the stored proof that each check fails without the plugin.
- `engine/` holds the engine tests, which need no model: `python3 -m unittest discover -s tests/engine`. They also pass on Python 3.9. `engine/measure.py` measures the turn flag and the typed-password detection on `engine/corpus/`, three batches of messages written by separate agents that were not shown the engine.
- `spike/` is the measurement made on Sat 5 Dec before the build; see `docs/spike-results.md`.

Planted secret-like values are generated for each try and are never written into this repo; stored replies have them removed.
