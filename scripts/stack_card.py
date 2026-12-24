#!/usr/bin/env python3
"""Draws assets/stack.svg and the matching text list in README.md. Standard library only.

    python3 scripts/stack_card.py

To add or remove a technology, edit STACK and run it again. Each entry is
(name, icon, color): the icon is a name from https://simpleicons.org or one drawn below.
"""
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from html import escape
from pathlib import Path

from leetcode_card import BACKGROUND, BORDER, GAP, MARGIN, SOFT, TEXT, TRACK, WIDTH, panel, text, text_width

ROOT = Path(__file__).resolve().parent.parent
START, END = "<!-- stack:start, written by scripts/stack_card.py -->", "<!-- stack:end -->"
WHITE = "#f5f5f5"

STACK = {
    "Languages": [
        ("TypeScript", "typescript", "#3178c6"), ("JavaScript", "javascript", "#f7df1e"), ("Java", "openjdk", "#f8981d"),
        ("Go", "go", "#00add8"), ("Rust", "rust", "#ffa116"), ("Python", "python", "#4b8bbe"),
        ("C", "c", "#a8b9cc"), ("C++", "cplusplus", "#659ad2"), ("Swift", "swift", "#f54a2a"),
        ("Bash", "gnubash", "#4eaa25"), ("HTML5", "html5", "#e34f26"), ("CSS3", "css", "#8a63d2"),
    ],
    "Frontend": [
        ("React", "react", "#61dafb"), ("Next.js", "nextdotjs", WHITE), ("Redux", "redux", "#8b5fc7"),
        ("React Query", "reactquery", "#ff4154"), ("React Hook Form", "reacthookform", "#ec5990"),
        ("React Router", "reactrouter", "#ca4245"), ("Tailwind CSS", "tailwindcss", "#38b2ac"),
        ("shadcn/ui", "shadcnui", WHITE), ("daisyUI", "daisyui", "#ffc63a"), ("Sass", "sass", "#cc6699"),
        ("Chart.js", "chartdotjs", "#ff6384"),
    ],
    "Backend": [
        ("NestJS", "nestjs", "#e0234e"), ("Node.js", "nodedotjs", "#5fa04e"), ("Spring Boot", "springboot", "#6db33f"),
        ("Gin", "gin", "#008ecf"), ("Axum", "rust", "#ffa116"), ("FastAPI", "fastapi", "#009688"),
        ("GraphQL", "graphql", "#e10098"), ("gRPC", "grpc", "#4db6ac"), ("REST", "rest", SOFT),
        ("Socket.io", "socketdotio", WHITE), ("JWT", "jsonwebtokens", WHITE), ("Apache Kafka", "apachekafka", WHITE),
        ("RabbitMQ", "rabbitmq", "#ff6600"), ("Microservices", "microservices", SOFT),
    ],
    "Data": [
        ("PostgreSQL", "postgresql", "#6c9bd2"), ("MariaDB", "mariadb", "#c0765a"), ("Prisma", "prisma", WHITE),
    ],
    "DevOps": [
        ("Docker", "docker", "#2496ed"), ("Docker Compose", "docker", "#2496ed"), ("Kubernetes", "kubernetes", "#5b8def"),
        ("Nginx", "nginx", "#009639"), ("Git", "git", "#f05033"), ("GitHub", "github", WHITE), ("npm", "npm", "#cb3837"),
    ],
}
# Panels per line, each with its number of columns.
LAYOUT = [[("Languages", 4), ("Frontend", 4)], [("Backend", 7)], [("Data", 3), ("DevOps", 7)]]

# Stroked shapes for things without a logo on simpleicons.org.
DRAWN = {
    "grpc": "M2 8h17m-5-5 5 5-5 5M22 16H5m5-5-5 5 5 5",
    "rest": "M8 3H6a2 2 0 0 0-2 2v4a3 3 0 0 1-2 3 3 3 0 0 1 2 3v4a2 2 0 0 0 2 2h2M16 3h2a2 2 0 0 1 2 2v4a3 3 0 0 0 2 3 3 3 0 0 0-2 3v4a2 2 0 0 1-2 2h-2M9 12h.01M15 12h.01",
    "microservices": "M9 2h6v6H9zM2 16h6v6H2zM16 16h6v6h-6zM12 8v4M5 16v-4h14v4",
}
TILE, ROW = 46, 90


def fetch_icon(name):
    url = f"https://cdn.jsdelivr.net/npm/simple-icons/icons/{name}.svg"
    try:
        with urllib.request.urlopen(url, timeout=30) as answer:
            return name, re.search(r'<path d="([^"]+)"', answer.read().decode()).group(1)
    except Exception as error:
        sys.exit(f"No icon called {name}: {error}. The previous card is kept.")


def label(name, limit):
    """One line, or two split at the space that balances them best."""
    if text_width(name, 12) <= limit or " " not in name:
        return [name]
    words = name.split()
    splits = [(" ".join(words[:i]), " ".join(words[i:])) for i in range(1, len(words))]
    return list(min(splits, key=lambda pair: max(text_width(line, 12) for line in pair)))


def group(x, y, w, h, title, columns, icons):
    out = panel(x, y, w, h, title)
    pitch = (w - 20) / columns
    for index, (name, icon, color) in enumerate(STACK[title]):
        cx, top = x + 10 + pitch * (index % columns + 0.5), y + 42 + ROW * (index // columns)
        out += f'<rect x="{cx - TILE / 2:.1f}" y="{top}" width="{TILE}" height="{TILE}" rx="10" fill="{TRACK}"/>'
        paint = (f'fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"'
                 if icon in DRAWN else f'fill="{color}"')
        out += f'<path transform="translate({cx - 12:.1f} {top + 11})" {paint} d="{DRAWN.get(icon) or icons[icon]}"/>'
        for line, value in enumerate(label(name, pitch - 6)):
            out += text(cx, top + TILE + 16 + line * 14, value, 12, TEXT, anchor="middle")
    return out


def draw(icons):
    parts, y = [], MARGIN
    for line in LAYOUT:
        room = WIDTH - 2 * MARGIN - GAP * (len(line) - 1)
        pitch = (room - 20 * len(line)) / sum(columns for _, columns in line)
        h = 46 + ROW * max(-(-len(STACK[title]) // columns) for title, columns in line)
        x = MARGIN
        for title, columns in line:
            w = pitch * columns + 20
            parts.append(group(round(x, 1), y, round(w, 1), h, title, columns, icons))
            x += w + GAP
        y += h + GAP
    height = y - GAP + MARGIN
    body = "".join(f'<g class="in" style="animation-delay:{i * 70}ms">{part}</g>' for i, part in enumerate(parts))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" viewBox="0 0 {WIDTH} {height}" role="img" aria-labelledby="t d">
<title id="t">Tech stack</title>
<desc id="d">{escape("; ".join(f"{title}: {', '.join(names(title))}" for title in STACK))}</desc>
<style>
text {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif; }}
@media (prefers-reduced-motion: no-preference) {{ .in {{ animation: in .5s ease-out backwards; }} }}
@keyframes in {{ from {{ opacity: 0; transform: translateY(8px); }} }}
</style>
<rect x=".5" y=".5" width="{WIDTH - 1}" height="{height - 1}" rx="16" fill="{BACKGROUND}" stroke="{BORDER}"/>
{body}
</svg>
"""


def names(title):
    return [name for name, _, _ in STACK[title]]


def readme_block():
    rows = "\n".join(f"- **{title}:** {', '.join(names(title))}" for title in STACK)
    return f"""{START}
<p align="center">
  <img src="assets/stack.svg" width="100%" alt="Tech stack by area: {', '.join(STACK).lower().replace('devops', 'DevOps')}. The full list is below." />
</p>

<details>
<summary>Tech stack as text</summary>

{rows}

</details>
{END}"""


def main():
    readme = ROOT / "README.md"
    content = readme.read_text(encoding="utf-8")
    if START not in content or END not in content:
        sys.exit(f"README.md needs the lines {START} and {END} around the tech stack.")
    wanted = {icon for rows in STACK.values() for _, icon, _ in rows if icon not in DRAWN}
    with ThreadPoolExecutor(8) as pool:
        icons = dict(pool.map(fetch_icon, sorted(wanted)))
    (ROOT / "assets" / "stack.svg").write_text(draw(icons), encoding="utf-8")
    before, rest = content.split(START, 1)
    readme.write_text(before + readme_block() + rest.split(END, 1)[1], encoding="utf-8")
    print("wrote assets/stack.svg and the tech stack in README.md")


if __name__ == "__main__":
    main()
