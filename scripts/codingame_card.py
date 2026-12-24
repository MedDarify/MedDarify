#!/usr/bin/env python3
"""Draws assets/codingame.svg and codingame-light.svg from public CodinGame data. Standard library only.

    python3 scripts/codingame_card.py
"""
import argparse
import base64
import datetime as dt
import json
import math
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from card import (GAP, MARGIN, MUTED, PANEL, SOFT, TEXT, TRACK, WIDTH, bar, frame, load_logos,
                  logo_grid, panel, save, shorten, split_label, text, text_width, tiles)

HANDLE = "deb176db7a12aa18278841e98d31ade99073884"
YELLOW = "@yellow@"
TIERS = {  # light, middle and dark of each metal
    "PLATINUM": ("#f2fbff", "#9fc6dd", "#5b87a3"), "GOLD": ("#fff0b0", "#f2bb13", "#a87400"),
    "SILVER": ("#ffffff", "#b9bec6", "#7a818c"), "BRONZE": ("#f3c7a0", "#c98350", "#7d4a26"),
}
HEXAGON = "M0-37 32-18.500V18.500L0 37-32 18.500V-18.500Z"
MODES = [("Multiplayer", "codingamePointsMultiTraining"), ("Optimization", "codingamePointsOptim"),
         ("Contests", "codingamePointsContests"), ("Code golf", "codingamePointsCodegolf")]
COLUMNS, SHOWN, ROW = 7, 14, 124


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
    out += (f'<linearGradient id="under" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{YELLOW}" stop-opacity=".35"/>'
            f'<stop offset="1" stop-color="{YELLOW}" stop-opacity="0"/></linearGradient>'
            f'<path class="late" d="{line}V{bottom}H{left}Z" fill="url(#under)"/>')
    out += f'<path d="{line}" fill="none" stroke="{YELLOW}" stroke-width="2" stroke-linejoin="round" class="draw" pathLength="1"/>'
    out += f'<circle class="late" cx="{px(points[-1]):.1f}" cy="{py(points[-1]["rank"]):.1f}" r="4" fill="{YELLOW}" stroke="{PANEL}" stroke-width="2"/>'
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


def level_ring(x, y, share):
    """How far the current level is done, drawn at the right end of the level tile."""
    around = 2 * math.pi * 17
    return (f'<circle cx="{x}" cy="{y}" r="17" fill="none" stroke="{TRACK}" stroke-width="5"/>'
            f'<circle cx="{x}" cy="{y}" r="17" fill="none" stroke="{YELLOW}" stroke-width="5" stroke-linecap="round" '
            f'stroke-dasharray="{around * share:.1f} {around:.1f}" transform="rotate(-90 {x} {y})"/>')


def best_of(earned):
    """The rarest first, leaving out "50% X" when "100% X" is earned too."""
    titles = {a["title"] for a in earned}
    return [a for a in earned if not (a["title"].startswith("50% ") and "100% " + a["title"][4:] in titles)][:SHOWN]


def medal(cx, cy, tier, icon, delay):
    """A hexagon in the metal of its tier. The inside stays dark, as the artwork is white."""
    art = (f'<image x="-17" y="-21" width="34" height="42" href="{icon}"/>' if icon else
           '<path d="m-11 1 8 8 15-17" fill="none" stroke="#fff" stroke-width="4"/>')
    return (f'<g transform="translate({cx:.1f} {cy})"><g class="pop" style="animation-delay:{delay}ms">'
            f'<path d="{HEXAGON}" fill="url(#{tier})" stroke="url(#{tier})" stroke-width="4" stroke-linejoin="round"/>'
            f'<path d="{HEXAGON}" transform="scale(.86)" fill="url(#inside)" stroke="#000" stroke-opacity=".35" stroke-width="1.5" stroke-linejoin="round"/>'
            f'{art}<g clip-path="url(#hexagon)"><g transform="translate(-34 -40) skewX(-18)">'
            f'<rect class="shine" style="animation-delay:{delay + 1200}ms" width="26" height="80" fill="url(#shine)"/></g></g></g></g>')


def achievements_panel(x, y, w, h, earned, best, icons):
    out = panel(x, y, w, h, "Achievements")
    out += f'<clipPath id="hexagon"><path d="{HEXAGON}"/></clipPath>'
    out += '<linearGradient id="inside" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3b424d"/><stop offset="1" stop-color="#1c2027"/></linearGradient>'
    for tier, (light, middle, dark) in TIERS.items():
        out += (f'<linearGradient id="{tier}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{light}"/>'
                f'<stop offset=".45" stop-color="{middle}"/><stop offset="1" stop-color="{dark}"/></linearGradient>')
    right = x + w - 18
    for tier in reversed(TIERS):
        label = f'{sum(a["level"] == tier for a in earned)} {tier.lower()}'
        out += text(right, y + 27, label, 12, SOFT, anchor="end")
        right -= text_width(label, 12) + 14
        out += f'<path transform="translate({right + 4:.1f} {y + 23}) scale(.17)" d="{HEXAGON}" fill="{TIERS[tier][1]}"/>'
        right -= 14
    pitch = (w - 20) / COLUMNS
    for index, (achievement, icon) in enumerate(zip(best, icons)):
        column, line = index % COLUMNS, index // COLUMNS
        cx, cy = x + 10 + pitch * (column + 0.5), y + 86 + ROW * line
        out += medal(cx, cy, achievement["level"], icon, 300 + 70 * column + 140 * line)
        for row, value in enumerate(split_label(achievement["title"].replace(" - Episode ", " "), pitch - 14)):
            out += text(cx, cy + 56 + row * 15, shorten(value, 12, pitch - 6), 12, TEXT, 500, "middle")
    return out


def draw(stats, achievements, languages, clash, icons_for, today):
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
    current = next((t for t in stats.get("xpThresholds") or [] if t["level"] == level), None)
    if clash.get("rank"):
        numbers.insert(1, (f'#{clash["rank"]:,}', f'Clash of Code, of {clash["totalPlayers"]:,}'))
    ring = ""
    if current and following:
        width = (inner - GAP * (len(numbers) - 1)) / len(numbers)
        need = following["cumulativeXp"] - current["cumulativeXp"]
        ring = level_ring(round(MARGIN + width - 32, 1), y + 34, min(1, max(0, (player["xp"] - current["cumulativeXp"]) / need)))
    parts.append(tiles(MARGIN, y, inner, 68, numbers) + ring)
    y += 68 + GAP
    parts.append(rank_panel(MARGIN, y, half, 190, ranking.get("rankHistory") or []))
    parts.append(points_panel(MARGIN + half + GAP, y, half, 190, ranking))
    y += 190 + GAP
    best = best_of(earned)
    if best:
        h = 54 + ROW * -(-len(best) // COLUMNS)
        parts.append(achievements_panel(MARGIN, y, inner, h, earned, best, icons_for(best)))
        y += h + GAP
    rows = sorted(languages, key=lambda r: (-r["puzzleCount"], r["languageName"]))
    if rows:
        items = [(r["languageName"], f'{r["puzzleCount"]} puzzle{"" if r["puzzleCount"] == 1 else "s"}') for r in rows]
        load_logos([name for name, _ in items])
        h = 48 + 92 * -(-len(items) // COLUMNS)
        parts.append(panel(MARGIN, y, inner, h, "Languages")
                     + logo_grid(MARGIN, y + 42, inner, min(COLUMNS, len(items)), items, 92))
        y += h + GAP
    return frame("CodinGame", player["pseudo"], player["rank"], y - GAP, parts, today,
                 f'Level {level}, global rank {player["rank"]:,}, {len(earned)} achievements.')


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
        card = draw(stats, achievements, languages, clash or {}, lambda best: list(pool.map(achievement_icon, best)),
                    int(time.time()))
    save("codingame", card)


if __name__ == "__main__":
    main()
