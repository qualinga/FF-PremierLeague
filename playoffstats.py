#!/usr/bin/env python3
"""Spielzug-Werte der Playoff-Wochen, nach denselben Regeln wie stats.py (gleiche Funktion, gleiche Quelle nflverse).
Aufruf: python3 playoffstats.py   (läuft auch im Workflow nach playoffs.py)

Gezählt werden nur Teams, die in der Woche ein Playoff-Spiel hatten (auch Flöten-Bowl), nur ihre Startelf.
Schreibt src/po-events-JAHR.json: {"15": {Einzelfälle wie in events-JAHR.json}}.
Lädt nur Wochen, die entschieden sind und noch fehlen. `python3 playoffstats.py neu` rechnet alles neu."""
import json, sys
import stats

ROOT = stats.ROOT


def games(po):
    """Entschiedene Playoff-Spiele: [Woche, Team A, Team B, Punkte A, Punkte B, Baum w/l, Runde, Platz].
    Entschieden heißt: Sleeper hat einen Sieger eingetragen. Nur Turniere mit einer Woche je Runde."""
    out = []
    for tree in ("w", "l"):
        for r, _, a, b, w, _, p in (po or {}).get(tree, []) if (po or {}).get("kind", 0) == 0 else []:
            week = po["start"] + (r or 1) - 1
            pts = po["pts"].get(str(week))
            if None in (a, b, w) or not pts or pts[a] is None or pts[b] is None:
                continue
            out.append([week, a, b, pts[a], pts[b], tree, r, p])
    return sorted(out, key=lambda g: (g[0], g[5] != "w", g[1]))


def sides(po, week):
    """Spiele der Woche im Format von data.json: [[{t, pts, s, b}, {...}], ...]"""
    lu = po.get("lu", {}).get(str(week)) or [None] * 10
    side = lambda t, pts: {"t": t, "pts": pts, "s": [x[0] for x in lu[t]["s"] if x], "b": [x[0] for x in lu[t]["b"]]}
    return [[side(a, x), side(b, y)] for w, a, b, x, y, *_ in games(po) if w == week and lu[a] and lu[b]]


def main():
    PO = json.loads((ROOT / "playoffs.json").read_text(encoding="utf-8"))
    tables = None
    for year, po in PO.items():
        path = ROOT / f"po-events-{year}.json"
        old = json.loads(path.read_text(encoding="utf-8")) if path.exists() and "neu" not in sys.argv else {}
        want = [w for w in sorted({g[0] for g in games(po)}) if str(w) not in old and sides(po, w)]
        if not want:
            continue
        src = next((p for p in (ROOT / f"data-{year}.json", ROOT / "data.json") if p.exists()))
        players = {i: {"n": n, "p": p} for i, (n, p) in po.get("pl", {}).items()} | json.loads(src.read_text(encoding="utf-8"))["players"]
        tables = tables or stats.id_tables()
        plays = [r for r in stats.rows(stats.fetch("pbp", year)) if r["season_type"] == "REG" and int(r["week"]) in want]
        dropped = {int(r["week"]) for r in stats.rows(stats.fetch("drops", year)) if r["game_type"] == "REG"}
        for w in want:
            pbp = [r for r in plays if int(r["week"]) == w]
            if len({r["game_id"] for r in pbp}) < 13 or w not in dropped:  # Woche bei nflverse noch nicht vollständig
                print(f"{year}, Woche {w}: Spielzüge noch nicht vollständig, kommt beim nächsten Lauf.")
                continue
            *_, ev = stats.season({"players": players, "weeks": [sides(po, w)]}, year, *tables, weeks=[w], pbp=pbp)
            old[str(w)] = ev
        if not old:
            continue
        path.write_text(json.dumps(old, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(f"{year}: {path.name}, Wochen {', '.join(old)}")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # Zusatz: ein Fehler hier darf das Update nicht stoppen
        print(f"Playoff-Spielzüge nicht geholt: {e!r}")
