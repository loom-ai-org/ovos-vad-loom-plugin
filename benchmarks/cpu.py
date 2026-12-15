"""Measure the CPU load at several `push_ms` values and write it as JSON.

    python benchmarks/cpu.py benchmarks/results/cpu-<machine>.json

The load is the CPU time of the process divided by the length of the audio: 100 % is one full core.
"""
import json
import platform
import sys
import time
import wave
from importlib.metadata import version
from pathlib import Path

from ovos_vad_plugin_loom import LoomVAD

CHUNK_BYTES = 4096  # the default chunk of the listener
SECONDS = 60
PUSH_MS = (32, 64, 128, 256, 512)

with wave.open(str(Path(__file__).parent.parent / "tests/speech.wav")) as clip:
    speech = clip.readframes(clip.getnframes())
audio = (speech * (SECONDS * 32000 // len(speech) + 1))[:SECONDS * 32000]

rows = []
for push_ms in PUSH_MS:
    vad = LoomVAD({"push_ms": push_ms}, sample_rate=16000)
    chunk = min(CHUNK_BYTES, push_ms * 32)  # a push holds at least one chunk
    cpu, wall = time.process_time(), time.perf_counter()
    for start in range(0, len(audio), chunk):
        vad.is_silence(audio[start:start + chunk])
    cpu, wall = time.process_time() - cpu, time.perf_counter() - wall
    rows.append({"push_ms": push_ms, "cpu_percent": round(100 * cpu / SECONDS, 1),
                 "wall_percent": round(100 * wall / SECONDS, 1)})
    print(rows[-1], flush=True)
board = Path("/proc/device-tree/model")
machine = board.read_text().strip("\0 ") if board.is_file() else platform.machine()
Path(sys.argv[1]).write_text(json.dumps({"machine": machine, "arch": platform.machine(), "python": platform.python_version(),
                                         "loom-py-rt": version("loom-py-rt"), "rows": rows}, indent=1) + "\n")
