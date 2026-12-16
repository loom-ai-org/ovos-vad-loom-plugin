# ovos-vad-plugin-loom
<!-- agent-hint
covers: what the plugin does, install, the smallest config, and where each topic is documented
source: ovos_vad_plugin_loom/__init__.py, pyproject.toml
generated: no
verify: pytest -q tests/test_docs.py
see: docs/index.md
-->

An OpenVoiceOS voice activity detection (VAD) plugin. It runs [Silero VAD v6](https://huggingface.co/loom-ai-org/silero-vad-loom) on the [loom](https://github.com/loom-ai-org/loom-py) runtime. It needs no onnxruntime and no numpy, so it also runs on a Raspberry Pi Zero.

## Install

```bash
uv pip install --prerelease=allow ovos-vad-plugin-loom
```

PyPI has `loom-py-rt` wheels for Python 3.10 to 3.13 on Linux (x86-64, 64-bit ARM) and macOS. For a Raspberry Pi Zero, see [armv6l](docs/getting-started.md#raspberry-pi-zero-armv6l).

## Quickstart

Put this in `~/.config/mycroft/mycroft.conf` and restart the listener:

```json
{
  "listener": {
    "VAD": {
      "module": "ovos-vad-plugin-loom"
    }
  }
}
```

The plugin downloads the model (4.3 MB) on its first start. The listener then uses it to run the wake word only while somebody speaks, to find the end of each command, and to remove the silence around a command before a speech recognition plugin that does not stream.

## Documentation

| Page | What you get there |
| :--- | :--- |
| [Getting started](docs/getting-started.md) | Install, configuration, a test on a WAV file, and fixes for a plugin that does not load |
| [Configuration](docs/configuration.md) | Each setting, the CPU load, and use without a network |
| [How it works](docs/how-it-works.md) | The live decision and the removal of silence |
| [Development](docs/development.md) | Tests, the benchmark and the figures |

## Licence

The plugin is Apache-2.0. The Silero VAD model is MIT.
