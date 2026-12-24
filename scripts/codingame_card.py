#!/usr/bin/env python3
"""Draws assets/codingame.svg from public CodinGame data. Standard library only.

    python3 scripts/codingame_card.py
"""
import argparse
import base64
import datetime as dt
import json
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from html import escape
from pathlib import Path

from leetcode_card import (BACKGROUND, BORDER, GAP, MARGIN, MUTED, PANEL, SOFT, TEXT, TRACK, WIDTH,
                           bar, chips, panel, shorten, text, text_width, tiles)

HANDLE = "deb176db7a12aa18278841e98d31ade99073884"
OUT = Path(__file__).resolve().parent.parent / "assets" / "codingame.svg"
YELLOW = "#f2bb13"
TIERS = {"PLATINUM": "#b9d3e6", "GOLD": "#f2bb13", "SILVER": "#b4b4b4", "BRONZE": "#c98350"}
MODES = [("Multiplayer", "codingamePointsMultiTraining"), ("Optimization", "codingamePointsOptim"),
         ("Contests", "codingamePointsContests"), ("Code golf", "codingamePointsCodegolf")]
COLUMNS, SHOWN, ROW = 7, 14, 112


# ------------------------------------------------------------------ data
def call(service, argument):
    request = urllib.request.Request(f"https://www.codingame.com/services/{service}",
                                     json.dumps([argument]).encode(), {"Content-Type": "application/json"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=30) as answer:
                return json.load(answer)
        except Exception as error:
            print(f"{service}, attempt {attempt + 1} failed: {error}", file=sys.stderr)
            time.sleep(3 * (attempt + 1))
    sys.exit("CodinGame did not answer. The previous card is kept.")


def achievement_icon(achievement):
    """The artwork as a data URI, or None: GitHub does not load outside images from inside an SVG."""
    url = f'https://static.codingame.com/servlet/fileservlet?id={achievement["imageBinaryId"]}'
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(request, timeout=30) as answer:
            data = answer.read()
        if data.startswith(b"\x89PNG"):
            return "data:image/png;base64," + base64.b64encode(data).decode()
    except Exception as error:
        print(f'no artwork for {achievement["title"]}: {error}', file=sys.stderr)
    return None


# ------------------------------------------------------------------ drawing
def rank_panel(x, y, w, h, history):
    out = panel(x, y, w, h, "Global rank over time")
    if len(history) < 2:
        return out + text(x + w / 2, y + h / 2 + 8, "No history yet", 13, MUTED, anchor="middle")
    points = history[::max(1, len(history) // 120)]
    if points[-1] is not history[-1]:
        points.append(history[-1])
    left, right, top, bottom = x + 72, x + w - 26, y + 52, y + h - 32
    first, last = points[0]["date"], points[-1]["date"]
    worst = -(-max(p["rank"] for p in points) // 10000) * 10000
    px = lambda p: left + (right - left) * (p["date"] - first) / max(1, last - first)
    py = lambda rank: top + (bottom - top) * (rank - 1) / max(1, worst - 1)  # rank 1 is at the top
    for rank in (1, worst // 2, worst):
        out += f'<path d="M{left} {py(rank):.1f}H{right}" stroke="{TRACK}"/>'
        out += text(left - 8, py(rank) + 4, f"#{rank:,}", 11, MUTED, anchor="end")
    line = " ".join(f'{"L" if i else "M"}{px(p):.1f} {py(p["rank"]):.1f}' for i, p in enumerate(points))
    out += f'<path d="{line}" fill="none" stroke="{YELLOW}" stroke-width="2" stroke-linejoin="round"/>'
    out += f'<circle cx="{px(points[-1]):.1f}" cy="{py(points[-1]["rank"]):.1f}" r="4" fill="{YELLOW}" stroke="{PANEL}" stroke-width="2"/>'
    month = lambda ms: dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc).strftime("%b %Y")
    out += text(left, y + h - 12, month(first), 11, MUTED)
    return out + text(right, y + h - 12, month(last), 11, MUTED, anchor="end")


def points_panel(x, y, w, h, ranking):
    out = panel(x, y, w, h, "Points by mode", f'{ranking["codingamePointsTotal"]:,} in total')
    most = max(1, *(ranking[key] for _, key in MODES))
    for index, (name, key) in enumerate(MODES):
        top = y + 64 + index * 32
        out += text(x + 18, top, name, 13)
        out += bar(x + 112, top - 7, w - 112 - 68, ranking[key] / most, YELLOW)
        out += text(x + w - 18, top, f"{ranking[key]:,}", 12, SOFT, anchor="end")
    return out


def title_lines(title, limit):
    """One line, or two split at the space that balances them best."""
    title = title.replace(" - Episode ", " ")
    words = title.split()
    if text_width(title, 12) <= limit or len(words) < 2:
        return [shorten(title, 12, limit)]
    splits = [(" ".join(words[:i]), " ".join(words[i:])) for i in range(1, len(words))]
    pair = min(splits, key=lambda lines: max(text_width(line, 12) for line in lines))
    return [shorten(line, 12, limit) for line in pair]


def best_of(earned):
    """The rarest first, leaving out "50% X" when "100% X" is earned too."""
    titles = {a["title"] for a in earned}
    return [a for a in earned if not (a["title"].startswith("50% ") and "100% " + a["title"][4:] in titles)][:SHOWN]


def achievements_panel(x, y, w, h, earned, best, icons):
    out = panel(x, y, w, h, "Achievements")
    right = x + w - 18
    for tier, color in reversed(TIERS.items()):
        label = f'{sum(a["level"] == tier for a in earned)} {tier.lower()}'
        out += text(right, y + 27, label, 12, SOFT, anchor="end")
        right -= text_width(label, 12) + 14
        out += f'<circle cx="{right + 5:.1f}" cy="{y + 23}" r="4" fill="{color}"/>'
        right -= 14
    pitch = (w - 20) / COLUMNS
    for index, (achievement, icon) in enumerate(zip(best, icons)):
        cx, top = x + 10 + pitch * (index % COLUMNS + 0.5), y + 44 + ROW * (index // COLUMNS)
        out += (f'<rect x="{cx - 27:.1f}" y="{top}" width="54" height="60" rx="12" fill="{TRACK}" '
                f'stroke="{TIERS[achievement["level"]]}" stroke-width="2"/>')
        if icon:
            out += f'<image x="{cx - 18:.1f}" y="{top + 7.5}" width="36" height="45" href="{icon}"/>'
        else:
            out += f'<path d="M{cx - 10:.1f} {top + 31}l7 7 13-15" fill="none" stroke="{TEXT}" stroke-width="3"/>'
        for line, value in enumerate(title_lines(achievement["title"], pitch - 14)):
            out += text(cx, top + 78 + line * 15, value, 12, TEXT, anchor="middle")
    return out


def draw(stats, achievements, languages, clash, icons_for):
    player, ranking = stats["codingamer"], stats["codingamePointsRankingDto"]
    earned = sorted((a for a in achievements if a.get("completionTime")),
                    key=lambda a: (list(TIERS).index(a["level"]), -a["weight"]))
    inner = WIDTH - 2 * MARGIN
    half = (inner - GAP) // 2
    parts, y = [], 84

    level = player["level"]
    following = next((t for t in stats.get("xpThresholds") or [] if t["level"] == level + 1), None)
    numbers = [(f"Level {level}", f'{following["cumulativeXp"] - player["xp"]:,} XP to level {level + 1}' if following else "Level"),
               (f'{player["xp"]:,}', "Experience points"),
               (f'{len(earned)}', f"Achievements, of {len(achievements)}")]
    if clash.get("rank"):
        numbers.insert(1, (f'#{clash["rank"]:,}', f'Clash of Code, of {clash["totalPlayers"]:,}'))
    parts.append(tiles(MARGIN, y, inner, 68, numbers))
    y += 68 + GAP
    parts.append(rank_panel(MARGIN, y, half, 190, ranking.get("rankHistory") or []))
    parts.append(points_panel(MARGIN + half + GAP, y, half, 190, ranking))
    y += 190 + GAP
    best = best_of(earned)
    if best:
        h = 50 + ROW * -(-len(best) // COLUMNS)
        parts.append(achievements_panel(MARGIN, y, inner, h, earned, best, icons_for(best)))
        y += h + GAP
    rows = sorted(languages, key=lambda r: (-r["puzzleCount"], r["languageName"]))
    if rows:
        items = [(r["languageName"], r["puzzleCount"]) for r in rows]
        parts.append(panel(MARGIN, y, inner, 78, "Languages", "puzzles solved") + chips(MARGIN + 18, y + 42, inner - 36, items, 1)[0])
        y += 78 + GAP
    height = y - GAP + 42

    name, updated = player["pseudo"], dt.datetime.now(dt.timezone.utc).strftime("%b %-d, %Y")
    body = "".join(f'<g class="in" style="animation-delay:{i * 70}ms">{part}</g>' for i, part in enumerate(parts))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" viewBox="0 0 {WIDTH} {height}" role="img" aria-labelledby="t d">
<title id="t">CodinGame profile of {escape(name)}</title>
<desc id="d">Level {level}, global rank {player["rank"]:,}, {len(earned)} achievements. Updated {updated}.</desc>
<style>
text {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif; }}
@media (prefers-reduced-motion: no-preference) {{
  .in {{ animation: in .5s ease-out backwards; }}
  .grow {{ transform-box: fill-box; transform-origin: left; animation: grow .9s .3s cubic-bezier(.2,.7,.2,1) backwards; }}
}}
@keyframes in {{ from {{ opacity: 0; transform: translateY(8px); }} }}
@keyframes grow {{ from {{ transform: scaleX(0); }} }}
</style>
<rect x=".5" y=".5" width="{WIDTH - 1}" height="{height - 1}" rx="16" fill="{BACKGROUND}" stroke="{BORDER}"/>
{text(MARGIN, 52, "CodinGame", 26, TEXT, 700)}
{text(MARGIN + text_width("CodinGame", 26) + 14, 52, "@" + name, 16, MUTED)}
{text(WIDTH - MARGIN, 40, f'#{player["rank"]:,}', 20, TEXT, 700, "end")}
{text(WIDTH - MARGIN, 58, "Global rank", 12, MUTED, anchor="end")}
{body}
{text(WIDTH - MARGIN, height - 15, f"Updated {updated}", 11, MUTED, anchor="end")}
</svg>
"""


def main():
    options = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    options.add_argument("--handle", default=HANDLE, help="the last part of the profile address")
    options = options.parse_args()

    stats = call("CodinGamer/findCodingamePointsStatsByHandle", options.handle)
    if not stats or "codingamer" not in stats:
        sys.exit(f"Unexpected answer from CodinGame, the previous card is kept: {stats}")
    user = stats["codingamer"]["userId"]
    with ThreadPoolExecutor(8) as pool:
        achievements, languages, clash = pool.map(call, (
            "Achievement/findByCodingamerId", "Puzzle/countSolvedPuzzlesByProgrammingLanguage",
            "ClashOfCode/getClashRankByCodinGamerId"), [user] * 3)
        if not isinstance(achievements, list) or not isinstance(languages, list):
            sys.exit("Unexpected answer from CodinGame, the previous card is kept.")
        card = draw(stats, achievements, languages, clash or {}, lambda best: list(pool.map(achievement_icon, best)))
    OUT.write_text(card, encoding="utf-8")
    print("wrote assets/codingame.svg")


if __name__ == "__main__":
    main()
