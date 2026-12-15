import os
import urllib.request
from array import array
from pathlib import Path
from typing import Optional

import loom
from ovos_plugin_manager.templates.vad import VADEngine

MODEL_REPO = "loom-ai-org/silero-vad-loom"
MODEL_REVISION = "01603e4021922aaee1f759ddaf365d56baad6279"
MODEL_FILE = "silero-vad.gguf"
FRAME_BYTES = 1024  # the model scores 512 samples of 16 bits at a time


def cache_dir() -> Path:
    base = os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache"
    return Path(base) / "ovos-vad-plugin-loom" / MODEL_REVISION


def download_model(directory: Optional[Path] = None) -> Path:
    """Download the model and its signature from the pinned revision, once.

    The engine looks for `<file>.sig` beside the model, so both go in one folder.
    """
    directory = directory or cache_dir()
    model = directory / MODEL_FILE
    for name in (MODEL_FILE + ".sig", MODEL_FILE):
        target = directory / name
        if target.is_file():
            continue
        directory.mkdir(parents=True, exist_ok=True)
        url = f"https://huggingface.co/{MODEL_REPO}/resolve/{MODEL_REVISION}/{name}"
        partial = target.with_name(name + ".part")
        with urllib.request.urlopen(url, timeout=60) as response, open(partial, "wb") as out:
            out.write(response.read())
        partial.replace(target)
    return model


def load_model(path, threads: int, **options):
    """Load a model that computes on `threads` CPU threads.

    loom reads LOOM_N_THREADS when it opens a model and keeps the value for that model,
    so the other loom models of the process keep their own count. Its default is every
    core. This graph is small, and threads that wait for a busy core make it slow.
    """
    previous = os.environ.get("LOOM_N_THREADS")
    os.environ["LOOM_N_THREADS"] = str(threads)
    try:
        return loom.Model.from_file(path, **options)
    finally:
        if previous is None:
            del os.environ["LOOM_N_THREADS"]
        else:
            os.environ["LOOM_N_THREADS"] = previous


class LoomVAD(VADEngine):
    """Silero VAD v6 on the loom runtime.

    The model gives one speech probability per 512-sample (32 ms) frame and carries
    its state from one push to the next, so chunks of any length can go in.
    A chunk that completes no frame keeps the last decision.

    Each push into loom has a fixed cost (about 25 ms on a Pi Zero W), so the plugin
    collects `push_ms` of audio (default 256) before it pushes. The decision lags by
    up to that time.
    """

    def __init__(self, config=None, sample_rate=None):
        super().__init__(config, sample_rate)
        if self.sample_rate != 16000:
            raise ValueError(f"Silero VAD takes 16000 Hz audio, not {self.sample_rate}")
        self.threshold = self.config.get("threshold", 0.5)
        self.push_bytes = int(self.config.get("push_ms", 256) * 16) * 2  # 16 samples/ms, 2 bytes each
        self._pending = b""
        path = self.config.get("model") or download_model()
        # loom-py-rt 1.0.0 checks no signature and takes no `verify`; pass it only when set.
        verify = self.config.get("verify")
        options = {} if verify is None else {"verify": verify}
        self.model = load_model(path, int(self.config.get("threads", 1)), **options)
        self.stream = self.model.speech2class.stream()
        # the first push builds the compute graph; do it here, not on live audio
        self.stream.push([0.0] * max(self.push_bytes // 2, 512))
        self.stream.reset()
        self._silent = True

    def reset(self):
        self.stream.reset()
        self._pending = b""
        self._silent = True

    def speech_probabilities(self, chunk: bytes) -> list:
        """Push 16-bit mono PCM and return the speech probability of each frame it completes."""
        samples = array("h", chunk)
        return self.stream.push([s / 32768.0 for s in samples]).probability("speech")

    def is_silence(self, chunk) -> bool:
        self._pending += chunk
        if len(self._pending) < self.push_bytes:
            return self._silent
        chunk, self._pending = self._pending, b""
        probabilities = self.speech_probabilities(chunk)
        if probabilities:
            self._silent = max(probabilities) < self.threshold
        return self._silent

    def extract_speech(self, audio: bytes) -> Optional[bytes]:
        """Return the audio from the first to the last speech frame, or None without speech.

        `padding_duration_ms` of audio stays on each side. The whole recording goes into
        loom in one push, so the decisions do not lag as in a live stream.
        """
        self.reset()
        probabilities = self.speech_probabilities(audio)
        self.reset()
        speech = [i for i, p in enumerate(probabilities) if p >= self.threshold]
        if not speech:
            return None
        padding = self.padding_duration_ms * 32  # 32 bytes per ms
        start = max(0, speech[0] * FRAME_BYTES - padding)
        return audio[start:(speech[-1] + 1) * FRAME_BYTES + padding]
