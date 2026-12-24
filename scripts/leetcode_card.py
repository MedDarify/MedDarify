#!/usr/bin/env python3
"""Draws assets/leetcode.svg from public LeetCode data. Standard library only.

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
from html import escape
from pathlib import Path
from urllib.parse import urljoin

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

# LeetCode's own dark theme.
BACKGROUND, PANEL, TRACK, BORDER = "#1a1a1a", "#282828", "#3a3a3a", "#333333"
TEXT, SOFT, MUTED, ACCENT = "#f5f5f5", "#bfbfbf", "#9a9a9a", "#ffa116"
LEVELS = {"Easy": "#1cbaba", "Medium": "#ffb700", "Hard": "#f8615c"}
HEAT = ["#3a3a3a", "#0e5a2c", "#16893f", "#2cbb5d", "#7fe19b"]
LANGUAGES = {
    "cpp": "C++", "java": "Java", "python": "Python", "python3": "Python", "mysql": "MySQL",
    "mssql": "SQL Server", "oraclesql": "Oracle", "c": "C", "csharp": "C#", "javascript": "JavaScript",
    "typescript": "TypeScript", "bash": "Bash", "php": "PHP", "swift": "Swift", "kotlin": "Kotlin",
    "dart": "Dart", "golang": "Go", "ruby": "Ruby", "scala": "Scala", "html": "HTML", "rust": "Rust",
    "racket": "Racket", "erlang": "Erlang", "elixir": "Elixir", "pythondata": "Pandas",
    "postgresql": "PostgreSQL",
}
WIDTH, MARGIN, GAP = 860, 24, 16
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
def text_width(value, size):
    """Good enough estimate for the system fonts GitHub falls back to."""
    total = 0
    for char in value:
        if char in "iljtfrI.,:;'|!()[]- ":
            total += 0.34
        elif char in "mwMW@%":
            total += 0.88
        elif char.isupper():
            total += 0.68
        else:
            total += 0.57
    return total * size


def shorten(value, size, limit):
    if text_width(value, size) <= limit:
        return value
    while value and text_width(value + "…", size) > limit:
        value = value[:-1]
    return value.rstrip() + "…"


def text(x, y, value, size=13, color=TEXT, weight=400, anchor="start"):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}" '
            f'font-weight="{weight}" text-anchor="{anchor}">{escape(str(value))}</text>')


def panel(x, y, w, h, title=None, note=None):
    out = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{PANEL}" stroke="{BORDER}"/>'
    if title:
        out += text(x + 18, y + 27, title, 13, SOFT, 600)
    if note:
        out += text(x + w - 18, y + 27, note, 12, MUTED, anchor="end")
    return out


def bar(x, y, w, share, color, height=6):
    filled = max(height, w * min(1, share)) if share > 0 else 0
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{height}" rx="{height / 2}" fill="{TRACK}"/>'
            f'<rect class="grow" x="{x}" y="{y}" width="{filled:.1f}" height="{height}" rx="{height / 2}" fill="{color}"/>')


def chips(x, y, width, items, rows):
    """Wrapped pills. `items` are (name, value) pairs; returns the drawing and how many fitted."""
    out, cx, row = "", x, 0
    for index, (name, value) in enumerate(items):
        value = "" if value is None else str(value)
        inner = text_width(name, 12) + (text_width(value, 12) + 7 if value else 0)
        w = inner + 20
        if cx + w > x + width:
            row, cx = row + 1, x
            if row == rows:
                return out, index
        cy = y + row * 30
        out += f'<rect x="{cx:.1f}" y="{cy}" width="{w:.1f}" height="23" rx="11.5" fill="{TRACK}"/>'
        out += (f'<text x="{cx + 10:.1f}" y="{cy + 15.8:.1f}" font-size="12" fill="{TEXT}">{escape(name)}'
                + (f'<tspan dx="6" fill="{MUTED}">{escape(value)}</tspan>' if value else "") + "</text>")
        cx += w + 7
    return out, len(items)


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
    out += text(cx, cy + 5, f'{solved["All"]:,}', 27, TEXT, 700, "middle")
    out += text(cx, cy + 24, f'of {totals["All"]:,}', 12, MUTED, anchor="middle")
    left, wide = x + 156, w - 156 - 14
    for index, (level, color) in enumerate(LEVELS.items()):
        top = y + 40 + index * 47
        out += f'<rect x="{left}" y="{top}" width="{wide}" height="41" rx="8" fill="{TRACK}"/>'
        out += text(left + 12, top + 25.5, level, 13, color, 600)
        out += text(left + 70, top + 25.5, f"{solved[level]:,}/{totals[level]:,}", 13, TEXT, 600)
        if beats.get(level):
            out += text(left + wide - 10, top + 25.5, f"beats {beats[level]:.1f}%", 11, SOFT, anchor="end")
    return out


def contest_panel(x, y, w, h, ranking, history):
    out = panel(x, y, w, h, "Contest rating")
    if not ranking:
        return out + text(x + w / 2, y + h / 2 + 8, "No contests yet", 13, MUTED, anchor="middle")
    out += text(x + 18, y + 68, f'{round(ranking["rating"]):,}', 34, TEXT, 700)
    badge = (ranking.get("badge") or {}).get("name")
    line = ([badge] if badge else []) + [f'Top {ranking["topPercentage"]:g}%']
    out += text(x + w - 18, y + 52, " · ".join(line), 14, TEXT, 600, "end")
    out += text(x + w - 18, y + 70, f'#{ranking["globalRanking"]:,} of {ranking["totalParticipants"]:,}', 12, MUTED, anchor="end")

    points = [p for p in history or [] if p["attended"]]
    count = ranking["attendedContestsCount"]
    out += text(x + w - 18, y + 27, f'{count} contest{"" if count == 1 else "s"}', 12, MUTED, anchor="end")
    if len(points) < 2:
        return out
    left, right, top, bottom = x + 52, x + w - 26, y + 94, y + h - 30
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
    out += f'<path d="{path}" fill="none" stroke="{ACCENT}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>'
    for p in points:
        out += f'<circle cx="{px(p):.1f}" cy="{py(p["rating"]):.1f}" r="4" fill="{ACCENT}" stroke="{PANEL}" stroke-width="2"/>'
    month = lambda seconds: dt.datetime.fromtimestamp(seconds, dt.timezone.utc).strftime("%b %Y")
    out += text(left, y + h - 11, month(first), 11, MUTED)
    out += text(right, y + h - 11, month(last), 11, MUTED, anchor="end")
    return out


def tiles(x, y, w, h, items):
    width = (w - GAP * (len(items) - 1)) / len(items)
    out = ""
    for index, (value, label) in enumerate(items):
        left = x + index * (width + GAP)
        out += f'<rect x="{left:.1f}" y="{y}" width="{width:.1f}" height="{h}" rx="12" fill="{PANEL}" stroke="{BORDER}"/>'
        out += text(left + 16, y + 33, value, 22, TEXT, 700)
        out += text(left + 16, y + 53, label, 12, MUTED)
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
    size, top = pitch - 2.5, y + 44
    for column, weekday, n in cells:
        level = 0 if not n else 1 if n < 3 else 2 if n < 8 else 3 if n < 20 else 4
        out += (f'<rect x="{x + 18 + column * pitch:.1f}" y="{top + weekday * pitch:.1f}" width="{size:.1f}" '
                f'height="{size:.1f}" rx="2" fill="{HEAT[level]}"/>')
    for name, start, end in months:
        if end - start >= 2:  # too narrow for a label otherwise
            out += text(x + 18 + ((start + end) * pitch + size) / 2, top + 7 * pitch + 14, name, 11, MUTED, anchor="middle")
    return out


def languages_panel(x, y, w, h, rows):
    rows = sorted(rows, key=lambda r: -r["problemsSolved"])
    out = panel(x, y, w, h, "Languages", "problems solved")
    shown, most = rows[:11], max([r["problemsSolved"] for r in rows] or [1])
    for index, row in enumerate(shown):
        top = y + 57 + index * 25
        out += text(x + 18, top, row["languageName"], 13)
        out += bar(x + 108, top - 7, w - 108 - 62, row["problemsSolved"] / most, ACCENT)
        out += text(x + w - 18, top, f'{row["problemsSolved"]:,}', 12, SOFT, anchor="end")
    rest = " · ".join(f'{r["languageName"]} {r["problemsSolved"]}' for r in rows[11:])
    return out + text(x + 18, y + h - 17, shorten(rest, 12, w - 36), 12, MUTED)


def topics_panel(x, y, w, h, groups):
    out = panel(x, y, w, h, "Topics", "problems solved")
    for index, name in enumerate(("fundamental", "intermediate", "advanced")):
        top = y + 53 + index * 92
        tags = sorted(groups[name], key=lambda t: -t["problemsSolved"])
        out += text(x + 18, top, name.capitalize(), 12, MUTED)
        out += chips(x + 18, top + 8, w - 36, [(t["tagName"], t["problemsSolved"]) for t in tags], 2)[0]
    return out


def recent_panel(x, y, w, h, rows):
    out = panel(x, y, w, h, "Recently solved")
    for index, row in enumerate(rows[:6]):
        top = y + 42 + index * 34
        when = dt.datetime.fromtimestamp(int(row["timestamp"]), dt.timezone.utc).strftime("%b %-d")
        if index % 2 == 0:
            out += f'<rect x="{x + 10}" y="{top}" width="{w - 20}" height="34" rx="6" fill="#333333"/>'
        out += f'<path d="M{x + 22} {top + 17.5}l4 4 7.500-8.500" fill="none" stroke="#2cbb5d" stroke-width="2"/>'
        out += text(x + 44, top + 21.5, shorten(row["title"], 14, w - 290), 14, TEXT, 500)
        out += text(x + w - 100, top + 21.5, LANGUAGES.get(row["lang"], row["lang"]), 12, SOFT, anchor="end")
        out += text(x + w - 24, top + 21.5, when, 12, MUTED, anchor="end")
    return out


def badge_label(badge):
    """The name in at most two lines, with the year on monthly challenges."""
    name = badge["displayName"].replace(" Badge", "")
    if name.endswith("LeetCoding Challenge"):
        name = f'{name.split()[0]} {badge["creationDate"][:4]} challenge'
    words, lines = name.split(), [""]
    for word in words:
        joined = f"{lines[-1]} {word}".strip()
        if lines[-1] and text_width(joined, 12) > 100:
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
    return 50 + 112 * math.ceil(len(cells) / BADGE_COLUMNS)


def badges_panel(x, y, w, h, cells):
    earned = sum(1 for cell in cells if cell[2])
    out = panel(x, y, w, h, "Badges", f"{earned} earned")
    pitch, size = (w - 20) / BADGE_COLUMNS, 68
    for index, (art, label, got) in enumerate(cells):
        cx = x + 10 + pitch * (index % BADGE_COLUMNS + 0.5)
        top = y + 42 + 112 * (index // BADGE_COLUMNS)
        fade = "" if got else ' opacity=".4"'
        if art:
            out += f'<image x="{cx - size / 2:.1f}" y="{top}" width="{size}" height="{size}" href="{art}"{fade}/>'
        else:
            out += (f'<g{fade}><circle cx="{cx:.1f}" cy="{top + 34}" r="27" fill="{TRACK}" stroke="{ACCENT}" stroke-width="4"/>'
                    f'<path d="M{cx - 11:.1f} {top + 34}l8 8 14-16" fill="none" stroke="{ACCENT}" stroke-width="4"/></g>')
        for line, value in enumerate(label):
            out += text(cx, top + size + 15 + line * 15, value, 12, TEXT if got else MUTED, anchor="middle")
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
    parts, y = [], 84

    parts.append(solved_panel(MARGIN, y, half, 190, user, totals))
    parts.append(contest_panel(right, y, half, 190, data.get("userContestRanking"), data.get("userContestRankingHistory")))
    y += 190 + GAP
    parts.append(tiles(MARGIN, y, inner, 68, [
        (f"{streak(days, today)} days", "Current streak"),
        (f'{calendar.get("totalActiveDays") or 0}', "Active days, last 12 months"),
        (f"{100 * accepted / max(1, submitted):.1f}%", "Acceptance rate"),
        (f"{submitted:,}", "Total submissions"),
    ]))
    y += 68 + GAP
    parts.append(heatmap(MARGIN, y, inner, 158, days, today))
    y += 158 + GAP
    badges = badge_cells(user)
    if badges:
        parts.append(badges_panel(MARGIN, y, inner, badges_height(badges), badges))
        y += badges_height(badges) + GAP
    parts.append(languages_panel(MARGIN, y, half, 336, user["languageProblemCount"]))
    parts.append(topics_panel(right, y, half, 336, user["tagProblemCounts"]))
    y += 336 + GAP
    parts.append(recent_panel(MARGIN, y, inner, 258, data.get("recentAcSubmissionList") or []))
    y += 258
    height = y + 42

    name = user["username"]
    updated = dt.datetime.fromtimestamp(today, dt.timezone.utc).strftime("%b %-d, %Y")
    body = "".join(f'<g class="in" style="animation-delay:{i * 70}ms">{part}</g>' for i, part in enumerate(parts))
    solved = by_level(user["submitStats"]["acSubmissionNum"], "count")["All"]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" viewBox="0 0 {WIDTH} {height}" role="img" aria-labelledby="t d">
<title id="t">LeetCode profile of {escape(name)}</title>
<desc id="d">{solved:,} problems solved, global rank {user["profile"]["ranking"]:,}. Updated {updated}.</desc>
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
{text(MARGIN, 52, "LeetCode", 26, TEXT, 700)}
{text(MARGIN + text_width("LeetCode", 26) + 14, 52, "@" + name, 16, MUTED)}
{text(WIDTH - MARGIN, 40, f'#{user["profile"]["ranking"]:,}', 20, TEXT, 700, "end")}
{text(WIDTH - MARGIN, 58, "Global rank", 12, MUTED, anchor="end")}
{body}
{text(WIDTH - MARGIN, height - 15, f"Updated {updated}", 11, MUTED, anchor="end")}
</svg>
"""


def main():
    options = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    options.add_argument("--user", default="mdarify")
    options.add_argument("--out", default="assets/leetcode.svg")
    options.add_argument("--data", help="saved API answer to use instead of the network")
    options = options.parse_args()

    answer = json.loads(Path(options.data).read_text()) if options.data else fetch(options.user)
    data = answer.get("data") or {}
    if not data.get("matchedUser") or not data.get("allQuestionsCount"):
        sys.exit(f"Unexpected answer from LeetCode, the previous card is kept: {answer.get('errors')}")
    today = int(time.time()) // DAY * DAY
    out = Path(options.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(draw(data, today), encoding="utf-8")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
