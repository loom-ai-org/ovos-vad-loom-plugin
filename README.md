# ovos-vad-plugin-loom

An OpenVoiceOS VAD plugin. It runs [Silero VAD v6](https://huggingface.co/loom-ai-org/silero-vad-loom) on the [loom](https://github.com/loom-ai-org/loom-py) runtime.

## Install

```bash
uv pip install ovos-vad-plugin-loom
```

On a Raspberry Pi Zero, Zero W or Pi 1 (armv6l), PyPI has no `loom-py-rt` wheel. Install the wheel from the loom-py release page first:

```bash
uv pip install https://github.com/loom-ai-org/loom-py/releases/download/1.0.0/loom_py_rt-1.0.0-cp311-cp311-linux_armv6l.whl
uv pip install ovos-vad-plugin-loom
```

## Configure

```json
"listener": {
  "VAD": {
    "module": "ovos-vad-plugin-loom",
    "ovos-vad-plugin-loom": {"threshold": 0.5}
  }
}
```

See [docs/index.md](docs/index.md) for all settings and the model details.
