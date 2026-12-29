#!/usr/bin/env python3
"""Draws one card per project, assets/project-<name>.svg and its -light.svg, and the matching
block in README.md. Standard library only.

    python3 scripts/project_cards.py

To add a project, add it to PROJECTS and put a screenshot of 780 pixels wide in assets/projects:
<name>-dark.webp and <name>-light.webp, or only <name>.webp when there is one theme.
"""
import base64
import sys

from card import ASSETS, MUTED, SOFT, TEXT, BORDER, document, load_logos, logo, save, stagger, text, text_width

README = ASSETS.parent / "README.md"
START, END = "<!-- projects:start, written by scripts/project_cards.py -->", "<!-- projects:end -->"
GITHUB = "https://github.com/MedDarify/"

# file name, title, repository or a folder in one, kind, what it does, main tools. The newest project comes first.
PROJECTS = [
    ("porchlight", "Porchlight", "Rust/tree/main/porchlight", "AI team for a shop",
     "Picks up the phone, answers chats and books visits, also at night. Four NestJS services over Kafka.",
     ["Next.js", "NestJS", "Apache Kafka", "PostgreSQL", "Three.js", "Docker"]),
    ("gloam", "Gloam", "gloam", "AI workspace",
     "Chat with your files, write, draw and answer mail. Letters an agent writes wait for your yes.",
     ["Next.js", "NestJS", "TypeORM", "PostgreSQL", "Jenkins", "Docker"]),
    ("waybill", "Waybill", "waybill", "Trucking",
     "Finds the load that will be late, and agents propose what to do. Six Go services over RabbitMQ.",
     ["Next.js", "Go", "Gin", "RabbitMQ", "PostgreSQL", "Three.js"]),
    ("suture", "Suture", "suture", "Clinics",
     "Tells a group of clinics what needs a decision today. Six Spring Boot services over gRPC.",
     ["Next.js", "Java", "Spring Boot", "gRPC", "PostgreSQL", "Three.js"]),
    ("kerf", "Kerf", "Kerf", "Machine shop",
     "Runs a machine shop, from the quote to the paid invoice. Six NestJS services over gRPC.",
     ["Next.js", "NestJS", "gRPC", "TypeORM", "PostgreSQL", "Three.js"]),
    ("wardline", "Wardline", "Wardline", "Hospitals",
     "Shows beds, visits, lab orders and claims of a hospital network as they are right now.",
     ["Next.js", "NestJS", "TypeORM", "PostgreSQL", "Jenkins", "Docker"]),
    ("countersign", "Countersign", "CounterSign", "Online shops",
     "Five agents watch stock, prices and refunds. What passes your limits comes to you to sign.",
     ["Next.js", "Rust", "Axum", "SeaORM", "PostgreSQL", "Docker"]),
]
WIDTH, EDGE, PICTURE, HEIGHT = 390, 12, 220, 362


def picture(name, theme):
    file = next((f for f in (ASSETS / "projects" / f"{name}-{theme}.webp", ASSETS / "projects" / f"{name}.webp") if f.exists()), None)
    if not file:
        sys.exit(f"assets/projects has no picture for {name}.")
    return "data:image/webp;base64," + base64.b64encode(file.read_bytes()).decode()


def lines(value, size, limit):
    out = [""]
    for word in value.split():
        longer = f"{out[-1]} {word}".strip()
        if text_width(longer, size) > limit:
            out.append(word)
        else:
            out[-1] = longer
    return out


def draw(name, title, kind, about, tools):
    inner = WIDTH - 2 * EDGE
    shot = (f'<clipPath id="shot"><rect x="{EDGE}" y="{EDGE}" width="{inner}" height="{PICTURE}" rx="8"/></clipPath>'
            f'<image href="@picture@" x="{EDGE}" y="{EDGE}" width="{inner}" height="{PICTURE}" preserveAspectRatio="xMidYMin slice" clip-path="url(#shot)"/>'
            f'<rect x="{EDGE + .5}" y="{EDGE + .5}" width="{inner - 1}" height="{PICTURE - 1}" rx="7.5" fill="none" stroke="{BORDER}"/>')
    top = EDGE + PICTURE + 28
    words = text(EDGE + 4, top, title, 18, TEXT, 700) + text(WIDTH - EDGE - 4, top, kind, 13, MUTED, anchor="end")
    for i, line in enumerate(lines(about, 13, inner - 8)):
        words += text(EDGE + 4, top + 22 + i * 18, line, 13, SOFT)
    row = "".join(logo(tool, EDGE + 4 + i * 38, HEIGHT - 46, 30, 200 + i * 70) for i, tool in enumerate(tools))
    return document(HEIGHT, title, f"{about} Built with {', '.join(tools)}.", stagger([shot, words, row]), WIDTH)


def readme_block():
    cards = "\n".join(
        f'  <a href="{GITHUB}{repo}"><picture><source media="(prefers-color-scheme: light)" srcset="assets/project-{name}-light.svg" />'
        f'<img src="assets/project-{name}.svg" width="{WIDTH}" alt="{title}. {about} Built with {", ".join(tools)}." /></picture></a>'
        for name, title, repo, _, about, tools in PROJECTS)
    return f'{START}\n<p align="center">\n{cards}\n</p>\n{END}'


def main():
    content = README.read_text(encoding="utf-8")
    if START not in content or END not in content:
        sys.exit(f"README.md needs the lines {START} and {END} around the projects.")
    load_logos([tool for project in PROJECTS for tool in project[-1]])
    for name, title, _, kind, about, tools in PROJECTS:
        save(f"project-{name}", draw(name, title, kind, about, tools))
        for theme, suffix in (("dark", ""), ("light", "-light")):
            file = ASSETS / f"project-{name}{suffix}.svg"
            svg = file.read_text(encoding="utf-8").replace("@picture@", picture(name, theme))
            # GitHub removes styles from the README, so the space between the cards is part of the drawing.
            svg = svg.replace(f'viewBox="0 0 {WIDTH} {HEIGHT}"', f'viewBox="-3 -4 {WIDTH + 6} {HEIGHT + 8}"', 1)
            file.write_text(svg, encoding="utf-8")
    before, rest = content.split(START, 1)
    README.write_text(before + readme_block() + rest.split(END, 1)[1], encoding="utf-8")
    print("updated the projects in README.md")


if __name__ == "__main__":
    main()
