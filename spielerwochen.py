#!/usr/bin/env python3
"""Woche-für-Woche-Werte jedes Spielers wie bei Sleeper (Gegner, Snaps, Passing, Rushing, Receiving, Returns, Kicker).
Aufruf im Projektordner: python3 spielerwochen.py   (danach: python3 build.py)
Quelle: nflverse Play-by-Play und Snap Counts (wie stats.py). Yards, Catches, Targets, Interceptions, FG und
verlorene Fumbles kommen von Sleeper (data*.json "ps"), wo es sie gibt, damit sie zu den Punkten passen. Schreibt src/pw-JAHR.json, build.py hängt es als D.pw an.

Je Spieler (Sleeper-ID) und Woche (0 = Woche 1) eine Liste, Nullen am Ende weggelassen:
  0 Gegner ("@SF" = auswärts, "Bye" = spielfrei), 1 Snap-% (None = nicht gespielt),
  2-6 Passing: Completions, Versuche, Yards, TD, Interceptions
  7-9 Rushing: Läufe, Yards, TD
  10-13 Receiving: Targets, Catches, Yards, TD
  14-18 Returns: Kick Returns, KR-Yards, Punt Returns, PR-Yards, Special-Teams-TD
  19-22 Kicker: FG getroffen, FG Versuche, Extrapunkte getroffen, Extrapunkt-Versuche
  23 verlorene Fumbles"""
import collections, json, sys
from pathlib import Path
sys.dont_write_bytecode = True
import stats as st

ROOT = Path(__file__).parent / "src"
F = 24


def schedule(year):
    """Team -> Woche -> (Gegner, Heimspiel) aus den Spielzügen."""
    out = collections.defaultdict(dict)
    seen = set()
    for r in st.rows(st.fetch("pbp", year)):
        g = r["game_id"]
        if g in seen or r["season_type"] != "REG":
            continue
        seen.add(g)
        w, h, a = int(r["week"]), r["home_team"], r["away_team"]
        out[h][w], out[a][w] = (a, True), (h, False)
    return out


def season(d, year, sl, pfr):
    P = d["players"]
    weeks = len(d["weeks"])
    gs = {g: i for i, g in sl.items() if i in P}  # GSIS -> Sleeper (nur Spieler der App)
    rows = collections.defaultdict(lambda: [0] * F)  # (gsis, Woche) -> Werte
    team = {}  # (gsis, Woche) -> NFL-Team
    snaps = {}
    try:
        for r in st.rows(st.fetch("snaps", year)):
            if r["game_type"] != "REG":
                continue
            g = pfr.get(r["pfr_player_id"])
            if g in gs:
                w = int(r["week"])
                team[g, w] = st.DEF_ABBR.get(r["team"], r["team"])
                pct = st.num(r["st_pct"]) if P[gs[g]]["p"] == "K" else st.num(r["offense_pct"])
                snaps[g, w] = round(pct * 100) if pct <= 1 else round(pct)
    except Exception as e:  # Snap-Daten kommen bei nflverse manchmal später
        print(f"{year}: keine Snap-Daten ({e})")
    n = st.num
    for r in st.rows(st.fetch("pbp", year)):
        if r["season_type"] != "REG" or r["play_type"] in ("no_play", "") or n(r["two_point_attempt"]):
            continue
        w = int(r["week"])
        if w > weeks:
            continue
        td = r["td_player_id"]

        def add(g, k, v):
            if g in gs and v:
                rows[g, w][k] += v
                team.setdefault((g, w), r["posteam"] if k < 14 or k > 18 else r["defteam"])
        p, ru, re_ = r["passer_player_id"], r["rusher_player_id"], r["receiver_player_id"]
        if n(r["pass_attempt"]) and not n(r["sack"]):
            add(p, 3, 1); add(p, 2, n(r["complete_pass"])); add(p, 4, n(r["passing_yards"]))
            add(p, 5, n(r["pass_touchdown"])); add(p, 6, n(r["interception"]))
            if re_:
                add(re_, 10, 1); add(re_, 11, n(r["complete_pass"])); add(re_, 12, n(r["receiving_yards"]))
                add(re_, 13, 1 if n(r["pass_touchdown"]) and td == re_ else 0)
        if n(r["rush_attempt"]) and ru:
            add(ru, 7, 1); add(ru, 8, n(r["rushing_yards"])); add(ru, 9, 1 if n(r["rush_touchdown"]) and td == ru else 0)
        for col, k in (("kickoff_returner_player_id", 14), ("punt_returner_player_id", 16)):
            g = r[col]
            if g:
                add(g, k, 1); add(g, k + 1, n(r["return_yards"]))
                add(g, 18, 1 if n(r["return_touchdown"]) and td == g else 0)
        k = r["kicker_player_id"]
        if r["play_type"] == "field_goal":
            add(k, 20, 1); add(k, 19, 1 if r["field_goal_result"] == "made" else 0)
        if r["play_type"] == "extra_point":
            add(k, 22, 1); add(k, 21, 1 if r["extra_point_result"] == "good" else 0)
        if n(r["fumble_lost"]):
            add(r["fumbled_1_player_id"], 23, 1)
    sched = schedule(year)
    out = {}
    for i, p in P.items():
        g = sl.get(i)
        if p["p"] == "DEF":
            tm = st.DEF_ABBR.get(i, i)
            known = {w: tm for w in range(1, weeks + 1)}
        else:
            known = {w: team[g, w] for w in range(1, weeks + 1) if (g, w) in team}
        if not known:
            continue
        wk = {}
        for w in range(1, weeks + 1):
            tm = known.get(w) or known.get(min(known, key=lambda x: abs(x - w)))
            opp = sched.get(tm, {}).get(w)
            row = list(rows.get((g, w), [0] * F)) if g else [0] * F
            row = [round(v) if isinstance(v, float) else v for v in row]
            row[0] = ("" if opp[1] else "@") + opp[0] if opp else "Bye"
            row[1] = snaps.get((g, w))
            ps = d.get("ps", {}).get(i, {}).get(str(w - 1))
            if ps and p["p"] != "DEF":  # wo Sleeper selbst zählt, gelten Sleepers Werte (eine Quelle, wie die Punkte)
                for k, j in ((8, 2), (12, 3), (4, 4), (11, 5), (10, 6), (23, 8), (6, 9), (19, 10)):
                    row[k] = ps[j]
            while len(row) > 2 and row[-1] == 0:
                row.pop()
            wk[str(w - 1)] = row
        out[i] = wk
    return out


def main():
    sl, pfr = st.id_tables()[:2]
    for f in sorted(ROOT.glob("data*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        year = d.get("season", "2026")
        pw = season(d, year, sl, pfr)
        (ROOT / f"pw-{year}.json").write_text(json.dumps(pw, ensure_ascii=False, separators=(",", ":"), sort_keys=True), encoding="utf-8")
        print(f"{year}: {len(pw)} Spieler")


if __name__ == "__main__":
    main()
