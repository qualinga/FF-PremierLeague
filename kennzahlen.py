#!/usr/bin/env python3
"""Kennzahlen-Katalog: jede Statistik genau einmal, mit Wert je Team und den Einzelfällen dahinter (Belege).
build.py rechnet den Katalog beim Bauen und legt ihn als D.kz in jede Seite.
Direkt aufgerufen (python3 kennzahlen.py) macht es nur die Gegenprobe: vergibt der Katalog dieselben Awards wie awards.py?

Aufbau je Saison und Kennzahl (Schlüssel = feste ID, z. B. "flip_w"):
  n     Name (überall derselbe)
  g     Gruppe (Punkte und Form, Draft und Kader, Glück und Spielplan, Spielzüge, Einzelspieler)
  e     Erklärung in einem Satz
  best  "max" = mehr ist besser, "min" = weniger ist besser
  v     Wert je Team (Liste mit 10 Einträgen, None = kein Wert)
  key   nur wenn die Reihenfolge nicht allein am Wert hängt (Gleichstand-Regel), sonst fehlt das Feld
  aw    [Award für den besten Wert, Award für den schlechtesten Wert] (interne Titel wie in awards.py, None = keiner)
  pair  Gegenstück (ID), rel = verwandte Kennzahlen oder Folien ("folie:ID")
  agg   wie über mehrere Jahre zusammengefasst wird: "sum", "max", "min" oder "none" (nicht zusammenfassbar)
  cols  Spaltennamen der Belege, b = Belege je Team (Liste von Zeilen, gleiche Reihenfolge wie cols)
  views Umschalter der Detailseite neben "Teams": [Titel, Spalte zum Gruppieren, Spalte zum Summieren oder -1 = zählen]
        z. B. ["Von wem", 2, -1] = Einzelfälle des Teams nach Spalte 2 gruppiert und gezählt
  duel  Spalte mit ja/nein, ob es im direkten Duell passierte (optional)
  d     Nachkommastellen des Werts
  st    Starts je Team auf der Position, av = Wert geteilt durch Starts (nur Kennzahlen einer Position, siehe PER)
  flex  1 (dazu pos = Position) = die Position kann über Flex unterschiedlich oft besetzt sein: Rang und Stärken/Schwächen gehen nach av statt nach v
  x     zweiter Zähler zum Wert, z. B. ["Catches", Summe je Team]
  sub   Zusatzzeile je Team in der Rangliste (fertiger Text)

Regeln wie in awards.py: Woche 1 bis 14, nur Startelf. Ein Spielerwert zählt immer für das Team,
in dessen Startelf der Spieler in dieser Woche stand (Team zuerst, Entscheidung Betreiber 17.12.).
Belege der Spielzug-Werte (Drops, Fumbles, Red Zone ...) kommen aus src/events-JAHR.json, das stats.py schreibt."""
import itertools, json, statistics, sys
from pathlib import Path

import builtins, math


def sum(it, start=0):
    """Wie sum(), aber Kommazahlen exakt gerundet (math.fsum).
    So kommt auf jeder Python-Version dieselbe Zahl heraus (ab 3.12 rechnet sum() anders)."""
    it = list(it)
    if isinstance(start, (int, float)) and all(isinstance(x, (int, float)) for x in it) and any(isinstance(x, float) for x in it + [start]):
        return math.fsum(it + [start])
    return builtins.sum(it, start)
sys.dont_write_bytecode = True
import awards
from awards import Season, WEEKS, POS, FLEX, POSNAME, winners, pct, label

ROOT = Path(__file__).parent
G_FORM, G_DRAFT, G_LUCK, G_PLAY, G_ONE = ("Punkte und Form", "Draft und Kader", "Glück und Spielplan",
                                          "Spielzüge", "Einzelspieler im Team")


# Kennzahlen einer einzelnen Position: dazu gibt es immer den Schnitt pro Start.
# Nur RB, WR und TE können über Flex öfter aufgestellt sein, bei QB, K und DEF hat jedes Team gleich viele Starts.
PER = {"rbyd": "RB", "wryd": "WR", "st_rb": "RB", "st_rbc": "RB", "st_wr": "WR", "st_te": "TE",
       **{f"{a}_{p}": p for a in ("tgt", "rz", "ez") for p in FLEX},
       "cmp": "QB", "int": "QB", "st_qb": "QB", "fgm": "K", "fg50": "K", "fg55": "K", "dint": "DEF", "sack": "DEF", "deftd": "DEF"}


def r1(x):
    return round(x, 1)


def catalog(d, extra=None, ev=None):
    S = Season(d, extra)
    N, n, P = S.N, S.n, S.P
    T = range(n)
    K = {}

    def kz(id, n_, g, e, best, v, aw=(None, None), key=None, pair=None, rel=(), agg="sum", cols=(), b=None, views=(), duel=None, elig=None):
        vals = [v[t] for t in T]
        d_ = max([len(f"{x:.2f}".rstrip("0").split(".")[1]) for x in vals if isinstance(x, float)] or [0])
        K[id] = {"n": n_, "g": g, "e": e, "best": best, "v": vals, "d": d_,
                 "aw": list(aw), "agg": agg, "cols": list(cols), "b": {str(t): (b or {}).get(t, []) for t in T}}
        if views:
            K[id]["views"] = [list(x) for x in views]
        if duel is not None:
            K[id]["duel"] = duel
        if elig is not None:  # nur diese Teams können den Award bekommen (Regel mit Bedingung, z. B. Jon Snow)
            K[id]["elig"] = sorted(elig)
        if key is not None:
            K[id]["key"] = [key[t] for t in T]
        if pair:
            K[id]["pair"] = pair
        if rel:
            K[id]["rel"] = list(rel)

    nm = lambda i: label(P[i]) if i in P else i
    wk = lambda w: w + 1
    pts = lambda t, w: S.me(t, w)["pts"]
    opp = lambda t, w: S.op(t, w)["t"]
    res = lambda t, w: f"{pts(t, w):.2f} : {S.op(t, w)['pts']:.2f}".replace(".", ",")
    starts = [(t, w, i) for t in T for w, i in S.starters(t)]

    # ---------- Punkte und Form ----------
    ONE = {"QB": "Quarterback", "RB": "Running Back", "WR": "Wide Receiver", "TE": "Tight End", "K": "Kicker", "DEF": "Defense"}
    for p in POS:
        own = {t: {} for t in T}
        for t, w, i in starts:
            if S.pos(i) == p:
                own[t][i] = own[t].get(i, [0, 0]); own[t][i][0] += 1; own[t][i][1] += S.pts(i, w)
        good, bad = {"QB": ("Der Spielmacher", "Der Rohrkrepierer"), "RB": ("Der Kilometerfresser", "Die Sackgasse"),
                     "WR": ("Die Fangmaschine", "Die Luftnummer"), "TE": ("Der Turm", "Das Phantom"),
                     "K": ("Der Punktefuß", "Der Wackelfuß"), "DEF": ("Die Betonmauer", "Das Scheunentor")}[p]
        kz("pos_" + p, "Punkte " + POSNAME[p], G_FORM, f"Fantasy-Punkte aller gestarteten {POSNAME[p]} (Flex zählt mit).",
           "max", {t: round(sum(x[1] for x in own[t].values())) for t in T}, (None, None) if p in FLEX else (good, bad), rel=["pts", "posavg_" + p, "folie:teampos"],
           cols=["Spieler", "Starts", "Punkte", "Ø je Start"],
           b={t: [[nm(i), s, r1(x), r1(x / s)] for i, (s, x) in sorted(sorted(own[t].items()), key=lambda z: -z[1][1])] for t in T})
        # Über Flex stellen Teams unterschiedlich viele Spieler je Position auf: der Schnitt pro Start macht sie vergleichbar
        st = {t: sum(x[0] for x in own[t].values()) for t in T}
        kz("posavg_" + p, "Ø Punkte je " + ONE[p], G_FORM,
           f"Punkte der gestarteten {POSNAME[p]} geteilt durch ihre Starts. So zählt nicht, wie oft ein Team einen {ONE[p]} aufgestellt hat.",
           "max", {t: round(sum(x[1] for x in own[t].values()) / st[t], 2) if st[t] else None for t in T},
           (good, bad) if p in FLEX else (None, None), rel=["pos_" + p], agg="none", cols=["Spieler", "Starts", "Punkte", "Ø je Start"],
           b={t: [[nm(i), s, r1(x), r1(x / s)] for i, (s, x) in sorted(sorted(own[t].items()), key=lambda z: -z[1][1])] for t in T})

    games = {t: [[wk(w), N[opp(t, w)], res(t, w), "Sieg" if S.won(t, w) else "Niederlage"] for w in range(WEEKS)] for t in T}
    pf = {t: sum(pts(t, w) for w in range(WEEKS)) for t in T}
    kz("pts", "Punkte gesamt", G_FORM, "Alle Punkte der Startelf in Woche 1 bis 14.", "max", {t: round(pf[t], 2) for t in T},
       (None, "Die Handbremse"), key={t: r1(pf[t] / WEEKS) for t in T}, rel=["wins", "sd"],
       cols=["Woche", "Gegner", "Spielstand", "Ergebnis"], b=games)
    wins = {t: sum(S.won(t, w) for w in range(WEEKS)) for t in T}
    kz("wins", "Siege", G_FORM, "Gewonnene Duelle in Woche 1 bis 14. Über mehrere Jahre auch als Siegquote.", "max", wins,
       rel=["allplay", "konto"], cols=["Woche", "Gegner", "Spielstand", "Ergebnis"],
       b={t: [g for g in games[t] if g[3] == "Sieg"] for t in T}, views=[["Gegen wen", 1, -1]])
    kz("games", "Spiele", G_FORM, "Gespielte Duelle, Nenner für die Siegquote.", "max", {t: WEEKS for t in T}, agg="sum")

    allp = {t: sum(sum(pts(t, w) > pts(o, w) for o in T if o != t) for w in range(WEEKS)) for t in T}
    kz("allplay", "All-Play-Siege", G_FORM, "Jede Woche gegen alle neun anderen Teams verglichen, als hätte man gegen jedes gespielt.",
       "max", allp, ("Der Platzhirsch", None), rel=["wins", "konto"], cols=["Woche", "Punkte", "Besser als"],
       b={t: [[wk(w), r1(pts(t, w)), f"{sum(pts(t, w) > pts(o, w) for o in T if o != t)} von 9"] for w in range(WEEKS)] for t in T})

    lineup = lambda t, w: [[wk(w), N[opp(t, w)], res(t, w), nm(i), S.pos(i), r1(S.pts(i, w))]
                           for i in sorted(S.me(t, w)["s"], key=lambda i: -S.pts(i, w))]
    lcols = ["Woche", "Gegner", "Spielstand", "Spieler", "Position", "Punkte"]
    hi = {t: max(range(WEEKS), key=lambda w: pts(t, w)) for t in T}
    lo = {t: min(range(WEEKS), key=lambda w: pts(t, w)) for t in T}
    kz("wk_hi", "Beste Woche", G_FORM, "Die höchste Punktzahl in einer Woche.", "max", {t: pts(t, hi[t]) for t in T},
       ("Die Explosion", None), pair="wk_lo", rel=["folie:wochen"], agg="max",
       cols=lcols, b={t: lineup(t, hi[t]) for t in T})
    kz("wk_lo", "Schwächste Woche", G_FORM, "Die niedrigste Punktzahl in einer Woche.", "max", {t: pts(t, lo[t]) for t in T},
       (None, "Der Kellerbesuch"), pair="wk_hi", rel=["folie:wochen"], agg="min",
       cols=lcols, b={t: lineup(t, lo[t]) for t in T})

    gapw = {t: max(range(WEEKS), key=lambda w: S.op(t, w)["pts"] - pts(t, w)) for t in T}
    kz("gap_max", "Höchster Rückstand", G_FORM, "Die deutlichste Niederlage: Abstand zum Gegner.", "min",
       {t: round(S.op(t, gapw[t])["pts"] - pts(t, gapw[t]), 2) for t in T}, (None, "Der Fußabtreter der Liga"),
       rel=["gap_avg"], agg="max", cols=lcols, b={t: lineup(t, gapw[t]) for t in T})

    # Neu 23.12.2026 (Chris): The Red Wedding, Statthalter von Minas Morgul, Jon Snow, Arthur Spooner, Kingslayer
    rw = S.red_wedding()
    kz("win_max", "Höchster Sieg", G_FORM, "Der deutlichste Sieg: Vorsprung auf den Gegner.", "max",
       {t: rw[t][0] if rw[t] else None for t in T}, ("The Red Wedding", None), pair="gap_max", rel=["win_lo"], agg="max",
       cols=lcols, b={t: lineup(t, rw[t][1]) if rw[t] else [] for t in T})
    uw = S.ugly_win()
    kz("win_lo", "Schwächster Sieg", G_LUCK, "Die wenigsten Punkte, mit denen ein Team trotzdem gewonnen hat.", "max",
       {t: uw[t][0] if uw[t] else None for t in T}, (None, "Statthalter von Minas Morgul"), rel=["win_max", "wk_lo"], agg="min",
       cols=lcols, b={t: lineup(t, uw[t][1]) if uw[t] else [] for t in T})
    low, fin = S.jon_snow()
    kz("low_rank", "Aufholjagd ab Woche 7", G_LUCK, "Wie viele Plätze ein Team vom schlechtesten Tabellenplatz ab Woche 7 bis zum Ende gutgemacht hat. Den Award bekommt nur, wer dabei auf Platz 8 oder schlechter stand und noch in die Top 6 kam.", "max",
       {t: low[t][0] - fin[t] for t in T}, ("Jon Snow", None), elig=[t for t in T if fin[t] <= 6 and low[t][0] >= 8],
       rel=["last_wk"], agg="max", cols=["Woche", "Platz danach", "Endplatz"],
       b={t: [[wk(low[t][1]), low[t][0], fin[t]]] for t in T})
    lw = S.last_weeks()
    kz("last_wk", "Wochen als Tabellenletzter", G_FORM, "Nach wie vielen Wochen das Team ganz unten in der Tabelle stand.", "min",
       {t: len(lw[t]) for t in T}, (None, "Arthur Spooner"), rel=["low_rank"], agg="sum", cols=["Woche", "Gegner", "Spielstand"],
       b={t: [[wk(w), N[opp(t, w)], res(t, w)] for w in lw[t]] for t in T})
    ch = awards.prev_champ(d)
    ks = S.kingslayer(ch)
    if ks:
        kz("kingslayer", "Erster Sieg gegen den Titelverteidiger", G_LUCK, f"In welcher Woche ein Team den Meister der Vorsaison ({N[ch]}) zum ersten Mal geschlagen hat. Den Award bekommt, wer das als Erster geschafft hat.", "min",
           {t: wk(ks[t][0]) if t != ch and ks[t] else None for t in T}, ("Kingslayer", None), agg="min", cols=["Woche", "Gegner", "Spielstand"],
           b={t: [[wk(w), N[opp(t, w)], res(t, w)] for w in ks[t]] for t in T})

    def streak(t, win):
        best = cur = 0; end = 0
        for w in range(WEEKS):
            cur = cur + 1 if S.won(t, w) == win else 0
            if cur > best:
                best, end = cur, w
        return best, end
    for id, win, aw, word in (("streak_w", True, ("Die Welle", None), "Siege"),
                              ("streak_l", False, (None, "Dauerparker auf dem Pannenstreifen"), "Niederlagen")):
        sv = {t: streak(t, win) for t in T}
        kz(id, f"Längste Serie ({word})", G_FORM, f"Die meisten {word} in Folge.", "max" if win else "min",
           {t: sv[t][0] for t in T}, aw, pair="streak_l" if win else "streak_w", rel=["folie:serien"], agg="max",
           cols=["Woche", "Gegner", "Spielstand", "Ergebnis"],
           b={t: games[t][sv[t][1] - sv[t][0] + 1: sv[t][1] + 1] for t in T})

    sd = {t: r1(statistics.pstdev([pts(t, w) for w in range(WEEKS)])) for t in T}
    kz("sd", "Streuung", G_FORM, "Wie stark die Wochenpunkte schwanken (Standardabweichung). Klein = konstant.", "min", sd,
       ("Das Uhrwerk", "Die Achterbahn"), rel=["pts", "folie:streuung"], agg="none",
       cols=["Woche", "Punkte"], b={t: [[wk(w), r1(pts(t, w))] for w in range(WEEKS)] for t in T})

    gap = {t: [S.op(t, w)["pts"] - pts(t, w) for w in range(WEEKS) if not S.won(t, w)] for t in T}
    kz("gap_avg", "Ø Rückstand in Niederlagen", G_FORM, "Wie knapp man im Schnitt verloren hat.", "min",
       {t: r1(sum(gap[t]) / len(gap[t])) if gap[t] else None for t in T}, ("Der Ehrenmann", None),
       rel=["close_w", "gap_max"], agg="none", cols=["Woche", "Gegner", "Spielstand", "Ergebnis"],
       b={t: [g for g in games[t] if g[3] == "Niederlage"] for t in T}, views=[["Gegen wen", 1, -1]])

    tm = d.get("tm")
    tdp = {t: {} for t in T}
    if S.ps:
        for t, w, i in starts:
            x = S.stat(i, w, "td")
            if x and S.pos(i) != "DEF":
                tdp[t][i] = tdp[t].get(i, 0) + x
    if tm:
        kz("td", "Offense-Touchdowns", G_FORM, "Touchdowns der Startelf: Lauf, Fang und Pass, ohne Defense.", "max",
           {t: tm[t]["td"] for t in T}, ("Die Touchdown-Maschine", None), rel=["rzq", "ez_td"],
           cols=["Spieler", "Touchdowns"], b={t: [[nm(i), x] for i, x in sorted(sorted(tdp[t].items()), key=lambda z: -z[1])] for t in T})

    # ---------- Draft und Kader ----------
    draft = d.get("draft") or []
    tot = lambda i: P.get(i, {}).get("tot", 0)
    if draft:
        picks = lambda t, rmax=99: [p for p in draft if p["t"] == t and p["r"] <= rmax]
        row = lambda p: [p["r"], p["n"], nm(p["id"]), r1(tot(p["id"]))]
        kz("draft_all", "Punkte der Draft-Picks", G_DRAFT, "Saisonpunkte aller 15 gedrafteten Spieler, egal wo sie später standen.",
           "max", {t: r1(sum(tot(p["id"]) for p in picks(t))) for t in T}, ("Der Draft King", "Der Draft Noob"),
           rel=["draft_r12", "folie:draft2"], cols=["Runde", "Pick", "Spieler", "Punkte"], b={t: [row(p) for p in picks(t)] for t in T})
        kz("draft_r12", "Punkte der Picks aus Runde 1 und 2", G_DRAFT, "Saisonpunkte der ersten beiden Picks.", "max",
           {t: r1(sum(tot(p["id"]) for p in picks(t, 2))) for t in T}, ("Der Doppelschlag", "Der Fehlzünder"),
           rel=["draft_all", "folie:draft1"], cols=["Runde", "Pick", "Spieler", "Punkte"], b={t: [row(p) for p in picks(t, 2)] for t in T})
        dw = {(t, w): sum(S.pts(p["id"], w) for p in picks(t)) for t in T for w in range(WEEKS)}
        dhi = {t: max(range(WEEKS), key=lambda w: dw[t, w]) for t in T}
        dlo = {t: min(range(WEEKS), key=lambda w: dw[t, w]) for t in T}
        wrow = lambda t, w: [[nm(p["id"]), r1(S.pts(p["id"], w))] for p in sorted(picks(t), key=lambda p: -S.pts(p["id"], w))]
        kz("draft_wk_hi", "Beste Woche der Draft-Picks", G_DRAFT, "Die beste Woche aller 15 Draft-Picks zusammen.", "max",
           {t: r1(dw[t, dhi[t]]) for t in T}, ("Die Sternstunde", None), pair="draft_wk_lo", rel=["folie:draftwochen"], agg="max",
           cols=["Spieler", "Punkte"], b={t: [[f"Woche {wk(dhi[t])}", ""]] + wrow(t, dhi[t]) for t in T})
        kz("draft_wk_lo", "Schwächste Woche der Draft-Picks", G_DRAFT, "Die schwächste Woche aller 15 Draft-Picks zusammen.", "max",
           {t: r1(dw[t, dlo[t]]) for t in T}, (None, None), pair="draft_wk_hi", rel=["folie:draftwochen"], agg="min",
           cols=["Spieler", "Punkte"], b={t: [[f"Woche {wk(dlo[t])}", ""]] + wrow(t, dlo[t]) for t in T})
        reach = {t: [] for t in T}
        for p in draft:
            if p["r"] <= 10:
                later = [q for q in draft if q["n"] > p["n"] and S.pos(q["id"]) == S.pos(p["id"]) and tot(q["id"]) > tot(p["id"])]
                if len(later) >= 5:
                    reach[p["t"]].append([p["n"], nm(p["id"]), r1(tot(p["id"])), len(later)])
        kz("reach", "Reaches im Draft", G_DRAFT, "Picks bis Runde 10, die mindestens fünf später gedraftete Spieler derselben Position überboten haben.",
           "min", {t: len(reach[t]) for t in T}, (None, "Der Griff ins Klo"), rel=["draft_all", "folie:draft3"],
           cols=["Pick", "Spieler", "Punkte", "Später besser"], b=reach)

    drafted = {p["id"] for p in draft}
    roster = {(t, w): set(S.me(t, w)["s"] + S.me(t, w)["b"]) for t in T for w in range(WEEKS)}
    pick = {}
    for t in T:
        for w in range(WEEKS):
            for i in roster[t, w]:
                if i not in drafted and (i, t) not in pick and S.pos(i) in POS:
                    pick[i, t] = w
    gain = {(i, t): sum(S.pts(i, w) for w in range(pick[i, t], WEEKS) if i in S.me(t, w)["s"]) for (i, t) in pick}
    if gain:
        kz("waiver", "Bester Waiver-Pickup", G_DRAFT, "Punkte in der Startelf seit dem Pickup, bester Spieler je Team.", "max",
           {t: max([x for (i, o), x in gain.items() if o == t] or [0]) for t in T}, ("Der Waiver-Zauberer", None),
           rel=["redrop", "folie:waiver"], agg="max", cols=["Spieler", "Ab Woche", "Punkte in der Startelf"],
           b={t: [[nm(i), wk(pick[i, o]), r1(x)] for (i, o), x in sorted(sorted(gain.items()), key=lambda z: -z[1]) if o == t and x > 0] for t in T})
    fits = {"QB": {0}, "RB": {1, 2, 6}, "WR": {3, 4, 6}, "TE": {5, 6}, "K": {7}, "DEF": {8}}
    drop = {}
    for t in T:
        for w in range(WEEKS - 1):
            for i in sorted(roster[t, w] - roster[t, w + 1]):  # feste Reihenfolge, sonst ändert jedes Bauen die Seiten
                came = roster[t, w + 1] - roster[t, w]
                if any(i in roster[o, w + 1] and came & (roster[o, w] - roster[o, w + 1]) for o in T if o != t):
                    continue
                lost = 0
                for x in range(w + 1, WEEKS):
                    if i in roster[t, x]:
                        break
                    s_ = S.me(t, x)["s"]
                    slots = [s_[k] for k in fits.get(S.pos(i), ()) if len(s_) == 9 and k < len(s_)]
                    if slots:
                        lost += max(0, S.pts(i, x) - min(S.pts(j, x) for j in slots))
                if lost > drop.get((i, t), (0,))[0]:
                    drop[i, t] = (round(lost, 1), w)
    if drop:
        def after(i, w):
            for x in range(w + 1, WEEKS):
                o = next((o for o in T if i in roster[o, x]), None)
                if o is not None:
                    return N[o]
            return "niemand"
        kz("redrop", "Teuerster Drop", G_DRAFT, "Punkte, die ein entlassener Spieler danach mehr gemacht hätte als der schwächste passende Starter.",
           "min", {t: max([x[0] for (i, o), x in drop.items() if o == t] or [0]) for t in T}, (None, "Der Reue-Drop"),
           rel=["waiver", "folie:waiver2"], agg="max", cols=["Spieler", "Gedroppt nach Woche", "Verschenkte Punkte", "Danach bei"],
           views=[["Danach bei", 3, -1]],
           b={t: [[nm(i), wk(w), x, after(i, w)] for (i, o), (x, w) in sorted(sorted(drop.items()), key=lambda z: -z[1][0]) if o == t and x > 0] for t in T})

    bench = {t: [(w, S.best_lineup(S.me(t, w), w) - pts(t, w)) for w in range(WEEKS)] for t in T}
    kz("bench", "Punkte auf der Bank liegen gelassen", G_DRAFT, "Bestmögliche Aufstellung minus echte Punkte, alle Wochen zusammen.",
       "min", {t: round(sum(x for _, x in bench[t])) for t in T}, ("Das Schachgehirn", "Bank-Flüsterer"), rel=["coin"],
       cols=["Woche", "Punkte", "Möglich", "Liegen gelassen"],
       b={t: [[wk(w), r1(pts(t, w)), r1(pts(t, w) + x), r1(x)] for w, x in bench[t] if x > 0.05] for t in T})
    coin = {t: [] for t in T}
    for t in T:
        for w in range(WEEKS):
            m = S.me(t, w)
            for b_ in m["b"]:
                for s in m["s"]:
                    if S.pos(b_) == S.pos(s) and S.pos(b_) in POS:
                        coin[t].append((S.pts(b_, w) - S.pts(s, w), w, s, b_))
    kz("coin", "Größter Fehlgriff in der Aufstellung", G_DRAFT, "Größter Abstand zwischen einem Bankspieler und einem Starter derselben Position.",
       "min", {t: max(c[0] for c in coin[t]) if coin[t] else None for t in T}, (None, "Der Münzwerfer"), rel=["bench"], agg="max",
       cols=["Woche", "Gestartet", "Punkte", "Auf der Bank", "Punkte"],
       b={t: [[wk(w), nm(s), r1(S.pts(s, w)), nm(b_), r1(S.pts(b_, w))] for x, w, s, b_ in sorted(coin[t], reverse=True)[:5] if x > 0] for t in T})
    if "out" in S.x:
        kz("out", "Ausfälle im Kader", G_DRAFT, "Spieler im Kader mit Status Out oder Doubtful, alle Wochen zusammen.", "min",
           {t: S.x["out"][t] for t in T}, ("Die Eisernen", "Das Lazarett"), rel=["ghost", "bye", "folie:verletzt"])
    for key, id, title, word in (("ghost", "ghost", "Der Geisterfahrer", "Out"), ("blind", "blind", "Der Bye-Week-Blindflug", "Bye")):
        if key in S.x:
            cnt = {t: [x for x in S.x[key] if x[1] == t] for t in T}
            if any(cnt.values()):
                kz(id, f"Starter trotz {word}", G_DRAFT, f"Spieler mit {word} in der Startelf.", "min", {t: len(c) for t, c in cnt.items()},
                   (None, title), rel=["out", "folie:geister"], cols=["Woche", "Spieler"],
                   b={t: [[wk(w), nm(i)] for w, _, i in c] for t, c in cnt.items()})

    # ---------- Glück und Spielplan ----------
    close = {t: [w for w in range(WEEKS) if abs(pts(t, w) - S.op(t, w)["pts"]) < 10] for t in T}
    cw = {t: sum(S.won(t, w) for w in close[t]) for t in T}
    cl = {t: len(close[t]) - cw[t] for t in T}
    cb = {t: [games[t][w] + [r1(abs(pts(t, w) - S.op(t, w)["pts"]))] for w in close[t]] for t in T}
    only = lambda rows, word: {t: [r for r in rows[t] if r[3] == word] for t in T}
    ccols = ["Woche", "Gegner", "Spielstand", "Ergebnis", "Abstand"]
    kz("close_w", "Knappe Siege", G_LUCK, "Siege mit weniger als 10 Punkten Abstand.", "max", cw, ("Der Nervendompteur", None),
       key={t: (cw[t], -cl[t]) for t in T}, pair="close_l", rel=["konto", "folie:knapp"], cols=ccols, b=only(cb, "Sieg"),
       views=[["Gegen wen", 1, -1]])
    kz("close_l", "Knappe Niederlagen", G_LUCK, "Niederlagen mit weniger als 10 Punkten Abstand.", "min", cl, (None, "Der Herzschmerz"),
       key={t: (cl[t], -cw[t]) for t in T}, pair="close_w", rel=["konto", "folie:knapp"], cols=ccols, b=only(cb, "Niederlage"),
       views=[["Gegen wen", 1, -1]])
    kz("close_d", "Knappe Siege minus knappe Niederlagen", G_LUCK, "Alle Spiele mit weniger als 10 Punkten Abstand: Siege zählen plus, Niederlagen minus.",
       "max", {t: cw[t] - cl[t] for t in T}, rel=["close_w", "close_l"], cols=ccols, b=cb)

    flip = {t: [[], []] for t in T}
    for t in T:
        for w in range(WEEKS):
            a, b_ = S.me(t, w), S.op(t, w)
            win = a["pts"] > b_["pts"]
            who = [(i, "eigener Spieler") for i in a["s"] if (a["pts"] - S.pts(i, w) + S.avg(i) > b_["pts"]) != win] + \
                  [(i, "Spieler des Gegners") for i in b_["s"] if (a["pts"] > b_["pts"] - S.pts(i, w) + S.avg(i)) != win]
            for i, side in who:
                flip[t][0 if win else 1].append([wk(w), N[b_["t"]], res(t, w), nm(i), side, r1(S.pts(i, w)), r1(S.avg(i))])
    fcols = ["Woche", "Gegner", "Spielstand", "Spieler", "Seite", "Punkte", "Schnitt"]
    games_of = lambda rows: len({r[0] for r in rows})
    fw = {t: games_of(flip[t][0]) for t in T}
    fl = {t: games_of(flip[t][1]) for t in T}
    kz("flip_w", "Siege, die ein Spieler gedreht hat", G_LUCK,
       "Ein Starter (eigener oder gegnerischer) lag weit neben seinem Saisonschnitt. Mit Schnitt hätte das Team verloren.", "max",
       fw, ("Der Ein-Mann-Held", None), pair="flip_l", rel=["konto", "buzzer", "folie:flips"], cols=fcols, b={t: flip[t][0] for t in T},
       views=[["Gegen wen", 1, -1], ["Spieler", 3, -1]])
    kz("flip_l", "Niederlagen, die ein Spieler gedreht hätte", G_LUCK,
       "Ein Starter lag weit neben seinem Saisonschnitt. Mit Schnitt hätte das Team gewonnen.", "min",
       fl, (None, "Um Haaresbreite"), pair="flip_w", rel=["konto", "folie:flips"], cols=fcols, b={t: flip[t][1] for t in T},
       views=[["Gegen wen", 1, -1], ["Spieler", 3, -1]])

    lucky = {t: 0 for t in T}
    lwin = {t: [] for t in T}
    for w in range(WEEKS):
        med = statistics.median(pts(t, w) for t in T)
        for t in T:
            x = pts(t, w)
            if S.won(t, w) and x < med:
                lucky[t] += 1; lwin[t].append(games[t][w] + ["Glückssieg"])
            if not S.won(t, w) and x > med:
                lucky[t] -= 1; lwin[t].append(games[t][w] + ["Pechniederlage"])
    kz("luckwins", "Glückssiege minus Pechniederlagen", G_LUCK,
       "Glückssieg: gewonnen mit Punkten unter dem Wochenmedian. Pechniederlage: verloren mit Punkten darüber.", "max", lucky,
       rel=["konto", "folie:gluecks2"], cols=["Woche", "Gegner", "Spielstand", "Ergebnis", "Art"], b=lwin)
    parts = {t: (wins[t] - allp[t] / 9, lucky[t], cw[t] - cl[t], fw[t] - fl[t]) for t in T}
    konto = {t: r1(sum(parts[t]) / 4) for t in T}
    kz("konto", "Glückskonto", G_LUCK, "Vier Arten von Glück in Siegen, gleich gewichtet. Plus heißt Glück, Minus heißt Pech.", "max",
       konto, ("Kleeblatt-Kapitän", "Schwarze-Katzen-Beauftragter"), rel=["rank_opp", "rank_diff", "allplay", "luckwins", "close_w", "flip_w", "folie:konto"],
       agg="sum", cols=["Spielplan (Siege minus All-Play)", "Glückssiege", "Knappe Spiele", "Gedrehte Spiele", "Konto"],
       b={t: [[r1(parts[t][0]), parts[t][1], parts[t][2], parts[t][3], konto[t]]] for t in T})

    bye = S.x.get("bye") or {}
    if bye:
        own = {t: {} for t in T}
        for t, w, i in starts:
            own[t][i] = own[t].get(i, 0) + S.pts(i, w)
        stars = {t: sorted(own[t], key=lambda i: -own[t][i])[:3] for t in T}
        missing = lambda t, w: [i for i in stars[t] if w in bye.get(i, []) and i in S.me(t, w)["s"] + S.me(t, w)["b"]]
        miss = lambda t, w: sum(S.avg(i) for i in missing(t, w))
        byel = {t: r1(sum(miss(opp(t, w), w) - miss(t, w) for w in range(WEEKS))) for t in T}
        brow = lambda t, w: [wk(w), N[opp(t, w)], ", ".join(nm(i) for i in missing(opp(t, w), w)) or "–",
                             ", ".join(nm(i) for i in missing(t, w)) or "–", r1(miss(opp(t, w), w) - miss(t, w))]
        kz("bye", "Bye-Glück", G_LUCK, "Schnittpunkte der Stars, die dem Gegner wegen Bye fehlten, minus die eigenen.", "max", byel,
           ("Der Bye-Profiteur", "Der Bye-Pechvogel"), rel=["out", "folie:bye"],
           cols=["Woche", "Gegner", "Fehlte beim Gegner", "Fehlte selbst", "Punkte"], views=[["Gegen wen", 1, 4]],
           b={t: [brow(t, w) for w in range(WEEKS) if missing(t, w) or missing(opp(t, w), w)] for t in T})

    def rec(t, plan):
        wn = 0
        for w in range(WEEKS):
            o = opp(plan, w)
            if o == t:
                o = plan
            wn += pts(t, w) > pts(o, w)
        return wn
    W = [[rec(t, p) for p in T] for t in T]
    ease = {p: r1(sum(W[t][p] for t in T if t != p) / (n - 1)) for p in T}
    wrank = lambda t, w: 1 + sum(pts(o, w) > pts(t, w) for o in T)
    kz("ease", "Spielplan-Leichtigkeit", G_LUCK,
       "Wie viele Siege die anderen neun Teams im Schnitt mit diesem Spielplan geholt hätten. Hoch = leichter Spielplan.", "max", ease,
       ("Die freie Fahrt", "Der Hindernislauf"), rel=["rank_opp", "rank_diff", "top_w", "chance", "folie:spielplan", "folie:tausch"], agg="none",
       cols=["Woche", "Gegner", "Punkte des Gegners", "Rang des Gegners", "Eigener Rang"],
       b={t: [[wk(w), N[opp(t, w)], r1(S.op(t, w)["pts"]), wrank(opp(t, w), w), wrank(t, w)] for w in range(WEEKS)] for t in T})
    # Wochenrang: 1 = meiste Punkte der Woche. Neutral = Ø-Rang, den ein zufälliger Gegner gehabt hätte (alle außer dem Team selbst)
    WR = [[wrank(t, w) for w in range(WEEKS)] for t in T]
    own_r = {t: round(sum(WR[t]) / WEEKS, 2) for t in T}
    opp_r = {t: round(sum(WR[opp(t, w)][w] for w in range(WEEKS)) / WEEKS, 2) for t in T}
    fair = {t: round(sum(WR[o][w] for o in T if o != t for w in range(WEEKS)) / WEEKS / (n - 1), 2) for t in T}
    de = lambda x, plus=False: (("+" if plus and x > 0 else "−" if x < 0 else "") + f"{abs(x):.2f}").replace(".", ",")
    rrows = {t: [[wk(w), N[opp(t, w)], WR[t][w], WR[opp(t, w)][w], WR[opp(t, w)][w] - WR[t][w]] for w in range(WEEKS)] for t in T}
    rcols = ["Woche", "Gegner", "Eigener Rang", "Rang des Gegners", "Differenz"]
    both = {t: f"Ø-Rang\u00a0{de(own_r[t])} · Gegner\u00a0{de(opp_r[t])}" for t in T}
    def lucky_plan(t):
        x = round(opp_r[t] - fair[t], 2)
        return f"Normal wären {de(fair[t])}<br>" + (f"{de(abs(x))} leichter: Glück" if x > 0 else f"{de(abs(x))} schwerer: Pech" if x < 0 else "genau normal")
    kz("rank_opp", "Ø Wochenrang der Gegner", G_LUCK, "Durchschnittlicher Rang der Gegner in der Woche des Duells.", "max", opp_r,
       rel=["rank_diff", "ease", "konto"], agg="none", cols=rcols, b=rrows)
    kz("rank_diff", "Wochenrang: Team gegen Gegner", G_LUCK, "Ø-Rang der Gegner minus eigener Ø-Rang.", "max",
       {t: round(sum(r[4] for r in rrows[t]) / WEEKS, 2) for t in T}, rel=["rank_opp", "allplay", "konto", "ease"], agg="none", cols=rcols, b=rrows)
    K["rank_diff"]["sign"], K["rank_diff"]["own"] = 1, [own_r[t] for t in T]
    K["rank_opp"]["sub"] = [lucky_plan(t) for t in T]
    for id in ("rank_diff", "ease", "konto"):
        K[id]["sub"] = [both[t] for t in T]
    K["allplay"]["sub"] = [f"Ø Wochenrang {de(own_r[t])}" for t in T]
    K["ease"]["matrix"] = W  # Siege von Team (Zeile) mit dem Spielplan von Team (Spalte)

    if n == 10:
        order = sorted(T, key=lambda t: pf[t])
        prank = {t: order.index(t) for t in T}
        key = [[W[t][p] * 16 + prank[t] for p in T] for t in T]
        top6 = [0] * n
        for perm in itertools.permutations(T):
            ks = [key[t][perm[t]] for t in T]
            cut = sorted(ks)[n - 6]
            for t in T:
                if ks[t] >= cut:
                    top6[t] += 1
        kz("chance", "Playoff-Chance über alle Auslosungen", G_LUCK,
           "Anteil aller 3.628.800 möglichen Spielplan-Verteilungen, in denen das Team unter die besten sechs kommt.", "max",
           {t: r1(pct(top6[t], 3628800)) for t in T}, ("Die sichere Bank", "Der Außenseiter"), rel=["ease", "folie:chancen"], agg="none")

    top = {t: [] for t in T}
    for w in range(WEEKS):
        best3 = sorted(T, key=lambda t: -pts(t, w))[:3]
        for t in T:
            if opp(t, w) in best3:
                top[t].append(w)
    tw = {t: sum(S.won(t, w) for w in top[t]) for t in T}
    tl = {t: len(top[t]) - tw[t] for t in T}
    tb = {t: [games[t][w] for w in top[t]] for t in T}
    tbw, tbl = only(tb, "Sieg"), only(tb, "Niederlage")
    kz("top_w", "Siege gegen die Top 3 der Woche", G_LUCK, "Siege gegen ein Team, das in dieser Woche unter den drei besten war.", "max",
       tw, ("Der Riesentöter", None), key={t: (tw[t], -tl[t]) for t in T}, pair="top_l", rel=["ease", "folie:topwoche"],
       cols=["Woche", "Gegner", "Spielstand", "Ergebnis"], b=tbw, views=[["Gegen wen", 1, -1]])
    kz("top_l", "Niederlagen gegen die Top 3 der Woche", G_LUCK, "Niederlagen gegen ein Team, das in dieser Woche unter den drei besten war.",
       "min", tl, (None, "Das Kanonenfutter"), key={t: (tl[t], -tw[t]) for t in T}, pair="top_w", rel=["ease", "folie:topwoche"],
       cols=["Woche", "Gegner", "Spielstand", "Ergebnis"], b=tbl, views=[["Gegen wen", 1, -1]])

    tg = {t: [] for t in T}
    for t in T:
        for w in range(WEEKS):
            for i in S.op(t, w)["s"]:
                v = S.pts(i, w)
                if v >= 15 and v == max(P[i]["w"][:WEEKS]):
                    tg[t].append([wk(w), N[opp(t, w)], nm(i), r1(v)])
    kz("target", "Saisonbestwerte der Gegner kassiert", G_LUCK, "Gegnerische Starter, die gegen das Team ihr bestes Saisonspiel hatten (mindestens 15 Punkte).",
       "min", {t: len(tg[t]) for t in T}, (None, "Die Zielscheibe"), rel=["hurt", "folie:gegner"],
       cols=["Woche", "Gegner", "Spieler", "Punkte"], b=tg, views=[["Von wem", 1, -1], ["Spieler", 2, -1]])

    lp = d.get("lp")
    if lp:
        kz("buzzer", "Siege durch den letzten Punkte-Spielzug", G_LUCK, "Duelle, die erst der allerletzte Punkte-Spielzug gedreht hat.", "max",
           {t: sum(1 for x in lp if x[1] == t) for t in T}, ("Der Buzzer-Beater", None),
           key={t: max([x[0] for x in lp if x[1] == t] or [0]) for t in T}, rel=["flip_w", "folie:lastplay"],
           cols=["Woche", "Gegner", "Spielstand"],
           b={t: [games[t][x[0] - 1][:3] for x in lp if x[1] == t] for t in T})

    # ---------- Spielzüge (Teamwerte aus stats.py, Belege folgen in Etappe 1b) ----------
    ts = d.get("ts") or {}
    if ts.get("drops"):
        kz("drops", "Drops", G_PLAY, "Fallengelassene Bälle der Startelf (Pro Football Reference).", "min", ts["drops"],
           ("Die Fanghände", "Drop It Like It’s Hot"), rel=["catchq", "folie:drops"])
    if tm:
        kz("fum", "Fumbles", G_PLAY, "Fumbles der Startelf, bei Gleichstand entscheiden die verlorenen.", "min",
           {t: tm[t]["fum"] for t in T}, ("Klebehand-Kommissar", "Die Butterfinger-Fabrik"),
           key={t: (tm[t]["fum"], tm[t]["fuml"]) for t in T}, rel=["fum_p", "folie:fumble"])
        kz("int", "Interceptions der Quarterbacks", G_PLAY, "Geworfene Interceptions der gestarteten Quarterbacks.", "min",
           {t: tm[t]["int"] for t in T}, (None, "Der Geschenkeverteiler"), rel=["dint"])
        kz("fgm", "Field Goals", G_PLAY, "Verwandelte Field Goals, bei Gleichstand zählen die aus 50+ Yards.", "max",
           {t: tm[t]["fgm"] for t in T}, ("Der Fernschütze", None), key={t: (tm[t]["fgm"], tm[t]["fg50"]) for t in T},
           rel=["fgq", "pos_K", "folie:kicker"])
        kz("fgq", "Field-Goal-Quote", G_PLAY, "Anteil verwandelter Field Goals in Prozent.", "max",
           {t: r1(pct(tm[t]["fgm"], tm[t]["fga"])) for t in T}, ("Der Scharfschütze", None), rel=["fgm", "pos_K"], agg="none")
        kz("dint", "Interceptions der Defense", G_PLAY, "Abgefangene Pässe der gestarteten Defense.", "max",
           {t: tm[t]["dint"] for t in T}, ("Der Pick-Dieb", None), rel=["sack", "pos_DEF"])
        kz("sack", "Sacks", G_PLAY, "Sacks der gestarteten Defense.", "max", {t: tm[t]["sack"] for t in T},
           ("Die Quarterback-Jäger", None), rel=["dint", "pos_DEF"])
    if ts.get("rz"):
        kz("rzq", "Touchdown-Quote in der Red Zone", G_PLAY, "Anteil der Red-Zone-Touches, die zum Touchdown führten.", "max",
           {t: r1(pct(ts["rztd"][t], ts["rz"][t])) for t in T}, ("Der Eiskalte", None), rel=["ez_td", "folie:redzone"], agg="none")
    if ts.get("ez"):
        kz("ez_td", "Touchdowns aus Endzonen-Würfen", G_PLAY, "Touchdowns nach Würfen in die Endzone, bei Gleichstand zählen weniger Würfe.",
           "max", ts["eztd"], ("Der Endzone-Sniper", None), key={t: (ts["eztd"][t], -ts["ez"][t]) for t in T},
           pair="ezq", rel=["rzq", "folie:endzone"])
        kz("ezq", "Quote der Endzonen-Würfe", G_PLAY, "Anteil der Würfe in die Endzone, die zum Touchdown wurden.", "max",
           {t: r1(pct(ts["eztd"][t], ts["ez"][t])) for t in T}, (None, "Das Streufeuer"), pair="ez_td", rel=["folie:endzone"], agg="none")
    if ts.get("stopnotd"):
        kz("stopnotd", "Drives nach Stopp ohne Touchdown", G_PLAY, "Drives, bei denen ein Starter kurz vor der Endzone gestoppt wurde und kein Touchdown mehr kam.",
           "min", ts["stopnotd"], ("Der Vollstrecker", "Knapp vorbei"), rel=["stop_p", "folie:goalline2"])
    if ts.get("sneak"):
        kz("sneak", "Touchdown nach Stopp an andere verloren", G_PLAY,
           "Ein eigener Starter wurde in den letzten 5 Yards gestoppt, den Touchdown machte dann irgendein Spieler außerhalb der eigenen Startelf (auch Bank, Free Agent oder Starter eines anderen Teams).",
           "min", ts["sneak"], (None, "Der Türöffner"), rel=["robbed", "steal", "stopnotd", "folie:goalline3"])
    if ts.get("robbed"):
        kz("robbed", "Touchdowns geklaut bekommen", G_PLAY,
           "Ein eigener Starter wurde in den letzten 5 Yards gestoppt, den Touchdown machte dann ein Starter eines anderen Teams. Genau das Spiegelbild von Touchdowns geklaut.",
           "min", ts["robbed"], (None, "Das Sneak-Opfer"), pair="steal", rel=["sneak", "stopnotd", "folie:goalline3"])
    if ts.get("steal"):
        kz("steal", "Touchdowns geklaut", G_PLAY,
           "Ein Starter eines anderen Teams wurde in den letzten 5 Yards gestoppt, den Touchdown machte dann ein eigener Starter. Je Drive einmal.",
           "max", ts["steal"], ("Sneaky Pete", None), pair="robbed", rel=["sneak", "stopnotd", "folie:goalline3"])
    if S.ps:
        catch = {}
        for t, w, i in starts:
            if S.pos(i) in ("RB", "WR", "TE"):
                a = catch.setdefault((i, t), [0, 0])
                a[0] += S.stat(i, w, "rec"); a[1] += S.stat(i, w, "tgt")
        team = {t: [0, 0] for t in T}
        for (i, t), (r, g) in catch.items():
            team[t][0] += r; team[t][1] += g
        kz("catchq", "Catch-Quote", G_PLAY, "Catches geteilt durch Anspiele der gestarteten Running Backs, Wide Receiver und Tight Ends.", "max",
           {t: r1(pct(*team[t])) for t in T}, (None, "Fäustlinge"), rel=["drops", "catchq_p"], agg="none",
           cols=["Spieler", "Catches", "Anspiele", "Quote"],
           b={t: [[nm(i), r, g, r1(pct(r, g))] for (i, o), (r, g) in sorted(sorted(catch.items()), key=lambda z: -z[1][1]) if o == t and g] for t in T})

    # ---------- Einzelspieler im Team (Spieler und Team immer zusammen) ----------
    def best_event(rows, best):
        """rows: (wert, team, beleg). Wert je Team = bester Einzelwert, Belege = Top 5 des Teams."""
        pick = max if best == "max" else min
        v = {t: pick([x for x, o, _ in rows if o == t], default=None) for t in T}
        b = {t: [r for x, o, r in sorted([z for z in rows if z[1] == t], key=lambda z: z[0], reverse=best == "max")[:5]] for t in T}
        return v, b
    up = [(S.pts(i, w) - S.avg(i, w), t, [wk(w), N[opp(t, w)], nm(i), r1(S.pts(i, w)), r1(S.avg(i, w))]) for t, w, i in starts]
    v, b = best_event(up, "max")
    kz("over", "Spiel weit über dem eigenen Schnitt", G_ONE, "Größter Vorsprung eines Starters vor seinem Saisonschnitt (ohne dieses Spiel).",
       "max", {t: r1(v[t]) for t in T}, ("Der Überflieger", None), key=v, pair="under", rel=["flip_w", "folie:ueber"], agg="max",
       cols=["Woche", "Gegner", "Spieler", "Punkte", "Schnitt"], b=b)
    dn = [(S.avg(i, w) - S.pts(i, w), t, [wk(w), N[opp(t, w)], nm(i), r1(S.pts(i, w)), r1(S.avg(i, w))])
          for t, w, i in starts if S.avg(i, w) >= 12]
    v, b = best_event(dn, "max")
    kz("under", "Spiel weit unter dem eigenen Schnitt", G_ONE, "Größter Rückstand eines Starters (Schnitt mindestens 12) auf seinen Saisonschnitt.",
       "min", {t: r1(v[t]) if v[t] is not None else None for t in T}, (None, "Der Tauchgang"), key=v, pair="over",
       rel=["flip_l", "folie:unter"], agg="max", cols=["Woche", "Gegner", "Spieler", "Punkte", "Schnitt"], b=b)
    one = [(S.pts(i, w), t, [wk(w), N[opp(t, w)], nm(i), r1(S.pts(i, w))]) for t, w, i in starts]
    v, b = best_event(one, "max")
    kz("single_hi", "Beste Einzelleistung", G_ONE, "Die meisten Punkte eines Starters in einem Spiel.", "max", v, ("Die Rakete", None),
       pair="single_lo", rel=["over", "folie:einzel"], agg="max", cols=["Woche", "Gegner", "Spieler", "Punkte"], b=b)
    v, b = best_event(one, "min")
    kz("single_lo", "Schwächste Einzelleistung", G_ONE, "Die wenigsten Punkte eines Starters in einem Spiel.", "max", v,
       (None, "Der Rückwärtsgang"), pair="single_hi", rel=["under", "folie:minus"], agg="min",
       cols=["Woche", "Gegner", "Spieler", "Punkte"], b=b)
    own = {}
    for t, w, i in starts:
        if S.pos(i) not in ("K", "DEF"):
            own[i, t] = own.get((i, t), 0) + S.pts(i, w)
    v, b = best_event([(x, t, [nm(i), r1(x)]) for (i, t), x in own.items()], "max")
    kz("star", "Bester Spieler für das Team", G_ONE, "Die meisten Startelf-Punkte eines Spielers für dieses Team (ohne Kicker und Defense).",
       "max", {t: r1(v[t]) for t in T}, ("Die Traumehe", None), key=v, pair="hurt", rel=["pos_QB", "folie:hass"], agg="none",
       cols=["Spieler", "Punkte"], b=b)
    hurt = {}
    for t in T:
        for w in range(WEEKS):
            for i in S.op(t, w)["s"]:
                hurt[i, t] = hurt.get((i, t), 0) + S.pts(i, w)
    v, b = best_event([(x, t, [nm(i), r1(x)]) for (i, t), x in hurt.items()], "max")
    kz("hurt", "Gefährlichster Gegenspieler", G_ONE, "Die meisten Punkte eines gegnerischen Starters gegen dieses Team, alle Duelle zusammen.",
       "min", {t: r1(v[t]) for t in T}, (None, "Der Albtraum"), key=v, pair="star", rel=["target", "folie:hass"], agg="none",
       cols=["Spieler", "Punkte gegen das Team"], b=b)
    if S.ps:
        fum = {}
        for t, w, i in starts:
            if S.pos(i) != "DEF":
                a = fum.setdefault((i, t), [0, 0])
                a[0] += S.stat(i, w, "fum"); a[1] += S.stat(i, w, "fuml")
        rows = [(tuple(x), t, [nm(i), x[0], x[1]]) for (i, t), x in fum.items() if x[0]]
        v, b = best_event(rows, "max")
        kz("fum_p", "Meiste Fumbles eines Spielers", G_ONE, "Fumbles eines Starters für dieses Team, bei Gleichstand zählen die verlorenen.",
           "min", {t: v[t][0] if v[t] else 0 for t in T}, (None, "Hot Potato"), key={t: v[t] or (0, 0) for t in T},
           rel=["fum"], agg="none", cols=["Spieler", "Fumbles", "Verloren"], b=b)
        ok = [(pct(r, g), t, [nm(i), r, g, r1(pct(r, g))]) for (i, t), (r, g) in catch.items() if g >= 30]
        if ok:
            v, b = best_event(ok, "min")
            kz("catchq_p", "Schwächste Catch-Quote eines Spielers", G_ONE, "Catches geteilt durch Anspiele, Spieler mit mindestens 30 Anspielen.",
               "max", {t: r1(v[t]) if v[t] is not None else None for t in T}, (None, "Return to Sender"), key=v,
               rel=["catchq"], agg="none", cols=["Spieler", "Catches", "Anspiele", "Quote"], b=b)
    pk = d.get("pk") or {}
    for key, id, n_, e, aw, best in (("stop", "stop_p", "Am häufigsten kurz vor der Endzone gestoppt",
                                      "Starter, die in den letzten 5 Yards vor der Endzone gestoppt wurden.", (None, "So close, Bro"), "min"),
                                     ):
        if pk.get(key):
            rows = [(x, t, [nm(i), x]) for x, i, t, _ in pk[key]]
            v, b = best_event(rows, "max")
            kz(id, n_, G_ONE, e + " Nur die zehn Spitzenreiter der Liga sind erfasst.", best, {t: v[t] or 0 for t in T}, aw,
               rel=["stopnotd", "folie:goalline"], agg="none",
               cols=["Spieler", "Anzahl"], b=b)
    # Belege der Spielzug-Werte: jeder Einzelfall mit Woche, Gegner und Spieler
    yn = lambda x: "ja" if x else "nein"
    # Drives (stats.py): Feld 7 = Name des Schützen (immer da), Feld 8 = Viertel des Stopps; ältere Dateien haben beides nicht
    shooter = lambda e: nm(e[4]) if e[4] else (e[7] if len(e) > 7 and e[7] else "?")
    qtr = lambda e: (("Q%d" % e[8]) if e[8] <= 4 else "OT") if len(e) > 8 and e[8] else "?"
    plays = {"drops": ("drop", ["Spieler", "Drops"], lambda e: [e[3]]),
             "sneak": ("drv", ["Team des Schützen", "Gestoppt", "Touchdown von", "Direktes Duell", "Viertel"],
                       lambda e: [shooter(e), yn(e[5] >= 0 and e[5] == opp(e[1], e[0] - 1)), qtr(e)] if e[3] == "Touchdown weggeschnappt" else None),
             "fum": ("fum", ["Spieler", "Verloren"], lambda e: [yn(e[3])]),
             "int": ("int", ["Quarterback", "Pick-Six"], lambda e: [yn(e[3])]),
             "fgm": ("fg", ["Kicker", "Yards", "Getroffen"], lambda e: [e[3], yn(e[4])]),
             "dint": ("dint", ["Defense"], lambda e: []),
             "ez_td": ("ez", ["Angespielt", "Touchdown"], lambda e: [yn(e[3])]),
             "stopnotd": ("drv", ["Gestoppt", "Viertel"], lambda e: [qtr(e)] if e[3] == "kein Touchdown" else None),
             }
    plays["robbed"] = ("drv", plays["sneak"][1], lambda e: plays["sneak"][2](e) if e[5] >= 0 else None)
    plays["fgq"], plays["ezq"] = plays["fgm"], plays["ez_td"]
    pview = {"drops": [["Spieler", 2, 3]], "fum": [["Spieler", 2, -1]], "int": [["Quarterback", 2, -1]], "fgm": [["Kicker", 2, -1]],
             "fgq": [["Kicker", 2, -1]], "ez_td": [["Angespielt", 2, -1]], "ezq": [["Angespielt", 2, -1]],
             "stopnotd": [["Gestoppt", 2, -1]], "sneak": [["Team des Schützen", 2, -1], ["Gestoppter Spieler", 3, -1]],
             "robbed": [["Team des Schützen", 2, -1], ["Gestoppter Spieler", 3, -1]]}
    for id, (kind, cols, more) in plays.items():
        if id not in K or not ev or kind not in ev:
            continue
        b = {str(t): [] for t in T}
        for e in sorted(ev[kind], key=lambda e: e[0]):
            x = more(e)
            if x is not None:
                lead = [N[e[5]] if e[5] >= 0 else "in keiner Startelf"] if id in ("sneak", "robbed") else []
                b[str(e[1])].append([e[0], N[opp(e[1], e[0] - 1)]] + lead + [nm(e[2])] + x)
        K[id]["cols"], K[id]["b"] = ["Woche", "Gegner"] + cols, b
        if id in pview:
            K[id]["views"] = pview[id]
        if id in ("sneak", "robbed"):
            K[id]["duel"] = 5  # Spalte "Direktes Duell"
    # Red Zone je Spieler und Sacks je Woche zusammengefasst (sonst über 1000 Zeilen)
    if ev and "rzq" in K and "rz" in ev:
        agg = {}
        for e in ev["rz"]:
            a = agg.setdefault((e[1], e[2]), [0, 0]); a[0] += 1; a[1] += e[3]
        K["rzq"].update(cols=["Spieler", "Touches", "Touchdowns", "Quote"], views=[["Spieler", 0, 2]],
                        b={str(t): [[nm(i), x, y, r1(pct(y, x))] for (o, i), (x, y) in sorted(sorted(agg.items()), key=lambda z: -z[1][0]) if o == t]
                           for t in T})
    if ev and "sack" in K and "sack" in ev:
        agg = {}
        for e in ev["sack"]:
            agg[e[1], e[0], e[2]] = agg.get((e[1], e[0], e[2]), 0) + 1
        K["sack"].update(cols=["Woche", "Gegner", "Defense", "Sacks"], views=[["Defense", 2, 3]],
                         b={str(t): [[w, N[opp(t, w - 1)], nm(i), x] for (o, w, i), x in sorted(agg.items()) if o == t] for t in T})
    for id, same in (("fgq", "fgm"), ("ezq", "ez_td")):
        if id in K and same in K and K[same]["b"] == K[id]["b"]:
            K[id]["same"] = same
            del K[id]["b"]
    # Geklaute Touchdowns aus Sicht des Teams, das getroffen hat: von welchem Team, im direkten Duell?, welcher Spieler
    if "steal" in K and ev and "drv" in ev:
        b = {str(t): [] for t in T}  # eine Zeile je bestohlenem Team (selten zwei in einem Drive)
        for e in sorted(ev["drv"], key=lambda e: e[0]):
            if e[3] == "Touchdown weggeschnappt" and e[5] >= 0:
                t, w = e[5], e[0]
                b[str(t)].append([w, N[opp(t, w - 1)], N[e[1]], nm(e[2]), shooter(e), yn(e[1] == opp(t, w - 1)), qtr(e)])
        K["steal"].update(cols=["Woche", "Gegner", "Bestohlenes Team", "Gestoppt", "Touchdown von", "Direktes Duell", "Viertel"], b=b,
                          views=[["Bestohlenes Team", 2, -1], ["Schütze", 4, -1]], duel=5)
    # Ranglisten, die bisher nur Teamwerte hatten (Wunsch Betreiber 18.12.): Liga-Rangliste, dann je Team die Spieler,
    # bei seltenen Ereignissen jeder Fall in einer Zeile. Gleiche Quelle wie die Teamwerte (stats.py), die Summen stimmen überein.
    def per_player(id, n_, e, best, rows, cols, val, sort=1, agg="sum"):
        """rows: (Team, Spieler, [Werte]) je Spieler; val(Summen) = Teamwert."""
        tot = {t: [0] * len(cols[1:]) for t in T}
        b = {t: [] for t in T}
        for t, i, x in rows:
            tot[t] = [a + y for a, y in zip(tot[t], x)]
            b[t].append([nm(i)] + x)
        for t in T:
            b[t].sort(key=lambda r: (-r[sort], r[0]))
        kz(id, n_, G_PLAY, e, best, {t: val(tot[t]) for t in T}, agg=agg, cols=cols, b=b)
    q = lambda a, b: r1(pct(a, b)) if b else 0
    if ev and "ply" in ev:
        pos = S.pos
        ply = ev["ply"]
        per_player("rushtd", "Rushing-Touchdowns", "Lauf-Touchdowns der Startelf, alle Positionen.", "max",
                   [(r[0], r[1], [r[6]]) for r in ply if r[6]], ["Spieler", "Touchdowns"], lambda x: x[0])
        per_player("rbyd", "Rushing Yards der Running Backs", "Laufyards der gestarteten Running Backs.", "max",
                   [(r[0], r[1], [r[5]]) for r in ply if pos(r[1]) == "RB" and r[5]], ["Spieler", "Yards"], lambda x: x[0])
        per_player("wryd", "Receiving Yards der Wide Receiver", "Fangyards der gestarteten Wide Receiver.", "max",
                   [(r[0], r[1], [r[4], r[3]]) for r in ply if pos(r[1]) == "WR" and (r[4] or r[3])], ["Spieler", "Yards", "Catches"], lambda x: x[0])
        qb = [(r[0], r[1], [r[7], r[8]]) for r in ply if pos(r[1]) == "QB" and r[8]]
        per_player("cmp", "QB-Completions", "Angekommene Pässe der gestarteten Quarterbacks.", "max", qb,
                   ["Spieler", "Completions", "Versuche"], lambda x: x[0])
        per_player("cmpq", "Completion-Quote der Quarterbacks", "Angekommene Pässe geteilt durch Passversuche der gestarteten Quarterbacks.", "max", qb,
                   ["Spieler", "Completions", "Versuche"], lambda x: q(*x), agg="none")
        for p_, word in (("RB", "Running Backs"), ("WR", "Wide Receiver"), ("TE", "Tight Ends")):
            rows = [(r[0], r[1], [r[2], r[3]]) for r in ply if pos(r[1]) == p_ and r[2]]
            per_player("tgt_" + p_, p_ + "-Targets", f"Anspiele der gestarteten {word}.", "max", rows, ["Spieler", "Targets", "Catches"], lambda x: x[0])
            per_player("cq_" + p_, f"Catch-Quote {word}", f"Catches geteilt durch Anspiele der gestarteten {word}.", "max", rows,
                       ["Spieler", "Targets", "Catches"], lambda x: q(x[1], x[0]), agg="none")
        # Drops je Spieler im Verhältnis zu seinen Anspielen
        tg = {}
        for r in ply:
            if pos(r[1]) in ("RB", "WR", "TE"):
                tg[r[0], r[1]] = r[2]
        dr = {}
        for e in ev.get("drop", []):
            dr[e[1], e[2]] = dr.get((e[1], e[2]), 0) + e[3]
        per_player("dropq", "Drop-Quote", "Drops geteilt durch Anspiele der gestarteten Running Backs, Wide Receiver und Tight Ends.", "min",
                   [(t, i, [dr.get((t, i), 0), g]) for (t, i), g in sorted(tg.items())], ["Spieler", "Drops", "Targets"], lambda x: q(*x), agg="none")
    if ev and "fum" in ev:
        fm = {}
        for e in ev["fum"]:
            a = fm.setdefault((e[1], e[2]), [0, 0]); a[0] += 1; a[1] += e[3]
        rows = [(t, i, x) for (t, i), x in sorted(fm.items())]
        per_player("fumq", "Verlorene Fumbles (Quote)", "Anteil der Fumbles der Startelf, die der Gegner aufgenommen hat.", "min", rows,
                   ["Spieler", "Fumbles", "Verloren"], lambda x: q(x[1], x[0]), agg="none")
        b = {t: [] for t in T}
        for e in sorted(ev["fum"], key=lambda e: e[0]):
            if e[3]:
                b[e[1]].append([e[0], N[opp(e[1], e[0] - 1)], nm(e[2])])
        kz("fuml", "Verlorene Fumbles", G_PLAY, "Fumbles der Startelf, bei denen der Gegner den Ball bekam.", "min",
           {t: len(b[t]) for t in T}, cols=["Woche", "Gegner", "Spieler"], b=b, rel=["fum", "fumq"])
    for kind, ids in (("rz", (("rz", None, "Red-Zone-Touches", "Ballkontakte der Startelf in den letzten 20 Yards (Läufe und Catches)."),
                              ("rz_RB", "RB", "Red-Zone-Touches Running Backs", "Ballkontakte gestarteter Running Backs in den letzten 20 Yards."),
                              ("rz_WR", "WR", "Red-Zone-Touches Wide Receiver", "Ballkontakte gestarteter Wide Receiver in den letzten 20 Yards."),
                              ("rz_TE", "TE", "Red-Zone-Touches Tight Ends", "Ballkontakte gestarteter Tight Ends in den letzten 20 Yards."))),
                      ("ez", (("ez", None, "Würfe in die Endzone", "Pässe der Liga direkt in die Endzone auf Spieler der Startelf."),
                              ("ez_WR", "WR", "Endzonen-Würfe auf Wide Receiver", "Würfe in die Endzone auf gestartete Wide Receiver."),
                              ("ez_TE", "TE", "Endzonen-Würfe auf Tight Ends", "Würfe in die Endzone auf gestartete Tight Ends."),
                              ("ez_RB", "RB", "Endzonen-Würfe auf Running Backs", "Würfe in die Endzone auf gestartete Running Backs.")))):
        if not ev or kind not in ev:
            continue
        for id, p_, n_, e in ids:
            agg_ = {}
            for x in ev[kind]:
                if p_ is None or S.pos(x[2]) == p_:
                    a = agg_.setdefault((x[1], x[2]), [0, 0]); a[0] += 1; a[1] += x[3]
            per_player(id, n_, e, "max", [(t, i, x) for (t, i), x in sorted(agg_.items())],
                       ["Spieler", "Touches" if kind == "rz" else "Würfe", "Touchdowns"], lambda x: x[0])
    if ev and "stop" in ev and all(len(x) > 4 for x in ev["stop"]):
        for id, f_, n_, e in (("st_all", lambda x: True, "Stopps in den letzten 5 Yards", "Läufe und Catches der Startelf, die 1 bis 5 Yards vor der Endzone endeten."),
                              ("st_rb", lambda x: x[4] == "run" and S.pos(x[2]) == "RB", "Läufe der Running Backs gestoppt", "Läufe gestarteter Running Backs, die 1 bis 5 Yards vor der Endzone endeten."),
                              ("st_wr", lambda x: x[4] == "pass" and S.pos(x[2]) == "WR", "Catches der Wide Receiver gestoppt", "Catches gestarteter Wide Receiver, die 1 bis 5 Yards vor der Endzone endeten."),
                              ("st_te", lambda x: x[4] == "pass" and S.pos(x[2]) == "TE", "Catches der Tight Ends gestoppt", "Catches gestarteter Tight Ends, die 1 bis 5 Yards vor der Endzone endeten."),
                              ("st_rbc", lambda x: x[4] == "pass" and S.pos(x[2]) == "RB", "Catches der Running Backs gestoppt", "Catches gestarteter Running Backs, die 1 bis 5 Yards vor der Endzone endeten."),
                              ("st_qb", lambda x: x[4] == "run" and S.pos(x[2]) == "QB", "Läufe der Quarterbacks gestoppt", "Läufe gestarteter Quarterbacks, die 1 bis 5 Yards vor der Endzone endeten."),
                              ("st1", lambda x: x[3] <= 1, "Stopps an der 1-Yard-Linie", "Läufe und Catches der Startelf, die genau 1 Yard vor der Endzone endeten.")):
            agg_ = {}
            for x in ev["stop"]:
                if f_(x):
                    a = agg_.setdefault((x[1], x[2]), [0, 0]); a[0] += 1; a[1] += x[3] <= 1
            cols = ["Spieler", "Stopps"] + ([] if id == "st1" else ["davon an der 1"])
            per_player(id, n_, e, "min", [(t, i, x if id != "st1" else x[:1]) for (t, i), x in sorted(agg_.items())], cols, lambda x: x[0])
    if ev and "drv" in ev:
        b = {t: [] for t in T}
        for e in sorted(ev["drv"], key=lambda e: e[0]):
            b[e[1]].append([e[0], N[opp(e[1], e[0] - 1)], nm(e[2]), {"kein Touchdown": "kein TD", "Touchdown selbst": "TD selbst",
                            "Touchdown eines Teamkollegen": "TD Teamkollege", "Touchdown weggeschnappt": "TD von anderem"}.get(e[3], e[3])])
        n_drv = {t: len(b[t]) for t in T}
        kz("drv", "Drives mit Stopp in den letzten 5 Yards", G_PLAY, "Angriffe, in denen ein Starter 1 bis 5 Yards vor der Endzone gestoppt wurde. Je Team und Angriff einmal.",
           "max", n_drv, cols=["Woche", "Gegner", "Gestoppt", "Ausgang"], b=b, rel=["stopnotd", "sneak"])
        cnt = lambda word: {t: sum(r[3] == word for r in b[t]) for t in T}
        for id, word, n_, e in (("drvq", "kein TD", "Drives nach Stopp ohne Touchdown (Quote)", "Anteil der Drives mit Stopp, in denen danach kein Touchdown mehr kam."),
                                ("sneakq", "TD von anderem", "Drives, in denen der Touchdown weggeschnappt wurde (Quote)", "Anteil der Drives mit Stopp, in denen ein Spieler außerhalb der eigenen Startelf den Touchdown machte.")):
            c_ = cnt(word)
            kz(id, n_, G_PLAY, e, "min", {t: q(c_[t], n_drv[t]) for t in T}, agg="none",
               cols=["Woche", "Gegner", "Gestoppt", "Ausgang"], b=b, rel=["drv"])
    if ev and "fg" in ev:
        for id, yd in (("fg50", 50), ("fg55", 55)):
            b = {t: [] for t in T}
            for e in sorted(ev["fg"], key=lambda e: e[0]):
                if e[4] and e[3] >= yd:
                    b[e[1]].append([e[0], N[opp(e[1], e[0] - 1)], nm(e[2]), e[3]])
            kz(id, f"Field Goals aus {yd}+ Yards", G_PLAY, f"Verwandelte Field Goals aus {yd} Yards und mehr.", "max",
               {t: len(b[t]) for t in T}, cols=["Woche", "Gegner", "Kicker", "Yards"], b=b, rel=["fgm", "fgq"])
    if ev and "deftd" in ev:
        b = {t: [] for t in T}
        for e in sorted(ev["deftd"], key=lambda e: e[0]):
            b[e[1]].append([e[0], N[opp(e[1], e[0] - 1)], nm(e[2]), e[3]])
        kz("deftd", "Defense-Touchdowns", G_PLAY, "Touchdowns der gestarteten Defense nach Interception oder Fumble.", "max",
           {t: len(b[t]) for t in T}, cols=["Woche", "Gegner", "Defense", "Nach"], b=b, rel=["dint", "pos_DEF"])
    kz("pa", "Gegnerpunkte", G_FORM, "Punkte, die die Gegner in Woche 1 bis 14 gegen das Team geholt haben.", "min",
       {t: round(sum(S.op(t, w)["pts"] for w in range(WEEKS)), 2) for t in T}, cols=["Woche", "Gegner", "Ergebnis"],
       b={t: [[wk(w), N[opp(t, w)], res(t, w)] for w in range(WEEKS)] for t in T}, rel=["pts"])
    # Schnitt pro Start (Wunsch Betreiber 23.12.), gleiche Definition wie posavg_*: Summe geteilt durch die Starts auf der Position
    count = {}
    for t, w, i in starts:
        count[t, i] = count.get((t, i), 0) + 1
    team_starts = {p: [sum(c for (o, i), c in count.items() if o == t and S.pos(i) == p) for t in T] for p in POS}
    by_name = {(t, nm(i)): c for (t, i), c in count.items()}
    for id, p in PER.items():
        e = K.get(id)
        if not e:
            continue
        dec = 1 if max(e["v"]) >= 1000 else 2  # Yards mit einer Stelle, seltene Ereignisse mit zwei
        st = team_starts[p]
        e["st"], e["ad"] = st, dec
        half = lambda x: math.floor(x * 10 ** dec + .5) / 10 ** dec  # ab ,5 aufrunden wie in der App, sonst weicht der Rang vom Rekordbuch ab
        e["av"] = [half(e["v"][t] / st[t]) if st[t] else None for t in T]
        if p in FLEX:
            e["flex"], e["pos"] = 1, p
        if e["cols"][0] == "Spieler":
            c = next((c for c in ("Catches", "Touchdowns", "Versuche") if c in e["cols"][2:]), None)
            if c:
                e["x"] = [c, [sum(r[e["cols"].index(c)] for r in e["b"][str(t)]) for t in T]]
            e["b"] = {t: [r + [by_name[int(t), r[0]], half(r[1] / by_name[int(t), r[0]])] for r in rs] for t, rs in e["b"].items()}
            e["cols"] = e["cols"] + ["Starts", "Ø je Start"]
    # Teamnamen in den Belegen als Teamnummer (die App zeigt den Namen samt Logo), Spaltentyp in ct
    for e in K.values():
        if "b" in e:  # eigene Kopie: mehrere Kennzahlen teilen sich Zeilen, sonst sieht die zweite schon Nummern statt Namen
            e["b"] = {t: [list(r) for r in rs] for t, rs in e["b"].items()}
        rows = [r for rs in e.get("b", {}).values() for r in rs]
        e["ct"] = ["t" if rows and all(len(r) > c and r[c] in N for r in rows) else "" for c in range(len(e["cols"]))]
        for rs in e.get("b", {}).values():
            for r in rs:
                for c, x in enumerate(e["ct"]):
                    if x == "t":
                        r[c] = N.index(r[c])
    for e in K.values():
        if "same" in e:
            e["ct"] = K[e["same"]]["ct"]
    return plain(K)

# Klartext je Kennzahl (Wunsch Betreiber 17.12.): Name, Erklärung in einfachen Worten, Satz mit dem Wert ({v}) für die Detailseite.
# Hier zentral, damit alle Detailseiten gleich klingen. Spaltennamen: "Spieler" statt "Gestoppt" usw.
TEXT = {
    "pos_QB": ("Punkte der Quarterbacks", "Alle Punkte, die gestartete Quarterbacks geholt haben.", "{v} Punkte von Quarterbacks in der Startelf"),
    "pos_RB": ("Punkte der Running Backs", "Alle Punkte, die gestartete Running Backs geholt haben, auch auf der Flex-Position.", "{v} Punkte von Running Backs in der Startelf"),
    "pos_WR": ("Punkte der Wide Receiver", "Alle Punkte, die gestartete Wide Receiver geholt haben, auch auf der Flex-Position.", "{v} Punkte von Wide Receivern in der Startelf"),
    "pos_TE": ("Punkte der Tight Ends", "Alle Punkte, die gestartete Tight Ends geholt haben, auch auf der Flex-Position.", "{v} Punkte von Tight Ends in der Startelf"),
    "posavg_RB": ("Ø Punkte je Running Back", "Punkte der gestarteten Running Backs geteilt durch ihre Starts. Wer über Flex öfter einen Running Back aufstellt, hat dadurch keinen Vorteil.", "Im Schnitt {v} Punkte pro Running Back in der Startelf"),
    "posavg_WR": ("Ø Punkte je Wide Receiver", "Punkte der gestarteten Wide Receiver geteilt durch ihre Starts. Wer über Flex öfter einen Wide Receiver aufstellt, hat dadurch keinen Vorteil.", "Im Schnitt {v} Punkte pro Wide Receiver in der Startelf"),
    "posavg_TE": ("Ø Punkte je Tight End", "Punkte der gestarteten Tight Ends geteilt durch ihre Starts. Wer über Flex öfter einen Tight End aufstellt, hat dadurch keinen Vorteil.", "Im Schnitt {v} Punkte pro Tight End in der Startelf"),
    "posavg_QB": ("Ø Punkte je Quarterback", "Punkte der gestarteten Quarterbacks geteilt durch ihre Starts. Wochen, in denen die Position leer blieb, zählen nicht mit.", "Im Schnitt {v} Punkte pro Quarterback in der Startelf"),
    "posavg_K": ("Ø Punkte je Kicker", "Punkte der gestarteten Kicker geteilt durch ihre Starts. Wochen, in denen die Position leer blieb, zählen nicht mit.", "Im Schnitt {v} Punkte pro Kicker in der Startelf"),
    "posavg_DEF": ("Ø Punkte je Defense", "Punkte der gestarteten Defenses geteilt durch ihre Starts. Wochen, in denen die Position leer blieb, zählen nicht mit.", "Im Schnitt {v} Punkte pro Defense in der Startelf"),
    "pos_K": ("Punkte der Kicker", "Alle Punkte, die gestartete Kicker geholt haben.", "{v} Punkte von Kickern in der Startelf"),
    "pos_DEF": ("Punkte der Defense", "Alle Punkte, die die gestartete Defense geholt hat.", "{v} Punkte von der Defense in der Startelf"),
    "pts": ("Punkte gesamt", "Alle Punkte der Startelf, Woche 1 bis 14.", "{v} Punkte in 14 Wochen"),
    "wins": ("Siege", "Gewonnene Duelle, Woche 1 bis 14.", "{v} Siege"),
    "games": ("Spiele", "Gespielte Duelle.", "{v} Spiele"),
    "allplay": ("Siege gegen alle", "Jede Woche gegen alle neun anderen Teams verglichen, als hätte man gegen jedes gespielt. Zeigt die Stärke ohne Spielplan-Glück.", "{v} von 126 möglichen Siegen gegen alle"),
    "wk_hi": ("Beste Woche", "Die höchste Punktzahl in einer einzigen Woche.", "Beste Woche: {v} Punkte"),
    "wk_lo": ("Schwächste Woche", "Die niedrigste Punktzahl in einer einzigen Woche.", "Schwächste Woche: {v} Punkte"),
    "gap_max": ("Höchste Niederlage", "Die deutlichste Niederlage, gemessen am Abstand zum Gegner.", "{v} Punkte hinter dem Gegner, so hoch wie nie"),
    "streak_w": ("Längste Siegesserie", "Die meisten Siege in Folge.", "{v} Siege in Folge"),
    "streak_l": ("Längste Niederlagenserie", "Die meisten Niederlagen in Folge.", "{v} Niederlagen in Folge"),
    "sd": ("Schwankung der Wochenpunkte", "Wie stark die Punkte von Woche zu Woche schwanken. Kleine Zahl = immer ähnlich viele Punkte.", "Schwankung: {v} Punkte"),
    "gap_avg": ("Ø Abstand in Niederlagen", "Wie knapp das Team im Schnitt verloren hat.", "Im Schnitt mit {v} Punkten Abstand verloren"),
    "td": ("Touchdowns", "Touchdowns der Startelf durch Lauf, Fang oder Pass. Ohne Defense.", "{v} Touchdowns der Startelf"),
    "draft_all": ("Punkte der Draft-Picks", "Saisonpunkte aller 15 gedrafteten Spieler, egal ob sie später gestartet, auf der Bank oder entlassen waren.", "{v} Punkte von allen Draft-Picks"),
    "draft_r12": ("Punkte der ersten zwei Picks", "Saisonpunkte der Picks aus Runde 1 und 2.", "{v} Punkte von den ersten zwei Picks"),
    "draft_wk_hi": ("Beste Woche der Draft-Picks", "Die beste Woche aller 15 Draft-Picks zusammen.", "Beste Woche der Draft-Picks: {v} Punkte"),
    "draft_wk_lo": ("Schwächste Woche der Draft-Picks", "Die schwächste Woche aller 15 Draft-Picks zusammen.", "Schwächste Woche der Draft-Picks: {v} Punkte"),
    "reach": ("Fehlgriffe im Draft", "Picks bis Runde 10, die von mindestens fünf später gedrafteten Spielern derselben Position überholt wurden.", "{v} Picks, die später gedraftete Spieler klar überholt haben"),
    "waiver": ("Bester Waiver-Pickup", "Der beste nachverpflichtete Spieler: Punkte in der Startelf seit der Verpflichtung.", "Bester Pickup: {v} Punkte in der Startelf"),
    "redrop": ("Teuerster Drop", "Ein entlassener Spieler hätte danach so viel mehr Punkte gebracht als der schwächste passende Starter.", "{v} Punkte verschenkt durch einen Drop"),
    "bench": ("Punkte auf der Bank liegen gelassen", "Bestmögliche Aufstellung minus echte Punkte, alle Wochen zusammen.", "{v} Punkte auf der Bank liegen gelassen"),
    "coin": ("Größter Fehlgriff in der Aufstellung", "Der größte Abstand zwischen einem Bankspieler und dem Starter derselben Position in einer Woche.", "Der Bankspieler hätte {v} Punkte mehr gebracht"),
    "out": ("Ausfälle im Kader", "Spieler im Kader mit Status Out oder Doubtful, alle Wochen zusammen.", "{v} Ausfälle im Kader"),
    "ghost": ("Starter trotz Out", "Spieler, die mit Status Out in der Startelf standen.", "{v} Starter trotz Out"),
    "close_w": ("Knappe Siege", "Siege mit weniger als 10 Punkten Abstand.", "{v} knappe Siege"),
    "close_l": ("Knappe Niederlagen", "Niederlagen mit weniger als 10 Punkten Abstand.", "{v} knappe Niederlagen"),
    "flip_w": ("Siege dank eines Ausreißers", "Ein Spieler (eigener oder gegnerischer) lag weit neben seinem Saisonschnitt. Hätte er nur seinen Schnitt gespielt, wäre das Spiel verloren gegangen.", "{v} Siege dank eines Ausreißers"),
    "flip_l": ("Niederlagen wegen eines Ausreißers", "Ein Spieler lag weit neben seinem Saisonschnitt. Hätte er nur seinen Schnitt gespielt, wäre das Spiel gewonnen worden.", "{v} Niederlagen wegen eines Ausreißers"),
    "luckwins": ("Glückssiege minus Pechniederlagen", "Glückssieg: gewonnen, obwohl die Punkte unter dem Wochenmittel lagen. Pechniederlage: verloren, obwohl sie darüber lagen.", "Glückssiege minus Pechniederlagen: {v}"),
    "konto": ("Glückskonto", "Vier Arten von Glück in Siegen gezählt und gleich gewichtet. Plus heißt Glück, Minus heißt Pech.", "Glückskonto: {v}"),
    "bye": ("Bye-Glück", "Punkte der Stars, die dem Gegner wegen Bye fehlten, minus die der eigenen Stars, die fehlten.", "Bye-Glück: {v} Punkte"),
    "ease": ("Leichtigkeit des Spielplans", "So viele Siege hätten die anderen neun Teams im Schnitt mit diesem Spielplan geholt. Hohe Zahl = leichter Spielplan.", "Mit diesem Spielplan hätten die anderen im Schnitt {v} Siege geholt"),
    "rank_opp": ("Ø Wochenrang der Gegner", "Jede Woche bekommen alle zehn Teams einen Rang nach Punkten, Rang 1 ist die beste Woche. Hier steht, welchen Rang die Gegner im Schnitt hatten, als sie gegen dieses Team spielten. Hohe Zahl = die Gegner hatten gerade schwache Wochen, das ist Glück. Niedrige Zahl = Pech. „Normal“ ist der Schnitt aller anderen neun Teams.", "Die Gegner hatten im Schnitt Rang {v} der Woche"),
    "rank_diff": ("Wochenrang: Team gegen Gegner", "Rang der Gegner minus eigener Rang, im Schnitt aller Wochen (Rang 1 = beste Woche). Plus = meist besser platziert als der Gegner, Minus = meist schlechter. In der einzelnen Woche heißt Plus Sieg und Minus Niederlage. Hier steckt Stärke und Glück zusammen: Der eigene Rang ist Leistung, der Rang der Gegner ist Glück.", "{v} Ränge Unterschied zum Gegner"),
    "chance": ("Playoff-Chance", "In wie viel Prozent aller möglichen Spielpläne das Team unter die besten sechs gekommen wäre.", "Playoff-Chance: {v}"),
    "top_w": ("Siege gegen ein Top-3-Team", "Siege gegen ein Team, das in dieser Woche zu den drei punktbesten gehörte.", "{v} Siege gegen ein Top-3-Team der Woche"),
    "top_l": ("Niederlagen gegen ein Top-3-Team", "Niederlagen gegen ein Team, das in dieser Woche zu den drei punktbesten gehörte.", "{v} Niederlagen gegen ein Top-3-Team der Woche"),
    "target": ("Saisonbestwerte der Gegner kassiert", "Gegnerische Starter, die gegen dieses Team ihr bestes Saisonspiel hatten (mindestens 15 Punkte).", "{v} Gegenspieler hatten hier ihr bestes Saisonspiel"),
    "drops": ("Drops", "Fallengelassene Bälle der Startelf (gezählt von Pro Football Reference).", "{v} Bälle fallen gelassen"),
    "fum": ("Fumbles", "Fumbles der Startelf. Bei Gleichstand entscheiden die verlorenen.", "{v} Fumbles"),
    "int": ("Interceptions der Quarterbacks", "Abgefangene Pässe der gestarteten Quarterbacks.", "{v} Interceptions geworfen"),
    "fgm": ("Field Goals", "Verwandelte Field Goals. Bei Gleichstand zählen die aus 50 Yards und mehr.", "{v} Field Goals verwandelt"),
    "fgq": ("Field-Goal-Quote", "Anteil der verwandelten Field Goals.", "{v} der Field Goals verwandelt"),
    "dint": ("Interceptions der Defense", "Abgefangene Pässe der gestarteten Defense.", "{v} Pässe abgefangen"),
    "sack": ("Sacks", "Sacks der gestarteten Defense.", "{v} Sacks"),
    "rzq": ("Touchdown-Quote in der Red Zone", "Anteil der Ballkontakte in den letzten 20 Yards, aus denen ein Touchdown wurde.", "{v} der Red-Zone-Ballkontakte wurden zum Touchdown"),
    "ez_td": ("Touchdowns aus Würfen in die Endzone", "Touchdowns nach Würfen direkt in die Endzone. Bei Gleichstand zählen weniger Würfe.", "{v} Touchdowns aus Würfen in die Endzone"),
    "ezq": ("Quote der Würfe in die Endzone", "Anteil der Würfe in die Endzone, die zum Touchdown wurden.", "{v} der Würfe in die Endzone wurden zum Touchdown"),
    "stopnotd": ("Gestoppt, und kein Touchdown kam", "Ein Starter wurde in den letzten 5 Yards vor der Endzone gestoppt, und danach kam in diesem Angriff gar kein Touchdown mehr.", "{v}-mal kurz vor der Endzone gestoppt, ohne dass danach noch ein Touchdown kam"),
    "sneak": ("Gestoppt, und ein anderer holte den Touchdown", "Ein Starter wurde in den letzten 5 Yards vor der Endzone gestoppt, und den Touchdown machte danach irgendein Spieler außerhalb der eigenen Startelf: Bank, Free Agent oder Starter eines anderen Teams.", "{v}-mal kurz vor der Endzone gestoppt, und ein anderer holte den Touchdown"),
    "robbed": ("Touchdowns geklaut bekommen", "Ein Starter wurde in den letzten 5 Yards vor der Endzone gestoppt, und den Touchdown machte danach ein Starter eines anderen Teams. Das Spiegelbild von Littlefinger.", "{v} Touchdowns von Startern anderer Teams geklaut bekommen"),
    "steal": ("Touchdowns geklaut", "Ein Starter eines anderen Teams wurde in den letzten 5 Yards vor der Endzone gestoppt, und den Touchdown machte danach ein eigener Starter. Pro Angriff höchstens einmal.", "{v} Touchdowns bei anderen Teams geklaut"),
    "catchq": ("Catch-Quote", "Wie viele Anspiele die gestarteten Running Backs, Wide Receiver und Tight Ends gefangen haben.", "{v} der Anspiele gefangen"),
    "over": ("Spiel weit über dem eigenen Schnitt", "Der größte Vorsprung eines Starters vor seinem Saisonschnitt (Schnitt ohne dieses Spiel).", "Ein Starter lag {v} Punkte über seinem Schnitt"),
    "under": ("Spiel weit unter dem eigenen Schnitt", "Der größte Rückstand eines Starters auf seinen Saisonschnitt (nur Spieler mit mindestens 12 Punkten Schnitt).", "Ein Starter lag {v} Punkte unter seinem Schnitt"),
    "single_hi": ("Beste Einzelleistung", "Die meisten Punkte eines Starters in einem Spiel.", "Bester Starter: {v} Punkte in einem Spiel"),
    "single_lo": ("Schwächste Einzelleistung", "Die wenigsten Punkte eines Starters in einem Spiel.", "Schwächster Starter: {v} Punkte in einem Spiel"),
    "star": ("Bester Spieler für das Team", "Die meisten Startelf-Punkte eines Spielers für dieses Team (ohne Kicker und Defense).", "Bester Spieler: {v} Punkte in der Startelf"),
    "hurt": ("Gefährlichster Gegenspieler", "Die meisten Punkte eines gegnerischen Starters gegen dieses Team, alle Duelle zusammen.", "Ein Gegenspieler holte {v} Punkte gegen dieses Team"),
    "fum_p": ("Meiste Fumbles eines Spielers", "Fumbles eines Starters für dieses Team. Bei Gleichstand zählen die verlorenen.", "Ein Spieler hatte {v} Fumbles"),
    "catchq_p": ("Schwächste Catch-Quote eines Spielers", "Gefangene Bälle geteilt durch Anspiele, nur Spieler mit mindestens 30 Anspielen.", "Schwächste Catch-Quote: {v}"),
    "stop_p": ("Am häufigsten kurz vor der Endzone gestoppt", "Starter, die in den letzten 5 Yards vor der Endzone gestoppt wurden. Erfasst sind nur die zehn Spieler mit den meisten Stopps in der Liga.", "Ein Spieler wurde {v}-mal kurz vor der Endzone gestoppt"),
    "buzzer": ("Siege durch den letzten Spielzug", "Duelle, die erst der allerletzte Spielzug mit Punkten gedreht hat.", "{v} Siege durch den letzten Spielzug"),
}
# Spaltennamen in den Einzelfällen, klarer als die internen
COLS = {"Gestoppt": "Gestoppter Spieler", "Touchdown von": "Touchdown-Schütze", "Direktes Duell": "Im direkten Duell", "Angespielt": "Angespielter Spieler",
        "Touchdown": "Touchdown?", "Getroffen": "Verwandelt?", "Verloren": "Verloren?", "Pick-Six": "Pick-Six?"}


def plain(K):
    """Klartext einsetzen: Name, Erklärung, Satz mit Wert, Spalten- und Umschalter-Namen."""
    for id, e in K.items():
        if id in TEXT:
            e["n"], e["e"], e["s"] = TEXT[id]
        e["cols"] = [COLS.get(c, c) for c in e.get("cols", [])]
        if len(e["cols"]) == 4 and e["cols"][2] == "Gestoppter Spieler" and e["cols"][3] == "Viertel":
            e["cols"][2] = "Spieler"  # nur ein Spieler in der Zeile
        e["views"] = [[COLS.get(v[0], v[0])] + list(v[1:]) for v in e.get("views", [])]
        for v in e["views"]:
            if e["cols"] and e["cols"][v[1]] == "Spieler" and v[0] in ("Gestoppter Spieler",):
                v[0] = "Spieler"
    return K


def award_winners(entry):
    """Welche Teams nach dieser Kennzahl die beiden Awards bekommen."""
    vals = entry.get("key") or entry["v"]
    have = {t: x for t, x in enumerate(vals) if x is not None and ("elig" not in entry or t in entry["elig"])}
    out = {}
    good, bad = entry["aw"]
    if good:
        out[good] = set(winners(have, entry["best"])[0])
    if bad:
        out[bad] = set(winners(have, "min" if entry["best"] == "max" else "max")[0])
    return {k: v for k, v in out.items() if v}  # kein Team erfüllt die Regel: Award entfällt


def main():
    src = ROOT / "src"
    now = json.loads((src / "data.json").read_text(encoding="utf-8"))
    files = {now.get("season", "2026"): "data.json"}
    for f in sorted(src.glob("data-*.json")):
        files[f.stem.split("-")[1]] = f.name
    extra = awards.load_extra()
    out, ok = {}, True
    for year in sorted(files):
        d = json.loads((src / files[year]).read_text(encoding="utf-8"))
        evf = src / f"events-{year}.json"
        K = catalog(d, extra.get(year), json.loads(evf.read_text(encoding="utf-8")) if evf.exists() else None)
        out[year] = K
        # Gegenprobe: vergibt der Katalog dieselben Awards wie awards.py?
        real = {}
        for a in awards.compute(d, extra.get(year)):
            real.setdefault(a["title"], set()).add(a["team"])
        mine = {}
        for e in K.values():
            mine.update(award_winners(e))
        kept = {t for t, field in awards.KEEP.items() if not d.get(field)}  # gespeicherter Award, Daten fehlen (z. B. Buzzer-Beater 2026)
        diff = [t for t in sorted(set(real) | set(mine)) if real.get(t) != mine.get(t) and t not in kept]
        print(f"{year}: {len(K)} Kennzahlen, {len(mine)} Awards aus dem Katalog, {len(real)} aus awards.py")
        for t in diff:
            ok = False
            print(f"  Abweichung {t}: awards.py {sorted(real.get(t, []))}, Katalog {sorted(mine.get(t, []))}")
    print("Gegenprobe ok" if ok else "Abweichungen siehe oben")


if __name__ == "__main__":
    main()
