#!/usr/bin/env python3
"""Holt neue Daten von Sleeper und schreibt src/data.json.
Aufruf: SLEEPER_LEAGUE_ID=... python3 update.py   (danach: python3 build.py)
Es werden keine Benutzernamen geholt oder gespeichert.

Automatisch: Spieltage, Tabelle, Punkte, Spieler, Draft, Ranglisten, All-Star-Teams.
Awards rechnet build.py (awards.py). Noch fest (Stand Ende Regular Season 2026): Folientexte, Redzone-/Stopp-Werte."""
import collections, datetime, json, os, sys, urllib.request
from pathlib import Path

API = "https://api.sleeper.app/v1"
FILE = Path(__file__).parent / "src" / "data.json"
LAST_WEEK = 14  # Ende der Regular Season
POS = ("QB", "RB", "WR", "TE", "K", "DEF")
MK = {"pts": None, "td": ("pass_td", "rush_td", "rec_td"), "rushyd": ("rush_yd",), "recyd": ("rec_yd",),
      "passyd": ("pass_yd",), "rec": ("rec",), "tgt": ("rec_tgt",), "fum": ("fum",), "fuml": ("fum_lost",),
      "int": ("pass_int",), "fgm": ("fgm",), "sack": ("sack",), "dint": ("int",)}


def get(path):
    with urllib.request.urlopen(f"{API}/{path}", timeout=60) as r:
        return json.load(r)


def main():
    lid = os.environ.get("SLEEPER_LEAGUE_ID", "").strip()
    if not lid:
        sys.exit("SLEEPER_LEAGUE_ID fehlt.")
    old = json.loads(FILE.read_text(encoding="utf-8"))
    state, league = get("state/nfl"), get(f"league/{lid}")
    season = league["season"]
    if season != old.get("season", "2026"):
        sys.exit(f"Neue Saison ({season}): Texte passen dann nicht mehr. Erst die App umstellen.")
    if season < state["season"] or state["season_type"] == "post":
        n = LAST_WEEK
    elif state["season_type"] == "regular":
        n = min(LAST_WEEK, state["week"] - 1)
    else:
        n = 0
    if n < 1:
        print("Noch keine fertige Spielwoche.")
        return

    new = compute(lid, league, n, old, get("players/nfl"))
    save(FILE, old, new, f"Daten bis Woche {n} aktualisiert.")


def compute(lid, league, n, old, meta, team=None):
    """team: ordnet Sleeper-Kadernummern den Teamnummern der App zu."""
    season = league["season"]
    team = team or {i: i - 1 for i in range(1, 11)}
    score = league["scoring_settings"]
    weeks_raw = range(1, n + 1)
    matchups = {w: get(f"league/{lid}/matchups/{w}") for w in weeks_raw}
    stats = {w: get(f"stats/nfl/regular/{season}/{w}") for w in weeks_raw}
    points = {}
    for w in weeks_raw:
        points[w] = {p: round(sum(score.get(k, 0) * v for k, v in s.items() if isinstance(v, (int, float))), 2)
                     for p, s in stats[w].items()}
        for m in matchups[w]:  # offizielle Liga-Punkte gehen vor
            points[w].update(m["players_points"] or {})

    position = lambda i: meta.get(i, {}).get("position")
    players = {}

    def pl(i):
        if i not in players:
            p, before = meta.get(i, {}), old["players"].get(i, {})
            if p.get("position") == "DEF" or not i.isdigit():
                name, pos = f"{p.get('first_name', '')} {p.get('last_name', i)} (D/ST)".strip(), "DEF"
            else:
                name, pos = p.get("full_name") or before.get("n") or i, p.get("position") or before.get("p") or "?"
            w = [round(points[k].get(i, 0), 2) for k in weeks_raw]
            players[i] = {"n": name, "p": pos, "t": p.get("team") or "", "w": w, "tot": round(sum(w), 1)}
        return i

    weeks = []
    for w in weeks_raw:
        games = collections.defaultdict(list)
        for m in matchups[w]:
            games[m["matchup_id"]].append({
                "t": team[m["roster_id"]], "pts": round(m["points"], 2),
                "s": [pl(x) for x in m["starters"] if x != "0"],
                "b": [pl(x) for x in m["players"] if x not in m["starters"]]})
        weeks.append([games[k] for k in sorted(games)])

    draft_id = get(f"league/{lid}/drafts")[0]["draft_id"]
    draft = [{"n": p["pick_no"], "r": p["round"], "t": team[p["roster_id"]], "id": pl(p["player_id"])}
             for p in get(f"draft/{draft_id}/picks")]

    # beste Aufstellung je Woche: aus allen Spielern und nur aus freien
    stars = []
    for w in weeks_raw:
        rostered = {x for m in matchups[w] for x in m["players"]}
        result = {}
        for key, free in (("all", False), ("free", True)):
            pool = sorted([(v, i) for i, v in points[w].items()
                           if not i.startswith("TEAM") and position(i) in POS and not (free and i in rostered)], reverse=True)
            used = []
            for slot in ["QB", "RB", "RB", "WR", "WR", "TE", "FLEX", "K", "DEF"]:
                ok = ("RB", "WR", "TE") if slot == "FLEX" else (slot,)
                _, i = next((v, i) for v, i in pool if position(i) in ok and i not in [u[1] for u in used])
                used.append((slot, i))
            result[key] = [[s, pl(i)] for s, i in used]
        stars.append(result)

    for i in list(old["players"]):  # in festen Awards erwähnte Spieler behalten
        pl(i)

    # Saisonrang gegen alle NFL-Spieler
    total = collections.Counter()
    for w in weeks_raw:
        for i, v in points[w].items():
            if not i.startswith("TEAM") and position(i) in POS:
                total[i] += v
    total = {i: round(v, 1) for i, v in total.items()}
    by_pos = collections.defaultdict(list)
    for i, v in total.items():
        by_pos[position(i)].append(v)
    for i, p in players.items():
        v, same = total.get(i, 0), by_pos.get(p["p"], [])
        p["ro"] = 1 + sum(x > v for x in total.values())
        p["rp"] = 1 + sum(x > v for x in same)
        p["no"], p["np"] = len(total), len(same)

    # Werte für Notable Stats und Baukasten
    ps = {}
    for i, p in players.items():
        for w in weeks_raw:
            s = stats[w].get(i, {})
            row = []
            for key, fields in MK.items():
                defense = key in ("sack", "dint")
                skip = fields is None or (p["p"] == "DEF") != defense or (key == "int" and p["p"] != "QB")
                row.append(0 if skip else sum(s.get(x, 0) for x in fields))
            if any(row):
                ps.setdefault(i, {})[str(w - 1)] = [int(v) if v == int(v) else v for v in row]

    # Teamwerte (nur Startelf)
    keys = ["td", "fum", "fuml", "int", "fgm", "fga", "fg50", "dint", "sack"]
    tm = [dict.fromkeys(keys, 0) for _ in range(10)]
    for w in weeks_raw:
        for m in matchups[w]:
            t = tm[team[m["roster_id"]]]
            for i in m["starters"]:
                s = stats[w].get(i, {})
                g = lambda k: s.get(k, 0)
                if position(i) == "DEF":
                    t["dint"] += g("int"); t["sack"] += g("sack")
                    continue
                t["td"] += g("rush_td") + g("rec_td") + g("pass_td")
                t["fum"] += g("fum"); t["fuml"] += g("fum_lost")
                if position(i) == "QB":
                    t["int"] += g("pass_int")
                if position(i) == "K":
                    t["fgm"] += g("fgm"); t["fga"] += g("fga"); t["fg50"] += g("fgm_50p")

    # Die Traumehe: meiste Punkte für das eigene Team
    own = {}
    for w, games in enumerate(weeks):
        for game in games:
            for side in game:
                for i in side["s"]:
                    if players[i]["p"] not in ("K", "DEF"):
                        own[i, side["t"]] = own.get((i, side["t"]), 0) + players[i]["w"][w]
    pk = dict(old["pk"])
    pk["pts"] = [[round(v, 1), i, t, ""] for (i, t), v in sorted(own.items(), key=lambda x: -x[1])[:10]]

    return dict(old, weeks=weeks, players=players, draft=draft, stars=stars, ps=ps, tm=tm, pk=pk)


def save(path, old, new, message):
    norm = lambda d: json.loads(json.dumps({k: v for k, v in d.items() if k != "updated"}))
    if norm(new) == norm(old):
        print("Keine Änderungen.")
        return
    new["updated"] = datetime.date.today().strftime("%d.%m.%Y")
    text = json.dumps(new, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    path.write_text(text, encoding="utf-8")
    print(message)


if __name__ == "__main__":
    main()
