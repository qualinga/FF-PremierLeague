#!/usr/bin/env python3
"""Awards nach festen Regeln, für jede Saison gleich.
Wird von build.py aufgerufen. Direkt aufgerufen (python3 awards.py) zeigt es für jede Saison,
welche Awards sich gegenüber den in der Datendatei gespeicherten geändert haben.

Grundregeln
- Regular Season, Woche 1 bis 14, nur Startelf (Ausnahme: Draft-Awards zählen alle Saisonpunkte).
- Gleichstand: alle Teams mit demselben Wert bekommen den Award.
- Fehlen einer Saison die Daten für einen Award, gibt es ihn in dieser Saison nicht.
- Zusatzdaten: src/awardsdata.json (Verletzungen, Bye Weeks; tools/awardsdata.py) und die Felder
  ts, sp, pk, lp der Datendatei (stats.py).
- Jeder Award hat einen festen Titel (interner Schlüssel für Spitznamen und Erklärtexte in info.js)."""
import itertools, json, statistics
from pathlib import Path

import builtins, math


def sum(it, start=0):
    """Wie sum(), aber Kommazahlen exakt gerundet (math.fsum).
    So kommt auf jeder Python-Version dieselbe Zahl heraus (ab 3.12 rechnet sum() anders)."""
    it = list(it)
    if isinstance(start, (int, float)) and all(isinstance(x, (int, float)) for x in it) and any(isinstance(x, float) for x in it + [start]):
        return math.fsum(it + [start])
    return builtins.sum(it, start)

ROOT = Path(__file__).parent
WEEKS = 14
POS = ("QB", "RB", "WR", "TE", "K", "DEF")
FLEX = ("RB", "WR", "TE")  # dürfen auf die Flex-Position, deshalb je Team unterschiedlich viele Starts
POSNAME = {"QB": "Quarterbacks", "RB": "Running Backs", "WR": "Wide Receiver", "TE": "Tight Ends", "K": "Kicker", "DEF": "Defense"}
SLOTS = ["QB", "RB", "RB", "WR", "WR", "TE", "FLEX", "K", "DEF"]
MK = ["pts", "td", "rushyd", "recyd", "passyd", "rec", "tgt", "fum", "fuml", "int", "fgm", "sack", "dint"]
C_POS, C_DRAFT, C_LUCK, C_DET, C_KDC, C_KAD = ("die Positionen", "Draft und Form", "Glück und Spielplan",
                                               "Spieler und Details", "Kicker, Defense, Coaching", "Kader und Coaching")


def f(v, dec=1):
    """Zahl im deutschen Format, Minus als echtes Minuszeichen."""
    s = f"{abs(v):,.{dec}f}".replace(",", " ").replace(".", ",").replace(" ", ".")
    return ("−" if v < 0 and round(abs(v), dec) else "") + s


def pct(a, b):
    return 100 * a / b if b else 0


class Season:
    def __init__(self, d, extra=None):
        self.d, self.x = d, extra or {}
        self.P, self.N = d["players"], d["names"]
        self.n = len(self.N)
        self.G = [[None] * WEEKS for _ in self.N]
        for w, games in enumerate(d["weeks"][:WEEKS]):
            for a, b in games:
                self.G[a["t"]][w], self.G[b["t"]][w] = (a, b), (b, a)
        self.ps = d.get("ps") or {}

    # Hilfen
    def pos(self, i):
        return self.P.get(i, {}).get("p")

    def pts(self, i, w):
        return self.P.get(i, {}).get("w", [0] * WEEKS)[w]

    def played(self, i, w):
        return str(w) in self.ps.get(i, {}) or self.pts(i, w) != 0

    def avg(self, i, skip=None):
        """Saisonschnitt über die Wochen, in denen der Spieler gespielt hat (ohne Woche skip)."""
        v = [self.pts(i, w) for w in range(WEEKS) if w != skip and self.played(i, w)]
        return sum(v) / len(v) if v else 0

    def stat(self, i, w, key):
        row = self.ps.get(i, {}).get(str(w))
        return row[MK.index(key)] if row else 0

    def me(self, t, w):
        return self.G[t][w][0]

    def op(self, t, w):
        return self.G[t][w][1]

    def won(self, t, w):
        return self.me(t, w)["pts"] > self.op(t, w)["pts"]

    def table(self, w):
        """Tabellenplatz je Team nach Woche w (0 = nach Woche 1): Siege, bei Gleichstand Punkte."""
        T = range(self.n)
        wins = {t: sum(self.won(t, x) for x in range(w + 1)) for t in T}
        pf = {t: round(sum(self.me(t, x)["pts"] for x in range(w + 1)), 2) for t in T}
        order = sorted(T, key=lambda t: (-wins[t], -pf[t], t))
        return {t: order.index(t) + 1 for t in T}

    def red_wedding(self):
        """Höchster Sieg je Team: (Vorsprung, Woche) oder None ohne Sieg."""
        out = {}
        for t in range(self.n):
            ws = [(round(self.me(t, w)["pts"] - self.op(t, w)["pts"], 2), w) for w in range(WEEKS) if self.won(t, w)]
            out[t] = max(ws, key=lambda x: (x[0], -x[1])) if ws else None
        return out

    def ugly_win(self):
        """Wenigste Punkte, mit denen ein Team trotzdem gewonnen hat: (Punkte, Woche) oder None."""
        out = {}
        for t in range(self.n):
            ws = [(round(self.me(t, w)["pts"], 2), w) for w in range(WEEKS) if self.won(t, w)]
            out[t] = min(ws) if ws else None
        return out

    def jon_snow(self):
        """Tiefster Tabellenplatz ab Woche 7 (Platz, Woche) und Endplatz je Team."""
        tabs = [self.table(w) for w in range(WEEKS)]
        low = {t: max(((tabs[w][t], w) for w in range(6, WEEKS)), key=lambda x: (x[0], -x[1])) for t in range(self.n)}
        return low, tabs[WEEKS - 1]

    def last_weeks(self):
        """Wochen, nach denen das Team Tabellenletzter war."""
        tabs = [self.table(w) for w in range(WEEKS)]
        return {t: [w for w in range(WEEKS) if tabs[w][t] == self.n] for t in range(self.n)}

    def kingslayer(self, champ):
        """Siege gegen den Titelverteidiger je Team: Liste der Wochen."""
        if champ is None or champ >= self.n:
            return None
        return {t: [w for w in range(WEEKS) if t != champ and self.op(t, w)["t"] == champ and self.won(t, w)] for t in range(self.n)}

    def starters(self, t):
        for w in range(WEEKS):
            for i in self.me(t, w)["s"]:
                yield w, i

    def best_lineup(self, side, w):
        pool = sorted(side["s"] + side["b"], key=lambda i: -self.pts(i, w))
        used, total = set(), 0
        for slot in sorted(SLOTS, key=lambda s: s == "FLEX"):
            ok = ("RB", "WR", "TE") if slot == "FLEX" else (slot,)
            i = next((i for i in pool if i not in used and self.pos(i) in ok), None)
            if i:
                used.add(i)
                total += self.pts(i, w)
        return total


def winners(values, best):
    """values: {team: wert}. Gibt alle Teams mit dem besten Wert zurück."""
    if not values:
        return [], None
    pick = max if best == "max" else min
    v = pick(values.values())
    return [t for t, x in values.items() if x == v], v


def prev_champ(d):
    """Meister der Vorsaison (Team-Nummer) aus src/hall.json, sonst None (z. B. 2024: Meister 2023 fehlt)."""
    year = int(d.get("season") or 2026)
    path = ROOT / "src" / "hall.json"
    hall = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    return next((h["champ"]["t"] for h in hall if h.get("year") == year - 1 and h.get("champ")), None)


def compute(d, extra=None):
    S = Season(d, extra)
    N, n, G, P = S.N, S.n, S.G, S.P
    T = range(n)
    out = []

    def add(title, cat, bad, teams, why):
        """why: Text oder Funktion(team) -> Text. Bei geteiltem Award wird 'geteilt mit' angehängt."""
        for t in teams:
            text = why(t) if callable(why) else why
            others = [N[o] for o in teams if o != t]
            if others and "gleichauf" not in text:
                text += ", gleichauf mit " + " und ".join(others)
            out.append({"bad": bad, "title": title, "team": t, "why": text, "cat": cat})

    def pair(good, bad, cat, values, gtext, btext, cat_bad=None, low_is_good=False):
        hi, lo = ("min", "max") if low_is_good else ("max", "min")
        tg, vg = winners(values, hi)
        tb, vb = winners(values, lo)
        if good:
            add(good, cat, False, tg, gtext(vg))
        if bad:
            add(bad, cat_bad or cat, True, tb, btext(vb))

    # ---------- Positionen ----------
    posp = {t: dict.fromkeys(POS, 0) for t in T}
    posn = {t: dict.fromkeys(POS, 0) for t in T}
    for t in T:
        for w, i in S.starters(t):
            if S.pos(i) in POS:
                posp[t][S.pos(i)] += S.pts(i, w)
                posn[t][S.pos(i)] += 1
    # RB, WR und TE gehen nach dem Schnitt pro Start (Betreiber 23.12.), weil Teams sie über Flex unterschiedlich oft aufstellen.
    # QB, K und DEF: jedes Team hat gleich viele Starts, dort zählt die Summe und der Schnitt steht dabei.
    per = lambda t, p: f" (Ø {f(posp[t][p] / posn[t][p])} pro Start, {posn[t][p]} Starts)" if posn[t][p] else ""
    names = {"QB": ("Der Spielmacher", "Der Rohrkrepierer"), "RB": ("Der Kilometerfresser", "Die Sackgasse"),
             "WR": ("Die Fangmaschine", "Die Luftnummer"), "TE": ("Der Turm", "Das Phantom"),
             "K": ("Der Punktefuß", "Der Wackelfuß"), "DEF": ("Die Betonmauer", "Das Scheunentor")}
    for p, (g, b) in names.items():
        if p in FLEX:
            vals = {t: round(posp[t][p] / posn[t][p], 2) for t in T if posn[t][p]}  # zwei Stellen, sonst entstehen unechte Gleichstände
            why = lambda word, p=p: lambda t: f"{word} {POSNAME[p]}, Ø {f(posp[t][p] / posn[t][p], 2)} Punkte pro Start ({f(posp[t][p], 0)} Punkte, {posn[t][p]} Starts)"
            add(g, C_POS, False, winners(vals, "max")[0], why("Beste"))
            add(b, C_POS, True, winners(vals, "min")[0], why("Schwächste"))
            continue
        vals = {t: round(posp[t][p]) for t in T}
        tg, vg = winners(vals, "max")
        tb, vb = winners(vals, "min")
        add(g, C_POS, False, tg, lambda t, p=p, v=vg: f"Beste {POSNAME[p]}, {f(v, 0)} Punkte{per(t, p)}")
        add(b, C_POS, True, tb, lambda t, p=p, v=vb: f"Schwächste {POSNAME[p]}, {f(v, 0)} Punkte{per(t, p)}")

    # ---------- Draft ----------
    draft = d.get("draft") or []
    if draft:
        tot = lambda i: P.get(i, {}).get("tot", 0)
        vals = {t: round(sum(tot(p["id"]) for p in draft if p["t"] == t), 1) for t in T}
        pair("Der Draft King", "Der Draft Noob", C_DRAFT, vals, lambda v: f"Meiste Punkte aus den 15 Picks: {f(v)}",
             lambda v: f"Wenigste Punkte aus den 15 Picks: {f(v)}")
        vals = {t: round(sum(tot(p["id"]) for p in draft if p["t"] == t and p["r"] <= 2), 1) for t in T}
        pair("Der Doppelschlag", "Der Fehlzünder", C_DRAFT, vals, lambda v: f"Beste erste zwei Picks: {f(v)} Punkte",
             lambda v: f"Schwächste erste zwei Picks: {f(v)} Punkte")
        wk = {(t, w): sum(S.pts(p["id"], w) for p in draft if p["t"] == t) for t in T for w in range(WEEKS)}
        hi = max(wk.values()); lo = min(wk.values())
        # "Der Stromausfall" (Funkloch, schwächste Draft-Woche) ist seit 23.12.2026 kein Award mehr (Chris), die Kennzahl bleibt
        for title, v, bad, txt in (("Die Sternstunde", hi, False, "Draft-Picks in Woche {w}: {v} Punkte"),):
            hits = [(t, w) for (t, w), x in wk.items() if round(x, 1) == round(v, 1)]
            add(title, C_DRAFT, bad, [t for t, _ in hits],
                lambda t, hits=hits, v=v, txt=txt: txt.format(w=next(w for x, w in hits if x == t) + 1, v=f(v, 0) if v >= 100 else f(v)))
        # Reach: Pick bis Runde 10, den mindestens 5 später gedraftete Spieler derselben Position überboten haben
        reach = {t: 0 for t in T}
        for p in draft:
            if p["r"] <= 10:
                later = [q for q in draft if q["n"] > p["n"] and S.pos(q["id"]) == S.pos(p["id"]) and tot(q["id"]) > tot(p["id"])]
                if len(later) >= 5:
                    reach[p["t"]] += 1
        tb, vb = winners(reach, "max")
        add("Der Griff ins Klo", C_DRAFT, True, tb, f"{vb} Reaches im Draft")

    # ---------- Form ----------
    pf = {t: sum(S.me(t, w)["pts"] for w in range(WEEKS)) for t in T}
    allp = {t: sum(sum(S.me(t, w)["pts"] > S.me(o, w)["pts"] for o in T if o != t) for w in range(WEEKS)) for t in T}
    tg, v = winners(allp, "max")
    add("Der Platzhirsch", C_DRAFT, False, tg, f"Stärkstes Team, All-Play {v}–{9 * WEEKS - v}")
    tb, v = winners({t: round(pf[t] / WEEKS, 1) for t in T}, "min")
    add("Die Handbremse", C_DRAFT, True, tb, f"Schwächste Offense, Ø {f(v)} Punkte")
    tm = d.get("tm")
    if tm:
        tg, v = winners({t: tm[t]["td"] for t in T}, "max")
        add("Die Touchdown-Maschine", C_DRAFT, False, tg, f"{f(v, 0)} Offense-Touchdowns")
    weeks = [(S.me(t, w)["pts"], t, w) for t in T for w in range(WEEKS)]
    hi = max(weeks)[0]; lo = min(weeks)[0]
    add("Die Explosion", C_DRAFT, False, [t for v, t, w in weeks if v == hi],
        lambda t: f"{f(hi, 2)} Punkte in Woche {next(w for v, x, w in weeks if v == hi and x == t) + 1}")
    add("Der Kellerbesuch", C_DRAFT, True, [t for v, t, w in weeks if v == lo],
        lambda t: f"Schwächste Woche: {f(lo, 2)} Punkte")
    loss = [(S.op(t, w)["pts"] - S.me(t, w)["pts"], t, w) for t in T for w in range(WEEKS)]
    m = max(loss)[0]
    add("Der Fußabtreter der Liga", C_DRAFT, True, [t for v, t, w in loss if v == m],
        lambda t: (lambda w: f"{f(m, 2)} Rückstand in Woche {w + 1} gegen {N[S.op(t, w)['t']]}")(
            next(w for v, x, w in loss if v == m and x == t)))

    # Neu 23.12.2026 (Chris): The Red Wedding, Statthalter von Minas Morgul, Jon Snow, Arthur Spooner, Kingslayer
    rw = S.red_wedding()
    tg, v = winners({t: x[0] for t, x in rw.items() if x}, "max")
    add("The Red Wedding", C_DRAFT, False, tg, lambda t: f"{f(v, 2)} Punkte Vorsprung in Woche {rw[t][1] + 1} gegen {N[S.op(t, rw[t][1])['t']]}")
    uw = S.ugly_win()
    tb, v = winners({t: x[0] for t, x in uw.items() if x}, "min")
    add("Statthalter von Minas Morgul", C_LUCK, True, tb, lambda t: f"Nur {f(v, 2)} Punkte in Woche {uw[t][1] + 1} und trotzdem gegen {N[S.op(t, uw[t][1])['t']]} gewonnen")
    low, fin = S.jon_snow()
    tg, v = winners({t: low[t][0] - fin[t] for t in T if fin[t] <= 6 and low[t][0] >= 8}, "max")
    add("Jon Snow", C_LUCK, False, tg, lambda t: f"Nach Woche {low[t][1] + 1} nur Platz {low[t][0]}, am Ende Platz {fin[t]} und in den Playoffs")
    lw = S.last_weeks()
    tb, v = winners({t: len(x) for t, x in lw.items() if x}, "max")
    add("Arthur Spooner", C_DRAFT, True, tb, lambda t: f"{v} {'Woche' if v == 1 else 'Wochen'} Tabellenletzter")
    ch = prev_champ(d)
    ks = S.kingslayer(ch)
    if ks:
        tg, v = winners({t: x[0] for t, x in ks.items() if x}, "min")
        add("Kingslayer", C_LUCK, False, tg, lambda t: f"Als Erster den Titelverteidiger {N[ch]} geschlagen, Woche {v + 1}")

    def streak(t, win):
        best = cur = 0; end = 0
        for w in range(WEEKS):
            cur = cur + 1 if S.won(t, w) == win else 0
            if cur > best:
                best, end = cur, w
        return best, end
    for title, win, bad in (("Die Welle", True, False), ("Dauerparker auf dem Pannenstreifen", False, True)):
        vals = {t: streak(t, win)[0] for t in T}
        tg, v = winners(vals, "max")
        word = "Siege" if win else "Niederlagen"
        add(title, C_DRAFT, bad, tg, lambda t, v=v, win=win, word=word:
            f"{v} {word} in Folge, Woche {streak(t, win)[1] - v + 2} bis {streak(t, win)[1] + 1}")

    # ---------- Glück und Spielplan ----------
    close = {t: [0, 0] for t in T}
    for t in T:
        for w in range(WEEKS):
            if abs(S.me(t, w)["pts"] - S.op(t, w)["pts"]) < 10:
                close[t][0 if S.won(t, w) else 1] += 1
    tg, _ = winners({t: (close[t][0], -close[t][1]) for t in T}, "max")
    add("Der Nervendompteur", C_LUCK, False, tg, lambda t: f"Knappe Spiele: {close[t][0]} {'Sieg' if close[t][0] == 1 else 'Siege'}, {close[t][1]} {'Niederlage' if close[t][1] == 1 else 'Niederlagen'}")
    tb, _ = winners({t: (close[t][1], -close[t][0]) for t in T}, "max")
    add("Der Herzschmerz", C_LUCK, True, tb, lambda t: f"Knappe Spiele: {close[t][0]} {'Sieg' if close[t][0] == 1 else 'Siege'}, {close[t][1]} {'Niederlage' if close[t][1] == 1 else 'Niederlagen'}")

    # Ein Spieler dreht das Duell: ein Starter (eigener oder gegnerischer) auf Saisonschnitt -> anderes Ergebnis
    flip = {t: [0, 0] for t in T}
    for t in T:
        for w in range(WEEKS):
            a, b = S.me(t, w), S.op(t, w)
            win = a["pts"] > b["pts"]
            turned = any((a["pts"] - S.pts(i, w) + S.avg(i) > b["pts"]) != win for i in a["s"]) or \
                     any((a["pts"] > b["pts"] - S.pts(i, w) + S.avg(i)) != win for i in b["s"])
            if turned:
                flip[t][0 if win else 1] += 1
    tg, v = winners({t: flip[t][0] for t in T}, "max")
    add("Der Ein-Mann-Held", C_LUCK, False, tg, f"{v} Siege, die ein Spieler gedreht hat")
    tb, v = winners({t: flip[t][1] for t in T}, "max")
    add("Um Haaresbreite", C_LUCK, True, tb, f"{v} Niederlagen, die ein Spieler gedreht hätte")

    # Glückskonto: Schnitt aus vier Bausteinen, alle in Siegen
    wins = {t: sum(S.won(t, w) for w in range(WEEKS)) for t in T}
    lucky = {t: 0 for t in T}
    for w in range(WEEKS):
        med = statistics.median(S.me(t, w)["pts"] for t in T)
        for t in T:
            x = S.me(t, w)["pts"]
            if S.won(t, w) and x < med:
                lucky[t] += 1
            if not S.won(t, w) and x > med:
                lucky[t] -= 1
    konto = {t: round(((wins[t] - allp[t] / 9) + lucky[t] + (close[t][0] - close[t][1]) + (flip[t][0] - flip[t][1])) / 4, 1) for t in T}
    tg, v = winners(konto, "max")
    add("Kleeblatt-Kapitän", C_LUCK, False, tg, f"Größtes Glück, Glückskonto {'+' if v > 0 else ''}{f(v)}")
    tb, v = winners(konto, "min")
    add("Schwarze-Katzen-Beauftragter", C_LUCK, True, tb, f"Größtes Pech, Glückskonto {'+' if v > 0 else ''}{f(v)}")

    # Bye-Glück: Stars = die drei Spieler mit den meisten Startelf-Punkten fürs Team
    bye = (S.x.get("bye") or {})
    if bye:
        own = {t: {} for t in T}
        for t in T:
            for w, i in S.starters(t):
                own[t][i] = own[t].get(i, 0) + S.pts(i, w)
        stars = {t: sorted(own[t], key=lambda i: -own[t][i])[:3] for t in T}
        miss = lambda t, w: sum(S.avg(i) for i in stars[t] if w in bye.get(i, []) and i in S.me(t, w)["s"] + S.me(t, w)["b"])
        byel = {t: round(sum(miss(S.op(t, w)["t"], w) - miss(t, w) for w in range(WEEKS)), 1) for t in T}
        sign = lambda v: ("+" if v > 0 else "") + f(v)
        pair("Der Bye-Profiteur", "Der Bye-Pechvogel", C_LUCK, byel, lambda v: f"Bye-Glück: {sign(v)} Punkte",
             lambda v: f"Bye-Glück: {sign(v)} Punkte")

    # Spielplan: jedes Team mit jedem Plan
    def rec(t, plan):
        wn = 0
        for w in range(WEEKS):
            o = S.op(plan, w)["t"]
            if o == t:
                o = plan
            wn += S.me(t, w)["pts"] > S.me(o, w)["pts"]
        return wn
    W = [[rec(t, p) for p in T] for t in T]
    ease = {p: round(sum(W[t][p] for t in T if t != p) / (n - 1), 1) for p in T}
    tg, v = winners(ease, "max")
    add("Die freie Fahrt", C_LUCK, False, tg, "Leichtester Spielplan")
    tb, v = winners(ease, "min")
    add("Der Hindernislauf", C_LUCK, True, tb, "Härtester Spielplan der Liga")

    # Alle Verteilungen der Spielpläne: wie oft unter den besten sechs (Gleichstand: Punkte)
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
        share = {t: round(pct(top6[t], 3628800), 1) for t in T}
        tg, v = winners(share, "max")
        add("Die sichere Bank", C_LUCK, False, tg, f"Playoffs in {f(v).removesuffix(',0')} % aller Auslosungen")
        tb, v = winners(share, "min")
        add("Der Außenseiter", C_LUCK, True, tb, f"Playoffs nur in {f(v).removesuffix(',0')} % aller Auslosungen")

    # Gegen die Top 3 der Woche
    top = {t: [0, 0] for t in T}
    for w in range(WEEKS):
        best3 = sorted(T, key=lambda t: -S.me(t, w)["pts"])[:3]
        for t in T:
            if S.op(t, w)["t"] in best3:
                top[t][0 if S.won(t, w) else 1] += 1
    tg, _ = winners({t: (top[t][0], -top[t][1]) for t in T}, "max")
    add("Der Riesentöter", C_LUCK, False, tg, lambda t: f"{top[t][0]} {'Sieg' if top[t][0] == 1 else 'Siege'} gegen die Top 3 der Woche")
    tb, _ = winners({t: (top[t][1], -top[t][0]) for t in T}, "max")
    add("Das Kanonenfutter", C_LUCK, True, tb, lambda t: f"{top[t][0]} Siege, {top[t][1]} Niederlagen gegen die Top 3 der Woche")

    # Saisonbestwerte der Gegner (mindestens 15 Punkte)
    target = {t: 0 for t in T}
    for t in T:
        for w in range(WEEKS):
            for i in S.op(t, w)["s"]:
                v = S.pts(i, w)
                if v >= 15 and v == max(P[i]["w"][:WEEKS]):
                    target[t] += 1
    tb, v = winners(target, "max")
    add("Die Zielscheibe", C_LUCK, True, tb, f"{v} Saisonbestwerte der Gegner kassiert")

    # ---------- Spieler und Details ----------
    ts = d.get("ts") or {}
    if ts.get("drops"):
        pair("Die Fanghände", "Drop It Like It’s Hot", C_DET, {t: ts["drops"][t] for t in T},
             lambda v: f"Nur {v} Drops in der Startelf", lambda v: f"{v} Drops, Ligahöchstwert. Snoop Dogg wäre stolz.",
             low_is_good=True)
    if tm:
        tg, _ = winners({t: (-tm[t]["fum"], -tm[t]["fuml"]) for t in T}, "max")
        add("Klebehand-Kommissar", C_DET, False, tg, lambda t: f"Nur {f(tm[t]['fum'], 0)} Fumbles, nur {f(tm[t]['fuml'], 0)} verloren")
        tb, v = winners({t: tm[t]["fum"] for t in T}, "max")
        add("Die Butterfinger-Fabrik", C_DET, True, tb, f"{f(v, 0)} Fumbles, Ligahöchstwert")
        tb, v = winners({t: tm[t]["int"] for t in T}, "max")
        add("Der Geschenkeverteiler", C_DET, True, tb, f"{f(v, 0)} Interceptions der Quarterbacks")
    if ts.get("rz"):
        tg, v = winners({t: round(pct(ts["rztd"][t], ts["rz"][t]), 1) for t in T}, "max")
        add("Der Eiskalte", C_DET, False, tg, f"{f(v)} % Touchdown-Quote in der Red Zone")
    if ts.get("ez"):
        tg, _ = winners({t: (ts["eztd"][t], -ts["ez"][t]) for t in T}, "max")
        add("Der Endzone-Sniper", C_DET, False, tg, lambda t: f"{ts['ez'][t]} Würfe in die Endzone, {ts['eztd'][t]} Touchdowns")
        tb, v = winners({t: round(pct(ts["eztd"][t], ts["ez"][t]), 1) for t in T}, "min")
        add("Das Streufeuer", C_DET, True, tb, f"Nur {f(v)} % der Endzonen-Würfe saßen")
    if ts.get("stopnotd"):
        pair("Der Vollstrecker", "Knapp vorbei", C_DET, {t: ts["stopnotd"][t] for t in T},
             lambda v: f"Nur {v} Drives nach Stopp ohne Touchdown", lambda v: f"{v} Drives nach Stopp ohne Touchdown",
             low_is_good=True)
    if ts.get("sneak"):  # breit: TD nach Stopp von irgendeinem Spieler außerhalb der eigenen Startelf
        tb, v = winners({t: ts["sneak"][t] for t in T}, "max")
        add("Der Türöffner", C_DET, True, tb, f"{v} Mal kurz vor der Endzone gestoppt, den Touchdown machte ein anderer")
    if ts.get("robbed") and any(ts["robbed"]):  # Snitched: Spiegelbild von Sneaky Pete, Schütze war Starter eines anderen Teams
        tb, v = winners({t: ts["robbed"][t] for t in T}, "max")
        add("Das Sneak-Opfer", C_DET, True, tb, f"{v} Touchdown{'' if v == 1 else 's'} von Startern anderer Teams geklaut bekommen")
    lp = d.get("lp")
    if lp:
        final = max(x[0] for x in lp)
        add("Der Buzzer-Beater", C_LUCK, False, sorted({x[1] for x in lp if x[0] == final}),
            lambda t: f"Sieg mit dem allerletzten Punkte-Play, Woche {max(x[0] for x in lp if x[1] == t)}")

    # Einzelspieler
    starts = [(t, w, i) for t in T for w, i in S.starters(t)]
    up = max(starts, key=lambda s: S.pts(s[2], s[1]) - S.avg(s[2], s[1]))
    up_v = S.pts(up[2], up[1]) - S.avg(up[2], up[1])
    for t, w, i in starts:
        if (t, w, i) == up or S.pts(i, w) - S.avg(i, w) == up_v:
            add("Der Überflieger", C_DET, False, [t], f"{last(P[i]['n'])} mit {f(S.pts(i, w))} statt Ø {f(S.avg(i, w))}")
    regular = [s for s in starts if S.avg(s[2], s[1]) >= 12]
    dn = max(regular, key=lambda s: S.avg(s[2], s[1]) - S.pts(s[2], s[1]))
    t, w, i = dn
    add("Der Tauchgang", C_DET, True, [t], f"{label(P[i])} mit {f(S.pts(i, w))} statt Ø {f(S.avg(i, w))}")
    hi = max(S.pts(i, w) for t, w, i in starts)
    for t, w, i in starts:
        if S.pts(i, w) == hi:
            add("Die Rakete", C_DET, False, [t], f"Beste Einzelleistung: {label(P[i])}, {f(hi)}")
    lo = min(S.pts(i, w) for t, w, i in starts)
    for t, w, i in starts:
        if S.pts(i, w) == lo:
            add("Der Rückwärtsgang", C_DET, True, [t], f"{label(P[i])}: {f(lo)} Punkte")
    own = {}
    for t, w, i in starts:
        if S.pos(i) not in ("K", "DEF"):
            own[i, t] = own.get((i, t), 0) + S.pts(i, w)
    v = max(own.values())
    for (i, t), x in own.items():
        if x == v:
            add("Die Traumehe", C_DET, False, [t], f"{label(P[i])}: {f(v)} Punkte in der Startelf")
    hurt = {}
    for t in T:
        for w in range(WEEKS):
            for i in S.op(t, w)["s"]:
                hurt[i, t] = hurt.get((i, t), 0) + S.pts(i, w)
    v = max(hurt.values())
    for (i, t), x in hurt.items():
        if x == v:
            add("Der Albtraum", C_KAD, True, [t], f"{label(P[i])}: {f(v)} Punkte gegen das Team")

    # Spieler-Ranglisten (aus den Wochenwerten)
    if S.ps:
        fum = {}
        for t, w, i in starts:
            if S.pos(i) != "DEF":
                a = fum.setdefault((i, t), [0, 0])
                a[0] += S.stat(i, w, "fum"); a[1] += S.stat(i, w, "fuml")
        v = max(fum.values())
        for (i, t), x in fum.items():
            if x == v and v[0]:
                add("Hot Potato", C_DET, True, [t], f"{label(P[i])}: {f(x[0], 0)} Fumbles, {f(x[1], 0)} davon verloren")
        catch = {}
        for t, w, i in starts:
            if S.pos(i) in ("RB", "WR", "TE"):
                a = catch.setdefault((i, t), [0, 0])
                a[0] += S.stat(i, w, "rec"); a[1] += S.stat(i, w, "tgt")
        ok = {k: pct(*v) for k, v in catch.items() if v[1] >= 30}
        if ok:
            v = min(ok.values())
            for (i, t), x in ok.items():
                if x == v:
                    r, g = catch[i, t]
                    add("Return to Sender", C_DET, True, [t], f"{label(P[i])}: {f(r, 0)} Catches bei {f(g, 0)} Anspielen ({f(x, 0)} %)")
        team = {t: [0, 0] for t in T}
        for (i, t), (r, g) in catch.items():
            team[t][0] += r; team[t][1] += g
        tb, v = winners({t: round(pct(*team[t]), 1) for t in T}, "min")
        add("Fäustlinge", C_DET, True, tb, lambda t: f"Schwächste Catch-Quote als Team: {f(team[t][0], 0)} von {f(team[t][1], 0)} ({f(v)} %)")
    stop = (d.get("pk") or {}).get("stop")
    if stop:
        v = stop[0][0]
        for x, i, t, _ in stop:
            if x == v:
                add("So close, Bro", C_DET, True, [t], f"{label(P[i])}: {v} Mal kurz vor der Endzone gestoppt")
    # Sneaky Pete: Team, dessen Starter am häufigsten Touchdowns geklaut haben (je Drive einmal), dazu der häufigste Schütze
    steal = ts.get("steal")
    if steal and any(steal):
        sneak = (d.get("pk") or {}).get("sneak") or []
        tg, v = winners({t: steal[t] for t in T}, "max")

        def who(t):
            top = [(x, i) for x, i, o, _ in sneak if o == t]
            best = max(top)[0] if top else 0
            names = " und ".join(label(P[i]) for x, i in top if x == best)
            return f"{v} Touchdown{'' if v == 1 else 's'} geklaut" + (f", am häufigsten {names} ({best})" if top else "")
        add("Sneaky Pete", C_DET, False, tg, who)

    # ---------- Kicker, Defense, Coaching ----------
    if tm:
        tg, _ = winners({t: (tm[t]["fgm"], tm[t]["fg50"]) for t in T}, "max")
        add("Der Fernschütze", C_KDC, False, tg, lambda t: f"{f(tm[t]['fgm'], 0)} von {f(tm[t]['fga'], 0)} Field Goals, {f(tm[t]['fg50'], 0)} aus 50+ Yards")
        tg, v = winners({t: round(pct(tm[t]["fgm"], tm[t]["fga"]), 1) for t in T}, "max")
        add("Der Scharfschütze", C_KDC, False, tg, lambda t: f"{f(v)} % Trefferquote: {f(tm[t]['fgm'], 0)} von {f(tm[t]['fga'], 0)}")
        tg, v = winners({t: tm[t]["dint"] for t in T}, "max")
        add("Der Pick-Dieb", C_KDC, False, tg, f"{f(v, 0)} Interceptions der Defense, Ligabestwert")
        tg, v = winners({t: tm[t]["sack"] for t in T}, "max")
        add("Die Quarterback-Jäger", C_KDC, False, tg, f"{f(v, 0)} Sacks")
    if "out" in S.x:
        pair("Die Eisernen", "Das Lazarett", C_KDC, {t: S.x["out"][t] for t in T},
             lambda v: f"Nur {v} Ausfälle im Kader (Out/Doubtful)", lambda v: f"{v} Ausfälle im Kader (Out/Doubtful)",
             cat_bad=C_KAD, low_is_good=True)
    bench = {t: round(sum(S.best_lineup(S.me(t, w), w) - S.me(t, w)["pts"] for w in range(WEEKS))) for t in T}
    pair("Das Schachgehirn", "Bank-Flüsterer", C_KDC, bench, lambda v: f"Nur {v} Punkte auf der Bank liegen gelassen",
         lambda v: f"{v} Punkte auf der Bank liegen gelassen", cat_bad=C_KAD, low_is_good=True)
    sd = {t: round(statistics.pstdev([S.me(t, w)["pts"] for w in range(WEEKS)]), 1) for t in T}
    pair("Das Uhrwerk", "Die Achterbahn", C_KDC, sd, lambda v: f"Konstanteste Wochen: Streuung {f(v)}",
         lambda v: f"Wildeste Schwankung: Streuung {f(v)}", cat_bad=C_KAD, low_is_good=True)
    gap = {t: [S.op(t, w)["pts"] - S.me(t, w)["pts"] for w in range(WEEKS) if not S.won(t, w)] for t in T}
    tg, v = winners({t: round(sum(g) / len(g), 1) for t, g in gap.items() if g}, "min")
    add("Der Ehrenmann", C_KDC, False, tg, f"Knappste Niederlagen: Ø {f(v)} Rückstand")

    # Münzwerfer: größter Abstand zwischen Bankspieler und gestartetem Spieler derselben Position
    coin = []
    for t in T:
        for w in range(WEEKS):
            m = S.me(t, w)
            for b in m["b"]:
                for s in m["s"]:
                    if S.pos(b) == S.pos(s) and S.pos(b) in POS:
                        coin.append((S.pts(b, w) - S.pts(s, w), t, w, s, b))
    v = max(coin)[0]
    for x, t, w, s, b in coin:
        if x == v:
            add("Der Münzwerfer", C_KAD, True, [t], f"Woche {w + 1}: {last(P[s]['n'])} ({f(S.pts(s, w))}) statt {last(P[b]['n'])} ({f(S.pts(b, w))})")

    # Geisterfahrer und Bye-Week-Blindflug (Zusatzdaten)
    for key, title in (("ghost", "Der Geisterfahrer"), ("blind", "Der Bye-Week-Blindflug")):
        if key not in S.x:
            continue
        cnt = {t: [x for x in S.x[key] if x[1] == t] for t in T}
        if not any(cnt.values()):
            continue
        tb, v = winners({t: len(c) for t, c in cnt.items()}, "max")
        for t in tb:
            who = " und ".join(dict.fromkeys(last(P[i]["n"]) if len(cnt[t]) > 1 else P[i]["n"] for _, _, i in cnt[t]))
            txt = (f"{who} trotz Out aufgestellt, Woche {', '.join(str(w + 1) for w, _, _ in cnt[t])}" if key == "ghost"
                   else f"{who} trotz Bye aufgestellt")
            add(title, C_KAD, True, [t], txt)

    # Waiver und Drops aus den Kadern je Woche (ohne Trades zu kennen)
    drafted = {(p["id"]) for p in draft}
    roster = {(t, w): set(S.me(t, w)["s"] + S.me(t, w)["b"]) for t in T for w in range(WEEKS)}
    pick = {}
    for t in T:
        for w in range(WEEKS):
            for i in roster[t, w]:
                if i not in drafted and (i, t) not in pick and S.pos(i) in POS:
                    pick[i, t] = w
    gain = {(i, t): sum(S.pts(i, w) for w in range(pick[i, t], WEEKS) if i in S.me(t, w)["s"]) for (i, t) in pick}
    if gain:
        v = max(gain.values())
        for (i, t), x in gain.items():
            if x == v:
                add("Der Waiver-Zauberer", C_DRAFT, False, [t], f"{label(P[i])}, {f(v)} Punkte nach dem Pickup")
    # Echter Verlust: je Woche nach dem Drop nur der Vorsprung vor dem schwächsten Starter, den er hätte verdrängen können
    fits = {"QB": {0}, "RB": {1, 2, 6}, "WR": {3, 4, 6}, "TE": {5, 6}, "K": {7}, "DEF": {8}}
    drop = {}
    for t in T:
        for w in range(WEEKS - 1):
            for i in sorted(roster[t, w] - roster[t, w + 1]):  # feste Reihenfolge, sonst ändert jedes Bauen die Seiten
                came = roster[t, w + 1] - roster[t, w]
                if any(i in roster[o, w + 1] and came & (roster[o, w] - roster[o, w + 1]) for o in T if o != t):
                    continue  # Tausch, kein Drop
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
        v = max(x[0] for x in drop.values())
        for (i, t), (x, w) in drop.items():
            if x == v:
                add("Der Reue-Drop", C_KAD, True, [t], f"{label(P[i])} gedroppt, {f(v)} Punkte verschenkt")
    # Ohne Zusatzdaten: gespeicherten Award behalten, statt ihn verschwinden zu lassen
    have = {a["title"] for a in out}
    for a in d.get("awards") or []:
        if a["title"] not in have and a["title"] in KEEP and not d.get(KEEP[a["title"]]):
            out.append(a)
    return out


KEEP = {"Der Buzzer-Beater": "lp"}


def last(name):
    return name.split(" ", 1)[-1] if " " in name else name


def label(p):
    return p["n"].replace(" (D/ST)", "-Defense") if p["p"] == "DEF" else p["n"]


def load_extra():
    path = ROOT / "src" / "awardsdata.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def main():
    extra = load_extra()
    for f_ in sorted((ROOT / "src").glob("data*.json")):
        d = json.loads(f_.read_text(encoding="utf-8"))
        year = d.get("season", "2026")
        new = compute(d, extra.get(year))
        old = d.get("awards") or []
        print(f"\n== {year}: {len(new)} Awards (bisher {len(old)})")
        key = lambda a: a["title"]
        o = {}
        for a in old:
            o.setdefault(key(a), []).append(a)
        nn = {}
        for a in new:
            nn.setdefault(key(a), []).append(a)
        for title in list(dict.fromkeys(list(o) + list(nn))):
            ot = sorted((a["team"], a["why"]) for a in o.get(title, []))
            nt = sorted((a["team"], a["why"]) for a in nn.get(title, []))
            if ot != nt:
                print(f"- {title}\n    alt: {ot}\n    neu: {nt}")


if __name__ == "__main__":
    main()
