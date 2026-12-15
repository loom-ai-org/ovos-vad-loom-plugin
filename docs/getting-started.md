# Getting started
<!-- agent-hint
covers: install, enable the plugin in OpenVoiceOS, test it on a WAV file, and fix a plugin that does not load
source: ovos_vad_plugin_loom/__init__.py, tests/speech.wav
generated: no
verify: pytest -q tests/test_docs.py
see: configuration.md
-->

This page takes you from the install to a listener that uses the plugin.

## Install

Install the plugin in the environment of the listener:

```bash
uv pip install --prerelease=allow ovos-vad-plugin-loom
```

PyPI has wheels of the `loom-py-rt` runtime for Python 3.10 to 3.13 on Linux (x86-64, 64-bit ARM) and macOS.

### Raspberry Pi Zero (armv6l)

PyPI has no `loom-py-rt` wheel for the Raspberry Pi Zero, Zero W and Pi 1. The loom-py release page has one, for Python 3.11 only. Install it before the plugin:

```bash
uv pip install https://github.com/loom-ai-org/loom-py/releases/download/1.0.0/loom_py_rt-1.0.0-cp311-cp311-linux_armv6l.whl
uv pip install --prerelease=allow ovos-vad-plugin-loom
```

## Enable the plugin

1. Open `~/.config/mycroft/mycroft.conf`.
2. Set the VAD module in `listener`:

   ```json
   {
     "listener": {
       "VAD": {
         "module": "ovos-vad-plugin-loom"
       }
     }
   }
   ```

3. Restart the listener. On its first start the plugin downloads the model, so the device needs a network connection.
4. Give a command. The listener stops the recording a short time after you stop speaking.

## Test the plugin on a WAV file

The plugin also works without the listener. This script adds 2 s of silence on each side of a clip, and then removes the silence with the plugin. Save it as `speech.py`. The file must have a sample rate of 16 kHz, one channel and 16-bit samples.

```python
import sys
import wave

from ovos_vad_plugin_loom import LoomVAD

vad = LoomVAD({"threshold": 0.5}, sample_rate=16000)
with wave.open(sys.argv[1]) as clip:  # 16 kHz, mono, 16 bits
    audio = clip.readframes(clip.getnframes())
silence = bytes(2 * 32000)  # 2 s
recording = silence + audio + silence
trimmed = vad.extract_speech(recording)
print(f"recording {len(recording) / 32000:.2f} s, speech {len(trimmed) / 32000:.2f} s")
```

Run it on the clip from this repository:

```bash
python speech.py tests/speech.wav
```

```text
recording 7.33 s, speech 3.74 s
```

## When the plugin does not load

The log of the listener shows `VAD plugin ovos-vad-plugin-loom could not be loaded!`, and the reason follows.

| Message | Cause and fix |
| :--- | :--- |
| `URLError` or `HTTPError` | The download failed. Connect the device for the first start, or [prepare the model](configuration.md#use-without-a-network). |
| `Silero VAD takes 16000 Hz audio` | `sample_rate` in `listener` is not `16000`. |
| `'NoneType' object is not callable` | The runtime `loom-py-rt` is not installed. On armv6l, use [its wheel](#raspberry-pi-zero-armv6l). |

---
[Home](index.md) · [Configuration →](configuration.md)
