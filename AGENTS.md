# ovos-vad-plugin-loom

An OpenVoiceOS VAD plugin: Silero VAD v6 on the loom runtime. The repository name is `ovos-vad-loom-plugin`, and the package name is `ovos-vad-plugin-loom`.

## Map

| Path | Content |
| :--- | :--- |
| `ovos_vad_plugin_loom/__init__.py` | the plugin class `LoomVAD`, the download and the model load |
| `tests/` | unit tests, tests with the real model, and tests of the documentation |
| `benchmarks/` | the CPU measurement, with its result in `benchmarks/results/` |
| `docs/` | the documentation; start at `docs/index.md` |

## Commands

```bash
uv venv && uv pip install --prerelease=allow -e ".[test]"
uv run --no-project pytest tests
```

## Rules

- The only runtime dependencies are `ovos-plugin-manager` and `loom-py-rt`. The code must run on a Raspberry Pi Zero without numpy.
- `is_silence` takes chunks of any size.
- `extract_speech` never cuts speech. It scores the full recording, not the delayed live buffer.
- Pin the model to a commit, never to a branch.
- Keep `LOOM_N_THREADS` at 1 unless the user sets it. loom reads it again on live audio, so do not restore it after the load.
- Never type a measured number into the docs. Change the result file, then run the scripts in `docs/img/`.
- Never edit `version.py`.
