#!/usr/bin/env python3
"""Baut die App: src/ -> docs/. Aufruf im Projektordner: python3 build.py
Je Saison eine Seite: index.html (aktuell), 2025.html, 2024.html."""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True  # kein __pycache__-Ordner im Projekt
import awards, kennzahlen, playoffstats, rekorde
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
# Anteil der Playoffs an der Ewigen Tabelle (nur entschiedene Spiele, auch Flöten-Bowl)
for y, rows in every["years"].items():
    for r in rows:
        r.update(pw=0, pl=0, ppf=0, ppa=0, pall=0, pvs=0)
    played = {}  # Punkte aller Teams, die in der Woche ein entschiedenes Playoff-Spiel hatten (ohne Freilos)
    for wk, a, b, x, z, *_ in playoffstats.games(PO.get(y)):
        played.setdefault(wk, {}).update({a: x, b: z})
        for t, m, o in ((a, x, z), (b, z, x)):
            rows[t]["pw" if m > o else "pl"] += 1
            rows[t]["ppf"] = round(rows[t]["ppf"] + m, 2)
            rows[t]["ppa"] = round(rows[t]["ppa"] + o, 2)
    for pts in played.values():  # „Gegen alle“ in den Playoffs: pall Siege aus pvs Vergleichen
        for t, m in pts.items():
            rows[t]["pall"] += sum(v < m for o, v in pts.items() if o != t)
            rows[t]["pvs"] += len(pts) - 1
# Direkte Duelle aller Jahre (Regular Season und Playoffs, auch Flöten-Bowl): h2h[a][b] = [Siege von a gegen b, Niederlagen, davon Playoffs: Siege, Niederlagen]
h2h = [[[0, 0, 0, 0] for _ in now["names"]] for _ in now["names"]]
def duel(a, b, x, y, po=False):
    if x == y:
        return
    w, l = (a, b) if x > y else (b, a)
    h2h[w][l][0] += 1
    h2h[l][w][1] += 1
    if po:
        h2h[w][l][2] += 1
        h2h[l][w][3] += 1
for y, (_, src) in sorted(pages.items()):
    for week in json.loads(read(src))["weeks"]:
        for a, b in week:
            duel(a["t"], b["t"], a["pts"], b["pts"])
    for _, a, b, x, z, *_ in playoffstats.games(PO.get(y)):  # erst, wenn das Spiel entschieden ist
        duel(a, b, x, z, True)
every["h2h"] = h2h
# Einzelne Duelle der Regular Season je Jahr für die Bilanz-Seite: [Woche, Team A, Team B, Punkte A, Punkte B]
every["duels"] = {y: [[w, a["t"], b["t"], a["pts"], b["pts"]] for w, week in enumerate(json.loads(read(src))["weeks"], 1) for a, b in week]
                  for y, (_, src) in pages.items()}
every["then"] = {y: json.loads(read(src))["names"] for y, (_, src) in pages.items()}  # Teamnamen der Saison (Historie)


def rank_table(d):
    """Ø-Rang selbst, Ø-Rang der Gegner und Unterschied je Team (aus kennzahlen.py)."""
    diff, own, opp = d["kz"]["rank_diff"]["v"], d["kz"]["rank_diff"]["own"], d["kz"]["rank_opp"]["v"]
    de = lambda x: f"{x:.2f}".replace(".", ",")
    rows = [f'<tr><td>{d["names"][t]}</td><td>{de(own[t])}</td><td>{de(opp[t])}</td>'
            f'<td class="{"g" if diff[t] > 0 else "b" if diff[t] < 0 else ""}">{"+" if diff[t] > 0 else "−" if diff[t] < 0 else ""}{de(abs(diff[t]))}</td></tr>'
            for t in sorted(range(len(diff)), key=lambda t: (-diff[t], t))]
    return ("<table>\n<tr><th>Team</th><th>Ø-Rang selbst</th><th>Ø-Rang Gegner</th><th>Differenz</th></tr>\n" + "\n".join(rows) + "\n</table>\n"
            '<p class="src">Rang 1 = meiste Punkte der Woche. Plus = im Schnitt besser platziert als die Gegner. Glück steckt im Rang der Gegner: hohe Zahl = schwache Gegner.</p>'
            '<button data-kz="rank_diff" style="width:100%;margin:6px 0">Jede Woche einzeln →</button>'
            '<button data-kz="rank_opp" style="width:100%;margin:6px 0">Wer hatte Glück mit den Gegnern? →</button>')


template = read("template.html").replace("/*FONTS*/", read("fonts.css"), 1).replace("/*INFO*/", read("info.js"))
# Saisonrückblick (Story je Team) liegt in eigenen Dateien
template = template.replace("/*RUECKBLICK-CSS*/", read("rueckblick.css"), 1).replace("/*RUECKBLICK*/", read("rueckblick.js"), 1).replace("/*STARTRING*/", read("startring.js"), 1)
template = template.replace("/*HISTORIE-CSS*/", read("historie.css"), 1).replace("/*HISTORIE*/", read("historie.js"), 1)
template = template.replace("/*REKORD-CSS*/", read("rekord.css"), 1).replace("/*REKORD*/", read("rekord.js"), 1)
data = {}
POEV = {f.stem.split("-")[2]: json.loads(f.read_text(encoding="utf-8")) for f in sorted((root / "src").glob("po-events-*.json"))}
for year, (page, src) in pages.items():
    d = one_source(json.loads(read(src)))  # Awards nach festen Regeln (awards.py), Favoriten aus favs.json
    d["awards"], d["favs"] = awards.compute(d, awards.load_extra().get(year)), json.loads(read("favs.json")).get(year, [])
    ev = root / "src" / f"events-{year}.json"  # Einzelfälle aus stats.py
    d["kz"] = kennzahlen.catalog(d, awards.load_extra().get(year), json.loads(ev.read_text(encoding="utf-8")) if ev.exists() else None)
        # Auswertung „Rangpunkte: für sich, gegen sich“ zeigt dieselbe Zahl wie die Kennzahl Wochenrang: Tabelle von dort, damit es nur eine Rechnung gibt
    for s in d["slides"]:
        if s["id"] == "powerpunkte":
            s["e"], s["h"], s["b"] = "Wochenrang", d["kz"]["rank_diff"]["n"], rank_table(d)
    data[year] = d
# Rekordbuch über alle Jahre (rekorde.py): gleiche Daten in jeder Seite, gelesen erst beim Öffnen
template = template.replace("/*REKDATA*/", json.dumps(rekorde.book({y: (d, d["kz"]) for y, d in data.items()}, PO, POEV), ensure_ascii=False,
                                                      separators=(",", ":")).replace("</", "<\\/"), 1)
for year, (page, src) in pages.items():
    d = data[year]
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
