#!/usr/bin/env python3
"""Draws assets/stack.svg and stack-light.svg, and the matching text list in README.md.
Standard library only.

    python3 scripts/stack_card.py

To add or remove a technology, edit STACK and run it again. Its logo and colors come from
logos.json; a name that is not there gets a coin with its first two letters.
"""
import sys

from card import ASSETS, GAP, MARGIN, WIDTH, document, logo_grid, panel, save, stagger

README = ASSETS.parent / "README.md"
START, END = "<!-- stack:start, written by scripts/stack_card.py -->", "<!-- stack:end -->"

STACK = {
    "Languages": ["TypeScript", "JavaScript", "Java", "Go", "Rust", "Python", "C", "C++", "Swift", "Bash", "HTML5", "CSS3"],
    "Frontend": ["React", "Next.js", "Redux", "React Query", "React Hook Form", "React Router", "Tailwind CSS",
                 "shadcn/ui", "daisyUI", "Sass", "Chart.js", "Three.js"],
    "Backend": ["NestJS", "Node.js", "Spring Boot", "Gin", "Axum", "FastAPI", "GraphQL", "gRPC", "REST", "Socket.io",
                "JWT", "Apache Kafka", "RabbitMQ", "Microservices"],
    "Data": ["PostgreSQL", "MariaDB", "Prisma", "TypeORM", "SeaORM", "Hibernate"],
    "DevOps": ["Docker", "Docker Compose", "Kubernetes", "Nginx", "Git", "GitHub", "npm",
               "Jenkins", "SonarQube", "Jaeger", "Terraform", "Ansible", "Argo CD", "Helm"],
}
# Panels per line, each with its number of columns.
LAYOUT = [[("Languages", 4), ("Frontend", 4)], [("Backend", 7)], [("Data", 3), ("DevOps", 7)]]
ROW = 98


def draw():
    parts, y = [], MARGIN
    for line in LAYOUT:
        room = WIDTH - 2 * MARGIN - GAP * (len(line) - 1)
        pitch = (room - 20 * len(line)) / sum(columns for _, columns in line)
        h = 54 + ROW * max(-(-len(STACK[title]) // columns) for title, columns in line)
        x = MARGIN
        for title, columns in line:
            w = round(pitch * columns + 20, 1)
            parts.append(panel(round(x, 1), y, w, h, title)
                         + logo_grid(x, y + 50, w, columns, [(name, None) for name in STACK[title]], ROW))
            x += w + GAP
        y += h + GAP
    about = "; ".join(f"{title}: {', '.join(names)}" for title, names in STACK.items())
    height = y - GAP + MARGIN
    paper = f'<rect x=".5" y=".5" width="{WIDTH - 1}" height="{height - 1}" rx="25.5" fill="@paper@" stroke="@line@"/>'
    return document(height, "Tech stack", about, paper + stagger(parts))


def readme_block():
    rows = "\n".join(f"- **{title}:** {', '.join(names)}" for title, names in STACK.items())
    return f"""{START}
<p align="center">
  <picture>
    <source media="(prefers-color-scheme: light)" srcset="assets/stack-light.svg" />
    <img src="assets/stack.svg" width="100%" alt="Tech stack by area: {', '.join(STACK).lower().replace('devops', 'DevOps')}. The full list is below." />
  </picture>
</p>

<details>
<summary>Tech stack as text</summary>

{rows}

</details>
{END}"""


def main():
    content = README.read_text(encoding="utf-8")
    if START not in content or END not in content:
        sys.exit(f"README.md needs the lines {START} and {END} around the tech stack.")
    save("stack", draw())
    before, rest = content.split(START, 1)
    README.write_text(before + readme_block() + rest.split(END, 1)[1], encoding="utf-8")
    print("updated the tech stack in README.md")


if __name__ == "__main__":
    main()
