"""Write docs/img/cpu.png, and the CPU table of docs/configuration.md."""
import json
from pathlib import Path

from plot_style import save

ROOT = Path(__file__).parent.parent.parent
RESULT = json.loads((ROOT / "benchmarks/results/cpu.json").read_text())
ROWS = RESULT["rows"]
DEFAULT = (256, 1, False)  # push_ms, threads, busy_core


def figure_data():
    return {str(r["push_ms"]): r["cpu_percent"] for r in ROWS if r["threads"] == 1 and not r["busy_core"]}


def alt_text():
    data = figure_data()
    return (f"CPU load on a {RESULT['machine']}: {data['32']} % of one core at a push_ms of 32, "
            f"{data['256']} % at the default of 256.")


def cpu_table():
    lines = [f"Measured on a {RESULT['machine']} with loom-py-rt {RESULT['loom-py-rt']}. `*` marks the default.", "",
             "| `push_ms` | Threads | Another program uses one core | CPU load | Elapsed time for each second of audio |",
             "| ---: | ---: | :--- | ---: | ---: |"]
    for r in ROWS:
        default = "*" if (r["push_ms"], r["threads"], r["busy_core"]) == DEFAULT else ""
        lines.append(f"| {r['push_ms']}{default} | {r['threads']} | {'yes' if r['busy_core'] else 'no'} | {r['cpu_percent']} % | {round(10 * r['wall_percent'])} ms |")
    return "\n".join(lines)


def replace_block(page, name, text):
    """Put text between the <!-- name:start --> and <!-- name:end --> lines of a page."""
    path = ROOT / page
    start, end = f"<!-- {name}:start -->\n", f"<!-- {name}:end -->"
    before, rest = path.read_text().split(start)
    path.write_text(before + start + text + "\n" + end + rest.split(end)[1])


def draw(fig, theme, data):
    ax = fig.subplots()
    bars = ax.bar(list(data), list(data.values()), color=theme["series"][0], width=0.6)
    ax.bar_label(bars, [f"{v} %" for v in data.values()], padding=3)
    ax.grid(axis="x", visible=False)
    ax.set_xlabel("push_ms")
    ax.set_ylabel("CPU load (% of one core)")


if __name__ == "__main__":
    save(str(ROOT / "docs/img/cpu"), draw, figure_data())
    replace_block("docs/configuration.md", "cpu", cpu_table())
    replace_block("docs/configuration.md", "cpu-figure", f"![{alt_text()}](img/cpu.png)")
