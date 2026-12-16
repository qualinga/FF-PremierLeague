#!/usr/bin/env python3
"""Baut die App: src/ -> docs/. Aufruf im Projektordner: python3 build.py
Je Saison eine Seite: index.html (aktuell), 2025.html, 2024.html."""
import json
from pathlib import Path

root = Path(__file__).parent
read = lambda name: (root / "src" / name).read_text(encoding="utf-8")

now = json.loads(read("data.json"))
pages = {now.get("season", "2026"): ("index.html", "data.json")}
for f in sorted((root / "src").glob("data-*.json"), reverse=True):
    year = f.stem.split("-")[1]
    pages[year] = (f"{year}.html", f.name)


def season(d):
    """Werte je Team für die Ewige Tabelle."""
    rows = [dict(w=0, l=0, pf=0, pa=0, all=0) for _ in d["names"]]
    for week in d["weeks"]:
        pts = {s["t"]: s["pts"] for game in week for s in game}
        for a, b in week:
            for me, op in ((a, b), (b, a)):
                r = rows[me["t"]]
                r["w" if me["pts"] > op["pts"] else "l"] += 1
                r["pf"] += me["pts"]
                r["pa"] += op["pts"]
                r["all"] += sum(v < me["pts"] for t, v in pts.items() if t != me["t"])
    return rows


every = {"names": now["names"], "years": {y: season(json.loads(read(src))) for y, (_, src) in pages.items()},
         "pages": {y: page for y, (page, _) in pages.items()}}

template = read("template.html").replace("/*FONTS*/", read("fonts.css"), 1).replace("/*INFO*/", read("info.js"))
for year, (page, src) in pages.items():
    html = template.replace("/*DATA*/null", read(src))
    html = html.replace("/*TEAMS*/{}", read("teams.json").strip())
    html = html.replace("/*HALL*/[]", read("hall.json").strip())
    html = html.replace("/*ALL*/null", json.dumps(every, ensure_ascii=False, separators=(",", ":")))
    (root / "docs" / page).write_text(html, encoding="utf-8")
    print("Fertig: docs/" + page)
