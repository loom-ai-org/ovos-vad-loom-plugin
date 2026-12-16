# How it works
<!-- agent-hint
covers: how the plugin decides between speech and silence on live audio, and how it removes silence from a recording
source: ovos_vad_plugin_loom/__init__.py:LoomVAD
generated: no
verify: pytest -q tests/test_docs.py
see: development.md
-->

This page explains the two jobs of the plugin. You do not need it to use the plugin.

Silero VAD gives one speech probability for each frame of 512 samples (32 ms) at 16 kHz. It is a recurrent model: its state goes from one frame to the next, so the result depends on the audio before the frame.

## Live audio

The listener calls `is_silence(chunk)` for each chunk from the microphone.

```mermaid
flowchart LR
  A[chunk] --> B[buffer]
  B -->|less than push_ms| C[last decision]
  B -->|push_ms or more| D[loom stream]
  D --> E{a frame at or above threshold?}
  E -->|yes| F[speech]
  E -->|no| G[silence]
```

1. The plugin adds the chunk to a buffer. Until the buffer holds `push_ms` of audio, it returns the last decision.
2. It then sends the buffer to one open loom stream, which keeps the state of the model.
3. The audio is speech when the probability of one frame or more is at or above `threshold`.
4. When the audio does not complete a frame, the last decision stays.

Chunks can have any length. `reset()` empties the buffer, clears the state of the model and sets the decision to silence.

The buffer makes the decision late by up to `push_ms`. No audio is lost, because the listener keeps the audio of the command itself.

## Silence around a command

Before speech recognition, the listener calls `extract_speech(audio)` with the full recording. It does this only when `remove_silence` is `true` in `listener` (the default), the speech recognition plugin does not stream, and the recording is longer than 1 s. When the result is shorter than 1 s, the listener uses the full recording.

1. The plugin clears the state and sends the full recording to the model, in blocks of 4 s. The decisions are thus for each frame, without the delay of the live buffer.
2. It finds the first and the last speech frame, and adds `padding_duration_ms` of audio on each side.
3. It returns the audio between these points. A pause inside the command stays.
4. When no frame is speech, it returns `None`, and the listener uses the full recording.

## First call

loom prepares its compute graph on the first call of a model, which takes more time than the next calls. The plugin makes this call with silence when it loads, and then clears the state.

---
[← Configuration](configuration.md) · [Home](index.md) · [Development →](development.md)
