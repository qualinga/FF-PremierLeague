#!/usr/bin/env python3
"""Holt Verletzungsmeldungen und Bye Weeks von nflverse und schreibt src/awardsdata.json.
Aufruf im Projektordner: python3 tools/awardsdata.py [Ordner]
Mit Ordner werden vorher geladene Dateien von dort gelesen (gleiche Dateinamen wie in den Adressen).
Gebraucht für die Awards Die Eisernen, Das Lazarett, Der Geisterfahrer, Der Bye-Week-Blindflug
und für das Bye-Glück. Nur nötig, wenn sich Daten einer Saison ändern."""
import csv, io, json, sys, urllib.request
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REL = "https://github.com/nflverse/nflverse-data/releases/download"
GAMES = "https://raw.githubusercontent.com/nflverse/nfldata/master/data/games.csv"
WEEKS = 14
BAD = ("Out", "Doubtful")
TEAM = {"LA": "LAR", "JAC": "JAX", "WSH": "WAS", "LV": "LV"}  # nflverse -> Sleeper


def rows(url):
    if len(sys.argv) > 1:
        local = Path(sys.argv[1]) / url.rsplit("/", 1)[1]
        return list(csv.DictReader(local.open(encoding="utf-8")))
    with urllib.request.urlopen(url, timeout=120) as r:
        return list(csv.DictReader(io.StringIO(r.read().decode("utf-8"))))


def season(year, d, games):
    ids = set(d["players"])
    # Sleeper-ID -> NFL-Team je Woche (aus den wöchentlichen Kadern)
    team = defaultdict(dict)
    gsis = {}
    for r in rows(f"{REL}/weekly_rosters/roster_weekly_{year}.csv"):
        if r["game_type"] != "REG" or not r["sleeper_id"]:
            continue
        team[r["sleeper_id"]][int(r["week"])] = TEAM.get(r["team"], r["team"])
        gsis[r["gsis_id"]] = r["sleeper_id"]
    playing = defaultdict(set)
    for g in games:
        if g["season"] == str(year) and g["game_type"] == "REG":
            for k in ("away_team", "home_team"):
                playing[int(g["week"])].add(TEAM.get(g[k], g[k]))

    def nfl(i, w):
        if not i.isdigit():
            return i  # Defense: ID ist das Teamkürzel
        t = team.get(i, {})
        if w in t:
            return t[w]
        near = sorted(t, key=lambda k: abs(k - w))
        return t[near[0]] if near else None

    bye = {}
    for i in ids:
        weeks = [w - 1 for w in range(1, WEEKS + 1) if nfl(i, w) and nfl(i, w) not in playing[w]]
        if weeks:
            bye[i] = weeks
    status = {}
    for r in rows(f"{REL}/injuries/injuries_{year}.csv"):
        if r.get("season_type", r["game_type"]) == "REG" and r["report_status"] in BAD and r["gsis_id"] in gsis:
            status[gsis[r["gsis_id"]], int(r["week"]) - 1] = r["report_status"]

    out = [0] * len(d["names"])
    ghost, blind = [], []
    for w, games_w in enumerate(d["weeks"]):
        for g in games_w:
            for side in g:
                t = side["t"]
                for i in side["s"] + side["b"]:
                    if (i, w) in status:
                        out[t] += 1
                for i in side["s"]:
                    if status.get((i, w)) == "Out":
                        ghost.append([w, t, i])
                    if w in bye.get(i, []):
                        blind.append([w, t, i])
    return {"out": out, "ghost": ghost, "bye": bye, "blind": blind}


def main():
    games = rows(GAMES)
    result = {}
    for f in sorted((ROOT / "src").glob("data*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        year = d.get("season", "2026")
        result[year] = season(year, d, games)
        print(year, "fertig")
    (ROOT / "src" / "awardsdata.json").write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("Gespeichert: src/awardsdata.json")


if __name__ == "__main__":
    main()
