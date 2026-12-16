#!/usr/bin/env python3
"""Baut die App: src/ -> docs/index.html. Aufruf im Projektordner: python3 build.py"""
from pathlib import Path

root = Path(__file__).parent
read = lambda name: (root / "src" / name).read_text(encoding="utf-8")

html = read("template.html")
html = html.replace("/*FONTS*/", read("fonts.css"), 1)
html = html.replace("/*INFO*/", read("info.js"))
html = html.replace("/*DATA*/null", read("data.json"))
html = html.replace("/*TEAMS*/{}", read("teams.json").strip())
html = html.replace("/*HALL*/[]", read("hall.json").strip())
(root / "docs" / "index.html").write_text(html, encoding="utf-8")
print("Fertig: docs/index.html")
