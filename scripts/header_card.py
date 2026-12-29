#!/usr/bin/env python3
"""Draws the top of the README: header (my badge), server (this profile as a NestJS server) and
link-<name> (the round buttons). Standard library only.

    python3 scripts/header_card.py
"""
import re
from html import escape

from card import (ON_GREEN_SOFT, TEXT, TIGHT, WHITE, WIDTH, document, dots, lines, logo, picture, save, shape, text,
                  text_width, title, title_width)

NAME, ROLE = "Mohamed Darify", "Full-stack software engineer"
LEFT, RIGHT = ("Software", ["I build web apps, from the", "screen to the database."]), ("engineer", ["1,000+ problems solved", "on LeetCode."])
MOST = ["Java", "Spring Boot", "TypeScript", "React", "Next.js", "NestJS", "PostgreSQL", "Docker", "Python"]
LINKS = [("linkedin", "LinkedIn", "LinkedIn"), ("leetcode", "LeetCode", "LeetCode"), ("codingame", "CodinGame", "CodinGame"),
         ("1337", "1337", "1337, 42 Network")]
CODE = """@Controller()
class Profile {
  @Get() name() { return 'Mohamed Darify'; }
  @Get('school') school() { return '1337, 42 Network'; }
  @Get('leetcode') solved() { return '1,000+ solved'; }
}
@Module({ controllers: [Profile] }) class App {}
const app = await NestFactory.create(App);
await app.listen(1337);"""
COLORS = [("#ffb693", r"'[^']*'"), ("#6ee2b0", r"@?\b[A-Z]\w*|@[A-Z]\w*"), ("#9ec5ff", r"\b(?:class|return|const|await)\b"),
          ("#ffe08a", r"\b[a-z]\w*(?=\()")]
HEIGHT, MIDDLE = 452, WIDTH / 2
CARD_W, CARD_H, TOP = 214, 312, 108

BADGE = """<style>
.back { opacity: 0; }
@media (prefers-reduced-motion: no-preference) {
  .badge { transform-origin: 430px -60px; animation: swing 5s ease-in-out infinite alternate; }
  .front, .back { transform-origin: 430px 264px; animation: 16s linear infinite; }
  .front { animation-name: front; } .back { animation-name: back; }
  .from-left { animation: from-left .9s .1s cubic-bezier(.2,.8,.2,1) backwards; }
  .from-right { animation: from-right .9s .1s cubic-bezier(.2,.8,.2,1) backwards; }
}
@keyframes swing { from { transform: rotate(-1.3deg); } to { transform: rotate(1.3deg); } }
@keyframes front { 0%, 56% { opacity: 1; transform: none; animation-timing-function: ease-in; } 58% { opacity: 1; transform: scaleX(0); } 58.01%, 97.99% { opacity: 0; transform: scaleX(0); } 98% { opacity: 1; transform: scaleX(0); animation-timing-function: ease-out; } 100% { opacity: 1; transform: none; } }
@keyframes back { 0%, 57.99% { opacity: 0; transform: scaleX(0); } 58% { opacity: 1; transform: scaleX(0); animation-timing-function: ease-out; } 60%, 96% { opacity: 1; transform: none; animation-timing-function: ease-in; } 98%, 100% { opacity: 1; transform: scaleX(0); } }
@keyframes from-left { from { opacity: 0; transform: translateX(120px); } }
@keyframes from-right { from { opacity: 0; transform: translateX(-120px); } }
</style>"""


def round_photo(x, y, size, name):
    """The same part of the photo as beside my name on the portfolio."""
    wide = size * 1.32
    return (f'<clipPath id="{name}"><circle cx="{x + size / 2}" cy="{y + size / 2}" r="{size / 2}"/></clipPath>'
            f'<circle cx="{x + size / 2}" cy="{y + size / 2}" r="{size / 2}" fill="#d9ebe2"/>'
            f'<image href="{picture("portrait.webp")}" x="{x - size * .47 * .32:.1f}" y="{y - size * .02:.1f}" width="{wide:.1f}" height="{wide * 1.25:.1f}" clip-path="url(#{name})"/>')


def strap():
    """Comes from both sides, through the clip, down to the badge."""
    x = MIDDLE
    return (f'<path d="M{x - 96} -20 {x - 58} -20 {x + 12} 60 {x - 6} 78ZM{x + 96} -20 {x + 58} -20 {x - 12} 60 {x + 6} 78Z" fill="@strap@"/>'
            f'<rect x="{x - 8}" y="66" width="16" height="36" fill="@strap@"/>'
            f'<rect x="{x - 16}" y="54" width="32" height="17" rx="4" fill="url(#metal)"/><rect x="{x - 11}" y="71" width="22" height="11" rx="4" fill="url(#metal)"/>')


def clasp():
    x = MIDDLE
    return (f'<circle cx="{x}" cy="102" r="7.5" fill="none" stroke="url(#metal)" stroke-width="3.500"/>'
            f'<rect x="{x - 7}" y="102" width="14" height="25" rx="4" fill="url(#metal)"/>')


def front():
    x, inner = MIDDLE - CARD_W / 2, CARD_W - 26
    return (f'<g class="front"><rect x="{x}" y="{TOP}" width="{CARD_W}" height="{CARD_H}" rx="16" fill="#fff"/>'
            f'<rect x="{MIDDLE - 24}" y="{TOP + 10}" width="48" height="9" rx="4.500" fill="@green@"/>'
            f'<clipPath id="photo"><rect x="{x + 13}" y="{TOP + 32}" width="{inner}" height="215" rx="10"/></clipPath>'
            f'<rect x="{x + 13}" y="{TOP + 32}" width="{inner}" height="215" rx="10" fill="#005a37"/>'
            f'<image href="{picture("portrait.webp")}" x="{x + 13}" y="{TOP + 32}" width="{inner}" height="{inner * 1.25}" clip-path="url(#photo)"/>'
            + title(x + 15, TOP + 275, NAME, 22, "#000") + text(x + 15, TOP + 294, ROLE, 12, "#3c4a43", 500) + "</g>")


def back():
    x, chip, gap = MIDDLE - CARD_W / 2, 53, 7
    out = (f'<g class="back"><rect x="{x}" y="{TOP}" width="{CARD_W}" height="{CARD_H}" rx="16" fill="#000"/>'
           f'<rect x="{x + .5}" y="{TOP + .5}" width="{CARD_W - 1}" height="{CARD_H - 1}" rx="15.500" fill="none" stroke="#fff" stroke-opacity=".2"/>'
           f'<rect x="{MIDDLE - 24}" y="{TOP + 10}" width="48" height="9" rx="4.500" fill="@green@"/>')
    out += round_photo(MIDDLE - 28, TOP + 36, 56, "round") + title(MIDDLE, TOP + 118, "What I use most", 19, "#fff", "middle")
    left = MIDDLE - (3 * chip + 2 * gap) / 2
    for index, name in enumerate(MOST):
        cx, cy = left + index % 3 * (chip + gap), TOP + 133 + index // 3 * 41
        out += (f'<rect x="{cx}" y="{cy}" width="{chip}" height="34" rx="9" fill="#fff"/>'
                f'<g transform="translate({cx + chip / 2 - 9.5} {cy + 7.5}) scale(.79)">{shape(name)}</g>')
    return out + text(MIDDLE, TOP + 280, NAME, 13, "#fff", 600, "middle") + text(MIDDLE, TOP + 296, ROLE, 11, "#adb5b1", 400, "middle") + "</g>"


def header():
    """My badge hangs between the two words, as on the portfolio."""
    edge, near = 34, 20
    room = MIDDLE - CARD_W / 2 - near - edge
    size = min(room / title_width(word, 1) for word, _ in (LEFT, RIGHT))
    start = MIDDLE + CARD_W / 2 + near
    out = (f'<clipPath id="card"><rect width="{WIDTH}" height="{HEIGHT}" rx="26"/></clipPath>'
           '<linearGradient id="metal"><stop offset="0" stop-color="#e8ecea"/><stop offset=".45" stop-color="#a3aaa7"/><stop offset="1" stop-color="#f4f6f5"/></linearGradient>'
           '<filter id="shadow" x="-30%" y="-20%" width="160%" height="150%"><feDropShadow dx="0" dy="14" stdDeviation="14" flood-color="#000" flood-opacity=".32"/></filter>'
           f'<g clip-path="url(#card)"><rect width="{WIDTH}" height="{HEIGHT}" fill="@green@"/>'
           + dots("ground", WIDTH, HEIGHT, [(MIDDLE, HEIGHT + 20, 470, 250)]))
    for (word, about), x, name in ((LEFT, edge, "from-left"), (RIGHT, start, "from-right")):
        out += f'<g class="{name}">{title(x - size * .04, 254, word, round(size, 1), WHITE)}</g>'
        out += f'<g class="in" style="animation-delay:.5s">{lines(x, 292, about, 19, WHITE, 1.35)}</g>'
    out += f'<g class="badge">{strap()}<g filter="url(#shadow)">{back()}{front()}</g>{clasp()}</g></g>'
    out += f'<rect x=".5" y=".5" width="{WIDTH - 1}" height="{HEIGHT - 1}" rx="25.5" fill="none" stroke="@edge@"/>'
    return document(HEIGHT, f"{NAME}, software engineer", f"A badge with my photo: {NAME}, {ROLE.lower()}. {' '.join(LEFT[1])} {' '.join(RIGHT[1])}", BADGE + out)


def highlight(line):
    pattern = "|".join(f"({rule})" for _, rule in COLORS)
    out, end = "", 0
    for found in re.finditer(pattern, line):
        out += escape(line[end:found.start()], quote=False)
        out += f'<tspan fill="{COLORS[found.lastindex - 1][0]}">{escape(found[0], quote=False)}</tspan>'
        end = found.end()
    return out + escape(line[end:], quote=False)


def server():
    h, x, w = 268, 372, WIDTH - 372 - 14
    out = """<style>
.code { font-family: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace; font-size: 12.5px; fill: #e6f4ed; white-space: pre; }
.caret { opacity: 0; }
@media (prefers-reduced-motion: no-preference) {
  .line { animation: line .35s ease-out backwards; } .caret { animation: caret 1.1s 1.6s steps(1) infinite; }
  .ping { transform-box: fill-box; transform-origin: center; animation: ping 2s ease-out infinite; }
}
@keyframes line { from { opacity: 0; transform: translateX(-8px); } }
@keyframes caret { 0% { opacity: 1; } 50% { opacity: 0; } }
@keyframes ping { from { opacity: .7; } to { opacity: 0; transform: scale(2.6); } }
</style>"""
    out += (f'<clipPath id="card"><rect width="{WIDTH}" height="{h}" rx="26"/></clipPath><g clip-path="url(#card)"><rect width="{WIDTH}" height="{h}" fill="@deep@"/>'
            + dots("ground", WIDTH, h, [(130, h + 30, 420, 200)], "#009a5f") + f'<rect x="{x}" y="14" width="{w}" height="{h - 28}" rx="16" fill="#000" fill-opacity=".5"/></g>')
    out += logo("NestJS", 32, 34, 50, coin="#ffffff")
    out += "".join(title(31, 126 + i * 36, line, 34, WHITE) for i, line in enumerate(["This profile,", "as a small server"]))
    out += (f'<circle class="ping" cx="38" cy="222" r="5" fill="#6ee2b0"/><circle cx="38" cy="222" r="5" fill="#6ee2b0"/>'
            + text(54, 227.5, "Listening on port 1337", 16, WHITE, 500))
    rows = CODE.split("\n")
    out += text(x + 22, 43, "main.ts", 13, "#adb5b1", 500)
    for index, line in enumerate(rows):
        caret = '<tspan class="caret">▏</tspan>' if index == len(rows) - 1 else ""
        out += (f'<text class="code line" style="animation-delay:{0.15 + index * 0.12:.2f}s" x="{x + 22}" y="{72 + index * 21}" '
                f'xml:space="preserve">{highlight(line)}{caret}</text>')
    return document(h, "This profile as a small server", f"A NestJS server in TypeScript that answers with {NAME}, 1337 of the 42 Network, and 1,000+ solved. It listens on port 1337.", out)


def link(name, label):
    h = 46
    w = round(8 + 30 + 9 + text_width(label, 16, 600) + 18)
    body = (f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="22.500" fill="@panel@" stroke="@line@"/>'
            f'<circle cx="23" cy="23" r="15" fill="@coin@"/><g transform="translate(14 14) scale(.75)">{shape(name)}</g>'
            + text(47, 28.7, label, 16, TEXT, 600))
    return document(h, label, f"Opens my profile on {label}.", body, w, (4, 4))


if __name__ == "__main__":
    save("header", header())
    save("server", server())
    for file, name, label in LINKS:
        save(f"link-{file}", link(name, label))
