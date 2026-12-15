# Development
<!-- agent-hint
covers: how to run the tests, the CPU benchmark and the figure scripts
source: tests/, benchmarks/cpu.py, docs/img/
generated: no
verify: pytest -q tests/test_docs.py
see: index.md
-->

This page is for a person who changes the plugin.

## Tests

```bash
uv venv
uv pip install --prerelease=allow -e ".[test]"
uv run --no-project pytest tests
```

- `tests/test_unit.py` uses a fake model. It checks the buffer, the decisions and the settings.
- `tests/test_model.py` runs the real model on `tests/speech.wav`, a synthetic voice. The test downloads the model. It skips only when the network does not work. A wrong revision or file name is a failure.
- `tests/test_docs.py` compares the documentation with the code and the result files.

## Benchmark

`benchmarks/cpu.py` measures the CPU load at several `push_ms` values:

```bash
python benchmarks/cpu.py benchmarks/results/cpu.json
```

## Figures and tables

After a change of the result file or the model, make the figures and the table again:

```bash
uv run --no-project --with matplotlib python docs/img/plot_speech.py
uv run --no-project --with matplotlib python docs/img/plot_cpu.py
```

`tests/test_docs.py` fails when the table or the data of the CPU figure does not agree with the result file.

## Change the model

1. Set `MODEL_REVISION` in `ovos_vad_plugin_loom/__init__.py` to a commit of the Hugging Face repository.
2. Run the tests and make the figures again.

---
[← How it works](how-it-works.md) · [Home](index.md)
