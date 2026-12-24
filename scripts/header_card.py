#!/usr/bin/env python3
"""Draws assets/header.svg and header-light.svg. Standard library only.

    python3 scripts/header_card.py
"""
import re
from html import escape

from card import GREEN, MUTED, SOFT, TEXT, document, load_logos, logo, save, text

NAME = "Mohamed Darify"
ROLES = ["Full-stack engineer", "Computer science student at 1337", "1,000+ LeetCode problems solved"]
STACK = ["NestJS, Spring Boot, Go and Rust on the server.", "React and Next.js in front."]
CODE = """@Controller()
class Profile {
  @Get() name() { return 'Mohamed Darify'; }
  @Get('school') school() { return '1337, 42 Network'; }
  @Get('leetcode') solved() { return '1,000+ solved'; }
}
@Module({ controllers: [Profile] }) class App {}
const app = await NestFactory.create(App);
await app.listen(1337);"""
COLORS = [("string", r"'[^']*'"), ("type", r"@?\b[A-Z]\w*|@[A-Z]\w*"), ("keyword", r"\b(?:class|return|const|await)\b"),
          ("call", r"\b[a-z]\w*(?=\()")]
STYLE = """<style>
.code { font-family: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace; font-size: 11.5px; fill: @code@; white-space: pre; }
.role { opacity: 0; } .first { opacity: 1; } .caret { opacity: 0; }
@media (prefers-reduced-motion: no-preference) {
  .role { animation: role 12s infinite; }
  .line { animation: line .35s ease-out backwards; }
  .caret { animation: caret 1.1s 1.6s steps(1) infinite; }
}
@keyframes role { 0% { opacity: 0; transform: translateY(6px); } 4%, 30% { opacity: 1; transform: none; } 34%, 100% { opacity: 0; transform: translateY(-6px); } }
@keyframes line { from { opacity: 0; transform: translateX(-6px); } }
@keyframes caret { 0% { opacity: 1; } 50% { opacity: 0; } }
</style>"""


def highlight(line):
    pattern = "|".join(f"(?P<{name}>{rule})" for name, rule in COLORS)
    out, end = "", 0
    for found in re.finditer(pattern, line):
        out += escape(line[end:found.start()], quote=False)
        out += f'<tspan fill="@{found.lastgroup}@">{escape(found[0], quote=False)}</tspan>'
        end = found.end()
    return out + escape(line[end:], quote=False)


def editor():
    out = f"""<g transform="translate(384 20)">
<rect width="456" height="296" rx="10" fill="@editor@"/>
<path d="M0 58V10A10 10 0 0 1 10 0H446A10 10 0 0 1 456 10V58Z" fill="@bar@"/>
<path d="M0 32H456M0 252H456" stroke="@line@"/>
<rect x=".5" y=".5" width="455" height="295" rx="9.5" fill="none" stroke="@line@"/>
<path d="m18 11.500-5 5 5 5m8-10 5 5-5 5" fill="none" stroke="{GREEN}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>"""
    out += text(40, 21, "Code", 13, TEXT, 600)
    out += logo("TypeScript", 13, 37, 16) + text(36, 50, "TypeScript", 13, SOFT) + text(440, 50, "main.ts", 13, MUTED, anchor="end")
    out += text(16, 279, "Listening on port 1337", 15, GREEN, 600)
    out += text(440, 279, "NestJS server", 13, SOFT, anchor="end") + logo("NestJS", 326, 263, 22, 1300)
    lines = CODE.split("\n")
    for index, line in enumerate(lines):
        y = 88 + index * 19
        out += f'<text class="code" x="28" y="{y}" text-anchor="end"><tspan fill="@number@">{index + 1}</tspan></text>'
        caret = '<tspan class="caret">▏</tspan>' if index == len(lines) - 1 else ""
        out += (f'<text class="code line" style="animation-delay:{0.15 + index * 0.12:.2f}s" x="42" y="{y}" '
                f'xml:space="preserve">{highlight(line)}{caret}</text>')
    return out + "</g>"


def draw():
    out = STYLE + text(32, 138, NAME, 42, TEXT, 700)
    for index, role in enumerate(ROLES):
        out += (f'<text class="role{"" if index else " first"}" style="animation-delay:{index * 4}s" x="33" y="172" '
                f'font-size="18" font-weight="500" fill="@accent-text@">{escape(role)}</text>')
    for index, line in enumerate(STACK):
        out += text(33, 206 + index * 21, line, 14, SOFT)
    about = f"{ROLES[0]} and computer science student at 1337. A TypeScript server written with NestJS, listening on port 1337."
    return document(336, NAME, about, out + editor())


if __name__ == "__main__":
    load_logos(["TypeScript", "NestJS"])
    save("header", draw())
