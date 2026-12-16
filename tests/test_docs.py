"""The documentation agrees with the code and with the committed result files."""
import json
import re
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

import ovos_vad_plugin_loom as plugin

ROOT = Path(__file__).parent.parent
PAGES = [ROOT / "README.md", ROOT / "AGENTS.md", *sorted((ROOT / "docs").glob("*.md"))]
sys.path.insert(0, str(ROOT / "docs/img"))
SETTINGS = {*re.findall(r'config\.get\("(\w+)"', Path(plugin.__file__).read_text()),
            "padding_duration_ms"}  # the base class reads this one


def block(page, name):
    return (ROOT / page).read_text().split(f"<!-- {name}:start -->\n")[1].split(f"\n<!-- {name}:end -->")[0]


def test_cpu_table_and_figure_are_current():
    import plot_cpu
    assert block("docs/configuration.md", "cpu") == plot_cpu.cpu_table()
    assert block("docs/configuration.md", "cpu-figure") == f"![{plot_cpu.alt_text()}](img/cpu.png)"
    assert json.loads((ROOT / "docs/img/cpu.json").read_text()) == plot_cpu.figure_data()


def test_speech_figure_text_agrees_with_its_data():
    import plot_speech
    data = json.loads((ROOT / "docs/img/speech.json").read_text())
    assert block("docs/index.md", "speech-figure") == f"![{plot_speech.alt_text(data)}](img/speech.png)"


def test_configuration_page_lists_each_setting():
    page = (ROOT / "docs/configuration.md").read_text().replace(block("docs/configuration.md", "cpu"), "")
    rows = dict(re.findall(r"^\| `(\w+)` \| (.+?) \|", page, re.M))
    assert set(rows) - {"push_ms"} == SETTINGS - {"push_ms"}
    with_defaults = {key: value.strip("`") for key, value in rows.items()}
    code = dict(re.findall(r'config\.get\("(\w+)", ([\w.]+)\)', Path(plugin.__file__).read_text()))
    assert {key: with_defaults[key] for key in code} == code


@pytest.mark.parametrize("page", PAGES, ids=lambda p: p.name)
def test_config_examples(page):
    for text in re.findall(r"^ *```json\n(.*?)^ *```", page.read_text(), re.S | re.M):
        vad = json.loads(text)["listener"]["VAD"]
        assert vad["module"] == "ovos-vad-plugin-loom"
        assert set(vad) <= {"module", "ovos-vad-plugin-loom"}
        assert set(vad.get("ovos-vad-plugin-loom", {})) <= SETTINGS


def test_wav_example_runs(monkeypatch, capsys):
    """The script of the getting started page, with a fake plugin that keeps 1.5 s."""
    page = (ROOT / "docs/getting-started.md").read_text()
    code = re.search(r"```python\n(.*?)```", page, re.S).group(1)
    monkeypatch.setattr(plugin, "LoomVAD", lambda config, sample_rate: SimpleNamespace(
        extract_speech=lambda audio: audio[:48000]))
    monkeypatch.setattr(sys, "argv", ["speech.py", str(ROOT / "tests/speech.wav")])
    exec(code, {})
    recording = re.search(r"```text\n(recording [\d.]+ s), speech", page).group(1)
    assert capsys.readouterr().out == f"{recording}, speech 1.50 s\n"


@pytest.mark.parametrize("page", PAGES, ids=lambda p: p.name)
def test_links(page):
    def anchors(path):
        return {re.sub(r"[^\w\- ]", "", h.lower()).replace(" ", "-") for h in re.findall(r"^#+ (.+)$", path.read_text(), re.M)}

    for target, _, anchor in re.findall(r"\]\((?!https?://)([^)#\s]*)(#([\w-]+))?\)", page.read_text()):
        path = (page.parent / target) if target else page
        assert path.exists(), target
        if anchor:
            assert anchor in anchors(path), f"{target}#{anchor}"
