#!/usr/bin/env python3
"""Spielzug-Statistiken für alle Saisons, nach denselben Regeln.
Aufruf im Projektordner: python3 stats.py   (danach: python3 build.py)

Quelle: nflverse (frei über GitHub): Play-by-Play, Spieler-IDs und die Drops von Pro Football Reference.
Gezählt werden nur Spieler in der Startelf, Woche 1-14 der Regular Season.

Schreibt in jede src/data*.json:
  ts  Teamwerte (Touchdowns, Yards, Fumbles, Targets, Red Zone, Endzone, Kicker, Defense, Drops, Drives)
  sp  Stopps in den letzten 5 Yards
  pk  Spieler-Ranglisten fum, stop, catch, drops, sneak (pts kommt aus update.py)
  nb  Karten für Notable Stats (Chancentod, Sack-Magnet ...)
Schreibt außerdem src/events-JAHR.json: die Einzelfälle hinter den Teamwerten (Belege für kennzahlen.py),
  je Art eine Liste [Woche, Team, Sleeper-ID, Zusatz ...]. Nicht in den App-Seiten, damit die klein bleiben."""
import collections, csv, gzip, json, re, sys, tempfile, urllib.request
from pathlib import Path

ROOT = Path(__file__).parent / "src"
LAST_WEEK = 14
NFLVERSE = "https://github.com/nflverse/nflverse-data/releases/download"
FILES = {"pbp": NFLVERSE + "/pbp/play_by_play_{y}.csv.gz", "drops": NFLVERSE + "/pfr_advstats/advstats_week_rec_{y}.csv",
         "players": NFLVERSE + "/players/players.csv", "snaps": NFLVERSE + "/snap_counts/snap_counts_{y}.csv",
         "injuries": NFLVERSE + "/injuries/injuries_{y}.csv",
         "ids": "https://raw.githubusercontent.com/dynastyprocess/data/master/files/db_playerids.csv"}
CACHE = Path(tempfile.gettempdir()) / "ffpl-nflverse"
DEF_ABBR = {"LAR": "LA", "JAC": "JAX", "WSH": "WAS"}  # Sleeper-Kürzel -> nflverse


def fetch(kind, year=""):
    url = FILES[kind].format(y=year)
    path = CACHE / url.rsplit("/", 1)[1]
    if not path.exists():
        CACHE.mkdir(exist_ok=True)
        print("Lade", path.name)
        with urllib.request.urlopen(url, timeout=300) as r:
            path.write_bytes(r.read())
    return path


def rows(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as f:
        yield from csv.DictReader(f)


norm = lambda n: re.sub(r"[^a-z]", "", re.sub(r" (jr|sr|ii|iii|iv|v)\.?$", "", (n or "").lower()))
num = lambda x: float(x) if x not in ("", "NA", None) else 0.0


def id_tables():
    """Sleeper-ID -> GSIS-ID (NFL) und PFR-ID -> GSIS-ID."""
    sl, pfr, byname, full = {}, {}, collections.defaultdict(set), {}
    for r in rows(fetch("ids")):
        g = r["gsis_id"]
        if g in ("", "NA"):
            continue
        if r["sleeper_id"] not in ("", "NA"):
            sl[r["sleeper_id"]] = g
        if r["pfr_id"] not in ("", "NA"):
            pfr[r["pfr_id"]] = g
    for r in rows(fetch("players")):
        g = r["gsis_id"]
        if not g:
            continue
        if r["pfr_id"]:
            pfr.setdefault(r["pfr_id"], g)
        byname[norm(r["display_name"]), r["position"]].add(g)
        full[g] = r["display_name"]
    return sl, pfr, byname, full


def season(d, year, sl, pfr, byname, full, weeks=range(1, LAST_WEEK + 1), pbp=None):
    """weeks = NFL-Wochen zu d["weeks"] (Playoffs: siehe playoffstats.py), pbp = schon geladene Spielzüge dieser Wochen."""
    P, weeks = d["players"], list(weeks)

    def gsis(i):
        if i in sl:
            return sl[i]
        c = byname.get((norm(P[i]["n"]), P[i]["p"]), set())
        return next(iter(c)) if len(c) == 1 else None

    # Startelf je Woche: NFL-ID -> Team der App, Sleeper-ID zurück, Position
    start, back, defs, dback, missing = {}, {}, {}, {}, set()
    for w, games in zip(weeks, d["weeks"]):
        start[w], defs[w], dback[w] = {}, {}, {}
        for game in games:
            for side in game:
                for i in side["s"]:
                    if P[i]["p"] == "DEF":
                        defs[w][DEF_ABBR.get(i, i)] = side["t"]
                        dback[w][DEF_ABBR.get(i, i)] = i
                        continue
                    g = gsis(i)
                    if g:
                        start[w][g], back[g] = side["t"], i
                    elif P[i]["p"] in ("QB", "RB", "WR", "TE", "K"):
                        missing.add(P[i]["n"])
    if missing:
        print(f"  {year}: ohne NFL-ID (nicht gezählt):", ", ".join(sorted(missing)))
    pos = lambda g: P[back[g]]["p"]

    T = collections.defaultdict(lambda: [0] * 10)
    sp = collections.defaultdict(lambda: [0] * 10)
    pl = collections.defaultdict(collections.Counter)  # (NFL-ID, Team) -> Werte
    ev = collections.defaultdict(list)  # Einzelfälle: Art -> [Woche, Team, Sleeper-ID, Zusatz ...]
    plays = pbp if pbp is not None else [r for r in rows(fetch("pbp", year)) if r["season_type"] == "REG" and int(r["week"]) in weeks]

    def info(r):
        if num(r["two_point_attempt"]) or r["play_type"] not in ("run", "pass") or num(r["qb_kneel"]) or num(r["qb_spike"]):
            return None
        if num(r["rush_attempt"]) and r["rusher_player_id"]:
            return r["rusher_player_id"], "run"
        if num(r["pass_attempt"]) and not num(r["sack"]) and r["receiver_player_id"]:
            return r["receiver_player_id"], "pass"

    td = lambda r: num(r["rush_touchdown"]) + num(r["pass_touchdown"]) > 0
    for r in plays:
        w, S = int(r["week"]), start[int(r["week"])]
        if num(r["two_point_attempt"]):
            continue
        # Defense der Startelf
        dt = defs[w].get(r["defteam"])
        if dt is not None:
            T["dint"][dt] += num(r["interception"]) > 0
            T["sack"][dt] += num(r["sack"]) > 0
            for kind in ("interception", "sack"):
                if num(r[kind]):
                    ev["dint" if kind == "interception" else "sack"].append([w, dt, dback[w][r["defteam"]]])
            T["deftd"][dt] += (num(r["interception"]) or num(r["fumble_lost"])) and r["td_team"] == r["defteam"]
            if (num(r["interception"]) or num(r["fumble_lost"])) and r["td_team"] == r["defteam"]:
                ev["deftd"].append([w, dt, dback[w][r["defteam"]], "Interception" if num(r["interception"]) else "Fumble"])
        # Kicker
        k = S.get(r["kicker_player_id"])
        if k is not None and num(r["field_goal_attempt"]):
            made, dist = r["field_goal_result"] == "made", num(r["kick_distance"])
            T["fga"][k] += 1; T["fgm"][k] += made; T["fg50"][k] += made and dist >= 50; T["fg55"][k] += made and dist >= 55
            ev["fg"].append([w, k, back[r["kicker_player_id"]], int(dist), int(made)])
        # Quarterback
        q = S.get(r["passer_player_id"])
        if q is not None and pos(r["passer_player_id"]) == "QB" and r["play_type"] in ("pass", "qb_spike"):
            c = pl[r["passer_player_id"], q]
            if num(r["sack"]):
                c["sacked"] += 1
            elif num(r["pass_attempt"]):
                T["att"][q] += 1; T["cmp"][q] += num(r["complete_pass"]) > 0
                c["att"] += 1; c["cmp"] += num(r["complete_pass"]) > 0
                if num(r["interception"]):
                    T["int"][q] += 1; c["int"] += 1; c["pick6"] += r["td_team"] == r["defteam"]
                    ev["int"].append([w, q, back[r["passer_player_id"]], int(r["td_team"] == r["defteam"])])
            if num(r["pass_touchdown"]):
                T["td"][q] += 1; ev["td"].append([w, q, back[r["passer_player_id"]]])
        # Fumbles
        for n in ("1", "2"):
            g = r[f"fumbled_{n}_player_id"]
            t = S.get(g)
            if t is not None:
                lost = bool(num(r["fumble_lost"])) and r["fumble_recovery_1_team"] != r[f"fumbled_{n}_team"]
                T["fum"][t] += 1; T["fuml"][t] += lost
                pl[g, t]["fum"] += 1; pl[g, t]["lost"] += lost
                ev["fum"].append([w, t, back[g], int(lost)])
        i = info(r)
        if not i:
            continue
        g, kind = i
        t = S.get(g)
        if t is None:
            continue
        p, c, y = pos(g), pl[g, t], num(r["yardline_100"])
        catch = bool(num(r["complete_pass"]))
        if kind == "run":
            c["runs"] += 1; c["nogain"] += num(r["yards_gained"]) <= 0
            if p == "RB":
                T["rbyd"][t] += num(r["rushing_yards"]); c["rushyd"] += num(r["rushing_yards"])
            if num(r["rush_touchdown"]):
                T["td"][t] += 1; T["rushtd"][t] += 1; c["rushtd"] += 1; ev["td"].append([w, t, back[g]])
        else:
            T["tgt_" + p][t] += 1; T["rec_" + p][t] += catch
            c["tgt"] += 1; c["rec"] += catch
            if p == "WR":
                T["wryd"][t] += num(r["receiving_yards"]); c["recyd"] += num(r["receiving_yards"])
            if num(r["pass_touchdown"]):
                T["td"][t] += 1; c["td"] += 1; ev["td"].append([w, t, back[g]])
            if r["air_yards"] not in ("", "NA") and num(r["air_yards"]) >= y:
                T["ez"][t] += 1; T["ez_" + p][t] += 1; T["eztd"][t] += td(r); T["eztd_" + p][t] += td(r)
                ev["ez"].append([w, t, back[g], int(td(r))])
        if y <= 20 and (kind == "run" or catch):
            T["rz"][t] += 1; T["rz_" + p][t] += 1; T["rztd"][t] += td(r)
            ev["rz"].append([w, t, back[g], int(td(r))])
        end = y - num(r["yards_gained"])
        if not td(r) and (kind == "run" or catch) and not num(r["fumble_lost"]) and 0 < end <= 5:
            sp["all"][t] += 1; sp["one"][t] += end <= 1; sp[f"{kind}_{p}"][t] += 1
            ev["stop"].append([w, t, back[g], int(end), kind])
            c["stop"] += 1

    # Drives mit Stopp in den letzten 5 Yards: Wer machte danach den Touchdown?
    opp = {w: {side["t"]: other["t"] for game in games for side, other in ((game[0], game[1]), (game[1], game[0]))}
           for w, games in zip(weeks, d["weeks"])}
    drives = collections.defaultdict(list)
    for r in plays:
        drives[r["game_id"], r["fixed_drive"]].append(r)
    for (gid, drive), d_ in drives.items():
        w = int(d_[0]["week"])
        S = start[w]
        scorer = next((info(r) for r in d_ if td(r) and info(r)), None)
        done = {}
        for r in d_:
            i = info(r)
            if not i or S.get(i[0]) is None:
                continue
            g, kind = i
            end = num(r["yardline_100"]) - num(r["yards_gained"])
            if (kind == "run" or num(r["complete_pass"])) and not td(r) and 0 < end <= 5 and not num(r["fumble_lost"]):
                t = S[g]
                if t in done:
                    done[t]["one"] |= end <= 1
                    continue  # je Team und Drive nur einmal
                done[t] = {"g": g, "one": end <= 1, "q": r["qtr"]}
        sneaked = False
        for t, x in done.items():
            T["drv"][t] += 1
            T["drv1"][t] += x["one"]
            if not scorer:
                T["stopnotd"][t] += 1
                T["stopnotd1"][t] += x["one"]
                how = "kein Touchdown"
            elif scorer[0] == x["g"]:
                T["tdsame"][t] += 1
                how = "Touchdown selbst"
            elif S.get(scorer[0]) == t:
                T["tdother"][t] += 1
                how = "Touchdown eines Teamkollegen"
            else:
                T["sneak"][t] += 1  # Touchdown eines Spielers, der nicht in der eigenen Startelf stand
                T["sneakopp"][t] += S.get(scorer[0]) == opp[w].get(t)
                T["robbed"][t] += S.get(scorer[0]) is not None  # Schütze war Starter eines anderen Teams (Spiegelbild von steal, Award Snitched)
                sneaked = True
                how = "Touchdown weggeschnappt"
            # Schütze: Sleeper-ID, wenn er irgendwann Starter war, sonst leer; Name immer aus nflverse (Feld 7), Viertel des Stopps (Feld 8)
            ev["drv"].append([w, t, back[x["g"]], how, back.get(scorer[0], "") if scorer else "", S.get(scorer[0], -1) if scorer else -1,
                              f"{gid}-{drive}", full.get(scorer[0], "") if scorer else "", int(num(x["q"]))])
        if sneaked and S.get(scorer[0]) is not None:  # Sneaky Pete: Starter holt den TD, den ein Starter eines anderen Teams fast hatte (je Drive einmal)
            pl[scorer[0], S[scorer[0]]]["sneak"] += 1
            T["steal"][S[scorer[0]]] += 1  # dasselbe je Team des Schützen (Award Sneaky Pete)

    # Drops (Pro Football Reference)
    for r in rows(fetch("drops", year)):
        if r["game_type"] != "REG" or int(r["week"]) not in weeks:
            continue
        g = pfr.get(r["pfr_player_id"])
        t = start[int(r["week"])].get(g)
        if t is not None and num(r["receiving_drop"]):
            T["drops"][t] += int(num(r["receiving_drop"]))
            pl[g, t]["drops"] += int(num(r["receiving_drop"]))
            ev["drop"].append([int(r["week"]), t, back[g], int(num(r["receiving_drop"]))])

    # Werte je Spieler und Team (nur Startelf): Belege der Ranglisten, Summe je Team = Teamwert oben
    # Felder: Team, Sleeper-ID, Anspiele, Catches, Receiving Yards (nur WR), Rushing Yards (nur RB), Rushing-TDs, Completions, Pass-Versuche
    ev["ply"] = sorted([t, back[g], c["tgt"], c["rec"], int(round(c["recyd"])), int(round(c["rushyd"])), c["rushtd"], c["cmp"], c["att"]]
                       for (g, t), c in pl.items() if g in back and (c["tgt"] or c["rushtd"] or c["rushyd"] or c["att"]))
    ts = {k: [int(round(x)) for x in v] for k, v in T.items()}
    for k in ("td", "rushtd", "fum", "fuml", "att", "cmp", "int", "rbyd", "wryd", "fgm", "fga", "fg50", "fg55", "dint", "sack",
              "deftd", "drops", "steal", "rz", "rztd", "ez", "eztd", "drv", "drv1", "stopnotd", "stopnotd1", "tdsame", "tdother", "sneak", "sneakopp", "robbed") + tuple(
              f"{a}_{p}" for a in ("tgt", "rec", "rz", "ez", "eztd") for p in ("RB", "WR", "TE")):
        ts.setdefault(k, [0] * 10)
    spd = {k: [int(x) for x in v] for k, v in sp.items()}
    for k in ("all", "one", "run_RB", "run_QB", "run_WR", "pass_RB", "pass_WR", "pass_TE"):
        spd.setdefault(k, [0] * 10)

    # Spieler-Ranglisten
    def top(val, note, ok=lambda c: True, rev=True):
        l = [(val(c), back[g], t, note(c)) for (g, t), c in pl.items() if ok(c) and g in back]
        l.sort(key=lambda x: (-x[0] if rev else x[0], x[1]))
        return [list(x) for x in l[:10]]

    pk = dict(d.get("pk") or {})
    pk["fum"] = top(lambda c: c["fum"], lambda c: f"{c['lost']} verloren", lambda c: c["fum"])
    pk["stop"] = top(lambda c: c["stop"], lambda c: "", lambda c: c["stop"])
    pk["catch"] = top(lambda c: round(c["rec"] / c["tgt"] * 100, 1), lambda c: f"{c['rec']} von {c['tgt']}",
                      lambda c: c["tgt"] >= 30, rev=False)
    pk["drops"] = top(lambda c: c["drops"], lambda c: "", lambda c: c["drops"])
    pk["sneak"] = top(lambda c: c["sneak"], lambda c: "", lambda c: c["sneak"])

    # Karten für Notable Stats: [Überschrift, Team, große Zeile, Text]
    best = lambda key, ok=lambda c: True: max(((c[key], g, t) for (g, t), c in pl.items() if ok(c) and g in back),
                                               default=(0, None, None), key=lambda x: (x[0], x[1]))
    name = lambda g: P[back[g]]["n"]
    nb = []
    for c in pl.values():
        c["miss"] = c["tgt"] - c["rec"]
    v, g, t = best("miss")
    if v:
        c = pl[g, t]
        nb.append(["Chancentod", t, f"{name(g)}: {v} Bälle nicht gefangen",
                   f"{c['tgt']} Anspiele, {c['rec']} Catches, {'immerhin ' if c['td'] else ''}{c['td']} Touchdown{'' if c['td'] == 1 else 's'}."])
    v, g, t = best("tgt", lambda c: c["td"] == 0)
    if v:
        nb.append(["Viel Lärm um nichts", t, f"{name(g)}: {v} Anspiele, 0 Touchdowns", f"{pl[g, t]['rec']} Catches, aber nie in der Endzone."])
    for c in pl.values():
        c["nogainq"] = c["nogain"] / c["runs"] if c["runs"] >= 100 else 0
    q, g, t = best("nogainq")
    if q:
        c = pl[g, t]
        v = c["nogain"]
        nb.append(["Wand im Weg", t, f"{name(g)}: {v} Läufe ohne Raumgewinn",
                   f"Das sind {round(v / c['runs'] * 100)} % seiner {c['runs']} Läufe in der Startelf."])
    v, g, t = best("sacked")
    if v:
        nb.append(["Sack-Magnet", t, f"{name(g)}: {v} Mal gesackt", "So oft wie kein anderer Starter."])
    v, g, t = best("pick6")
    if v:
        nb.append(["Falsche Richtung", t, f"{name(g)}: {v} Pick-Six{'es' if v > 1 else ''}",
                   f"{'Zwei' if v == 2 else v} Interceptions, die direkt zum Gegner-Touchdown wurden." if v > 1
                   else "Eine Interception, die direkt zum Gegner-Touchdown wurde."])
    return ts, spd, pk, nb, dict(ev)


def one_source(d):
    """Eine Quelle je Statistik (Wunsch Betreiber 17.12.): Touchdowns zählen nach Sleeper (wie die Spieler-Einzelfälle),
    Fumbles und verlorene Fumbles nach den Spielzügen (wie die Fumble-Einzelfälle). Gilt für Ranglisten, Folien, Awards und Detailseiten."""
    tm, ts = d.get("tm"), d.get("ts")
    if not tm or not ts:
        return d
    ts["td"] = [int(round(tm[t]["td"])) for t in range(len(tm))]
    for k in ("fum", "fuml"):
        if k in ts:
            for t in range(len(tm)):
                tm[t][k] = ts[k][t]
    return d


def main():
    sl, pfr, byname, full = id_tables()
    files = [ROOT / "data.json"] + sorted(ROOT.glob("data-*.json"))
    want = set(sys.argv[1:])
    for path in files:
        d = json.loads(path.read_text(encoding="utf-8"))
        year = d.get("season", "2026")
        if want and year not in want:
            continue
        d["ts"], d["sp"], d["pk"], d["nb"], ev = season(d, year, sl, pfr, byname, full)
        one_source(d)
        (ROOT / f"events-{year}.json").write_text(json.dumps(ev, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        text = json.dumps(d, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
        path.write_text(text, encoding="utf-8")
        print(f"{year}: {path.name} aktualisiert.")


if __name__ == "__main__":
    main()
