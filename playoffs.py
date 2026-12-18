#!/usr/bin/env python3
"""Holt die Playoffs aller Sleeper-Saisons nach src/playoffs.json (Turnierbaum und Punkte je Playoff-Woche).
Aufruf: SLEEPER_LEAGUE_ID=... python3 playoffs.py   (läuft auch im Workflow "Daten aktualisieren")
Gespeichert werden nur Teamnummern und Punkte, keine Benutzernamen.

Aufbau je Saison:
  start  erste Playoff-Woche (z. B. 15)
  kind   0 = jede Runde eine Woche, 1 = Finale über zwei Wochen, 2 = jede Runde zwei Wochen (Sleeper playoff_round_type)
  w, l   Gewinner-Baum (Titel) und Verlierer-Baum (Flöten-Bowl): je Spiel
         [Runde, Spiel-Nr., Team 1, Team 2, Sieger, Verlierer, Platz]  (Team = App-Nummer 0-9, None = noch offen)
  pts    Punkte je Woche ab start: {"15": [Punkte Team 0, ..., Team 9], ...}
  lu     Aufstellungen je Playoff-Woche: {"15": [je Team {"s": [[Sleeper-ID, Punkte], ...], "b": [...]} oder None]}
         s = Startelf in der Reihenfolge der Positionen (QB, RB, RB, WR, WR, TE, FLEX, K, DEF), b = Bank
  pl     Name und Position der Spieler aus lu: {Sleeper-ID: [Name, Position]} (öffentliche NFL-Spielernamen)"""
import json, os, sys
import update as u

FILE = u.FILE.parent / "playoffs.json"


def season(lid, league, team):
    start = int(league["settings"].get("playoff_week_start") or 15)
    kind = int(league["settings"].get("playoff_round_type") or 0)
    tm = lambda r: team.get(r) if isinstance(r, int) else None
    tree = lambda key: [[g.get("r"), g.get("m"), tm(g.get("t1")), tm(g.get("t2")), tm(g.get("w")), tm(g.get("l")), g.get("p")]
                        for g in (u.get(f"league/{lid}/{key}") or [])]
    w, l = tree("winners_bracket"), tree("losers_bracket")
    rounds = max([g[0] or 0 for g in w + l] or [0])
    last = start + (rounds * 2 if kind == 2 else rounds + (1 if kind == 1 else 0)) - 1
    pts, lu = {}, {}
    for week in range(start, min(last, 18) + 1):
        ms = u.get(f"league/{lid}/matchups/{week}") or []
        row, ups = [None] * 10, [None] * 10
        for m in ms:
            if m.get("roster_id") in team and m.get("points") is not None:
                row[team[m["roster_id"]]] = round(m["points"], 2)
                pp, st = m.get("players_points") or {}, [x for x in (m.get("starters") or [])]
                one = lambda i: [i, round(pp.get(i, 0), 2)]
                ups[team[m["roster_id"]]] = {"s": [one(i) if i != "0" else None for i in st],
                                             "b": [one(i) for i in sorted(m.get("players") or []) if i not in st]}
        if any(v for v in row if v):
            pts[str(week)] = row
            lu[str(week)] = ups
    return {"start": start, "kind": kind, "w": w, "l": l, "pts": pts, "lu": lu}


def names(out):
    """Name und Position aller Spieler in den Playoff-Aufstellungen (eine Abfrage für alle Saisons)."""
    ids = sorted({x[0] for s in out.values() for week in s.get("lu", {}).values() for up in week if up
                  for x in up["s"] + up["b"] if x})
    if not ids:
        return
    meta = u.get("players/nfl")
    pl = {}
    for i in ids:
        p = meta.get(i, {})
        if p.get("position") == "DEF" or not i.isdigit():
            pl[i] = [f"{p.get('first_name', '')} {p.get('last_name', i)} (D/ST)".strip(), "DEF"]
        else:
            pl[i] = [p.get("full_name") or i, p.get("position") or "?"]
    for s in out.values():
        used = {x[0] for week in s.get("lu", {}).values() for up in week if up for x in up["s"] + up["b"] if x}
        s["pl"] = {i: pl[i] for i in sorted(used)}


def main():
    lid = os.environ.get("SLEEPER_LEAGUE_ID", "").strip() or sys.exit("SLEEPER_LEAGUE_ID fehlt.")
    old = json.loads(FILE.read_text(encoding="utf-8")) if FILE.exists() else {}
    current = {r["owner_id"]: r["roster_id"] - 1 for r in u.get(f"league/{lid}/rosters")}
    out = {}
    while lid and lid != "0":
        league = u.get(f"league/{lid}")
        team = {r["roster_id"]: current[r["owner_id"]] for r in u.get(f"league/{lid}/rosters") if r.get("owner_id") in current}
        out[league["season"]] = season(lid, league, team)
        lid = league.get("previous_league_id")
    out = dict(sorted(out.items()))
    names(out)
    if out == old:
        print("Playoffs: keine Änderungen.")
        return
    FILE.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("Playoffs gespeichert: " + ", ".join(out))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # Playoffs sind ein Zusatz: ein Fehler hier darf das Update nicht stoppen
        print(f"Playoffs nicht geholt: {e}")
