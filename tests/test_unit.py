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

    def push(self, samples):
        self.pushed.append(samples)
        probs = self.answers.pop(0)
        return SimpleNamespace(probability=lambda label: probs if label == "speech" else None)

    def reset(self):
        self.resets += 1


def make_vad(answers, **config):
    stream = FakeStream(answers)
    model = SimpleNamespace(speech2class=SimpleNamespace(stream=lambda: stream))
    with mock.patch.object(plugin.loom.Model, "from_file", return_value=model) as from_file:
        vad = plugin.LoomVAD({"model": "/m.gguf", **config}, sample_rate=16000)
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
    assert stream.resets == 1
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
