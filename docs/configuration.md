# Configuration
<!-- agent-hint
covers: each setting of the plugin, its default and its effect, the CPU load of push_ms, and offline use
source: ovos_vad_plugin_loom/__init__.py:LoomVAD, benchmarks/results/cpu.json
generated: the CPU table, by docs/img/plot_cpu.py
verify: pytest -q tests/test_docs.py
see: how-it-works.md
-->

This page lists each setting. They go in a section with the name of the plugin, inside `VAD`.

## Example

```json
{
  "listener": {
    "VAD": {
      "module": "ovos-vad-plugin-loom",
      "ovos-vad-plugin-loom": {
        "threshold": 0.6,
        "push_ms": 256
      }
    }
  }
}
```

## Settings

| Key | Default | Effect |
| :--- | :--- | :--- |
| `threshold` | `0.5` | The lowest speech probability that is speech. Raise it when noise keeps the recording open. Lower it when the listener misses quiet speech. |
| `push_ms` | `256` | Audio that the plugin collects before it calls the model. See [CPU load](#cpu-load). |
| `padding_duration_ms` | `300` | Audio that stays on each side of the speech when the listener removes silence. |
| `model` | download | Path to a local `silero-vad.gguf`. |
| `verify` | `null` | The signature check of the model file. See [Signature check](#signature-check). |

The listener sets how much speech starts a command with `speech_begin` (default `0.3` s), and how much silence ends it with `silence_end` (default `0.7` s). These keys are in `listener`, not in `VAD`.

## CPU load

<!-- cpu-figure:start -->
![CPU load on a Raspberry Pi 4 Model B Rev 1.4: 11.2 % of one core at a push_ms of 32, 3.2 % at the default of 256.](img/cpu.png)
<!-- cpu-figure:end -->

`img/plot_cpu.py` makes this figure and the table from `benchmarks/results/cpu.json`. The load is the CPU time divided by the length of the audio, and 100 % is one full core.

<!-- cpu:start -->
Measured on a Raspberry Pi 4 Model B Rev 1.4 with loom-py-rt 1.0.0. `*` marks the default.

| `push_ms` | Threads | Another program uses one core | CPU load | Elapsed time for each second of audio |
| ---: | ---: | :--- | ---: | ---: |
| 32 | 1 | no | 11.2 % | 112 ms |
| 64 | 1 | no | 6.3 % | 63 ms |
| 128 | 1 | no | 3.8 % | 38 ms |
| 256* | 1 | no | 3.2 % | 32 ms |
| 512 | 1 | no | 2.5 % | 25 ms |
| 256 | 4 | no | 7.6 % | 33 ms |
| 256 | 1 | yes | 3.1 % | 32 ms |
| 256 | 4 | yes | 273.7 % | 939 ms |
<!-- cpu:end -->

Each call of the model has a fixed cost, so many small calls use more CPU. A large `push_ms` makes the decision later, by up to that time. The listener sends chunks of 128 ms (4096 bytes) by default. A `push_ms` of `128` or less then makes one call for each chunk, so it gives the same decisions and the same load as `128`. The rows below `128` in the table use chunks of `push_ms`.

- On a Raspberry Pi Zero, keep `256` or more.
- On a faster device, `128` gives the earliest decision with the default chunk.

### CPU threads

The plugin sets the environment variable `LOOM_N_THREADS` to `1` when it has no value. With more threads, the CPU load is higher for the same result. When another program uses one of the cores, the threads wait for each other, and the model takes almost as long as the audio. The table shows both cases.

loom applies the variable to a model when it opens it. Silero VAD is a recurrent model, and loom reads the variable again after each pass, so a value for the VAD alone does not stay. The variable thus also applies to the other loom models of the process that set no value of their own, such as a speech recognition model. `ovos-ww-plugin-loom` sets its own value. To use another number of threads, set `LOOM_N_THREADS` before the listener starts.

## Use without a network

The plugin downloads `silero-vad.gguf` (4.3 MB) and its signature once, from a pinned revision of [loom-ai-org/silero-vad-loom](https://huggingface.co/loom-ai-org/silero-vad-loom). The files go to `$XDG_CACHE_HOME/ovos-vad-plugin-loom/<revision>/`. `XDG_CACHE_HOME` is `~/.cache` by default.

To prepare a device that has no network, do one of these:

- Copy the cache folder from another machine.
- Copy the two files to one folder, and set `model` to the path of `silero-vad.gguf`.

## Signature check

loom-py-rt 1.0.0 does not check signatures, and it refuses the `verify` option. With that version, leave `verify` at `null`.

With a loom-py-rt version that has signature checks, the plugin passes `true`, `false` or `"warn"` to loom without a change, and `null` leaves the decision to loom. The check needs the `.sig` file in the same folder as the model. The plugin downloads both files. For a local `model`, copy both files. Set `false` only for a file that you trust.

---
[← Getting started](getting-started.md) · [Home](index.md) · [How it works →](how-it-works.md)
