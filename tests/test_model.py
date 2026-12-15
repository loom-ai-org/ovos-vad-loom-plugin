"""Real audio through the published model. Skips only when Hugging Face cannot be reached."""
import urllib.error
import wave
from pathlib import Path

import pytest

import ovos_vad_plugin_loom as plugin

CHUNK = 2048  # samples per listener chunk (4096 bytes)


@pytest.fixture(scope="module")
def vad():
    try:
        return plugin.LoomVAD({"threshold": 0.5}, sample_rate=16000)
    except urllib.error.HTTPError:  # the server answered: the pinned repo, revision or file is wrong
        raise
    except urllib.error.URLError as e:
        pytest.skip(f"no network: {e}")


def chunks(pcm: bytes):
    step = CHUNK * 2
    return [pcm[i:i + step] for i in range(0, len(pcm) - step + 1, step)]


def test_silence_is_silence(vad):
    vad.reset()
    assert all(vad.is_silence(c) for c in chunks(b"\0\0" * 16000 * 2))


def speech() -> bytes:
    with wave.open(str(Path(__file__).with_name("speech.wav"))) as w:
        assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (16000, 1, 2)
        return w.readframes(w.getnframes())


def test_speech_clip_has_speech(vad):
    pcm = speech()
    vad.reset()
    decisions = [not vad.is_silence(c) for c in chunks(pcm)]
    assert sum(decisions) / len(decisions) > 0.5


@pytest.mark.parametrize("offset_ms", range(1000, 1512, 64))
def test_extract_speech_keeps_the_whole_utterance(vad, offset_ms):
    """The listener trims a recording with extract_speech before STT, so no speech may go."""
    pcm = speech()
    before = b"\0\0" * 16 * offset_ms
    audio = before + pcm + b"\0\0" * 16 * 2000
    vad.is_silence(pcm[:960])  # audio that a live stream leaves in the buffer
    trimmed = vad.extract_speech(audio)
    start = audio.index(trimmed)
    assert start <= len(before)  # nothing of the clip is cut at the start
    assert start + len(trimmed) >= len(before) + len(pcm) - 2 * 16 * 300  # the clip ends in silence
    assert len(trimmed) < len(audio) - 2 * 16 * 2000  # most of the added silence is gone


def test_extract_speech_of_silence_is_none(vad):
    assert vad.extract_speech(b"\0\0" * 16000 * 2) is None
