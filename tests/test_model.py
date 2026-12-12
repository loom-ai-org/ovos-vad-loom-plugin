"""Real audio through the published model. Skips when the model cannot be loaded."""
import wave
from pathlib import Path

import pytest

import ovos_vad_plugin_loom as plugin

CHUNK = 2048  # samples per listener chunk (4096 bytes)


@pytest.fixture(scope="module")
def vad():
    try:
        return plugin.LoomVAD({"threshold": 0.5}, sample_rate=16000)
    except Exception as e:  # no network, no loom wheel for this platform
        pytest.skip(f"model not available: {e}")


def chunks(pcm: bytes):
    step = CHUNK * 2
    return [pcm[i:i + step] for i in range(0, len(pcm) - step + 1, step)]


def test_silence_is_silence(vad):
    vad.reset()
    assert all(vad.is_silence(c) for c in chunks(b"\0\0" * 16000 * 2))


def test_speech_clip_has_speech(vad):
    with wave.open(str(Path(__file__).with_name("speech.wav"))) as w:
        assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (16000, 1, 2)
        pcm = w.readframes(w.getnframes())
    vad.reset()
    decisions = [not vad.is_silence(c) for c in chunks(pcm)]
    assert sum(decisions) / len(decisions) > 0.5
