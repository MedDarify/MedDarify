"""Shared by every card: colors for both themes, typeface, logos, animation and basic shapes.

The look is the one of my portfolio: a card starts on green, #007a4b, and goes on as white paper.
In dark mode it is black, with nearly black paper. Logos always have their own colors.

Drawings use color names such as @text@. `save` fills them in twice, once per theme, so each
card becomes assets/<name>.svg (dark) and assets/<name>-light.svg. The README picks the right
one with <picture>. GitHub runs no JavaScript inside images, so all motion is plain CSS.
"""
import base64
import datetime as dt
import functools
import json
import re
from html import escape
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
LOGOS = json.loads((Path(__file__).resolve().parent / "logos.json").read_text(encoding="utf-8"))
WIDTHS = json.loads((ASSETS / "fonts" / "widths.json").read_text(encoding="utf-8"))
WIDTH, MARGIN, GAP = 860, 24, 14
BAND, TIGHT = 104, -0.04

# name: (dark, light)
THEME = {
    "green": ("#000000", "#007a4b"), "glow": ("#007a4b", "#13a76d"), "on-green": ("#ffffff", "#ffffff"),
    "on-green-soft": ("#adb5b1", "#d5ebe0"), "edge": ("#29302d", "#007a4b"),
    "paper": ("#0e1110", "#f2f6f4"), "panel": ("#171c1a", "#ffffff"), "line": ("#29302d", "#dfe8e3"),
    "track": ("#29302d", "#e8f0ec"), "stripe": ("#1f2523", "#f2f6f4"), "coin": ("#ffffff", "#f0f5f2"),
    "text": ("#ffffff", "#000000"), "soft": ("#c3cac6", "#3c4a43"), "muted": ("#98a19d", "#5a6a62"),
    "accent": ("#2ba574", "#007a4b"),
    "easy": ("#1cbaba", "#0b8a8a"), "medium": ("#ffb700", "#a86f00"), "hard": ("#f8615c", "#d5332e"),
    "heat0": ("#262d2a", "#e8f0ec"), "heat1": ("#0e5a3b", "#a5d6bf"), "heat2": ("#12865a", "#4fa87e"),
    "heat3": ("#3fbd8a", "#007a4b"), "heat4": ("#a9ecd0", "#003d25"),
    "deep": ("#05120c", "#00331f"), "strap": ("#007a4b", "#000000"),
}
PANEL, TRACK, BORDER, STRIPE = "@panel@", "@track@", "@line@", "@stripe@"
TEXT, SOFT, MUTED, ACCENT, GREEN = "@text@", "@soft@", "@muted@", "@accent@", "@accent@"
WHITE, ON_GREEN_SOFT = "@on-green@", "@on-green-soft@"

MOTION = {"React": "spin", "Kubernetes": "spin", "Docker": "bob", "Docker Compose": "bob"}
COIN = 48


def font(name):
    return base64.b64encode((ASSETS / "fonts" / f"{name}.woff2").read_bytes()).decode()


STYLE = """@font-face { font-family: "Card"; font-weight: 400 700; src: url(data:font/woff2;base64,%s) format("woff2"); }
@font-face { font-family: "Card Title"; font-weight: 600; src: url(data:font/woff2;base64,%s) format("woff2"); }
text { font-family: "Card", -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; }
.title { font-family: "Card Title", "Card", -apple-system, "Segoe UI", sans-serif; font-weight: 600; letter-spacing: %sem; }
.spin, .bob, .pop, .grow { transform-box: fill-box; transform-origin: center; }
@media (prefers-reduced-motion: no-preference) {
  .in { animation: in .6s cubic-bezier(.2,.8,.2,1) backwards; }
  .grow { transform-origin: left; animation: grow 1s .3s cubic-bezier(.2,.7,.2,1) backwards; }
  .pop { animation: pop .55s cubic-bezier(.3,1.5,.5,1) backwards; }
  .draw { stroke-dasharray: 1; animation: draw 2s .4s ease-in-out backwards; }
  .late { animation: in .6s 2s ease-out backwards; }
  .spin { animation: spin 14s linear infinite; }
  .bob { animation: bob 3s ease-in-out infinite alternate; }
}
@keyframes in { from { opacity: 0; transform: translateY(12px); } }
@keyframes grow { from { transform: scaleX(0); } }
@keyframes pop { from { opacity: 0; transform: scale(.4); } }
@keyframes draw { from { stroke-dashoffset: 1; } to { stroke-dashoffset: 0; } }
@keyframes spin { to { transform: rotate(360deg); } }
@keyframes bob { from { transform: translateY(-1.5px); } to { transform: translateY(1.5px); } }""" % (font("card-text"), font("card-title"), TIGHT)


# ------------------------------------------------------------------ output
def save(name, drawing):
    for index, suffix in enumerate(("", "-light")):
        svg = re.sub(f"@({'|'.join(THEME)})@", lambda found: THEME[found[1]][index], drawing)
        (ASSETS / f"{name}{suffix}.svg").write_text(svg, encoding="utf-8")
    print(f"wrote assets/{name}.svg and assets/{name}-light.svg")


def document(height, title, about, body, width=WIDTH, space=(0, 0)):
    """The picture. `space` is empty room at the sides and above and below: GitHub removes styles from
    the README, so the space between two pictures has to be part of the drawing."""
    x, y = space
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width + 2 * x}" height="{height + 2 * y}" viewBox="{-x} {-y} {width + 2 * x} {height + 2 * y}" role="img" aria-labelledby="t d">
<title id="t">{escape(title)}</title>
<desc id="d">{escape(about)}</desc>
<style>
{STYLE}
</style>
{body}
</svg>
"""


def stagger(parts, start=0):
    return "".join(f'<g class="in" style="animation-delay:{start + i * 70}ms">{part}</g>' for i, part in enumerate(parts))


def dots(name, w, h, glows, color="@glow@"):
    """Small dots that only show where light falls on them. `glows` are (x, y, radius x, radius y)."""
    lights = "".join(f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="url(#{name}-light)"/>' for x, y, rx, ry in glows)
    return (f'<defs><radialGradient id="{name}-light"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
            f'<pattern id="{name}-dots" width="11" height="11" patternUnits="userSpaceOnUse"><circle cx="5.5" cy="5.5" r="1" fill="#fff" fill-opacity=".5"/></pattern>'
            f'<mask id="{name}-mask">{lights}</mask></defs>'
            f'<g mask="url(#{name}-mask)"><rect width="{w}" height="{h}" fill="{color}" fill-opacity=".75"/><rect width="{w}" height="{h}" fill="url(#{name}-dots)"/></g>')


def sheet(height, body, width=WIDTH, band=BAND, glows=None):
    """Starts on green and goes on as paper."""
    glows = glows or [(width, band, 330, 190), (width * .35, -30, 260, 90)]
    return (f'<clipPath id="card"><rect width="{width}" height="{height}" rx="26"/></clipPath><g clip-path="url(#card)">'
            f'<rect width="{width}" height="{height}" fill="@green@"/>{dots("band", width, band + 40, glows)}'
            f'<rect y="{band}" width="{width}" height="{height - band + 40}" rx="26" fill="@paper@"/></g>'
            f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="25.5" fill="none" stroke="@edge@"/>{body}')


def frame(site, user, rank, bottom, parts, today, about):
    """A profile card: logo, site, user and global rank on green, the date below."""
    height = bottom + 44
    updated = dt.datetime.fromtimestamp(today, dt.timezone.utc).strftime("%b %-d, %Y")
    return document(height, f"{site} profile of {user}", f"{about} Updated {updated}.", sheet(height, "\n".join([
        logo(site, MARGIN, 25, 54, coin="#ffffff"),
        title(MARGIN + 70, 63, site, 32, WHITE),
        text(MARGIN + 70 + title_width(site, 32) + 14, 62, "@" + user, 17, ON_GREEN_SOFT),
        title(WIDTH - MARGIN - 4, 54, f"#{rank:,}", 28, WHITE, "end"),
        text(WIDTH - MARGIN - 4, 76, "Global rank", 13, ON_GREEN_SOFT, anchor="end"),
        stagger(parts),
        text(WIDTH - MARGIN - 4, height - 17, f"Updated {updated}", 12, MUTED, anchor="end"),
    ])))


# ------------------------------------------------------------------ logos
def shape(name):
    """The logo itself, 24 by 24, in its own colors. The ones without a color are black."""
    found = LOGOS[name]
    color = found["c"] or "#000000"
    if "line" in found:
        return f'<path d="{found["line"]}" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'
    bold = f' stroke="{color}" stroke-width="{found["bold"]}"' if found.get("bold") else ""
    return (f'<path d="{found["d"]}" fill="{color}"{bold}/>' + "".join(f'<path d="{o["d"]}" fill="{o["c"]}"/>' for o in found.get("over", [])))


def logo(name, x, y, size=COIN, delay=0, coin="@coin@"):
    """A logo on a round coin. A name that is not in logos.json gets a coin with its first letters."""
    if name in LOGOS:
        motion = f' class="{MOTION[name]}"' if name in MOTION else ""
        mark = f'<g transform="translate(11.5 11.5) scale(1.0417)"><g{motion}>{shape(name)}</g></g>'
    else:
        mark = text(24, 30, name[:2], 17, "#000000", 600, "middle")
    return (f'<g transform="translate({x:.1f} {y:.1f}) scale({size / COIN:.4g})"><g class="pop" style="animation-delay:{delay}ms">'
            f'<circle cx="24" cy="24" r="24" fill="{coin}"/>{mark}</g></g>')


def split_label(name, limit):
    """One line, or two split at the space that balances them best."""
    words = name.split()
    if text_width(name, 13) <= limit or len(words) < 2:
        return [name]
    splits = [(" ".join(words[:i]), " ".join(words[i:])) for i in range(1, len(words))]
    return list(min(splits, key=lambda pair: max(text_width(line, 13) for line in pair)))


def logo_grid(x, y, w, columns, items, row, delay=0):
    """Logos with their names below. `items` are (name, note) pairs; the note may be None."""
    out, pitch = "", (w - 20) / columns
    for index, (name, note) in enumerate(items):
        column, line = index % columns, index // columns
        cx, top = x + 10 + pitch * (column + 0.5), y + line * row
        out += logo(name, cx - COIN / 2, top, delay=round(delay + (cx + 1.5 * top) * 0.5))
        lines = split_label(name, pitch - 4)
        for i, value in enumerate(lines):
            out += text(cx, top + COIN + 18 + i * 15, value, 13, TEXT, 500, "middle")
        if note:
            out += text(cx, top + COIN + 18 + len(lines) * 15, note, 12, MUTED, anchor="middle")
    return out


# ------------------------------------------------------------------ shapes
def width_in(table, value):
    return sum(WIDTHS[table].get(char, 0.6) for char in value)


def text_width(value, size, weight=500):
    nearest = min((400, 500, 600, 700), key=lambda known: abs(known - weight))
    return width_in(str(nearest), str(value)) * size


def title_width(value, size):
    return (width_in("wide", value) + TIGHT * len(value)) * size


def shorten(value, size, limit):
    if text_width(value, size) <= limit:
        return value
    while value and text_width(value + "…", size) > limit:
        value = value[:-1]
    return value.rstrip() + "…"


def wrap(value, size, limit, width=text_width):
    """The words on as many lines as they need."""
    out = [""]
    for word in value.split():
        longer = f"{out[-1]} {word}".strip()
        if out[-1] and width(longer, size) > limit:
            out.append(word)
        else:
            out[-1] = longer
    return out


def text(x, y, value, size=13, color=TEXT, weight=400, anchor="start"):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}" '
            f'font-weight="{weight}" text-anchor="{anchor}">{escape(str(value))}</text>')


def title(x, y, value, size, color=TEXT, anchor="start"):
    return f'<text class="title" x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}" text-anchor="{anchor}">{escape(str(value))}</text>'


def panel(x, y, w, h, name=None, note=None):
    out = f'<rect x="{x + .5}" y="{y + .5}" width="{w - 1}" height="{h - 1}" rx="16" fill="{PANEL}" stroke="{BORDER}"/>'
    if name:
        out += text(x + 20, y + 30, name, 15, TEXT, 600)
    if note:
        out += text(x + w - 20, y + 30, note, 13, MUTED, anchor="end")
    return out


def bar(x, y, w, share, color, height=8):
    filled = max(height, w * min(1, share)) if share > 0 else 0
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{height}" rx="{height / 2}" fill="{TRACK}"/>'
            f'<rect class="grow" x="{x}" y="{y}" width="{filled:.1f}" height="{height}" rx="{height / 2}" fill="{color}"/>')


def chips(x, y, width, items, rows):
    """Wrapped pills. `items` are (name, value) pairs; returns the drawing and how many fitted."""
    out, cx, row = "", x, 0
    for index, (name, value) in enumerate(items):
        value = "" if value is None else str(value)
        inner = text_width(name, 13) + (text_width(value, 13) + 7 if value else 0)
        w = inner + 22
        if cx + w > x + width:
            row, cx = row + 1, x
            if row == rows:
                return out, index
        cy = y + row * 31
        out += f'<rect x="{cx:.1f}" y="{cy}" width="{w:.1f}" height="25" rx="12.5" fill="{TRACK}"/>'
        out += (f'<text x="{cx + 11:.1f}" y="{cy + 17:.1f}" font-size="13" font-weight="500" fill="{TEXT}">{escape(name)}'
                + (f'<tspan dx="6" font-weight="400" fill="{MUTED}">{escape(value)}</tspan>' if value else "") + "</text>")
        cx += w + 6
    return out, len(items)


def tiles(x, y, w, h, items):
    width = (w - GAP * (len(items) - 1)) / len(items)
    out = ""
    for index, (value, label) in enumerate(items):
        left = x + index * (width + GAP)
        out += f'<rect x="{left + .5:.1f}" y="{y + .5}" width="{width - 1:.1f}" height="{h - 1}" rx="16" fill="{PANEL}" stroke="{BORDER}"/>'
        out += title(left + 18, y + 36, value, 25)
        out += text(left + 18, y + 57, label, 13, MUTED)
    return out


def lines(x, y, values, size, color, step=1.4, weight=400, anchor="start"):
    return "".join(text(x, y + i * size * step, value, size, color, weight, anchor) for i, value in enumerate(values))


@functools.lru_cache(None)
def picture(path, kind="webp"):
    """A file as a data URI: GitHub does not load other pictures from inside an SVG."""
    return f"data:image/{kind};base64," + base64.b64encode((ASSETS / path).read_bytes()).decode()
