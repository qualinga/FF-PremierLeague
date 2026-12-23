#!/usr/bin/env python3
"""Rekordbuch über alle Jahre: Liga-Rekorde (Bestenlisten) und Ranglisten (Summen, Quoten).
build.py ruft book() beim Bauen auf und legt das Ergebnis in jede Seite, src/rekord.js zeigt es an.

Regeln:
- Playoff-Spiele zählen mit (Betreiber 23.12.), auch der Flöten-Bowl. Die App zeigt „Gesamt“, „Regular Season“ oder „Playoffs“ und in
  „Gesamt“ den Anteil der Playoffs. Ein Playoff-Spiel zählt erst, wenn Sleeper den Sieger eingetragen hat (playoffstats.games).
- Kennzahlen, die auf 14 Wochen zugeschnitten sind (Draft, Bye, Spielplan, Wochenrang, Glückskonto ...), gibt es nur für die Regular Season.
- Ein neues Jahr kommt von selbst dazu, sobald es eine Datei src/data-JAHR.json gibt. Fehlt einem Jahr eine
  Kennzahl, bleibt das Jahr dort weg (die App nennt die fehlenden Jahre). Es wird nichts geschätzt.
- Eine angefangene Saison zählt bei Spiel- und Spieler-Rekorden mit, aber nicht bei Saison-Rekorden.
- Kennzahlen einer Flex-Position (RB, WR, TE) haben zusätzlich den Schnitt pro Start: alle Werte durch alle Starts, auch über mehrere Jahre.
- Quoten werden neu gerechnet (alle Treffer durch alle Versuche), nie als Schnitt der Jahresquoten.
- Aufschlüsselung nach Gegner und Spieler gibt es nur, wenn ihre Summe den Teamwert ergibt (parts prüft das).
- Siege, Punkte, Gegnerpunkte und Siege gegen alle stehen in der Ewigen Tabelle, nicht hier (keine Doppelungen).
Direkt aufgerufen (python3 rekorde.py) zeigt es den ersten Platz jedes Rekords."""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
import awards, playoffstats
from awards import SLOTS, Season, WEEKS, POS, label
from kennzahlen import PER, sum  # rechnet auf jeder Python-Version gleich

TOP = 10
ONE = {"QB": "Quarterback", "RB": "Running Back", "WR": "Wide Receiver", "TE": "Tight End", "K": "Kicker", "DEF": "Defense"}
# Kennzahlen, die woanders stehen oder sich nicht über Jahre zusammenfassen lassen
SKIP = {"wins", "pts", "pa", "allplay", "games", "chance"}
PLAYER = ("Spieler", "Quarterback", "Kicker", "Defense", "Angespielter Spieler", "Gestoppter Spieler")
# Welche Spalte der Belege den Wert enthält (sonst zählt jede Zeile einmal)
VALUE = ("Drops", "Sacks", "Yards", "Completions", "Targets", "Touches", "Würfe", "Stopps", "Touchdowns", "Punkte", "Liegen gelassen")
COUNT = {"fgm", "fg50", "fg55", "target", "reach", "flip_w", "flip_l", "close_w", "close_l", "luckwins", "top_w", "top_l"}


class Phase:
    """Alle Spiele eines Jahres in einer Phase ("reg" oder "po"), gleich aufgebaut, dazu Punkte, Position und Name der Spieler."""

    def __init__(self, y, d, po, phase):
        self.y, self.P = y, {i: {"n": n, "p": p} for i, (n, p) in (po or {}).get("pl", {}).items()} | d["players"]
        self.games, self.val = [], {}  # (Woche, Team, Gegner, Punkte, Punkte Gegner, Startelf, Bank, Name des Spiels)
        if phase == "reg":
            rounds = [(w + 1, a, b, "") for w, ms in enumerate(d["weeks"][:WEEKS]) for a, b in ms]
            for i, p in d["players"].items():
                for w, v in enumerate(p["w"][:WEEKS]):
                    self.val[i, w + 1] = v
        else:
            rounds = []
            for g in playoffstats.games(po):
                for ms in playoffstats.sides(po, g[0]):
                    if {ms[0]["t"], ms[1]["t"]} == {g[1], g[2]}:
                        rounds.append((g[0], *ms, self.title(po, g)))
            for w, lu in po.get("lu", {}).items() if po else []:
                for up in lu:
                    for x in (up["s"] + up["b"] if up else []):
                        if x:
                            self.val[x[0], int(w)] = x[1]
        for w, a, b, name in rounds:
            for m, o in ((a, b), (b, a)):
                self.games.append((w, m["t"], o["t"], m["pts"], o["pts"], [i for i in m["s"] if i in self.P], [i for i in m["b"] if i in self.P], name))

    @staticmethod
    def title(po, g):
        if g[5] == "l":
            return "Flöten-Bowl"
        last = max(x[0] or 0 for x in po["w"])
        return {1: "Finale", 3: "Spiel um Platz 3", 5: "Spiel um Platz 5"}.get(g[7]) or ("Halbfinale" if g[6] == last - 1 else "Viertelfinale" if g[6] == last - 2 else f"Runde {g[6]}")

    pos = lambda self, i: self.P[i]["p"]
    name = lambda self, i: label(self.P[i])
    pts = lambda self, i, w: self.val.get((i, w), 0)

    def best(self, s, b, w):
        """Bestmögliche Aufstellung, gleiche Rechnung wie awards.Season.best_lineup."""
        pool, used, total = sorted(s + b, key=lambda i: -self.pts(i, w)), set(), 0
        for slot in sorted(SLOTS, key=lambda s: s == "FLEX"):
            i = next((i for i in pool if i not in used and self.pos(i) in (("RB", "WR", "TE") if slot == "FLEX" else (slot,))), None)
            if i:
                used.add(i)
                total += self.pts(i, w)
        return total


def cases(F, ev):
    """Einzelfälle je Kennzahl für eine Phase: {Kennzahl: [(Team, Gegner, Spieler oder None, Wert, Nenner)]}.
    ev = Einzelfälle aus stats.py je Woche. Gleiche Regeln wie kennzahlen.py; `python3 rekorde.py` prüft das an der Regular Season."""
    C = {}
    add = lambda id, t, o, i, a, n=1: C.setdefault(id, []).append((t, o, None if i is None else F.name(i), a, n))
    opp = {(w, t): o for w, t, o, *_ in F.games}
    for w, t, o, a, b, s, bench, _ in F.games:
        for i in s:
            p, v = F.pos(i), F.pts(i, w)
            if p in POS:
                add("pos_" + p, t, o, i, v)
                add("posavg_" + p, t, o, i, v)
        if abs(a - b) < 10:
            add("close_w" if a > b else "close_l", t, o, None, 1)
            add("close_d", t, o, None, 1 if a > b else -1)
        if a < b:
            add("gap_avg", t, o, None, b - a)
        add("bench", t, o, None, F.best(s, bench, w) - a)
    if ev is None:
        return C
    for e in ev.get("fg", []):
        w, t, i, yd, ok = e
        add("fgm", t, opp[w, t], i, ok); add("fgq", t, opp[w, t], i, ok)
        for k in (50, 55):
            add(f"fg{k}", t, opp[w, t], i, int(ok and yd >= k))
    for kind, ids in (("drop", ["drops"]), ("fum", ["fuml", "fumq"]), ("rz", ["rzq"]), ("ez", ["ez_td", "ezq"])):
        for w, t, i, x, *_ in ev.get(kind, []):
            for id in ids:
                add(id, t, opp[w, t], i, x)
    for kind, id in (("fum", "fum"), ("int", "int"), ("dint", "dint"), ("sack", "sack"), ("deftd", "deftd"), ("td", "td"), ("rz", "rz"), ("ez", "ez"), ("stop", "st_all")):
        for e in ev.get(kind, []):
            w, t, i = e[:3]
            add(id, t, opp[w, t], i, 1)
            if kind in ("rz", "ez") and F.pos(i) in ("RB", "WR", "TE"):
                add(f"{id}_{F.pos(i)}", t, opp[w, t], i, 1)
            if kind == "stop":
                sub = {("run", "RB"): "st_rb", ("pass", "WR"): "st_wr", ("pass", "TE"): "st_te", ("pass", "RB"): "st_rbc", ("run", "QB"): "st_qb"}.get((e[4], F.pos(i)))
                if sub:
                    add(sub, t, opp[w, t], i, 1)
                if e[3] <= 1:
                    add("st1", t, opp[w, t], i, 1)
    stolen = set()
    for w, t, i, how, _, by, drive, *_ in ev.get("drv", []):
        add("drv", t, opp[w, t], i, 1)
        add("drvq", t, opp[w, t], i, int(how == "kein Touchdown")); add("sneakq", t, opp[w, t], i, int(how == "Touchdown weggeschnappt"))
        if how == "kein Touchdown":
            add("stopnotd", t, opp[w, t], i, 1)
        if how == "Touchdown weggeschnappt":
            add("sneak", t, opp[w, t], i, 1)
            if by >= 0:
                add("robbed", t, opp[w, t], i, 1)
                if drive not in stolen:  # je Drive einmal
                    stolen.add(drive)
                    add("steal", by, None, None, 1)
    drops = {}
    for w, t, i, x in ev.get("drop", []):
        drops[t, i] = drops.get((t, i), 0) + x
    # ply = Summen je Spieler; bei den Playoffs je Woche, deshalb ohne Gegner
    for t, i, tgt, rec, recyd, rushyd, rushtd, cmp_, att in ev.get("ply", []):
        p = F.pos(i)
        add("rushtd", t, None, i, rushtd)
        if p == "RB":
            add("rbyd", t, None, i, rushyd)
        if p == "WR":
            add("wryd", t, None, i, recyd)
        if p == "QB":
            add("cmp", t, None, i, cmp_); add("cmpq", t, None, i, cmp_, att)
        if p in ("RB", "WR", "TE") and tgt:
            add("tgt_" + p, t, None, i, tgt); add("cq_" + p, t, None, i, rec, tgt); add("catchq", t, None, i, rec, tgt)
            add("dropq", t, None, i, drops.get((t, i), 0), tgt)
    return C


# Diese Kennzahlen gibt es auch für die Playoffs. PBP = braucht die Spielzüge aus playoffstats.py
LINEUP = [f"{a}{p}" for a in ("pos_", "posavg_") for p in POS] + ["close_w", "close_l", "close_d", "gap_avg", "bench", "sd"]
PBP = (["fgm", "fgq", "fg50", "fg55", "drops", "fum", "fuml", "fumq", "int", "dint", "sack", "deftd", "rz", "rzq", "ez", "ez_td", "ezq", "st_all", "st_rb", "st_wr", "st_te",
        "st_rbc", "st_qb", "st1", "drv", "drvq", "sneakq", "stopnotd", "sneak", "robbed", "steal", "rushtd", "rbyd", "wryd", "cmp", "cmpq", "catchq", "dropq", "td"]
       + [f"{a}_{p}" for a in ("rz", "ez", "tgt", "cq") for p in ("RB", "WR", "TE")])


def book(seasons, PO=None, EV=None):
    """seasons: {Jahr: (Daten, Kennzahlen-Katalog)}, PO = playoffs.json, EV = {Jahr: po-events-JAHR.json}
    -> {"r": Rekorde, "s": Ranglisten, "p": Spielernamen, "g": Spiele je Team und Phase, "o": Jahre mit offenen Playoffs, "m": fehlende Spielzüge}"""
    PO, EV = PO or {}, EV or {}
    years = sorted(seasons)
    S = {y: Season(d) for y, (d, _) in seasons.items()}
    K = {y: k for y, (_, k) in seasons.items()}
    T = range(len(S[years[-1]].N))
    weeks = {y: min(WEEKS, len(seasons[y][0]["weeks"])) for y in years}
    F = {(y, ph): Phase(y, seasons[y][0], PO.get(y), ph) for y in years for ph in ("reg", "po")}
    full = [y for y in years if weeks[y] == WEEKS]
    # Playoffs zu Ende = alle Spiele im Turnierbaum entschieden
    done = [y for y in full if PO.get(y, {}).get("w") and all(g[4] is not None for g in PO[y]["w"] + PO[y]["l"])]
    names, index = [], {}

    def ref(name):
        if name not in index:
            index[name] = len(names)
            names.append(name)
        return index[name]

    side = {(y, w, t): (S[y].me(t, w), S[y].op(t, w)) for y in years for w in range(weeks[y]) for t in T}
    R = []
    MODES = {"all": ("reg", "po"), "reg": ("reg",), "po": ("po",)}

    def record(id, group, name, text, rows, high=True, good=True, d=2, only=()):
        """rows: Funktion(Phasen) -> [(Wert, Jahr, Woche oder 0, Team, Gegner oder None, Spieler oder None, Zusatz)].
        only = Phasen, für die es den Rekord gibt (leer = alle)."""
        tops = {}
        for mode, phases in MODES.items():
            if only and mode not in only:
                continue
            l = sorted(rows(phases), key=lambda r: (-r[0] if high else r[0], r[1], r[2], r[3], str(r[5])))
            if not l:
                continue
            # Gleichstand mit Platz 10 bleibt drin, solange die Liste überschaubar ist
            last = l[min(TOP, len(l)) - 1][0]
            top = [r for r in l if (r[0] >= last if high else r[0] <= last)]
            if len(top) > 2 * TOP:
                top = [r for r in l if r[0] != last][:TOP] if l[0][0] != last else l[:TOP]
            tops[mode] = [[r[0], int(r[1]), r[2], r[3], r[4], None if r[5] is None else ref(r[5]), r[6]] for r in top]
        if tops:
            R.append({"id": id, "g": group, "n": name, "e": text, "good": int(good), "d": d, "top": tops})

    # ---------- Ein Spiel ----------
    g = "Ein Spiel"
    score = lambda a, b: f"{a:.2f} : {b:.2f}".replace(".", ",")
    dot = lambda *x: ", ".join(str(v) for v in x if v)
    def games(val, ok=lambda a, b: True):
        return lambda phases: [(round(val(a, b), 2), y, w, t, o, None, dot(nm, score(a, b)))
                               for y in years for ph in phases for w, t, o, a, b, _, _, nm in F[y, ph].games if ok(a, b)]
    won, lost, own_ = (lambda a, b: a > b), (lambda a, b: a < b), (lambda a, b: a)
    record("hi", g, "Höchste Punktzahl", "Die meisten Punkte eines Teams in einem Spiel.", games(own_))
    record("lo", g, "Niedrigste Punktzahl", "Die wenigsten Punkte eines Teams in einem Spiel.", games(own_), False, False)
    record("win", g, "Höchster Sieg", "Der größte Abstand zum Gegner.", games(lambda a, b: a - b, won))
    record("close", g, "Knappster Sieg", "Der kleinste Abstand, der trotzdem zum Sieg gereicht hat.", games(lambda a, b: a - b, won), False)
    record("losshi", g, "Meiste Punkte bei einer Niederlage", "Stark gespielt und trotzdem verloren.", games(own_, lost), True, False)
    record("winlo", g, "Wenigste Punkte bei einem Sieg", "Schwach gespielt und trotzdem gewonnen.", games(own_, won), False)
    record("both", g, "Punktreichstes Duell", "Die Punkte beider Teams zusammen. Genannt ist der Sieger.", games(lambda a, b: a + b, won))

    # ---------- Ein Spieler, ein Spiel ----------
    g = "Ein Spieler in einem Spiel"
    def single(k, ok=lambda f, i, v: True):
        return lambda phases: [(v, y, x[0], x[1], x[2], f.name(i), x[7]) for y in years for ph in phases for f in [F[y, ph]]
                               for x in f.games for i in x[k] for v in [f.pts(i, x[0])] if ok(f, i, v)]
    record("one", g, "Beste Einzelleistung", "Die meisten Punkte eines Spielers in der Startelf.", single(5))
    for p in POS:
        record("one_" + p, g, "Bestes Spiel: " + ONE[p], "Nur diese Position, nur Startelf.", single(5, lambda f, i, v, p=p: f.pos(i) == p))
    record("bad", g, "Schwächste Einzelleistung", "Die wenigsten Punkte eines Spielers in der Startelf.", single(5, lambda f, i, v: v < 0), False, False)
    record("bank", g, "Bestes Spiel auf der Bank", "Diese Punkte hat das Team nicht bekommen.", single(6), True, False)
    record("coin", g, "Größter Fehlgriff in der Aufstellung", "Der Bankspieler hätte so viel mehr gebracht als der Starter derselben Position.",
           lambda phases: [(round(f.pts(b, x[0]) - f.pts(s, x[0]), 2), y, x[0], x[1], x[2], f.name(b), dot(f"statt {f.name(s)}", x[7]))
                           for y in years for ph in phases for f in [F[y, ph]] for x in f.games for b in x[6] for s in x[5]
                           if f.pos(b) == f.pos(s) and f.pos(b) in POS and f.pts(b, x[0]) > f.pts(s, x[0]) + 10], True, False, 1)

    # ---------- Serien (laufen über die Saisonpause weiter) ----------
    g = "Serien"
    def streaks(win):
        def rows(phases):
            out = []
            for t in T:
                run, prev = [], None
                for y in years:
                    if prev and int(y) != int(prev) + 1 and run:
                        out.append((t, run, False)); run = []  # fehlt ein Jahr dazwischen, endet die Serie
                    prev = y
                    for w, a, b in sorted((x[0], x[3], x[4]) for ph in phases for x in F[y, ph].games if x[1] == t):
                        if (a > b) if win else (a < b):
                            run.append((y, w))
                        elif run:
                            out.append((t, run, False)); run = []
                if run:
                    out.append((t, run, True))
            when = lambda r: f"Woche {r[0][1]} bis {r[-1][1]}" if r[0][0] == r[-1][0] else f"Woche {r[0][1]} ({r[0][0]}) bis Woche {r[-1][1]} ({r[-1][0]})"
            return [(len(r), r[0][0], 0, t, None, None, when(r) + (", noch offen" if live else "")) for t, r, live in out if len(r) > (2 if "reg" in phases else 1)]
        return rows
    for id, name, win in (("streak_w", "Längste Siegesserie", True), ("streak_l", "Längste Niederlagenserie", False)):
        record(id, g, name, ("Siege" if win else "Niederlagen") + " in Folge, auch über die Saisonpause hinweg.", streaks(win), True, win, 0)

    # ---------- Eine Saison ----------
    g = "Eine Saison"
    tab = {}
    for y in full:
        res = {t: (sum(1 for w in range(WEEKS) if side[y, w, t][0]["pts"] > side[y, w, t][1]["pts"]), sum(side[y, w, t][0]["pts"] for w in range(WEEKS))) for t in T}
        for rank, t in enumerate(sorted(T, key=lambda t: (-res[t][0], -res[t][1])), 1):
            tab[y, t] = (rank, *res[t])
    def total(what, low=False):
        """Summe einer Saison. Tiefstwerte nur aus fertigen Saisons, sonst wäre die laufende immer vorn."""
        def rows(phases):
            out = []
            for y in (done if low and "po" in phases else full):
                for t in T:
                    m = [x for ph in phases for x in F[y, ph].games if x[1] == t]
                    if not m:
                        continue
                    w_, p_ = sum(x[3] > x[4] for x in m), sum(x[3] for x in m)
                    extra = f"{w_}–{len(m) - w_}" if what == "p" else f"von {len(m)} Spielen"
                    out.append((round(p_, 2) if what == "p" else w_, y, 0, t, None, None, dot(extra, "Playoffs laufen noch" if "po" in phases and y not in done else "")))
            return out
        return rows
    record("pf_hi", g, "Meiste Punkte in einer Saison", "Alle Spiele der Saison zusammen.", total("p"))
    record("pf_lo", g, "Wenigste Punkte in einer Saison", "Alle Spiele der Saison zusammen, nur abgeschlossene Saisons.", total("p", True), False, False)
    record("w_hi", g, "Meiste Siege in einer Saison", "Alle Spiele der Saison zusammen.", total("w"), True, True, 0)
    record("w_lo", g, "Wenigste Siege in einer Saison", "Alle Spiele der Saison zusammen, nur abgeschlossene Saisons.", total("w", True), False, False, 0)
    pf = lambda inn: lambda _: [(round(x[2], 2), y, 0, t, None, None, f"{x[1]}–{WEEKS - x[1]}, Platz {x[0]}") for (y, t), x in tab.items() if (x[0] <= 6) == inn]
    record("unlucky", g, "Meiste Punkte ohne Playoffs", "Nach 14 Wochen nicht unter den ersten sechs.", pf(False), True, False, only=("all", "reg"))
    record("lucky", g, "Wenigste Punkte mit Playoffs", "Nach 14 Wochen trotzdem unter den ersten sechs.", pf(True), False, only=("all", "reg"))
    def owners(phases):
        own = {}
        for y in years:
            for ph in phases:
                f = F[y, ph]
                for x in f.games:
                    for i in x[5]:
                        own.setdefault((x[1], i), {}).setdefault(y, []).append((f.pts(i, x[0]), f.name(i)))
        return own
    record("star", g, "Meiste Punkte eines Spielers für ein Team", "In einer Saison, nur Spiele in der Startelf.",
           lambda phases: [(round(sum(v for v, _ in l), 2), y, 0, t, None, l[0][1], f"{len(l)} Starts") for (t, i), by in owners(phases).items() for y, l in by.items()])
    for id, name, text, col, good in (("waiver", "Bester Waiver-Pickup", "Punkte in der Startelf seit der Verpflichtung, Woche 1 bis 14.", 2, True),
                                      ("redrop", "Teuerster Drop", "So viel mehr hätte der entlassene Spieler danach gebracht als der schwächste passende Starter, Woche 1 bis 14.", 2, False)):
        record(id, g, name, text, lambda _, id=id, col=col, good=good: [
            (x[col], y, 0, int(t), None, x[0], (f"ab Woche {x[1]}" if good else f"entlassen nach Woche {x[1]}"))
            for y in full for t, b in (K[y].get(id) or {"b": {}})["b"].items() for x in b], True, good, 1, only=("all", "reg"))

    # ---------- Alle Jahre ----------
    record("franchise", "Alle Jahre", "Meiste Punkte für ein Team", "Alle Saisons zusammen, nur Spiele in der Startelf.",
           lambda phases: [(round(sum(v for l in by.values() for v, _ in l), 2), max(by), 0, t, None, by[max(by)][0][1],
                            f"{sum(len(l) for l in by.values())} Starts, {', '.join(sorted(by))}") for (t, i), by in owners(phases).items()])

    # ---------- Ranglisten: Werte je Jahr, die App zählt sie zusammen ----------
    def ratio(id, y):
        """Zähler und Nenner je Team, damit Quoten über mehrere Jahre stimmen."""
        e, d, s = K[y].get(id), seasons[y][0], S[y]
        if not e:
            return None
        ts, tm = d.get("ts") or {}, d.get("tm")
        cols, b = e["cols"], e.get("b") or {}
        total = lambda name: [sum(r[cols.index(name)] for r in b[str(t)]) for t in T]
        if id.startswith("posavg_"):
            v = [[s.pts(i, w) for w, i in s.starters(t) if s.pos(i) == id[7:]] for t in T]
            return [round(sum(x), 2) for x in v], [len(x) for x in v]
        if id == "fgq":
            return [tm[t]["fgm"] for t in T], [tm[t]["fga"] for t in T]
        if id == "rzq":
            return ts["rztd"], ts["rz"]
        if id == "ezq":
            return ts["eztd"], ts["ez"]
        if id in ("drvq", "sneakq"):
            word = "kein TD" if id == "drvq" else "TD von anderem"
            return [sum(r[3] == word for r in b[str(t)]) for t in T], [len(b[str(t)]) for t in T]
        if id == "gap_avg":
            gap = [[o["pts"] - m["pts"] for m, o in (side[y, w, t] for w in range(weeks[y])) if m["pts"] < o["pts"]] for t in T]
            return [round(sum(x), 2) for x in gap], [len(x) for x in gap]
        if id in ("rank_opp", "rank_diff"):
            c = cols.index("Rang des Gegners" if id == "rank_opp" else "Differenz")
            return [sum(r[c] for r in b[str(t)]) for t in T], [len(b[str(t)]) for t in T]
        if id == "ease":  # Schnitt der Saisons, jede Saison hat gleich viele Spiele
            return e["v"], [1] * len(T)
        pair = {"catchq": ("Catches", "Anspiele"), "cmpq": ("Completions", "Versuche"), "cq_RB": ("Catches", "Targets"), "cq_WR": ("Catches", "Targets"),
                "cq_TE": ("Catches", "Targets"), "dropq": ("Drops", "Targets"), "fumq": ("Verloren?", "Fumbles")}.get(id)
        return (total(pair[0]), total(pair[1])) if pair else None

    def parts(id, e):
        """Wert je Gegner und je Spieler aus den Belegen. None, wenn die Summe nicht den Teamwert ergibt."""
        cols, b, v = e["cols"], e.get("b"), e["v"]
        if not b or any(x is None for x in v):
            return None, None
        val = None if id in COUNT or id == "out" else next((cols.index(c) for c in VALUE if c in cols), None)
        yes = next((cols.index(c) for c in ("Touchdown?", "Verwandelt?") if c in cols), None)
        if id == "luckwins" or id == "close_d":
            win = cols.index("Ergebnis")
            amount = lambda r: 1 if r[win] == "Sieg" else -1
        else:
            amount = lambda r: (r[val] if val is not None else 1) if yes is None or r[yes] == "ja" else 0
        slack = 1.01 if id.startswith("pos_") or id == "bench" else .6
        ok = all(abs(sum(amount(r) for r in b[str(t)]) - v[t]) <= slack for t in T)
        if not ok:
            return None, None
        opp = who_ = None
        if "Gegner" in cols:
            c = cols.index("Gegner")
            opp = [[round(sum(amount(r) for r in b[str(t)] if r[c] == o), 1) for o in T] for t in T]
        c = next((cols.index(x) for x in (("Touchdown-Schütze",) if id == "steal" else PLAYER) if x in cols), None)
        if c is not None:
            who_ = []
            for t in T:
                n = {}
                for r in b[str(t)]:
                    n[r[c]] = n.get(r[c], 0) + amount(r)
                who_.append([[ref(k), round(x, 1)] for k, x in sorted(n.items(), key=lambda z: (-z[1], z[0])) if x])
        return opp, who_

    int_ = lambda x: int(x) if isinstance(x, float) and x == int(x) else x
    ids = list(dict.fromkeys(i for y in reversed(years) for i in K[y]))
    L = {}
    for id in ids:
        have = {y: K[y][id] for y in years if id in K[y]}
        e = have[max(have)]
        if id in SKIP or e["agg"] in ("max", "min") or not weeks:
            continue
        # keine Fälle in einer Saison: der Katalog lässt die Kennzahl weg, der echte Wert ist 0
        zero = [y for y in years if y not in have and ((id == "buzzer" and "lp" in seasons[y][0]) or (id in ("ghost", "blind") and id in (awards.load_extra().get(y) or {})))]
        out = {"n": e["n"], "g": e["g"], "e": e["e"], "low": int(e["best"] == "min"), "d": e["d"], "y": {}}
        if e["agg"] == "none":
            if id == "sd":  # Schwankung: mittlere Varianz der Saisons, die App zieht die Wurzel
                out["root"] = 1
                val = {}
                for y in have:
                    p = {t: [side[y, w, t][0]["pts"] for w in range(weeks[y])] for t in T}
                    val[y] = ([round(sum((x - sum(p[t]) / len(p[t])) ** 2 for x in p[t]), 1) for t in T], [len(p[t]) for t in T])
            else:
                val = {y: ratio(id, y) for y in have}
            if not all(val.values()):
                continue  # Einzelspieler-Werte: stehen bei den Rekorden
            out["q"] = {y: [[int_(x) for x in v[0]], v[1]] for y, v in val.items()}
            if id not in ("gap_avg", "ease", "sd", "rank_opp", "rank_diff") and not id.startswith("posavg_"):
                out["pc"] = 1
            for y, (a, b) in val.items():
                for t in T:  # Gegenprobe: die Quote der Saison muss herauskommen
                    if b[t] and K[y][id]["v"][t] is not None:
                        x = (a[t] / b[t]) ** .5 if id == "sd" else a[t] / b[t] * (100 if "pc" in out else 1)
                        assert abs(x - K[y][id]["v"][t]) < .11, (id, y, t, x, K[y][id]["v"][t])
        else:
            pa = {y: parts(id, x) for y, x in have.items()}
            for k, c in (("o", 0), ("w", 1)):
                if all(p[c] for p in pa.values()):
                    out[k] = {y: p[c] for y, p in pa.items()}
        for y, x in have.items():
            out["y"][y] = [int_(v) for v in x["v"]]
        if e.get("flex"):  # Schnitt pro Start: Starts je Team auf der Position, die App teilt die Summen dadurch
            out["st"], out["ad"] = {y: x["st"] for y, x in have.items()}, e["ad"]
        if e.get("sign"):
            out["sign"] = 1
        for y in zero:
            out["y"][y] = [0] * len(T)
            for k, v in (("o", [[0] * len(T) for _ in T]), ("w", [[] for _ in T])):
                if k in out:
                    out[k][y] = v
        L[id] = out
    # ---------- Ranglisten: Anteil der Playoffs ----------
    missing = {}
    for y in years:
        f = F[y, "po"]
        if not f.games:
            continue
        ev, have = {}, EV.get(y) or {}
        need = sorted({x[0] for x in f.games})
        if all(str(w) in have for w in need):
            for w in need:
                for k, v in have[str(w)].items():
                    ev[k] = ev.get(k, []) + v
        else:
            missing[y], ev = [w for w in need if str(w) not in have], None
        C = cases(f, ev)
        for id in LINEUP + (PBP if ev is not None else []):
            e = L.get(id)
            if not e:
                continue
            c = C.get(id, [])
            if id == "sd":
                p = {t: [x[3] for x in f.games if x[1] == t] for t in T}
                e.setdefault("pq", {})[y] = [[round(sum((x - sum(p[t]) / len(p[t])) ** 2 for x in p[t]), 1) if p[t] else 0 for t in T], [len(p[t]) for t in T]]
                continue
            tot = [sum(x[3] for x in c if x[0] == t) for t in T]
            if "q" in e:
                e.setdefault("pq", {})[y] = [[int_(round(x, 2)) for x in tot], [sum(x[4] for x in c if x[0] == t) for t in T]]
                continue
            if "st" in e:
                e.setdefault("ps", {})[y] = [sum(f.pos(i) == PER[id] for x in f.games if x[1] == t for i in x[5]) for t in T]
            e.setdefault("py", {})[y] = [int_(round(x, 0 if id.startswith("pos_") or id == "bench" else 1)) for x in tot]
            if "o" in e and all(x[1] is not None for x in c):
                e.setdefault("po", {})[y] = [[round(sum(x[3] for x in c if x[0] == t and x[1] == o), 1) for o in T] for t in T]
            if "w" in e and all(x[2] is not None for x in c):
                l = []
                for t in T:
                    n = {}
                    for x in c:
                        if x[0] == t:
                            n[x[2]] = n.get(x[2], 0) + x[3]
                    l.append([[ref(k), round(v, 1)] for k, v in sorted(n.items(), key=lambda z: (-z[1], z[0])) if v])
                e.setdefault("pw", {})[y] = l
    for id, e in L.items():
        e["p"] = int(id in LINEUP or id in PBP)
        e["pbp"] = int(id in PBP)
        for a, b in (("o", "po"), ("w", "pw")):  # fehlt der Playoff-Anteil je Gegner/Spieler, die Aufschlüsselung ganz weglassen
            if a in e and e.get("py") and set(e.get(b, {})) != set(e["py"]):
                e.pop(a), e.pop(b, None)
    n = lambda y, ph: [sum(x[1] == t for x in F[y, ph].games) for t in T]
    return {"r": R, "s": L, "p": names, "g": {y: n(y, "reg") for y in years}, "gp": {y: n(y, "po") for y in years},
            "o": [y for y in years if y not in done], "m": missing}


if __name__ == "__main__":
    import kennzahlen
    from stats import one_source
    src, S = Path(__file__).parent / "src", {}
    for f in [src / "data.json", *src.glob("data-*.json")]:
        d = one_source(json.loads(f.read_text(encoding="utf-8")))
        y = f.stem.split("-")[1] if "-" in f.stem else str(d.get("season", "2026"))
        ev = src / f"events-{y}.json"
        S[y] = d, kennzahlen.catalog(d, awards.load_extra().get(y), json.loads(ev.read_text(encoding="utf-8")) if ev.exists() else None)
    PO = json.loads((src / "playoffs.json").read_text(encoding="utf-8"))
    EV = {y: json.loads(p.read_text(encoding="utf-8")) for y in S for p in [src / f"po-events-{y}.json"] if p.exists()}
    B = book(S, PO, EV)
    # Gegenprobe: cases() muss für die Regular Season dieselben Teamwerte liefern wie der Katalog
    for y, (d, K) in S.items():
        C = cases(Phase(y, d, None, "reg"), json.loads((src / f"events-{y}.json").read_text(encoding="utf-8")))
        off = {}
        for id in LINEUP + PBP:
            if id in ("sd", "td") or id not in K:
                continue
            c = C.get(id, [])
            for t in range(10):
                a, n = sum(x[3] for x in c if x[0] == t), sum(x[4] for x in c if x[0] == t)
                if K[id]["agg"] == "none":
                    a = a / n * (100 if "avg" not in id else 1) if n else None
                v = K[id]["v"][t]
                if a is not None and v is not None and abs(a - v) > (.51 if id.startswith("pos_") or id == "bench" else .11):
                    off.setdefault(id, []).append((t, round(a, 1), v))
        print(y, "Gegenprobe:", off or "gleich")
    for mode in ("all", "reg", "po"):
        print("==", mode)
        for r in B["r"]:
            if mode in r["top"]:
                v, y, w, t, o, p, x = r["top"][mode][0]
                nm = S[str(y)][0]["names"]
                print(f"{r['n']}: {v} | {nm[t]}" + (f" gegen {nm[o]}" if o is not None else "") + (f" | {B['p'][p]}" if p is not None else "")
                      + f" | {y}" + (f" Woche {w}" if w else "") + (f" | {x}" if x else "") + f" ({len(r['top'][mode])})")
    print(len(B["s"]), "Ranglisten. Ohne Gegner/Spieler:", [k for k, e in B["s"].items() if "q" not in e and "o" not in e and "w" not in e])
    print("mit Gegner", [k for k, e in B["s"].items() if "o" in e]); print("mit Spieler", [k for k, e in B["s"].items() if "w" in e]); print("nur Regular Season", [k for k, e in B["s"].items() if not e["p"]])
    print(len(json.dumps(B, ensure_ascii=False, separators=(",", ":"))), "Zeichen")
