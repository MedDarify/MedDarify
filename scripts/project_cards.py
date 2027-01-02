#!/usr/bin/env python3
"""Draws one card per project in the color of the project, assets/project-<name>.svg and its
-light.svg, and the matching block in README.md. Standard library only.

    python3 scripts/project_cards.py

The first project gets a wide card, and the second one too when a small card would be left alone in
the last row. To add a project, add it to PROJECTS and put three files in
assets/projects: a logo <name>-logo.svg, and a screenshot of 780 pixels wide, <name>-dark.webp and
<name>-light.webp, or only <name>.webp when there is one theme.
"""
import sys

from card import ASSETS, document, lines, logo, picture, save, stagger, text, text_width, title, wrap

README = ASSETS.parent / "README.md"
START, END = "<!-- projects:start, written by scripts/project_cards.py -->", "<!-- projects:end -->"
GITHUB = "https://github.com/MedDarify/"

# file name, title, color, repository or a folder in one, kind, what it does, main tools. The newest project comes first.
PROJECTS = [
    ("firstbell", "Firstbell", "#cabff7", "Firstbell", "Sports training",
     "Guides you through twelve sports, and an athlete in 3D shows you every move. One Spring Boot server does the rest.",
     ["Next.js", "Java", "Spring Boot", "PostgreSQL", "Three.js", "Kubernetes"]),
    ("alpenglow", "Alpenglow", "#2b4bf2", "Alpenglow", "Sales teams",
     "Gives every customer a warmth, and shows who goes cold. One Rust server behind it.",
     ["Next.js", "Rust", "Axum", "SeaORM", "PostgreSQL", "Kubernetes"]),
    ("quarterdeck", "Quarterdeck", "#00c46f", "quarterdeck", "Sales forecast",
     "Shows where a sales quarter ends while you can still change it. Every deal moves the forecast at once.",
     ["Next.js", "Rust", "Axum", "SeaORM", "PostgreSQL", "Kubernetes"]),
    ("latchkey", "Latchkey", "#a8432f", "latchkey", "Holiday homes",
     "Rents out homes across Morocco, and your phone is the key. Seven Go services over Kafka.",
     ["Next.js", "Go", "Apache Kafka", "Kubernetes", "Terraform", "Argo CD"]),
    ("porchlight", "Porchlight", "#14392f", "Rust/tree/main/porchlight", "AI team for a shop",
     "Picks up the phone, answers chats and books visits, also at night. Four NestJS services over Kafka.",
     ["Next.js", "NestJS", "Apache Kafka", "PostgreSQL", "Three.js", "Docker"]),
    ("gloam", "Gloam", "#f6c3a8", "gloam", "AI workspace",
     "Chat with your files, write, draw and answer mail. Letters an agent writes wait for your yes.",
     ["Next.js", "NestJS", "TypeORM", "PostgreSQL", "Jenkins", "Docker"]),
    ("waybill", "Waybill", "#5b3df0", "waybill", "Trucking",
     "Finds the load that will be late, and agents propose what to do. Six Go services over RabbitMQ.",
     ["Next.js", "Go", "Gin", "RabbitMQ", "PostgreSQL", "Three.js"]),
    ("suture", "Suture", "#a8dcc5", "suture", "Clinics",
     "Tells a group of clinics what needs a decision today. Six Spring Boot services over gRPC.",
     ["Next.js", "Java", "Spring Boot", "gRPC", "PostgreSQL", "Three.js"]),
    ("kerf", "Kerf", "#c9f235", "Kerf", "Machine shop",
     "Runs a machine shop, from the quote to the paid invoice. Six NestJS services over gRPC.",
     ["Next.js", "NestJS", "gRPC", "TypeORM", "PostgreSQL", "Three.js"]),
    ("wardline", "Wardline", "#0a7d52", "Wardline", "Hospitals",
     "Shows beds, visits, lab orders and claims of a hospital network as they are right now.",
     ["Next.js", "NestJS", "TypeORM", "PostgreSQL", "Jenkins", "Docker"]),
    ("countersign", "Countersign", "#ffdf5d", "CounterSign", "Online shops",
     "Five agents watch stock, prices and refunds. What passes your limits comes to you to sign.",
     ["Next.js", "Rust", "Axum", "SeaORM", "PostgreSQL", "Docker"]),
]
SMALL, SPACE = (400, 392), (4, 5)
WIDE = (2 * SMALL[0] + 2 * SPACE[0] + 4, 372)
WIDE_CARDS = 2 - len(PROJECTS) % 2


def shot_file(name, theme):
    file = next((f for f in (f"projects/{name}-{theme}.webp", f"projects/{name}.webp") if (ASSETS / f).exists()), None)
    if not file:
        sys.exit(f"assets/projects has no picture for {name}.")
    return picture(file)


def ink(color):
    """Black or white, whichever can be read better on this color."""
    light = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    light = [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in light]
    bright = .2126 * light[0] + .7152 * light[1] + .0722 * light[2]
    return "#000000" if (bright + .05) / .05 > 1.05 / (bright + .05) else "#ffffff"


def draw(name, heading, color, kind, about, tools, wide):
    (w, h), pad, dark = WIDE if wide else SMALL, 24, ink(color)
    # The screenshot leaves the card at the right and at the bottom.
    x, y, shown = (372, 44, 720) if wide else (pad, 196, 560)
    mark = (f'<rect x="{pad}" y="{pad}" width="46" height="46" rx="13" fill="#fff"/>'
            f'<image href="{picture(f"projects/{name}-logo.svg", "svg+xml")}" x="{pad + 5}" y="{pad + 5}" width="36" height="36"/>')
    if wide:
        words = mark + title(pad - 1, 128, heading, 46, dark) + text(pad + 60, 53, kind, 16, dark, 500)
        words += lines(pad, 164, wrap(about, 17, 310), 17, dark, 1.42)
        row = "".join(logo(tool, pad + i * 48, h - pad - 40, 40, 200 + i * 70, "#ffffff") for i, tool in enumerate(tools))
    else:
        words = mark + title(pad + 58, 57, heading, 28, dark)
        words += text(w - pad, 54, kind, 14, dark, 500, "end")
        # Two lines, so that the logos keep their place. A longer sentence gets a little smaller.
        size = next((x for x in (15, 14.5, 14, 13.5) if len(wrap(about, x, w - 2 * pad)) < 3), None)
        if not size:
            sys.exit(f"The sentence about {heading} is too long for its card.")
        words += lines(pad, 99, wrap(about, size, w - 2 * pad), size, dark, 1.4)
        row = "".join(logo(tool, pad + i * 40, 143, 34, 200 + i * 70, "#ffffff") for i, tool in enumerate(tools))
    tall = round(shown * .625)
    shot = (f'<g clip-path="url(#card)"><clipPath id="shot"><rect x="{x}" y="{y}" width="{shown}" height="{tall}" rx="14"/></clipPath>'
            f'<rect x="{x - 5}" y="{y - 5}" width="{shown + 10}" height="{tall + 10}" rx="18" fill="#000" fill-opacity=".14"/>'
            f'<image href="@picture@" x="{x}" y="{y}" width="{shown}" height="{tall}" preserveAspectRatio="xMidYMin slice" clip-path="url(#shot)"/></g>')
    base = (f'<clipPath id="card"><rect width="{w}" height="{h}" rx="26"/></clipPath><rect width="{w}" height="{h}" rx="26" fill="{color}"/>')
    return document(h, heading, f"{about} Built with {', '.join(tools)}.", base + stagger([words, row, shot]), w, SPACE)


def readme_block():
    cards = "\n".join(
        f'  <a href="{GITHUB}{repo}"><picture><source media="(prefers-color-scheme: light)" srcset="assets/project-{name}-light.svg" />'
        f'<img src="assets/project-{name}.svg" width="{(WIDE if i < WIDE_CARDS else SMALL)[0] + 2 * SPACE[0]}" alt="{heading}. {about} Built with {", ".join(tools)}." /></picture></a>'
        for i, (name, heading, _, repo, _, about, tools) in enumerate(PROJECTS))
    return f'{START}\n<p align="center">\n{cards}\n</p>\n{END}'


def main():
    content = README.read_text(encoding="utf-8")
    if START not in content or END not in content:
        sys.exit(f"README.md needs the lines {START} and {END} around the projects.")
    for index, (name, heading, color, _, kind, about, tools) in enumerate(PROJECTS):
        save(f"project-{name}", draw(name, heading, color, kind, about, tools, index < WIDE_CARDS))
        for theme, suffix in (("dark", ""), ("light", "-light")):
            file = ASSETS / f"project-{name}{suffix}.svg"
            file.write_text(file.read_text(encoding="utf-8").replace("@picture@", shot_file(name, theme)), encoding="utf-8")
    before, rest = content.split(START, 1)
    README.write_text(before + readme_block() + rest.split(END, 1)[1], encoding="utf-8")
    print("updated the projects in README.md")


if __name__ == "__main__":
    main()
