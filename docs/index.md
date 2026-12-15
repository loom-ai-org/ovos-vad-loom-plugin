# ovos-vad-plugin-loom documentation
<!-- agent-hint
covers: the reading order of the docs and one line for each page
source: docs/
generated: no
verify: diff <(ls docs/*.md | grep -v index.md | xargs -n1 basename | sort) <(grep -o '([a-z0-9-]*\.md)' docs/index.md | tr -d '()' | sort -u)
see: ../README.md
-->

Speech detection for OpenVoiceOS with Silero VAD v6, on devices as small as a Raspberry Pi Zero.

<!-- speech-figure:start -->
![Speech probability of a recording of 5.3 s. Speech frames are from 1.06 s to 4.19 s, and the plugin keeps 0.76 s to 4.49 s.](img/speech.png)
<!-- speech-figure:end -->

`img/plot_speech.py` makes this figure from `tests/speech.wav`, with the plugin.

## Quickstart

```bash
uv pip install --prerelease=allow ovos-vad-plugin-loom
```

```json
{
  "listener": {
    "VAD": {"module": "ovos-vad-plugin-loom"}
  }
}
```

[Getting started](getting-started.md#test-the-plugin-on-a-wav-file) has a script that shows the plugin at work on a WAV file.

## Pages

| Page | What you get there |
| :--- | :--- |
| [Getting started](getting-started.md) | Install, configuration, a test on a WAV file, and fixes for a plugin that does not load |
| [Configuration](configuration.md) | Each setting, the CPU load, and use without a network |
| [How it works](how-it-works.md) | The live decision and the removal of silence |
| [Development](development.md) | Tests, the benchmark and the figures |
