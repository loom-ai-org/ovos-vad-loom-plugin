import os
import struct
from types import SimpleNamespace
from unittest import mock

import pytest

import ovos_vad_plugin_loom as plugin


class FakeStream:
    """Answers each push with the probabilities queued for it."""

    def __init__(self, answers):
        self.answers = list(answers)
        self.pushed = []
        self.resets = 0
        self.warm = None

    def push(self, samples):
        if self.warm is None:  # the plugin's warm-up push
            self.warm = len(samples)
            return SimpleNamespace(probability=lambda label: [])
        self.pushed.append(samples)
        probs = self.answers.pop(0)
        return SimpleNamespace(probability=lambda label: probs if label == "speech" else None)

    def reset(self):
        self.resets += 1


def make_vad(answers, **config):
    stream = FakeStream(answers)
    model = SimpleNamespace(speech2class=SimpleNamespace(stream=lambda: stream))
    with mock.patch.object(plugin.loom.Model, "from_file", return_value=model) as from_file:
        vad = plugin.LoomVAD({"model": "/m.gguf", "push_ms": 0, **config}, sample_rate=16000)
    return vad, stream, from_file


def test_threshold_decides():
    vad, _, _ = make_vad([[0.2], [0.7], [0.49, 0.51]], threshold=0.5)
    assert vad.is_silence(b"\0\0" * 512) is True
    assert vad.is_silence(b"\0\0" * 512) is False
    assert vad.is_silence(b"\0\0" * 1024) is False  # any frame over the threshold is speech


def test_default_threshold_is_half():
    vad, _, _ = make_vad([[0.45]])
    assert vad.threshold == 0.5
    assert vad.is_silence(b"\0\0" * 512) is True


def test_chunk_with_no_complete_frame_keeps_last_decision():
    vad, _, _ = make_vad([[0.9], [], [0.1], []])
    assert vad.is_silence(b"\0\0" * 512) is False
    assert vad.is_silence(b"\0\0" * 480) is False
    assert vad.is_silence(b"\0\0" * 512) is True
    assert vad.is_silence(b"\0\0" * 480) is True


def test_first_chunk_with_no_frame_is_silence():
    vad, _, _ = make_vad([[]])
    assert vad.is_silence(b"\0\0" * 100) is True


def test_int16_scaled_to_floats():
    vad, stream, _ = make_vad([[0.0]])
    vad.is_silence(struct.pack("<3h", -32768, 0, 16384))
    assert stream.pushed[0] == [-1.0, 0.0, 0.5]


def test_reset_resets_stream_and_decision():
    vad, stream, _ = make_vad([[0.9]])
    vad.is_silence(b"\0\0" * 512)
    vad.reset()
    assert stream.resets == 2  # one after the warm-up
    assert vad._silent is True


def test_verify_passed_to_loom():
    _, _, from_file = make_vad([], verify="warn")
    from_file.assert_called_once_with("/m.gguf", verify="warn")
    _, _, from_file = make_vad([])
    from_file.assert_called_once_with("/m.gguf")


def test_other_sample_rate_refused():
    with pytest.raises(ValueError):
        plugin.LoomVAD({"model": "/m.gguf"}, sample_rate=8000)


def test_download_writes_both_files_at_pinned_revision(tmp_path):
    urls = []

    def fake_urlopen(url, timeout):
        urls.append(url)
        return mock.MagicMock(__enter__=lambda s: SimpleNamespace(read=lambda: url.encode()))

    with mock.patch.object(plugin.urllib.request, "urlopen", fake_urlopen):
        path = plugin.download_model(tmp_path)
        plugin.download_model(tmp_path)  # cached: no second fetch
    assert path == tmp_path / "silero-vad.gguf"
    assert (tmp_path / "silero-vad.gguf.sig").is_file()
    assert len(urls) == 2
    assert all(f"/resolve/{plugin.MODEL_REVISION}/" in u for u in urls)


def test_audio_is_pushed_in_256_ms_blocks_by_default():
    vad, stream, _ = make_vad([[0.1] * 8, [0.9] * 8], push_ms=256)
    chunk = b"\0\0" * 512  # 32 ms
    answers = [vad.is_silence(chunk) for _ in range(16)]
    assert [len(p) for p in stream.pushed] == [4096, 4096]
    assert answers == [True] * 15 + [False]


def test_default_push_is_256_ms():
    vad, _, _ = make_vad([], push_ms=256)
    assert vad.push_bytes == 4096 * 2
    with mock.patch.object(plugin.loom.Model, "from_file"):
        assert plugin.LoomVAD({"model": "/m.gguf"}, sample_rate=16000).push_bytes == 8192


def test_reset_drops_pending_audio():
    vad, stream, _ = make_vad([[0.9]], push_ms=64)
    vad.is_silence(b"\0\0" * 512)
    vad.reset()
    vad.is_silence(b"\0\0" * 512)
    assert stream.pushed == []


def test_model_is_warmed_up_on_load():
    vad, stream, _ = make_vad([], push_ms=256)
    assert stream.warm == 4096
    assert stream.resets == 1


def test_extract_speech_pads_the_first_and_last_speech_frame():
    audio = bytes(range(256)) * 4 * 40  # 40 frames of 1024 bytes
    probabilities = [0.1] * 12 + [0.9] * 3 + [0.1] * 4 + [0.5] + [0.1] * 20  # a pause between two parts
    vad, stream, _ = make_vad([probabilities], padding_duration_ms=64)
    assert vad.extract_speech(audio) == audio[10 * 1024:22 * 1024]
    assert [len(p) for p in stream.pushed] == [40 * 512]  # one push for the whole recording
    assert stream.resets == 3  # after the warm-up, before and after the recording


def test_extract_speech_stays_inside_the_audio():
    audio = b"\1\0" * 512 * 4
    vad, _, _ = make_vad([[0.9] * 4])
    assert vad.extract_speech(audio) == audio


def test_extract_speech_without_speech_is_none():
    vad, _, _ = make_vad([[0.49] * 4])
    assert vad.extract_speech(b"\0\0" * 512 * 4) is None


@pytest.mark.parametrize("before,expected", [(None, "1"), ("6", "6")])
def test_one_thread_unless_the_user_sets_a_count(monkeypatch, before, expected):
    monkeypatch.setenv("LOOM_N_THREADS", "x")  # restores the variable after the test
    if before is None:
        monkeypatch.delenv("LOOM_N_THREADS")
    else:
        monkeypatch.setenv("LOOM_N_THREADS", before)
    seen = []
    with mock.patch.object(plugin.loom.Model, "from_file",
                           side_effect=lambda path: seen.append(os.environ["LOOM_N_THREADS"]) or mock.MagicMock()):
        plugin.LoomVAD({"model": "/m.gguf"}, sample_rate=16000)
    assert seen == [expected]
    assert os.environ["LOOM_N_THREADS"] == expected  # loom reads it again on live audio


def test_extract_speech_pushes_a_long_recording_in_blocks():
    frames = 300  # 9.6 s: blocks of 128, 128 and 44 frames
    probabilities = [[0.1] * 128, [0.1] * 100 + [0.9] * 28, [0.9] * 4 + [0.1] * 40]
    vad, stream, _ = make_vad(probabilities, padding_duration_ms=32.55)  # 1041.6 bytes: whole samples are 1040
    audio = bytes(range(256)) * 4 * frames
    assert vad.extract_speech(audio) == audio[228 * 1024 - 1040:260 * 1024 + 1040]
    assert [len(p) for p in stream.pushed] == [128 * 512, 128 * 512, 44 * 512]
