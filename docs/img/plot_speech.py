"""Write docs/img/speech.png: the probabilities of the model on a recording, and the part that extract_speech keeps."""
import json
import wave
from pathlib import Path

from plot_cpu import ROOT, replace_block
from plot_style import save

SILENCE_S = 1


def figure_data():
    from ovos_vad_plugin_loom import LoomVAD

    with wave.open(str(ROOT / "tests/speech.wav")) as clip:
        speech = clip.readframes(clip.getnframes())
    silence = bytes(32000 * SILENCE_S)
    recording = silence + speech + silence
    vad = LoomVAD({}, sample_rate=16000)
    trimmed = vad.extract_speech(recording)
    start = recording.index(trimmed) / 32000
    return {"threshold": vad.threshold, "kept": [round(start, 2), round(start + len(trimmed) / 32000, 2)],
            "probabilities": [round(p, 2) for p in vad.speech_probabilities(recording)]}


def alt_text(data):
    frames = [i for i, p in enumerate(data["probabilities"]) if p >= data["threshold"]]
    return (f"Speech probability of a recording of {len(data['probabilities']) * 0.032:.1f} s. Speech frames are from "
            f"{frames[0] * 0.032:.2f} s to {(frames[-1] + 1) * 0.032:.2f} s, and the plugin keeps "
            f"{data['kept'][0]:.2f} s to {data['kept'][1]:.2f} s.")


def draw(fig, theme, data):
    ax = fig.subplots()
    times = [(i + 0.5) * 0.032 for i in range(len(data["probabilities"]))]
    ax.axvspan(*data["kept"], color=theme["series"][0], alpha=0.12, linewidth=0)
    ax.plot(times, data["probabilities"], color=theme["series"][0])
    ax.axhline(data["threshold"], color=theme["muted"], linewidth=1, linestyle="--")
    ax.text(0.02, data["threshold"] + 0.02, "threshold", color=theme["muted"])
    ax.text(sum(data["kept"]) / 2, 1.04, "kept for speech recognition", ha="center", color=theme["series"][0])
    ax.set_xlim(0, times[-1])
    ax.set_ylim(0, 1.12)
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("Speech probability")


if __name__ == "__main__":
    result = figure_data()
    save(str(ROOT / "docs/img/speech"), draw, result)
    replace_block("docs/index.md", "speech-figure", f"![{alt_text(result)}](img/speech.png)")
