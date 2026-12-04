"""Draw the customer's problem from the real baseline data, as SVG charts for the README.

    python3 discovery/draw_charts.py

Reads discovery/output/baseline.json (written by baseline_metrics.py) and writes three charts, each in a
light and a dark version, to docs/img/. Standard library only. Every number on a chart comes from the
JSON; nothing is typed in by hand.

Colours follow a validated palette: one accent blue for what the chart is about, gray for context. The
gray is below 3:1 contrast on purpose, so every bar also carries its number as text.
"""

import datetime as dt
import json
import pathlib
from xml.sax.saxutils import escape

ROOT = pathlib.Path(__file__).resolve().parents[1]
BASELINE = ROOT / "discovery" / "output" / "baseline.json"
OUT = ROOT / "docs" / "img"
FONT = "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif"
WIDTH, PAD = 720, 28
THEMES = {
    "light": {"surface": "#ffffff", "ring": "rgba(11,11,11,0.10)", "ink": "#191919", "ink2": "#666666",
              "axis": "#c2c2c2", "accent": "#257de0", "context": "#a3a3a3"},
    "dark": {"surface": "#191919", "ring": "rgba(255,255,255,0.10)", "ink": "#efefef", "ink2": "#9c9c9c",
             "axis": "#474747", "accent": "#338ced", "context": "#666666"},
}
TOOL_GROUPS = [  # (label, substrings of the normalized Assisted-By tool name)
    ("Claude", ("claude",)), ("OpenAI (Codex, GPT)", ("codex", "gpt")),
    ("Google (Gemini, Antigravity)", ("gemini", "antigravity")), ("Grok", ("grok",)),
    ("GitHub Copilot", ("copilot",)), ("Devin", ("devin",)),
]


NARROW, WIDE = set("il.,:;'|!()[]/ "), set("mwMW@%")


def text_width(content, size, bold=False):
    """Estimated rendered width of a system sans string, in pixels (on the generous side)."""
    em = sum(0.3 if c in NARROW else 0.36 if c in "fjrt-" else 0.86 if c in WIDE
             else 0.66 if c.isupper() else 0.55 for c in content)
    return em * size * (1.06 if bold else 1.0)


def wrap(text, size, width, bold=False):
    """Break text into lines that fit `width` pixels."""
    lines, line = [], ""
    for word in text.split():
        candidate = f"{line} {word}".strip()
        if line and text_width(candidate, size, bold) > width:
            lines.append(line)
            line = word
        else:
            line = candidate
    return lines + [line] if line else lines


def text(x, y, content, size, color, weight=400, anchor="start", extra=""):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" fill="{color}" '
            f'text-anchor="{anchor}"{extra}>{escape(str(content))}</text>')


def bar_path(x, y, length, thickness, horizontal):
    """A bar square at the baseline with a 4px rounded data end."""
    r = min(4, length / 2, thickness / 2)
    if length <= 0:
        return ""
    if horizontal:  # grows right from x
        x2, y2 = x + length, y + thickness
        return (f"M{x:.1f},{y:.1f} H{x2 - r:.1f} Q{x2:.1f},{y:.1f} {x2:.1f},{y + r:.1f} V{y2 - r:.1f} "
                f"Q{x2:.1f},{y2:.1f} {x2 - r:.1f},{y2:.1f} H{x:.1f} Z")
    top = y - length  # grows up from baseline y
    return (f"M{x:.1f},{y:.1f} V{top + r:.1f} Q{x:.1f},{top:.1f} {x + r:.1f},{top:.1f} H{x + thickness - r:.1f} "
            f"Q{x + thickness:.1f},{top:.1f} {x + thickness:.1f},{top + r:.1f} V{y:.1f} Z")


def frame(theme, title, subtitle, note, body_height, body, description):
    """The card: title and subtitle above the plot, source note below. Returns (svg, height)."""
    t = THEMES[theme]
    room = (WIDTH - 2 * PAD) * 0.9  # fonts differ by system; leave a margin rather than run off the card
    title_lines = wrap(title, 19, room, bold=True)
    sub_lines = wrap(subtitle, 13, room)
    note_lines = wrap(note, 11, room)
    y = PAD + 18
    head = []
    for line in title_lines:
        head.append(text(PAD, y, line, 19, t["ink"], 600))
        y += 25
    y += 2
    for line in sub_lines:
        head.append(text(PAD, y, line, 13, t["ink2"]))
        y += 18
    plot_top = y + 14
    foot_y = plot_top + body_height + 26
    foot = [text(PAD, foot_y + i * 15, line, 11, t["ink2"]) for i, line in enumerate(note_lines)]
    height = foot_y + 15 * (len(note_lines) - 1) + PAD - 6
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height:.0f}" '
           f'viewBox="0 0 {WIDTH} {height:.0f}" role="img" aria-labelledby="t d" '
           f'font-family="{FONT}" style="font-variant-numeric: tabular-nums">'
           f'<title id="t">{escape(title)}</title><desc id="d">{escape(description)}</desc>'
           f'<rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{height - 1:.0f}" rx="12" fill="{t["surface"]}" '
           f'stroke="{t["ring"]}"/>'
           + "".join(head) + f'<g transform="translate(0,{plot_top:.1f})">{body}</g>' + "".join(foot) + "</svg>\n")
    return svg


def ranked_bars(theme, rows, label_width, emphasis=None, bold=None):
    """Horizontal bars, largest first. rows: [(label, value)]. Returns (svg body, height)."""
    t = THEMES[theme]
    pitch, thick = 34, 20
    x0 = PAD + label_width + 12
    max_len = WIDTH - PAD - x0 - 48
    top = max(v for _, v in rows) or 1
    parts = []
    for i, (label, value) in enumerate(rows):
        y = i * pitch
        mid = y + thick / 2 + 4.5
        color = t["accent"] if emphasis is None or label == emphasis else t["context"]
        weight = 600 if label in (emphasis, bold) else 400
        parts.append(text(x0 - 12, mid, label, 13, t["ink"], weight, "end"))
        length = value / top * max_len
        if value:
            parts.append(f'<path d="{bar_path(x0, y, length, thick, True)}" fill="{color}">'
                         f'<title>{escape(label)}: {value}</title></path>')
        parts.append(text(x0 + length + 8, mid, f"{value:,}", 13, t["ink"], weight))
    height = len(rows) * pitch - (pitch - thick)
    parts.append(f'<line x1="{x0}" y1="-4" x2="{x0}" y2="{height + 4}" stroke="{t["axis"]}" stroke-width="1"/>')
    return "".join(parts), height


def window(baseline):
    start, end = (dt.date.fromisoformat(baseline["window"][k]) for k in ("start", "end"))
    return f"{start.day} {start:%b} to {end.day} {end:%b %Y}"


def who_merges(baseline, theme):
    people = baseline["git"]["merges_by_committer"]
    total = sum(people.values())
    rows = [(f"Committer {chr(65 + i)}", count) for i, count in enumerate(sorted(people.values(), reverse=True))]
    share = rows[0][1] / total
    body, height = ranked_bars(theme, rows, 96, emphasis=rows[0][0])
    title = f"One person merged {share:.0%} of all pull requests"
    if round(share * 5) == 4:
        title = f"One person merged 4 out of every 5 pull requests ({share:.0%})"
    subtitle = (f"Who pressed merge on the {total} pull requests merged into Fineract's main development "
                f"branch, {window(baseline)}. {len(rows)} people merged anything at all.")
    note = "Names withheld. Source: git history of apache/fineract, read by discovery/baseline_metrics.py."
    desc = f"{title}. " + "; ".join(f"{label}: {value}" for label, value in rows) + "."
    return frame(theme, title, subtitle, note, height, body, desc)


def wait_times(baseline, theme):
    t = THEMES[theme]
    bins = baseline["merged"]["time_to_merge"]["all"]["days_histogram"]
    total = sum(b["count"] for b in bins)
    slow = sum(b["count"] for b in bins if b["from_days"] >= 7)
    slot = (WIDTH - 2 * PAD) / len(bins)
    thick, plot_h, bracket_h = 24, 170, 40
    base_y = bracket_h + plot_h
    top = max(b["count"] for b in bins)
    parts = []
    for i, b in enumerate(bins):
        x = PAD + i * slot + (slot - thick) / 2
        length = b["count"] / top * (plot_h - 26)
        color = t["accent"] if b["from_days"] >= 7 else t["context"]
        parts.append(f'<path d="{bar_path(x, base_y, length, thick, False)}" fill="{color}">'
                     f'<title>{escape(b["label"])}: {b["count"]} pull requests</title></path>')
        parts.append(text(x + thick / 2, base_y - length - 8, f"{b['count'] / total:.0%}", 13, t["ink"], 600
                          if b["from_days"] >= 7 else 400, "middle"))
        words = b["label"].replace("-", "–").split(" ", 1) if b["label"] != "Over 2 months" else ["Over 2", "months"]
        for j, word in enumerate(words):
            parts.append(text(x + thick / 2, base_y + 20 + j * 15, word, 12, t["ink2"], anchor="middle"))
    parts.append(f'<line x1="{PAD}" y1="{base_y}" x2="{WIDTH - PAD}" y2="{base_y}" stroke="{t["axis"]}"/>')

    def bracket(first, last, label, color):
        x1, x2 = PAD + first * slot + 10, PAD + (last + 1) * slot - 10
        return (f'<path d="M{x1:.1f},18 V12 H{x2:.1f} V18" fill="none" stroke="{color}" stroke-width="1.5"/>'
                + text((x1 + x2) / 2, 4, label, 13, t["ink"], 600, "middle"))

    split = next(i for i, b in enumerate(bins) if b["from_days"] >= 7)
    parts.append(bracket(0, split - 1, f"Merged within a week: {total - slow} ({(total - slow) / total:.0%})",
                         t["context"]))
    parts.append(bracket(split, len(bins) - 1, f"Waited longer: {slow} ({slow / total:.0%})", t["accent"]))
    body_height = base_y + 20 + 15 + 4
    share = slow / total
    title = ("Half of all merged pull requests waited more than a week" if round(share, 2) == 0.5
             else f"{share:.0%} of merged pull requests waited more than a week")
    subtitle = (f"Time from opening a pull request to merging it, for the {total} pull requests merged into "
                f"apache/fineract, {window(baseline)}.")
    over_month = sum(b["count"] for b in bins if b["from_days"] >= 30)
    note = (f"{over_month} waited more than a month. Percentages are of all {total}. "
            "Source: GitHub search, read by discovery/baseline_metrics.py.")
    desc = f"{title}. " + "; ".join(f"{b['label']}: {b['count']}" for b in bins) + "."
    return frame(theme, title, subtitle, note, body_height, "".join(parts), desc)


def ai_disclosure(baseline, theme):
    g = baseline["git"]
    tools = g["assisted_by_tools"]
    counts = {label: 0 for label, _ in TOOL_GROUPS}
    other = 0
    for name, count in tools.items():
        group = next((label for label, keys in TOOL_GROUPS if any(k in name for k in keys)), None)
        if group:
            counts[group] += count
        else:
            other += count
    rows = sorted(((k, v) for k, v in counts.items() if k != "Devin"), key=lambda kv: -kv[1])
    rows += [("Other", other)] if other else []
    rows += [("Devin", counts["Devin"])]
    body, height = ranked_bars(theme, rows, 200, bold="Devin")
    share = g["assisted_by_share"]
    third = "A third" if round(share * 3) == 1 else f"{share:.0%}"
    devin = "None name Devin." if counts["Devin"] == 0 else f"{counts['Devin']} name Devin."
    title = f"{third} of commits disclose AI help. {devin}"
    subtitle = (f"AI tools named in the Assisted-By line that Fineract asks for: {g['commits_with_assisted_by']} "
                f"of {g['non_merge_commits']} commits ({share:.0%}), {window(baseline)}.")
    note = ("Each of these commits has a person as its author, who answers for it under Fineract's AI policy. "
            "A commit can name more than one tool. Source: git history, read by discovery/baseline_metrics.py.")
    desc = f"{title} " + "; ".join(f"{label}: {value}" for label, value in rows) + "."
    return frame(theme, title, subtitle, note, height, body, desc)


CHARTS = {"who-merges": who_merges, "wait-times": wait_times, "ai-disclosure": ai_disclosure}


def main():
    baseline = json.loads(BASELINE.read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    for name, draw in CHARTS.items():
        for theme in THEMES:
            path = OUT / f"{name}{'' if theme == 'light' else '-dark'}.svg"
            path.write_text(draw(baseline, theme))
            print(path.relative_to(ROOT))


if __name__ == "__main__":
    main()
