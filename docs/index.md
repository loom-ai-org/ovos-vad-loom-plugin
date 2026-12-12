# ovos-vad-plugin-loom

## Contents

- [Function](#function)
- [Settings](#settings)
- [Model download](#model-download)
- [Signature check](#signature-check)
- [Install on armv6l](#install-on-armv6l)

## Function

The plugin gives the OpenVoiceOS listener a voice activity detector. The detector is Silero VAD v6, in the loom file `silero-vad.gguf` from the Hugging Face repo `loom-ai-org/silero-vad-loom`.

The model gives one speech probability for each frame of 512 samples (32 ms) at 16 kHz. The plugin keeps one loom frame stream open. The stream keeps the model state from one chunk to the next, so the listener can send chunks of any length. The plugin does these steps for each chunk:

1. It converts the 16-bit mono PCM to floats.
2. It pushes the floats into the stream.
3. If the chunk completes one or more frames, the chunk is speech when one frame has a probability at or above `threshold`.
4. If the chunk completes no frame, the plugin keeps the decision of the last chunk.

`reset()` clears the stream state and sets the decision to silence.

The plugin accepts only 16 kHz audio. Other sample rates cause a `ValueError`.

## Settings

| Key | Default | Function |
| :--- | :--- | :--- |
| `threshold` | `0.5` | Speech probability at which a frame is speech. |
| `model` | none | Path to a local `silero-vad.gguf`. Put its `.sig` file in the same folder. |
| `verify` | `null` | Signature policy for loom: `null` (loom decides), `true`, `false`, `"warn"`. Needs a loom-py-rt version with signature checks. |

```json
"listener": {
  "VAD": {
    "module": "ovos-vad-plugin-loom",
    "ovos-vad-plugin-loom": {"threshold": 0.5}
  }
}
```

## Model download

When `model` is not set, the plugin downloads `silero-vad.gguf` (4.3 MB) and `silero-vad.gguf.sig` at a pinned revision of the Hugging Face repo. It uses the Python standard library for the download. The files go to `$XDG_CACHE_HOME/ovos-vad-plugin-loom/<revision>/` (default `~/.cache`). The plugin downloads the files one time only.

## Signature check

loom-py-rt 1.0.0 does not check signatures, and its `Model.from_file` takes no `verify` argument. With that version, leave `verify` unset. The plugin passes `verify` to loom only when the setting has a value.

A loom-py-rt version with signature checks examines the model file against its `.sig` file before it loads the model. The loom-ai-org key is built into loom, so the default policy (`require`) loads the published file. If the check fails, the plugin does not load. Set `verify` to `false` only for a file that you trust, for example your own export.

## Install on armv6l

PyPI does not accept armv6l wheels. On a Raspberry Pi Zero, Zero W or Pi 1, install `loom-py-rt` from the loom-py release page before the plugin:

```bash
uv pip install https://github.com/loom-ai-org/loom-py/releases/download/1.0.0/loom_py_rt-1.0.0-cp311-cp311-linux_armv6l.whl
uv pip install ovos-vad-plugin-loom
```

The wheel is for Python 3.11.
