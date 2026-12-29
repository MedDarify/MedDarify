#!/usr/bin/env python3
"""Draws assets/leetcode.svg and leetcode-light.svg from public LeetCode data. Standard library only.

    python scripts/leetcode_card.py                    # fetch live data
    python scripts/leetcode_card.py --data answer.json # use a saved API answer

Badge artwork is downloaded once into assets/badges/ and built into the card, because
GitHub does not load outside images from inside an SVG. Shrinking new artwork uses `sips`,
which ships with macOS; elsewhere a badge without saved artwork gets a plain medal.
"""
import argparse
import base64
import datetime as dt
import json
import math
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from urllib.parse import urljoin

from card import ACCENT, BAND, GAP, GREEN, MARGIN, MUTED, PANEL, SOFT, STRIPE, TEXT, TRACK, WIDTH
from card import bar, chips, frame, panel, save, shorten, text, text_width, tiles, title

QUERY = """
query card($user: String!) {
  allQuestionsCount { difficulty count }
  matchedUser(username: $user) {
    username
    profile { ranking }
    submitStats {
      acSubmissionNum { difficulty count submissions }
      totalSubmissionNum { difficulty count submissions }
    }
    problemsSolvedBeatsStats { difficulty percentage }
    languageProblemCount { languageName problemsSolved }
    tagProblemCounts {
      advanced { tagName problemsSolved }
      intermediate { tagName problemsSolved }
      fundamental { tagName problemsSolved }
    }
    userCalendar { totalActiveDays submissionCalendar }
    badges { displayName creationDate icon medal { slug } }
    upcomingBadges { name icon progress }
  }
  userContestRanking(username: $user) {
    attendedContestsCount rating globalRanking totalParticipants topPercentage badge { name }
  }
  userContestRankingHistory(username: $user) { attended rating contest { startTime } }
  recentAcSubmissionList(username: $user, limit: 6) { title timestamp lang }
}
"""

LEVELS = {"Easy": "@easy@", "Medium": "@medium@", "Hard": "@hard@"}
HEAT = ["@heat0@", "@heat1@", "@heat2@", "@heat3@", "@heat4@"]
LANGUAGES = {
    "cpp": "C++", "java": "Java", "python": "Python", "python3": "Python", "mysql": "MySQL",
    "mssql": "SQL Server", "oraclesql": "Oracle", "c": "C", "csharp": "C#", "javascript": "JavaScript",
    "typescript": "TypeScript", "bash": "Bash", "php": "PHP", "swift": "Swift", "kotlin": "Kotlin",
    "dart": "Dart", "golang": "Go", "ruby": "Ruby", "scala": "Scala", "html": "HTML", "rust": "Rust",
    "racket": "Racket", "erlang": "Erlang", "elixir": "Elixir", "pythondata": "Pandas",
    "postgresql": "PostgreSQL",
}
BADGE_COLUMNS = 7
DAY = 86400
ICONS = Path(__file__).resolve().parent.parent / "assets" / "badges"


# ------------------------------------------------------------------ data
def fetch(user):
    body = json.dumps({"query": QUERY, "variables": {"user": user}}).encode()
    headers = {
        "Content-Type": "application/json",
        "Referer": f"https://leetcode.com/u/{user}/",
        "User-Agent": "Mozilla/5.0 (compatible; readme-leetcode-card)",
    }
    for attempt in range(4):
        try:
            request = urllib.request.Request("https://leetcode.com/graphql", body, headers)
            with urllib.request.urlopen(request, timeout=30) as answer:
                return json.load(answer)
        except Exception as error:
            print(f"attempt {attempt + 1} failed: {error}", file=sys.stderr)
            time.sleep(5 * (attempt + 1))
    sys.exit("LeetCode did not answer. The previous card is kept.")


def badge_icon(slug, url):
    """The badge artwork as a data URI, or None if it cannot be had."""
    saved = ICONS / (re.sub(r"[^a-z0-9-]", "", slug.lower()) + ".png")
    if not saved.exists() and url and shutil.which("sips"):
        ICONS.mkdir(parents=True, exist_ok=True)
        raw = saved.with_suffix(".download")
        try:
            request = urllib.request.Request(urljoin("https://leetcode.com/", url), headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(request, timeout=30) as answer:
                raw.write_bytes(answer.read())
            subprocess.run(["sips", "-s", "format", "png", "-Z", "128", str(raw), "--out", str(saved)],
                           check=True, capture_output=True)
        except Exception as error:
            print(f"no artwork for {slug}: {error}", file=sys.stderr)
        finally:
            raw.unlink(missing_ok=True)
    if not saved.exists():
        return None
    return "data:image/png;base64," + base64.b64encode(saved.read_bytes()).decode()


def by_level(rows, field):
    return {row["difficulty"]: row[field] or 0 for row in rows}


def streak(days, today):
    """Days in a row up to today, or up to yesterday if today has no submission yet."""
    day = today if days.get(today) else today - DAY
    count = 0
    while days.get(day):
        count += 1
        day -= DAY
    return count


# ------------------------------------------------------------------ drawing
def solved_panel(x, y, w, h, user, totals):
    solved = by_level(user["submitStats"]["acSubmissionNum"], "count")
    beats = by_level(user.get("problemsSolvedBeatsStats") or [], "percentage")
    out = panel(x, y, w, h, "Problems solved")
    cx, cy, radius = x + 78, y + 112, 56
    around = 2 * math.pi * radius
    # An open ring like LeetCode's: one stretch per level, bright as far as it is solved.
    sweep, gap, start = around * 0.78, 12, 0
    room = sweep - gap * (len(LEVELS) - 1)
    turn = 90 + 360 * (1 - 0.78) / 2

    def arc(length, color, opacity):
        return (f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="none" stroke="{color}" stroke-width="6" '
                f'stroke-linecap="round" stroke-opacity="{opacity}" stroke-dasharray="{length:.2f} {around:.2f}" '
                f'stroke-dashoffset="{-start:.2f}" transform="rotate({turn:.1f} {cx} {cy})"/>')

    for level, color in LEVELS.items():
        length = room * totals[level] / max(1, totals["All"])
        out += arc(length, color, 0.25)
        if solved[level]:
            out += arc(length * min(1, solved[level] / max(1, totals[level])), color, 1)
        start += length + gap
    out += title(cx, cy + 6, f'{solved["All"]:,}', 30, TEXT, "middle")
    out += text(cx, cy + 25, f'of {totals["All"]:,}', 13, MUTED, anchor="middle")
    left, wide = x + 156, w - 156 - 14
    for index, (level, color) in enumerate(LEVELS.items()):
        top = y + 40 + index * 47
        out += f'<rect x="{left}" y="{top}" width="{wide}" height="41" rx="12" fill="{TRACK}"/>'
        out += text(left + 14, top + 25.5, level, 14, color, 600)
        out += text(left + 76, top + 25.5, f"{solved[level]:,}", 14, TEXT, 600)
        if beats.get(level):
            out += text(left + wide - 14, top + 25.5, f"beats {beats[level]:.1f}%", 13, SOFT, anchor="end")
    return out


def contest_panel(x, y, w, h, ranking, history):
    out = panel(x, y, w, h, "Contest rating")
    if not ranking:
        return out + text(x + w / 2, y + h / 2 + 8, "No contests yet", 13, MUTED, anchor="middle")
    out += title(x + 19, y + 72, f'{round(ranking["rating"]):,}', 40)
    badge = (ranking.get("badge") or {}).get("name")
    line = ([badge] if badge else []) + [f'Top {ranking["topPercentage"]:g}%']
    out += text(x + w - 20, y + 54, ", ".join(line), 15, TEXT, 600, "end")
    out += text(x + w - 20, y + 73, f'#{ranking["globalRanking"]:,} of {ranking["totalParticipants"]:,}', 13, MUTED, anchor="end")

    points = [p for p in history or [] if p["attended"]]
    count = ranking["attendedContestsCount"]
    out += text(x + w - 20, y + 30, f'{count} contest{"" if count == 1 else "s"}', 13, MUTED, anchor="end")
    if len(points) < 2:
        return out
    left, right, top, bottom = x + 56, x + w - 26, y + 98, y + h - 32
    ratings = [p["rating"] for p in points]
    low, high = math.floor(min(ratings) / 100) * 100, math.ceil(max(ratings) / 100) * 100
    high = max(high, low + 100)
    first, last = points[0]["contest"]["startTime"], points[-1]["contest"]["startTime"]
    px = lambda p: left + (right - left) * (p["contest"]["startTime"] - first) / max(1, last - first)
    py = lambda value: bottom - (bottom - top) * (value - low) / (high - low)
    for value in (low, (low + high) / 2, high):
        out += f'<path d="M{left} {py(value):.1f}H{right}" stroke="{TRACK}"/>'
        out += text(left - 8, py(value) + 4, f"{value:,.0f}", 11, MUTED, anchor="end")
    path = " ".join(f'{"L" if i else "M"}{px(p):.1f} {py(p["rating"]):.1f}' for i, p in enumerate(points))
    out += f'<path d="{path}" fill="none" class="draw" pathLength="1" stroke="{ACCENT}" stroke-width="2.500" stroke-linejoin="round" stroke-linecap="round"/>'
    for p in points:
        out += f'<circle cx="{px(p):.1f}" cy="{py(p["rating"]):.1f}" r="4" fill="{ACCENT}" stroke="{PANEL}" stroke-width="2"/>'
    month = lambda seconds: dt.datetime.fromtimestamp(seconds, dt.timezone.utc).strftime("%b %Y")
    out += text(left, y + h - 11, month(first), 11, MUTED)
    out += text(right, y + h - 11, month(last), 11, MUTED, anchor="end")
    return out


def heatmap(x, y, w, h, days, today):
    """Submissions per day, with each month as its own block, as on LeetCode."""
    first = today - 364 * DAY
    total = sum(n for day, n in days.items() if day >= first)
    out = panel(x, y, w, h, "Last 12 months", f"{total:,} submissions")
    cells, months, column, month = [], [], 0, None
    for day in range(first, today + DAY, DAY):
        date = dt.datetime.fromtimestamp(day, dt.timezone.utc)
        weekday = (date.weekday() + 1) % 7  # Sunday = 0
        if (date.year, date.month) != month:
            if month:
                column += 1.7  # next column plus a gap
            month = (date.year, date.month)
            months.append([date.strftime("%b"), column, column])
        elif weekday == 0:
            column += 1
        months[-1][2] = column
        cells.append((column, weekday, days.get(day, 0)))
    pitch = (w - 36 + 2.5) / (column + 1)
    size, top = pitch - 2.5, y + 48
    for column, weekday, n in cells:
        level = 0 if not n else 1 if n < 3 else 2 if n < 8 else 3 if n < 20 else 4
        out += (f'<rect x="{x + 18 + column * pitch:.1f}" y="{top + weekday * pitch:.1f}" width="{size:.1f}" '
                f'height="{size:.1f}" rx="2.500" fill="{HEAT[level]}"/>')
    for name, start, end in months:
        if end - start >= 2:  # too narrow for a label otherwise
            out += text(x + 18 + ((start + end) * pitch + size) / 2, top + 7 * pitch + 15, name, 12, MUTED, anchor="middle")
    return out


def languages_panel(x, y, w, h, rows):
    rows = sorted(rows, key=lambda r: -r["problemsSolved"])
    out = panel(x, y, w, h, "Languages", "problems solved")
    shown, most = rows[:10], max([r["problemsSolved"] for r in rows] or [1])
    for index, row in enumerate(shown):
        top = y + 62 + index * 26
        out += text(x + 20, top, row["languageName"], 14, TEXT, 500)
        out += bar(x + 118, top - 8, w - 118 - 60, row["problemsSolved"] / most, ACCENT)
        out += text(x + w - 20, top, f'{row["problemsSolved"]:,}', 13, SOFT, 500, "end")
    rest = ", ".join(f'{r["languageName"]} {r["problemsSolved"]}' for r in rows[10:])
    return out + text(x + 20, y + h - 16, shorten(rest, 13, w - 40), 13, MUTED)


def topics_panel(x, y, w, h, groups):
    out = panel(x, y, w, h, "Topics", "problems solved")
    for index, name in enumerate(("fundamental", "intermediate", "advanced")):
        top = y + 58 + index * 97
        tags = sorted(groups[name], key=lambda t: -t["problemsSolved"])
        out += text(x + 20, top, name.capitalize(), 13, MUTED)
        out += chips(x + 20, top + 9, w - 40, [(t["tagName"], t["problemsSolved"]) for t in tags], 2)[0]
    return out


def recent_panel(x, y, w, h, rows):
    out = panel(x, y, w, h, "Recently solved")
    for index, row in enumerate(rows[:6]):
        top = y + 46 + index * 35
        when = dt.datetime.fromtimestamp(int(row["timestamp"]), dt.timezone.utc).strftime("%b %-d")
        if index % 2 == 0:
            out += f'<rect x="{x + 10}" y="{top}" width="{w - 20}" height="35" rx="10" fill="{STRIPE}"/>'
        out += f'<path d="M{x + 22} {top + 18}l4 4 7.500-8.500" fill="none" stroke="{GREEN}" stroke-width="2.500" stroke-linecap="round" stroke-linejoin="round"/>'
        out += text(x + 46, top + 22.5, shorten(row["title"], 15, w - 290), 15, TEXT, 500)
        out += text(x + w - 100, top + 22.5, LANGUAGES.get(row["lang"], row["lang"]), 13, SOFT, anchor="end")
        out += text(x + w - 26, top + 22.5, when, 13, MUTED, anchor="end")
    return out


def badge_label(badge):
    """The name in at most two lines, with the year on monthly challenges."""
    name = badge["displayName"].replace(" Badge", "")
    if name.endswith("LeetCoding Challenge"):
        name = f'{name.split()[0]} {badge["creationDate"][:4]} challenge'
    words, lines = name.split(), [""]
    for word in words:
        joined = f"{lines[-1]} {word}".strip()
        if lines[-1] and text_width(joined, 13) > 106:
            lines.append(word)
        else:
            lines[-1] = joined
    return lines[:2]


def badge_cells(user):
    """(artwork, label lines, earned) for every badge, then the next one being worked on."""
    def rank(badge):  # yearly and monthly badges go last
        name = badge["displayName"]
        return name[-4:].isdigit() or name.endswith("LeetCoding Challenge")

    cells = []
    for badge in sorted(user.get("badges") or [], key=rank):
        slug = (badge.get("medal") or {}).get("slug") or badge["displayName"].replace(" ", "-")
        cells.append((badge_icon(slug, badge.get("icon")), badge_label(badge), True))
    started = [b for b in user.get("upcomingBadges") or [] if 0 < b["progress"] < 100]
    if started:
        following = max(started, key=lambda b: b["progress"])
        art = badge_icon(Path(following["icon"]).stem, following["icon"])
        name = following["name"].replace("LeetCoding Challenge", "challenge")
        cells.append((art, [name, f'{following["progress"]:g}% done'], False))
    return cells


def badges_height(cells):
    return 54 + 114 * math.ceil(len(cells) / BADGE_COLUMNS)


def badges_panel(x, y, w, h, cells):
    earned = sum(1 for cell in cells if cell[2])
    out = panel(x, y, w, h, "Badges", f"{earned} earned")
    pitch, size = (w - 20) / BADGE_COLUMNS, 68
    for index, (art, label, got) in enumerate(cells):
        cx = x + 10 + pitch * (index % BADGE_COLUMNS + 0.5)
        top = y + 46 + 114 * (index // BADGE_COLUMNS)
        fade = "" if got else ' opacity=".4"'
        if art:
            out += f'<image x="{cx - size / 2:.1f}" y="{top}" width="{size}" height="{size}" href="{art}"{fade}/>'
        else:
            out += (f'<g{fade}><circle cx="{cx:.1f}" cy="{top + 34}" r="27" fill="{TRACK}" stroke="{ACCENT}" stroke-width="4"/>'
                    f'<path d="M{cx - 11:.1f} {top + 34}l8 8 14-16" fill="none" stroke="{ACCENT}" stroke-width="4"/></g>')
        for line, value in enumerate(label):
            out += text(cx, top + size + 16 + line * 15, value, 13, TEXT if got else MUTED, 500, "middle")
    return out


def draw(data, today):
    user = data["matchedUser"]
    totals = by_level(data["allQuestionsCount"], "count")
    accepted = by_level(user["submitStats"]["acSubmissionNum"], "submissions")["All"]
    submitted = by_level(user["submitStats"]["totalSubmissionNum"], "submissions")["All"]
    calendar = user.get("userCalendar") or {}
    days = {int(day): n for day, n in json.loads(calendar.get("submissionCalendar") or "{}").items()}
    inner = WIDTH - 2 * MARGIN
    half = (inner - GAP) // 2
    right = MARGIN + half + GAP
    parts, y = [], BAND + 20

    parts.append(solved_panel(MARGIN, y, half, 196, user, totals))
    parts.append(contest_panel(right, y, half, 196, data.get("userContestRanking"), data.get("userContestRankingHistory")))
    y += 196 + GAP
    parts.append(tiles(MARGIN, y, inner, 76, [
        (f"{streak(days, today)} days", "Current streak"),
        (f'{calendar.get("totalActiveDays") or 0}', "Active days, last 12 months"),
        (f"{100 * accepted / max(1, submitted):.1f}%", "Acceptance rate"),
        (f"{submitted:,}", "Total submissions"),
    ]))
    y += 76 + GAP
    parts.append(heatmap(MARGIN, y, inner, 166, days, today))
    y += 166 + GAP
    badges = badge_cells(user)
    if badges:
        parts.append(badges_panel(MARGIN, y, inner, badges_height(badges), badges))
        y += badges_height(badges) + GAP
    parts.append(languages_panel(MARGIN, y, half, 350, user["languageProblemCount"]))
    parts.append(topics_panel(right, y, half, 350, user["tagProblemCounts"]))
    y += 350 + GAP
    parts.append(recent_panel(MARGIN, y, inner, 268, data.get("recentAcSubmissionList") or []))
    y += 268
    solved = by_level(user["submitStats"]["acSubmissionNum"], "count")["All"]
    return frame("LeetCode", user["username"], user["profile"]["ranking"], y, parts, today,
                 f"{solved:,} problems solved, global rank {user['profile']['ranking']:,}.")


def main():
    options = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    options.add_argument("--user", default="mdarify")
    options.add_argument("--data", help="saved API answer to use instead of the network")
    options = options.parse_args()

    answer = json.loads(Path(options.data).read_text()) if options.data else fetch(options.user)
    data = answer.get("data") or {}
    if not data.get("matchedUser") or not data.get("allQuestionsCount"):
        sys.exit(f"Unexpected answer from LeetCode, the previous card is kept: {answer.get('errors')}")
    today = int(time.time()) // DAY * DAY
    save("leetcode", draw(data, today))


if __name__ == "__main__":
    main()
