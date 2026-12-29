#!/usr/bin/env python3
"""Draws assets/github.svg and github-light.svg from the public GitHub data. Standard library only.

    python3 scripts/github_card.py

It is a picture of my own, because the services that draw such cards are often switched off.
"""
import argparse
import datetime as dt
import json
import sys
import urllib.request
from collections import Counter

from card import ACCENT, BAND, GAP, MARGIN, MUTED, ON_GREEN_SOFT, SOFT, TEXT, WHITE, WIDTH, bar, document, logo, panel, save, sheet, stagger, text, tiles, title, title_width

# GitHub counts bytes, so a project with a long Makefile is a "Makefile" project there. This is what they are written in.
REALLY = {"CounterSign": "Rust"}
NOT_LANGUAGES = {"Makefile", "Dockerfile", "Shell"}


def fetch(path):
    request = urllib.request.Request(f"https://api.github.com/{path}", headers={"Accept": "application/vnd.github+json", "User-Agent": "readme-github-card"})
    try:
        with urllib.request.urlopen(request, timeout=30) as answer:
            return json.load(answer)
    except Exception as error:
        sys.exit(f"GitHub did not answer: {error}. The previous card is kept.")


def draw(user, repos):
    own = [r for r in repos if not r["fork"]]
    named = [REALLY.get(r["name"], r["language"]) for r in own]
    counted = Counter(x for x in named if x and x not in NOT_LANGUAGES).most_common(8)
    inner, y, parts = WIDTH - 2 * MARGIN, BAND + 20, []
    since = dt.datetime.strptime(user["created_at"][:10], "%Y-%m-%d")
    parts.append(tiles(MARGIN, y, inner, 76, [(f'{user["public_repos"]}', "Public repositories"), (f"{len(set(x for x in named if x) - NOT_LANGUAGES)}", "Languages in them"),
                                              (since.strftime("%b %Y"), "Here since")]))
    y += 76 + GAP
    rows = -(-len(counted) // 2)
    h = 50 + rows * 44 + 8
    out, half, most = panel(MARGIN, y, inner, h, "Main language", "repositories"), inner / 2, max(n for _, n in counted)
    for i, (name, n) in enumerate(counted):
        left, top = MARGIN + 20 + (i // rows) * (half - 4), y + 46 + i % rows * 44
        out += logo({"HTML": "HTML5", "CSS": "CSS3"}.get(name, name), left, top, 32, i * 60)
        out += text(left + 42, top + 21, name, 15, TEXT, 500) + bar(left + 134, top + 12, half - 134 - 74, n / most, ACCENT)
        out += text(left + half - 38, top + 21, n, 14, SOFT, 500, "end")
    parts.append(out)
    height = y + h + 24
    about = f'{user["public_repos"]} public repositories. Main languages: ' + ", ".join(f"{name} {n}" for name, n in counted) + "."
    return document(height, "GitHub of MedDarify", about, sheet(height, logo("GitHub", MARGIN, 25, 54, coin="#ffffff") + title(MARGIN + 70, 63, "GitHub", 32, WHITE)
                    + text(MARGIN + 84 + title_width("GitHub", 32), 62, "@MedDarify", 17, ON_GREEN_SOFT) + stagger(parts)))


def main():
    options = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    options.add_argument("--user", default="MedDarify")
    options = options.parse_args()
    save("github", draw(fetch(f"users/{options.user}"), fetch(f"users/{options.user}/repos?per_page=100")))


if __name__ == "__main__":
    main()
