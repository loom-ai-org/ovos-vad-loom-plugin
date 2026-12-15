"""Measure the CPU load at several `push_ms` values and write it as JSON.

    python benchmarks/cpu.py benchmarks/results/cpu-<machine>.json

cpu_percent is the CPU time of the process divided by the length of the audio: 100 is one full core.
wall_percent is the elapsed time divided by the length of the audio: above 100 the plugin falls behind.
"""
import json
import os
import platform
import subprocess
import sys
import time
import wave
from importlib.metadata import version
from pathlib import Path

from ovos_vad_plugin_loom import LoomVAD

CHUNK_BYTES = 4096  # the default chunk of the listener
SECONDS = 60
# push_ms, threads, another program uses one core
CASES = [(push_ms, 1, False) for push_ms in (32, 64, 128, 256, 512)] + [(256, 4, False), (256, 1, True), (256, 4, True)]


def measure(run, seconds, busy):
    """CPU and elapsed time of run() in percent of the audio length, with or without a program that uses one core."""
    other = subprocess.Popen([sys.executable, "-c", "while True: pass"]) if busy else None
    try:
        cpu, wall = time.process_time(), time.perf_counter()
        run()
        return {"cpu_percent": round(100 * (time.process_time() - cpu) / seconds, 1),
                "wall_percent": round(100 * (time.perf_counter() - wall) / seconds, 1)}
    finally:
        if other:
            other.kill()
            other.wait()


with wave.open(str(Path(__file__).parent.parent / "tests/speech.wav")) as clip:
    speech = clip.readframes(clip.getnframes())
audio = (speech * (SECONDS * 32000 // len(speech) + 1))[:SECONDS * 32000]

rows = []
for push_ms, threads, busy in CASES:
    os.environ["LOOM_N_THREADS"] = str(threads)
    vad = LoomVAD({"push_ms": push_ms}, sample_rate=16000)
    chunk = min(CHUNK_BYTES, push_ms * 32)  # a push holds at least one chunk

    def run():
        for start in range(0, len(audio), chunk):
            vad.is_silence(audio[start:start + chunk])

    rows.append({"push_ms": push_ms, "threads": threads, "busy_core": busy, **measure(run, SECONDS, busy)})
    print(rows[-1], flush=True)
board = Path("/proc/device-tree/model")
machine = board.read_text().strip("\0 ") if board.is_file() else platform.machine()
Path(sys.argv[1]).write_text(json.dumps({"machine": machine, "arch": platform.machine(), "python": platform.python_version(),
                                         "loom-py-rt": version("loom-py-rt"), "rows": rows}, indent=1) + "\n")
