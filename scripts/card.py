"""Shared by every card: colors for both themes, logos, animation and basic shapes.

Drawings use color names such as @text@. `save` fills them in twice, once per theme, so each
card becomes assets/<name>.svg (dark) and assets/<name>-light.svg. The README picks the right
one with <picture>. GitHub runs no JavaScript inside images, so all motion is plain CSS.
"""
import datetime as dt
import functools
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from html import escape
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
WIDTH, MARGIN, GAP = 860, 24, 16

# name: (dark, light)
THEME = {
    "page": ("#1a1a1a", "#f6f7f9"), "panel": ("#282828", "#ffffff"), "track": ("#3a3a3a", "#ebecef"),
    "line": ("#333333", "#dfe1e6"), "stripe": ("#333333", "#f4f5f7"),
    "text": ("#f5f5f5", "#1f2328"), "soft": ("#bfbfbf", "#4d5561"), "muted": ("#9a9a9a", "#69717d"),
    "accent": ("#ffa116", "#ef8e00"), "accent-text": ("#ffa116", "#b25f00"), "yellow": ("#f2bb13", "#e0a800"),
    "green": ("#2cbb5d", "#1a8a3f"),
    "easy": ("#1cbaba", "#0b8a8a"), "medium": ("#ffb700", "#b27700"), "hard": ("#f8615c", "#d5332e"),
    "heat0": ("#3a3a3a", "#ebecef"), "heat1": ("#0e5a2c", "#b5e6bd"), "heat2": ("#16893f", "#6fcb80"),
    "heat3": ("#2cbb5d", "#2f9e4f"), "heat4": ("#7fe19b", "#176b33"),
    "editor": ("#1e1e1e", "#ffffff"), "bar": ("#282828", "#f1f2f5"), "code": ("#d4d4d4", "#24292f"),
    "keyword": ("#569cd6", "#0000ff"), "call": ("#dcdcaa", "#795e26"), "type": ("#4ec9b0", "#267f99"),
    "string": ("#ce9178", "#a31515"), "number": ("#858585", "#7a828e"),
}
BACKGROUND, PANEL, TRACK, BORDER, STRIPE = "@page@", "@panel@", "@track@", "@line@", "@stripe@"
TEXT, SOFT, MUTED, ACCENT, GREEN = "@text@", "@soft@", "@muted@", "@accent@", "@green@"

# name: (icon on simpleicons.org or in DRAWN, tile color, logo color)
# A tile color of None means the logo is itself a square in the second color, on the third.
LOGOS = {
    "LeetCode": ("leetcode", "#2b2b2b", "#ffa116"), "CodinGame": ("codingame", "#f2bb13", "#1f1f1f"),
    "TypeScript": ("typescript", None, "#3178c6", "#ffffff"), "JavaScript": ("javascript", None, "#f7df1e", "#1f1f1f"),
    "Java": ("openjdk", "#e76f00", "#ffffff"), "Go": ("go", "#00a7d0", "#ffffff"), "Rust": ("rust", "#c4501b", "#ffffff"),
    "Python": ("python", "#3572a5", "#ffd43b"), "C": ("c", "#5c6bc0", "#ffffff"), "C++": ("cplusplus", "#00599c", "#ffffff"),
    "Swift": ("swift", None, "#f05138", "#ffffff"), "Bash": ("gnubash", "#293138", "#6fdc6a"),
    "HTML5": ("html5", "#e34f26", "#ffffff"), "CSS3": ("css", None, "#663399", "#ffffff"), "Ruby": ("ruby", "#cc342d", "#ffffff"),
    "React": ("react", "#20232a", "#61dafb"), "Next.js": ("nextdotjs", "#111111", "#ffffff"), "Redux": ("redux", "#764abc", "#ffffff"),
    "React Query": ("reactquery", "#ff4154", "#ffffff"), "React Hook Form": ("reacthookform", "#ec5990", "#ffffff"),
    "React Router": ("reactrouter", "#20232a", "#f44250"), "Tailwind CSS": ("tailwindcss", "#0b1f33", "#38bdf8"),
    "shadcn/ui": ("shadcnui", "#111111", "#ffffff"), "daisyUI": ("daisyui", "#ffc63a", "#1f1f1f"), "Sass": ("sass", "#cc6699", "#ffffff"),
    "Chart.js": ("chartdotjs", "#ff6384", "#ffffff"), "NestJS": ("nestjs", "#e0234e", "#ffffff"), "Node.js": ("nodedotjs", "#3c873a", "#ffffff"),
    "Spring Boot": ("springboot", "#6db33f", "#ffffff"), "Gin": ("gin", "#0083c1", "#ffffff"), "Axum": ("rust", "#2b2b2b", "#ffa116"),
    "FastAPI": ("fastapi", "#009688", "#ffffff"), "GraphQL": ("graphql", "#e10098", "#ffffff"), "gRPC": ("grpc", "#244c5a", "#5fe0d0"),
    "REST": ("rest", "#475569", "#ffffff"), "Socket.io": ("socketdotio", "#111111", "#ffffff"), "JWT": ("jsonwebtokens", "#111111", "#ffffff"),
    "Apache Kafka": ("apachekafka", "#231f20", "#ffffff"), "RabbitMQ": ("rabbitmq", "#ff6600", "#ffffff"),
    "Microservices": ("microservices", "#5b5bd6", "#ffffff"), "PostgreSQL": ("postgresql", "#336791", "#ffffff"),
    "Three.js": ("threedotjs", "#111111", "#ffffff"), "TypeORM": ("typeorm", "#fe0803", "#ffffff"), "Hibernate": ("hibernate", "#59666c", "#bcae79"),
    "SeaORM": ("seaorm", "#0b3b5c", "#7fd1f0"), "Jenkins": ("jenkins", "#d24939", "#ffffff"), "SonarQube": ("sonarqube", "#126ed3", "#ffffff"),
    "Jaeger": ("jaeger", "#3f8c9b", "#ffffff"),
    "MariaDB": ("mariadb", "#1f5f75", "#ffffff"), "Prisma": ("prisma", "#2d3748", "#ffffff"), "Docker": ("docker", "#2496ed", "#ffffff"),
    "Docker Compose": ("docker", "#1d4fd7", "#ffffff"), "Kubernetes": ("kubernetes", "#326ce5", "#ffffff"), "Nginx": ("nginx", "#009639", "#ffffff"),
    "Git": ("git", "#f05033", "#ffffff"), "GitHub": ("github", "#24292f", "#ffffff"), "npm": ("npm", None, "#cb3837", "#ffffff"),
}
# Stroked shapes for things without a logo on simpleicons.org.
DRAWN = {
    "grpc": "M2 8h17m-5-5 5 5-5 5M22 16H5m5-5-5 5 5 5",
    "rest": "M8 3H6a2 2 0 0 0-2 2v4a3 3 0 0 1-2 3 3 3 0 0 1 2 3v4a2 2 0 0 0 2 2h2M16 3h2a2 2 0 0 1 2 2v4a3 3 0 0 0 2 3 3 3 0 0 0-2 3v4a2 2 0 0 1-2 2h-2M9 12h.01M15 12h.01",
    "seaorm": "M2 8c3.300-3 6.700-3 10 0s6.700 3 10 0M2 13c3.300-3 6.700-3 10 0s6.700 3 10 0M2 18c3.300-3 6.700-3 10 0s6.700 3 10 0",
    "microservices": "M9 2h6v6H9zM2 16h6v6H2zM16 16h6v6h-6zM12 8v4M5 16v-4h14v4",
}
MOTION = {"react": "spin", "kubernetes": "spin", "rust": "spin", "docker": "bob"}
TILE = 48

DEFS = """<defs>
<linearGradient id="gloss" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".22"/><stop offset=".5" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".22"/></linearGradient>
<linearGradient id="shine"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".55"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<clipPath id="tile"><rect width="48" height="48" rx="12"/></clipPath>
</defs>"""
STYLE = """text { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif; }
.shine { opacity: 0; }
.spin, .bob, .pop, .grow { transform-box: fill-box; transform-origin: center; }
@media (prefers-reduced-motion: no-preference) {
  .in { animation: in .5s ease-out backwards; }
  .grow { transform-origin: left; animation: grow .9s .3s cubic-bezier(.2,.7,.2,1) backwards; }
  .pop { animation: pop .55s cubic-bezier(.3,1.6,.5,1) backwards; }
  .draw { stroke-dasharray: 1; animation: draw 2s .4s ease-in-out backwards; }
  .late { animation: in .6s 2s ease-out backwards; }
  .shine { opacity: 1; animation: shine 9s ease-in-out infinite backwards; }
  .spin { animation: spin 14s linear infinite; }
  .bob { animation: bob 3s ease-in-out infinite alternate; }
}
@keyframes in { from { opacity: 0; transform: translateY(8px); } }
@keyframes grow { from { transform: scaleX(0); } }
@keyframes pop { from { opacity: 0; transform: scale(.4); } }
@keyframes draw { from { stroke-dashoffset: 1; } to { stroke-dashoffset: 0; } }
@keyframes shine { from { transform: translateX(-50px); } 12%, to { transform: translateX(90px); } }
@keyframes spin { to { transform: rotate(360deg); } }
@keyframes bob { from { transform: translateY(-1.5px); } to { transform: translateY(1.5px); } }"""


# ------------------------------------------------------------------ output
def save(name, drawing):
    for index, suffix in enumerate(("", "-light")):
        svg = re.sub(f"@({'|'.join(THEME)})@", lambda found: THEME[found[1]][index], drawing)
        (ASSETS / f"{name}{suffix}.svg").write_text(svg, encoding="utf-8")
    print(f"wrote assets/{name}.svg and assets/{name}-light.svg")


def document(height, title, about, body, width=WIDTH):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="t d">
<title id="t">{escape(title)}</title>
<desc id="d">{escape(about)}</desc>
<style>
{STYLE}
</style>
{DEFS}
<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="16" fill="{BACKGROUND}" stroke="{BORDER}"/>
{body}
</svg>
"""


def stagger(parts):
    return "".join(f'<g class="in" style="animation-delay:{i * 70}ms">{part}</g>' for i, part in enumerate(parts))


def frame(site, user, rank, bottom, parts, today, about):
    """A profile card: logo, site, user and global rank on top, the date below."""
    height = bottom + 42
    updated = dt.datetime.fromtimestamp(today, dt.timezone.utc).strftime("%b %-d, %Y")
    if site == "CodinGame":  # its logo is the name itself
        brand, left = wordmark(site, MARGIN, 24, 186, 40), MARGIN + 186
    else:
        brand = logo(site, MARGIN, 24, 38) + text(MARGIN + 50, 52, site, 26, TEXT, 700)
        left = MARGIN + 50 + text_width(site, 26)
    return document(height, f"{site} profile of {user}", f"{about} Updated {updated}.", "\n".join([
        brand,
        text(left + 14, 52, "@" + user, 16, MUTED),
        text(WIDTH - MARGIN, 40, f"#{rank:,}", 20, TEXT, 700, "end"),
        text(WIDTH - MARGIN, 58, "Global rank", 12, MUTED, anchor="end"),
        stagger(parts),
        text(WIDTH - MARGIN, height - 15, f"Updated {updated}", 11, MUTED, anchor="end"),
    ]))


# ------------------------------------------------------------------ logos
@functools.lru_cache(None)
def icon_path(icon):
    if icon in DRAWN:
        return DRAWN[icon]
    try:
        with urllib.request.urlopen(f"https://cdn.jsdelivr.net/npm/simple-icons/icons/{icon}.svg", timeout=30) as answer:
            return re.search(r'<path d="([^"]+)"', answer.read().decode())[1]
    except Exception as error:
        sys.exit(f"Could not get the {icon} logo: {error}. The previous card is kept.")


def load_logos(names):
    """Fetches all the logos a card needs at the same time."""
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(icon_path, sorted({LOGOS[name][0] for name in names if name in LOGOS})))


def logo(name, x, y, size=TILE, delay=0):
    """An app-style tile. Names missing from LOGOS get a tile with their first letters."""
    icon, tile, ink, *back = LOGOS.get(name, (None, "#5c6470", "#ffffff"))
    if not icon:
        mark = text(24, 31, name[:2], 20, ink, 700, "middle")
    elif back:  # the logo fills the tile
        tile, mark = back[0], f'<path transform="scale(2)" fill="{ink}" d="{icon_path(icon)}"/>'
    else:
        paint = (f'fill="none" stroke="{ink}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"'
                 if icon in DRAWN else f'fill="{ink}"')
        motion = f' class="{MOTION[icon]}"' if icon in MOTION else ""
        mark = f'<g transform="translate(10 10) scale(1.1667)"><path{motion} {paint} d="{icon_path(icon)}"/></g>'
    return (f'<g transform="translate({x:.1f} {y:.1f}) scale({size / TILE:.4g})">'
            f'<g class="pop" style="animation-delay:{delay}ms"><g clip-path="url(#tile)">'
            f'<rect width="48" height="48" fill="{tile}"/>{mark}<rect width="48" height="48" fill="url(#gloss)"/>'
            f'<g transform="skewX(-18)"><rect class="shine" style="animation-delay:{delay + 1200}ms" width="26" height="48" fill="url(#shine)"/></g></g>'
            f'<rect x=".5" y=".5" width="47" height="47" rx="11.5" fill="none" stroke="#8b8b8b" stroke-opacity=".45"/></g></g>')


def wordmark(name, x, y, w, h):
    """A wide tile for a logo that is a line of lettering, centered in its 24 by 24 box."""
    icon, tile, ink = LOGOS[name]
    scale = (w - 24) / 24
    return (f'<g class="pop"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{tile}"/>'
            f'<path transform="translate({x + 12} {y + h / 2 - 12 * scale:.2f}) scale({scale:.4g})" fill="{ink}" d="{icon_path(icon)}"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="url(#gloss)"/></g>')


def split_label(name, limit):
    """One line, or two split at the space that balances them best."""
    words = name.split()
    if text_width(name, 12) <= limit or len(words) < 2:
        return [name]
    splits = [(" ".join(words[:i]), " ".join(words[i:])) for i in range(1, len(words))]
    return list(min(splits, key=lambda pair: max(text_width(line, 12) for line in pair)))


def logo_grid(x, y, w, columns, items, row, delay=0):
    """Logos with their names below. `items` are (name, note) pairs; the note may be None."""
    out, pitch = "", (w - 20) / columns
    for index, (name, note) in enumerate(items):
        column, line = index % columns, index // columns
        cx, top = x + 10 + pitch * (column + 0.5), y + line * row
        out += logo(name, cx - TILE / 2, top, delay=round(delay + (cx + 1.5 * top) * 0.6))
        lines = split_label(name, pitch - 6)
        for i, value in enumerate(lines):
            out += text(cx, top + TILE + 17 + i * 14, value, 12, TEXT, 500, "middle")
        if note:
            out += text(cx, top + TILE + 17 + len(lines) * 15, note, 11, MUTED, anchor="middle")
    return out


# ------------------------------------------------------------------ shapes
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


def tiles(x, y, w, h, items):
    width = (w - GAP * (len(items) - 1)) / len(items)
    out = ""
    for index, (value, label) in enumerate(items):
        left = x + index * (width + GAP)
        out += f'<rect x="{left:.1f}" y="{y}" width="{width:.1f}" height="{h}" rx="12" fill="{PANEL}" stroke="{BORDER}"/>'
        out += text(left + 16, y + 33, value, 22, TEXT, 700)
        out += text(left + 16, y + 53, label, 12, MUTED)
    return out
