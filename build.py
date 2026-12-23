#!/usr/bin/env python3
"""Baut die App: src/ -> docs/. Aufruf im Projektordner: python3 build.py
Je Saison eine Seite: index.html (aktuell), 2025.html, 2024.html."""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True  # kein __pycache__-Ordner im Projekt
import awards, kennzahlen
from stats import one_source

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

# Teamnamen: jede Saison zeigt den Namen, der damals galt, mit dem Coach der Saison in Klammern
# (teams.json), z. B. "Carlsbad Cougars (Schawa)". Gilt auch für Folien- und Award-Texte.
# Alte Namen eines Teams in Texten werden zum Namen dieser Saison. "then" = Namen der Saison ohne Coach.
oldnames = {}
for _, src in pages.values():
    for t, old in enumerate(json.loads(read(src))["names"]):
        if old != now["names"][t]:
            oldnames[old] = t
every["updated"], every["weeks"] = now.get("updated", ""), len(now["weeks"])
# Playoffs aus playoffs.py (fehlt die Datei, zeigt die App einfach keine Playoffs)
po_file = root / "src" / "playoffs.json"
PO = json.loads(po_file.read_text(encoding="utf-8")) if po_file.exists() else {}
every["po"] = PO
# Direkte Duelle aller Jahre (Regular Season und Playoffs, auch Flöten-Bowl): h2h[a][b] = [Siege von a gegen b, Niederlagen]
h2h = [[[0, 0] for _ in now["names"]] for _ in now["names"]]
def duel(a, b, x, y):
    if x == y:
        return
    w, l = (a, b) if x > y else (b, a)
    h2h[w][l][0] += 1
    h2h[l][w][1] += 1
for y, (_, src) in sorted(pages.items()):
    for week in json.loads(read(src))["weeks"]:
        for a, b in week:
            duel(a["t"], b["t"], a["pts"], b["pts"])
    po = PO.get(y) or {}
    if po.get("kind", 0) == 0:  # jede Runde eine Woche; Spiele mit beiden Teams und Punkten
        for g in po.get("w", []) + po.get("l", []):
            pts = (po.get("pts") or {}).get(str(po["start"] + (g[0] or 1) - 1))
            if pts and g[2] is not None and g[3] is not None and pts[g[2]] is not None and pts[g[3]] is not None:
                duel(g[2], g[3], pts[g[2]], pts[g[3]])
every["h2h"] = h2h
every["then"] = {y: json.loads(read(src))["names"] for y, (_, src) in pages.items()}  # Teamnamen der Saison (Historie)

template = read("template.html").replace("/*FONTS*/", read("fonts.css"), 1).replace("/*INFO*/", read("info.js"))
# Saisonrückblick (Story je Team) liegt in eigenen Dateien
template = template.replace("/*RUECKBLICK-CSS*/", read("rueckblick.css"), 1).replace("/*RUECKBLICK*/", read("rueckblick.js"), 1)
for year, (page, src) in pages.items():
    d = one_source(json.loads(read(src)))  # Awards nach festen Regeln (awards.py), Favoriten aus favs.json
    d["awards"], d["favs"] = awards.compute(d, awards.load_extra().get(year)), json.loads(read("favs.json")).get(year, [])
    ev = root / "src" / f"events-{year}.json"  # Einzelfälle aus stats.py
    d["kz"] = kennzahlen.catalog(d, awards.load_extra().get(year), json.loads(ev.read_text(encoding="utf-8")) if ev.exists() else None)
    d["po"] = PO.get(year)
    pw = root / "src" / f"pw-{year}.json"  # Spielerwerte je Woche aus spielerwochen.py
    d["pw"] = json.loads(pw.read_text(encoding="utf-8")) if pw.exists() else {}
    then = d["names"]
    text = json.dumps(d, ensure_ascii=False, separators=(",", ":"))
    coach = lambda t: (json.loads(read("teams.json")).get(year, {}).get(str(t)) or {}).get("coach")
    label = [f"{n} ({coach(t)})" if coach(t) else n for t, n in enumerate(then)]
    for old, t in sorted({**oldnames, **{n: t for t, n in enumerate(then)}}.items(), key=lambda x: -len(x[0])):
        text = text.replace(old, "\0%d\0" % t)  # erst Platzhalter, damit kein Name doppelt ersetzt wird
    for t in range(len(label)):
        text = text.replace("\0%d\0" % t, label[t])
    d = json.loads(text)
    d["then"] = then
    html = template.replace("/*DATA*/null", json.dumps(d, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))
    html = html.replace("/*TEAMS*/{}", read("teams.json").strip())
    html = html.replace("/*HALL*/[]", read("hall.json").strip())
    html = html.replace("/*ALL*/null", json.dumps(every, ensure_ascii=False, separators=(",", ":")))
    (root / "docs" / page).write_text(html, encoding="utf-8")
    print("Fertig: docs/" + page)
