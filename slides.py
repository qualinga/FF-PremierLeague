#!/usr/bin/env python3
"""Baut die Auswertungen (Folien unter Statistik) für abgeschlossene Vorjahre.
Aufruf im Projektordner: python3 slides.py   (vorher python3 stats.py, danach python3 build.py)

Schreibt in src/data-JAHR.json die Felder slides (alle Folien wie 2026) und lp (Duelle, die der letzte
Punkte-Spielzug gedreht hat). In src/data.json (2026) sind die Folien von Hand getextet: dort werden nur die
Zahlen angeglichen, die aus stats.py kommen (Drops, Spieler-Statistiken, Kurz vor dem Ziel 2 und 3).
Quellen: die Liga-Daten in src/ und nflverse (Play-by-Play, Snaps, Verletzungsberichte), siehe stats.py."""
import collections, datetime, html, itertools, json, random, re, statistics, sys
from pathlib import Path
from zoneinfo import ZoneInfo

import stats as nfl

ROOT = Path(__file__).parent / "src"
WEEKS = nfl.LAST_WEEK
SLOTS = {"QB": "Quarterback", "RB": "Running Back", "WR": "Wide Receiver", "TE": "Tight End", "K": "Kicker", "DEF": "Defense"}
ET = ZoneInfo("America/New_York")
DAY = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]


# ---------- kleine Helfer ----------
def de(x, d=1, sign=False):
    """Zahl auf Deutsch: 1.234 (ganz), 123,4 (Komma), Minus als −."""
    s = f"{abs(x):,.{d}f}".replace(",", " ").replace(".", ",")
    s = s.replace(" ", "." if d == 0 else "")
    neg = x < 0 and round(abs(x), d) > 0
    return ("−" if neg else "+" if sign else "") + s


esc = html.escape


def td(x, c=""):
    return f'<td class="{c}">{x}</td>' if c else f"<td>{x}</td>"


def tr(cells):
    return "<tr>" + "".join(str(c) if str(c).startswith("<td") else td(c) for c in cells) + "</tr>"


def th(*heads):
    return "<tr>" + "".join(f"<th>{h}</th>" for h in heads) + "</tr>"


def table(head, body, cls=""):
    return f'<table{f" class={chr(34)}{cls}{chr(34)}" if cls else ""}>\n{head}\n' + "\n".join(body) + "\n</table>"


def src(text):
    return f'<p class="src">{text}</p>'


def cls(v, vals, high=True):
    """g = unter den besten zwei, b = unter den schlechtesten zwei."""
    better = sum((x > v) if high else (x < v) for x in vals)
    worse = sum((x < v) if high else (x > v) for x in vals)
    return "g" if better < 2 else "b" if worse < 2 else ""


def card(title, num, text, c=""):
    return f'<div class="card"><h3>{title}</h3><p class="num {c}">{num}</p><p>{text}</p></div>'


def cols(left_title, left, right_title, right):
    return (f'<div class="cols">\n<div class="col"><h3 class="g">{left_title}</h3>{"".join(left)}</div>\n'
            f'<div class="col"><h3 class="b">{right_title}</h3>{"".join(right)}</div>\n</div>')


def listing(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " und " + items[-1] if items else ""


def times(n, one, many):
    return f"{n} {one if n == 1 else many}"


# ---------- die Saison ----------
class Season:
    def __init__(self, d):
        self.d, self.P, self.N = d, d["players"], d["names"]
        self.year = d["season"]
        self.T = range(len(self.N))
        self.G = [[None] * WEEKS for _ in self.T]
        for w, games in enumerate(d["weeks"][:WEEKS]):
            for a, b in games:
                self.G[a["t"]][w], self.G[b["t"]][w] = (a, b), (b, a)
        self.pts = [[self.G[t][w][0]["pts"] for w in range(WEEKS)] for t in self.T]
        self.opp = [[self.G[t][w][1]["t"] for w in range(WEEKS)] for t in self.T]
        self.win = [[self.pts[t][w] > self.pts[self.opp[t][w]][w] for w in range(WEEKS)] for t in self.T]
        self.wins = [sum(self.win[t]) for t in self.T]
        self.pf = [sum(self.pts[t]) for t in self.T]
        self.pa = [sum(self.pts[self.opp[t][w]][w] for w in range(WEEKS)) for t in self.T]
        self.table = sorted(self.T, key=lambda t: (-self.wins[t], -self.pf[t]))
        self.place = {t: i + 1 for i, t in enumerate(self.table)}

    n = lambda self, t: esc(self.N[t])
    pn = lambda self, i: esc(self.P[i]["n"].replace(" (D/ST)", "")) + (" (Defense)" if self.P[i]["p"] == "DEF" else "")
    pw = lambda self, i, w: self.P[i]["w"][w]

    def avg(self, i, skip=None):
        v = [x for w, x in enumerate(self.P[i]["w"][:WEEKS]) if x != 0 and w != skip]
        return sum(v) / len(v) if v else 0

    def score(self, t, w):
        return f"{de(self.pts[t][w], 2)} zu {de(self.pts[self.opp[t][w]][w], 2)}"

    def result(self, t, w):
        return f"{self.score(t, w)}, {'gewonnen' if self.win[t][w] else 'verloren'}"

    def starters(self, t, w):
        return self.G[t][w][0]["s"]

    def roster(self, t, w):
        return self.G[t][w][0]["s"] + self.G[t][w][0]["b"]

    def margin(self, t, w):
        return self.pts[t][w] - self.pts[self.opp[t][w]][w]

    def slot(self, i):
        return self.P[i]["p"] if self.P[i]["p"] in SLOTS else "RB"


def slide(id_, c, e, h, b):
    return {"id": id_, "c": c, "e": e, "h": h, "b": b}


# ---------- Tabellen ----------
def teampos(S):
    pos = [{k: 0 for k in SLOTS} for _ in S.T]
    for t in S.T:
        for w in range(WEEKS):
            for i in S.starters(t, w):
                pos[t][S.slot(i)] += S.pw(i, w)
    tot = [sum(p.values()) for p in pos]
    rank = lambda k, t: 1 + sum(pos[o][k] > pos[t][k] for o in S.T)
    body = []
    for t in sorted(S.T, key=lambda t: -tot[t]):
        cells = [S.n(t)] + [td(f"{de(pos[t][k], 0)} · {rank(k, t)}.", cls(pos[t][k], [p[k] for p in pos])) for k in SLOTS]
        body.append(tr(cells + [td(f"{de(tot[t], 0)} · {1 + sum(x > tot[t] for x in tot)}.", cls(tot[t], tot))]))
    b1 = table(th("Team", *SLOTS.values(), "Gesamt"), body, "mid") + "\n" + src(
        "Punkte der gestarteten Spieler, Woche 1 bis 14, gerundet, dahinter der Platz auf dieser Position. FLEX zählt zur Position des Spielers. Sortiert nach Gesamtpunkten.")
    body = []
    for k in ("RB", "WR", "TE", "QB", "K", "DEF"):
        hi, lo = max(S.T, key=lambda t: pos[t][k]), min(S.T, key=lambda t: pos[t][k])
        body.append(tr([SLOTS[k], td(f"{S.n(hi)} · {de(pos[hi][k], 0)}", "g"), td(f"{S.n(lo)} · {de(pos[lo][k], 0)}", "b")]))
    b2 = table(th("Position", "Elite", "Trash"), body) + "\n" + src("Punkte der gestarteten Spieler, Woche 1 bis 14, gerundet.")
    return [slide("teampos", "Tabellen", "Punkte pro Position · alle Teams", "Wer steht wo?", b1),
            slide("positionen", "Tabellen", "Punkte nach Position", "Wer lieferte, wer nicht?", b2)], pos


# ---------- Draft ----------
def draft(S):
    picks = sorted(S.d["draft"], key=lambda x: x["n"])
    seen = collections.Counter()
    for p in picks:
        seen[S.slot(p["id"])] += 1
        p["pr"] = f"{S.P[p['id']]['p']}{seen[S.slot(p['id'])]}"
    tot = lambda p: S.P[p["id"]]["tot"]
    label = lambda p: f"{S.pn(p['id'])} ({p['pr']}) · {de(tot(p))}"
    by = {(p["t"], p["r"]): p for p in picks}
    order = [p["t"] for p in picks if p["r"] == 1]
    rounds = max(p["r"] for p in picks)
    out = []

    def rtable(rs, extra=False):
        body = []
        sums = [sum(tot(by[t, r]) for r in range(1, 5) if (t, r) in by) for t in S.T]
        for t in order:
            cells = [S.n(t)]
            for r in rs:
                vals = [tot(by[o, r]) for o in order if (o, r) in by]
                p = by.get((t, r))
                cells.append(td(label(p), cls(tot(p), vals)) if p else "–")
            if extra:
                cells.append(td(de(sums[t]), cls(sums[t], sums)))
            body.append(tr(cells))
        return body

    best = {r: max((p for p in picks if p["r"] == r), key=tot) for r in (1, 2)}
    worst = {r: min((p for p in picks if p["r"] == r), key=tot) for r in (1, 2)}
    b = table(th("Team", "Runde 1: Pick 1–10 (Punkte)", "Runde 2: Pick 11–20 (Punkte)"), rtable((1, 2))) + "\n" + src(
        "In Klammern der Positionsrang im Draft, z. B. RB2 = zweiter gedrafteter Running Back. Snake-Draft: Reihenfolge wie in Runde 1, "
        "Runde 2 läuft von unten nach oben. Punkte der ganzen Saison (Woche 1 bis 14, Ligaregeln). Grün = beste zwei, orange = schlechteste zwei der Runde. "
        f"Runde 1: Volltreffer {S.pn(best[1]['id'])} ({S.n(best[1]['t'])}), Flop {S.pn(worst[1]['id'])} ({S.n(worst[1]['t'])}). "
        f"Runde 2: Volltreffer {S.pn(best[2]['id'])} ({S.n(best[2]['t'])}), Flop {S.pn(worst[2]['id'])} ({S.n(worst[2]['t'])}).")
    out.append(slide("draft1", "Draft", "Draft · Teil 1", "Die ersten zwei Picks: Volltreffer und Flops", b))
    b = table(th("Team", "Runde 3: Pick 21–30 (Punkte)", "Runde 4: Pick 31–40 (Punkte)", "Summe Runde 1–4"), rtable((3, 4), True)) + "\n" + src(
        "In Klammern der Positionsrang im Draft, z. B. RB2 = zweiter gedrafteter Running Back. Reihenfolge wie im Snake-Draft: Runde 3 läuft von oben nach unten, "
        "Runde 4 von unten nach oben. Punkte der ganzen Saison (Woche 1 bis 14, Ligaregeln). Grün = beste zwei, orange = schlechteste zwei der Runde bzw. der Summe.")
    out.append(slide("draft1b", "Draft", "Draft · Teil 1b", "Runde 3 und 4: Volltreffer und Flops", b))

    mine = {t: [p for p in picks if p["t"] == t] for t in S.T}
    allp = {t: sum(tot(p) for p in mine[t]) for t in S.T}
    own = {t: sum(S.pw(p["id"], w) for p in mine[t] for w in range(WEEKS) if p["id"] in S.starters(t, w)) for t in S.T}
    kept = {t: sum(p["id"] in S.roster(t, WEEKS - 1) for p in mine[t]) for t in S.T}
    body = []
    for t in sorted(S.T, key=lambda t: -allp[t]):
        c = cls(allp[t], list(allp.values()))
        body.append(tr([td(S.n(t), c), td(de(allp[t]), c), td(de(own[t]), cls(own[t], list(own.values()))), f"{kept[t]} von {len(mine[t])}"]))
    hi, lo = max(S.T, key=allp.get), min(S.T, key=allp.get)
    b = table(th("Team", f"Punkte aller {rounds} Picks", "Davon in der eigenen Startelf", "Noch im Kader"), body) + "\n" + src(
        f"Spalte 2: alles, was die {rounds} gedrafteten Spieler in der Saison gemacht haben, egal bei wem. Spalte 3: nur die Wochen, in denen sie bei der eigenen "
        f"Mannschaft in der Startelf standen. {S.n(hi)} holte am meisten aus dem Draft heraus, {S.n(lo)} am wenigsten und behielt {kept[lo]} der {len(mine[lo])} Spieler.")
    out.append(slide("draft2", "Draft", "Draft · Teil 2", "Wer hat das beste Team gedraftet?", b))

    weekly = {t: [sum(S.pw(p["id"], w) for p in mine[t]) for w in range(WEEKS)] for t in S.T}
    body = []
    for t in sorted(S.T, key=lambda t: -allp[t]):
        v = weekly[t]
        body.append(tr([S.n(t)] + [td(de(x, 0), "g" if x == max(v) else "b" if x == min(v) else "") for x in v] + [f"<td><b>{de(allp[t])}</b></td>"]))
    lowt = min(S.T, key=lambda t: min(weekly[t]))
    hight = max(S.T, key=lambda t: min(weekly[t]))
    b = table(th("Team", *[f"W{w + 1}" for w in range(WEEKS)], "Summe"), body, "grid") + "\n" + src(
        f"Pro Woche die Punkte aller {rounds} gedrafteten Spieler zusammen, egal ob sie noch im Team standen, auf der Bank saßen oder abgegeben wurden. "
        f"Grün = beste, orange = schlechteste Woche des Teams. Beispiel: {S.n(lowt)} kam in Woche {weekly[lowt].index(min(weekly[lowt])) + 1} nur auf "
        f"{de(min(weekly[lowt]), 0)} Punkte, {S.n(hight)} nie unter {de(min(weekly[hight]), 0)}.")
    out.append(slide("draftwochen", "Draft", "Draft · Teil 2b", f"Die {rounds} Draft-Picks, Woche für Woche", b))

    # Reaches: Pick bis Runde 10, den mindestens 5 später gedraftete Spieler derselben Position überboten
    info = {}
    for p in picks:
        if p["r"] > 10:
            continue
        later = [q for q in picks if q["n"] > p["n"] and S.slot(q["id"]) == S.slot(p["id"]) and tot(q) > tot(p)]
        if len(later) >= 5:
            info[p["n"]] = (p, later)
    rows = []
    for t in S.T:
        mine_r = [v for v in info.values() if v[0]["t"] == t]
        if mine_r:
            p, later = max(mine_r, key=lambda v: (len(v[1]), -v[0]["n"]))
            ex = max(later, key=tot)
            rows.append((t, len(mine_r), f"R{p['r']}: {label(p)}", len(later), f"R{ex['r']}: {label(ex)}"))
        else:
            rows.append((t, 0, "–", 0, "–"))
    rows.sort(key=lambda r: (-r[1], -r[3]))
    counts = [r[1] for r in rows]
    body = [tr([S.n(r[0]), td(r[1], cls(r[1], counts, False)), r[2], r[3], r[4]]) for r in rows]
    star = collections.Counter(max(v[1], key=tot)["id"] for v in info.values())
    tip = f" {S.pn(star.most_common(1)[0][0])} war oft der bessere Pick." if star else ""
    b = table(th("Team", "Reaches", "Größter Reach", "Besser, später", "Bestes Beispiel"), body, "mid") + "\n" + src(
        "In Klammern der Positionsrang im Draft (RB1 = erster gedrafteter Running Back), dahinter die Punkte. Reach = Pick bis Runde 10, den mindestens 5 später "
        f"gedraftete Spieler derselben Position in der Saison überboten haben. „Besser, später“ = so viele davon beim größten Reach.{tip}")
    out.append(slide("draft3", "Draft", "Draft · Teil 3", "Wer hat sich beim Draft verzockt?", b))
    return out


# ---------- Glück & Pech ----------
def luck(S, X):
    out = []
    # Bye Week: Top-3-Spieler (Saisonschnitt) des Kaders fehlen wegen Bye
    lucky, own_miss, opp_miss, ex = [0.0] * 10, [[0, 0] for _ in S.T], [[0, 0] for _ in S.T], collections.defaultdict(list)
    biggest = None
    for w in range(WEEKS):
        missing = {}
        for t in S.T:
            top3 = sorted([i for i in S.roster(t, w) if S.P[i]["p"] in ("QB", "RB", "WR", "TE")], key=lambda i: -S.avg(i))[:3]
            missing[t] = [i for i in top3 if X.bye(i, w)]
        for t in S.T:
            o = S.opp[t][w]
            if missing[o]:
                opp_miss[t][0] += 1; opp_miss[t][1] += S.win[t][w]
                ex[t].append(f"{w + 1} ({S.n(o)}, {listing(S.pn(i) for i in missing[o])})")
            if missing[t]:
                own_miss[t][0] += 1; own_miss[t][1] += not S.win[t][w]
            gain = sum(S.avg(i) for i in missing[o]) - sum(S.avg(i) for i in missing[t])
            lucky[t] += gain
            if missing[o] and S.win[t][w] and (biggest is None or sum(S.avg(i) for i in missing[o]) > biggest[0]):
                biggest = (sum(S.avg(i) for i in missing[o]), t, w, missing[o])
    body = [tr([S.n(t), f"{opp_miss[t][0]} ({times(opp_miss[t][1], 'Sieg', 'Siege')})", f"{own_miss[t][0]} ({times(own_miss[t][1], 'Niederlage', 'Niederlagen')})",
                td(de(lucky[t], 1, True), "g" if lucky[t] > 0 else "b")]) for t in sorted(S.T, key=lambda t: -lucky[t])]
    top = max(S.T, key=lambda t: lucky[t])
    b = table(th("Team", "Gegner ohne Top-3-Spieler (Wochen)", "Eigene Top-3-Ausfälle", "Bye-Glück (Punkte)"), body, "small")
    if ex[top]:
        b += f'\n<div class="cols tcards"><div class="col"><div class="card"><h3>Beispiel {S.n(top)}</h3><p>Dem Gegner fehlte ein Top-3-Spieler in Woche {listing(ex[top])}.</p></div></div></div>'
    note = ""
    if biggest:
        _, t, w, miss = biggest
        note = f" Größter Fall: Woche {w + 1}, {S.n(t)} gegen {S.n(S.opp[t][w])} {S.score(t, w)}, {listing(S.pn(i) for i in miss)} {'fehlte' if len(miss) == 1 else 'fehlten'}."
    b += "\n" + src("Top 3 = die drei punktstärksten Spieler eines Kaders im Saisonschnitt. Bye-Glück = Ø-Punkte der fehlenden Gegner-Stars minus Ø-Punkte der eigenen fehlenden Stars." + note)
    out.append(slide("bye", "Glück & Pech", "Bye Week: Glück und Pech", "Gegner ohne ihre Stars", b))

    # Wie verliert man?
    lost = {t: [w for w in range(WEEKS) if not S.win[t][w]] for t in S.T}
    avgl = {t: statistics.mean(S.pts[t][w] for w in lost[t]) if lost[t] else 0 for t in S.T}
    gap = {t: statistics.mean(-S.margin(t, w) for w in lost[t]) if lost[t] else 0 for t in S.T}
    has = [t for t in S.T if lost[t]]
    body = [tr([S.n(t), len(lost[t]), td(de(avgl[t]), cls(avgl[t], [avgl[o] for o in has])) if lost[t] else "–",
                td(de(gap[t]), cls(gap[t], [gap[o] for o in has], False)) if lost[t] else "–"]) for t in sorted(S.T, key=lambda t: -avgl[t])]
    lg = statistics.mean(x for t in S.T for x in S.pts[t])
    out.append(slide("verlieren", "Glück & Pech", "Wie verliert man?", "Niederlagen im Schnitt",
                     table(th("Team", "Niederlagen", "Ø Punkte beim Verlieren", "Ø Rückstand"), body) + "\n" + src(f"Liga-Schnitt pro Team und Woche: {de(lg)} Punkte.")))

    # Spielplan-Glück: Siege minus erwartete Siege (gegen alle)
    exp = [sum(sum(S.pts[o][w] < S.pts[t][w] for o in S.T if o != t) / 9 for w in range(WEEKS)) for t in S.T]
    l1 = [S.wins[t] - exp[t] for t in S.T]
    oppavg = [S.pa[t] / WEEKS for t in S.T]
    order = sorted(S.T, key=lambda t: -l1[t])
    txt = lambda t: f"{times(S.wins[t], 'Sieg', 'Siege')}, erwartet {de(exp[t])}. Gegner im Schnitt {de(oppavg[t])} Punkte."
    b = cols("Dusel", [card(S.n(t), de(l1[t], 2, True), txt(t), "g") for t in order[:2]],
             "Verflucht", [card(S.n(t), de(l1[t], 2, True), txt(t), "o") for t in order[::-1][:2]])
    b += "\n" + src("Erwartete Siege: Wie oft hätte das Team jede Woche gegen alle neun anderen gewonnen, geteilt durch neun und aufsummiert.")
    out.append(slide("glueck", "Glück & Pech", "Spielplan-Glück", "Glück und Pech", b))

    # Glückssiege / Pechniederlagen (Median der Woche)
    med = [statistics.median(S.pts[t][w] for t in S.T) for w in range(WEEKS)]
    gw = {t: [w for w in range(WEEKS) if S.win[t][w] and S.pts[t][w] < med[w]] for t in S.T}
    pl = {t: [w for w in range(WEEKS) if not S.win[t][w] and S.pts[t][w] > med[w]] for t in S.T}
    l2 = [len(gw[t]) - len(pl[t]) for t in S.T]
    wk = lambda t, ws: listing(f"Woche {w + 1} gegen {S.n(S.opp[t][w])}" for w in ws)
    order = sorted(S.T, key=lambda t: (-l2[t], -len(gw[t])))
    good = lambda t: (f"{times(len(gw[t]), 'Glückssieg', 'Glückssiege')}: {wk(t, gw[t])}." if gw[t] else "") + (
        f" {times(len(pl[t]), 'Pechniederlage', 'Pechniederlagen')}: {wk(t, pl[t])}." if pl[t] else "")
    bad = lambda t: (f"{times(len(pl[t]), 'Niederlage', 'Niederlagen')} trotz Score über dem Median: {wk(t, pl[t])}." if pl[t] else "") + (
        f" Dazu {times(len(gw[t]), 'Glückssieg', 'Glückssiege')}: {wk(t, gw[t])}." if gw[t] else "")
    lowwin = min(((S.pts[t][w], t, w) for t in S.T for w in range(WEEKS) if S.win[t][w]))
    b = cols("Dusel", [card(S.n(t), de(l2[t], 0, True), good(t), "g") for t in order[:2]],
             "Verflucht", [card(S.n(t), de(l2[t], 0, True), bad(t), "o") for t in order[::-1][:2]])
    b += "\n" + src(f"Glückssieg = gewonnen mit weniger Punkten als der Median der Woche, Pechniederlage = verloren mit mehr. Saldo = Glückssiege minus Pechniederlagen. "
                    f"Niedrigster Siegerscore der Saison: {S.n(lowwin[1])} mit {de(lowwin[0], 2)} in Woche {lowwin[2] + 1} gegen {S.n(S.opp[lowwin[1]][lowwin[2]])}.")
    out.append(slide("gluecks2", "Glück & Pech", "Glückssiege und Pechniederlagen", "Gewonnen, obwohl schwach. Verloren, obwohl stark.", b))

    # Knappe Spiele (< 10 Punkte)
    close = {t: [w for w in range(WEEKS) if abs(S.margin(t, w)) < 10] for t in S.T}
    cw = {t: [w for w in close[t] if S.win[t][w]] for t in S.T}
    cl = {t: [w for w in close[t] if not S.win[t][w]] for t in S.T}
    l3 = [len(cw[t]) - len(cl[t]) for t in S.T]
    det = lambda t, ws: listing(f"Woche {w + 1} mit {de(abs(S.margin(t, w)), 2)} gegen {S.n(S.opp[t][w])}" for w in ws)
    order = sorted(S.T, key=lambda t: (-l3[t], -len(cw[t])))
    b = cols("Ice In My Veins", [card(S.n(t), f"{len(cw[t])}–{len(cl[t])}", (f"Gewonnen: {det(t, cw[t])}." if cw[t] else "Kein knapper Sieg.") +
                                      (f" Verloren: {det(t, cl[t])}." if cl[t] else ""), "g") for t in order[:2]],
             "Heartbreak Hotel", [card(S.n(t), f"{len(cw[t])}–{len(cl[t])}", (f"Verloren: {det(t, cl[t])}." if cl[t] else "Keine knappe Niederlage.") +
                                       (f" Gewonnen: {det(t, cw[t])}." if cw[t] else ""), "o") for t in order[::-1][:2]])
    out.append(slide("knapp", "Glück & Pech", "Knappe Spiele", "Entschieden mit weniger als 10 Punkten", b + "\n" + src("Knapp = weniger als 10 Punkte Unterschied.")))

    # Der eine Spieler: ein Spieler auf Saisonschnitt dreht das Ergebnis
    key = {}
    for t in S.T:
        for w in range(WEEKS):
            if not S.win[t][w]:
                continue
            o, m = S.opp[t][w], S.margin(t, w)
            cand = [(S.pw(i, w) - S.avg(i, w), i, t) for i in S.starters(t, w)] + [(S.avg(i, w) - S.pw(i, w), i, o) for i in S.starters(o, w)]
            dev, i, side = max(cand)
            if dev > m:
                key[t, w] = key[o, w] = (i, side, dev, m)
    fw = {t: [w for w in range(WEEKS) if (t, w) in key and S.win[t][w]] for t in S.T}
    fl = {t: [w for w in range(WEEKS) if (t, w) in key and not S.win[t][w]] for t in S.T}
    l4 = [len(fw[t]) - len(fl[t]) for t in S.T]
    why = lambda t, w: f"{S.pn(key[t, w][0])} {de(S.pw(key[t, w][0], w))} statt Ø {de(S.avg(key[t, w][0], w))}"
    order = sorted(S.T, key=lambda t: (-l4[t], -len(fw[t])))
    b = cols("Gewonnen, weil einer ausschlug",
             [card(S.n(t), de(l4[t], 0, True), f"{times(len(fw[t]), 'Sieg', 'Siege')}, die ein Spieler gedreht hätte: " +
                   listing(f"Woche {w + 1} gegen {S.n(S.opp[t][w])} ({why(t, w)})" for w in fw[t]) + "." if fw[t] else "Kein solcher Sieg.", "g") for t in order[:2]],
             "Verloren, weil einer ausschlug",
             [card(S.n(t), de(l4[t], 0, True), f"{times(len(fl[t]), 'Niederlage', 'Niederlagen')}, die ein Spieler gedreht hätte: " +
                   listing(f"Woche {w + 1} gegen {S.n(S.opp[t][w])} ({why(t, w)})" for w in fl[t]) + "." if fl[t] else "Keine solche Niederlage.", "o") for t in order[::-1][:2]])
    b += "\n" + src("Ein Spiel zählt, wenn ein einziger Starter (eigener oder gegnerischer) mit seinem Saisonschnitt statt seiner echten Punkte das Ergebnis gedreht hätte. "
                    "Saldo = solche Siege minus solche Niederlagen. Ø = Schnitt der übrigen Wochen, in denen er punktete.")
    out.append(slide("flips", "Glück & Pech", "Der eine Spieler", "Ein Spieler auf Saisonschnitt, ein anderes Ergebnis", b))

    # Hätte, wäre, wenn: die knappsten dieser Spiele
    games = sorted({(w, min(t, S.opp[t][w])) for (t, w) in key}, key=lambda x: key[x[1], x[0]][3])[:8]
    body = []
    for w, t in sorted(games, key=lambda x: key[x[1], x[0]][3]):
        win = t if S.win[t][w] else S.opp[t][w]
        i, side, dev, m = key[win, w]
        good_ = side == win
        txt = f"{S.pn(i)} {de(S.pw(i, w))} statt Ø {de(S.avg(i, w))}" + ("" if good_ else f" für {S.n(side)}") + "."
        body.append(tr([w + 1, f"{S.n(win)} – {S.n(S.opp[win][w])}, {de(m, 2)}", td(txt, "g" if good_ else "b")]))
    out.append(slide("haette", "Glück & Pech", "Hätte, wäre, wenn", "Ein Spieler hat das Spiel entschieden",
                     table(th("Woche", "Spiel", "Der Knackpunkt"), body, "text") + "\n" +
                     src("Grün: Gewinner dank Überleistung. Orange: Verlierer wegen Ausfall. Ø = Saisonschnitt des Spielers. Sortiert nach Abstand.")))

    # Fumbles: verlorene Fumbles kosten 3 Punkte
    k = [m[0] for m in S.d["mk"]].index("fuml")
    fum = lambda t, w: [(i, S.d["ps"].get(i, {}).get(str(w), [0] * 20)[k]) for i in S.starters(t, w)]
    cost = lambda t, w: 3 * sum(n for _, n in fum(t, w))
    fw_, fl_ = collections.defaultdict(list), collections.defaultdict(list)
    for t in S.T:
        for w in range(WEEKS):
            if not S.win[t][w] and cost(t, w) > -S.margin(t, w):
                fl_[t].append(w); fw_[S.opp[t][w]].append(w)
    who = lambda t, w: listing(S.pn(i) for i, n in fum(t, w) if n)
    left = [card(S.n(t), f"{len(ws)}×", " ".join(f"Woche {w + 1} gegen {S.n(S.opp[t][w])} ({de(S.margin(t, w), 2)} Vorsprung, deren Fumbles −{de(cost(S.opp[t][w], w))})." for w in ws), "g")
            for t, ws in sorted(fw_.items(), key=lambda x: -len(x[1]))[:2]]
    right = [card(S.n(t), "−" + de(sum(cost(t, w) for w in ws)), " ".join(f"Woche {w + 1}: {who(t, w)} {'fumbelt' if len(who(t, w).split(' und ')) == 1 else 'fumbeln'}, "
                                                                          f"{de(-S.margin(t, w), 2)} Punkte Rückstand auf {S.n(S.opp[t][w])}." for w in ws), "o")
             for t, ws in sorted(fl_.items(), key=lambda x: -len(x[1]))[:2]]
    if not left:
        left, right = [card("Niemand", "0", "Kein Duell wurde durch verlorene Fumbles entschieden.")], [card("Niemand", "0", "Kein Duell wurde durch verlorene Fumbles entschieden.")]
    out.append(slide("fumble", "Glück & Pech", "Fumbles", "Hätte er nicht gefummelt …",
                     cols("Gewonnen, weil der Gegner fumbelte", left, "Verloren wegen Fumbles", right) + "\n" +
                     src("Ein verlorener Fumble kostet 3 Punkte. Gezählt wird, wenn die Fumble-Punkte der Startelf größer waren als der Rückstand.")))

    # Glückskonto und verdiente Tabelle
    konto = [(l1[t] + l2[t] + l3[t] + l4[t]) / 4 for t in S.T]
    parts = lambda t: f"({de(l1[t])} {'+' if l2[t] >= 0 else '−'} {abs(l2[t])} {'+' if l3[t] >= 0 else '−'} {abs(l3[t])} {'+' if l4[t] >= 0 else '−'} {abs(l4[t])}) ÷ 4"
    order = sorted(S.T, key=lambda t: -konto[t])
    b = cols("Dusel", [card(S.n(t), de(konto[t], 1, True), f"{parts(t)}. {times(S.wins[t], 'Sieg', 'Siege')}, verdient wären {de(S.wins[t] - konto[t])}.", "g") for t in order[:2]],
             "Verflucht", [card(S.n(t), de(konto[t], 1, True), f"{parts(t)}. {times(S.wins[t], 'Sieg', 'Siege')}, verdient {de(S.wins[t] - konto[t])}.", "o") for t in order[::-1][:2]])
    b += ('\n<div class="card"><h3>So wird gerechnet</h3><p>Vier Bausteine, jeder zählt gleich viel (je ein Viertel), alle in Siegen gemessen: 1. Spielplan-Glück '
          '(Siege minus erwartete Siege), 2. Glückssiege minus Pechniederlagen, 3. knappe Siege minus knappe Niederlagen, 4. Spielerausschlag-Siege minus -Niederlagen. '
          'Der Durchschnitt ist das Glückskonto. Verdiente Siege = echte Siege minus Glückskonto.</p></div>')
    out.append(slide("konto", "Glück & Pech", "Glückskonto", "Alles zusammen: wer hatte wie viele Siege Glück?", b))
    earned = [S.wins[t] - konto[t] for t in S.T]
    body = [tr([S.n(t), td(S.wins[t], cls(S.wins[t], S.wins)), td(de(konto[t], 1, True), cls(konto[t], konto)), td(de(earned[t]), cls(earned[t], earned))])
            for t in sorted(S.T, key=lambda t: -earned[t])]
    out.append(slide("verdient", "Glück & Pech", "Die verdiente Tabelle", "Siege echt und verdient",
                     table(th("Team", "Siege echt", "Glückskonto", "Siege verdient"), body) + "\n" + src("Verdiente Siege = echte Siege minus Glückskonto.")))
    return out


def lastplays(S, X):
    """Echte Uhrzeit: wann wurde jedes Duell entschieden?"""
    tl = X.timeline()
    rows, lp, late = [], [], []
    for w in range(WEEKS):
        for a, b in S.d["weeks"][w]:
            ta, tb = a["t"], b["t"]
            win, lose = (ta, tb) if a["pts"] > b["pts"] else (tb, ta)
            ev = sorted([e for e in tl[w] if e["t"] in (win, lose) and e["pts"]], key=lambda e: e["time"])
            if not ev:
                continue
            m, path = 0.0, []
            for e in ev:
                before = m
                m += e["pts"] if e["t"] == win else -e["pts"]
                path.append((before, m, e))
            k = len(path)
            while k > 0 and path[k - 1][1] > 0:
                k -= 1
            if k >= len(path) or k == 0:
                continue
            before, after, e = path[k]
            if e["fix"]:
                continue  # Wendepunkt nur aus echten Spielzügen
            last = max(x["time"] for x in ev)
            mins = int((last - e["time"]).total_seconds() // 60)
            rest = len(ev) - k - 1
            rows.append(dict(w=w, win=win, lose=lose, e=e, before=before, after=after, mins=mins, rest=rest))
            if rest == 0:
                lp.append([w + 1, win, lose])
    when = lambda e: e["time"].astimezone(ET)
    label = {"run": "Lauf", "catch": "Catch", "pass": "Pass", "fg": "Field Goal", "pat": "Extrapunkt", "def": "Defense", "2pt": "Zwei-Punkte-Versuch"}
    verb = {"run": "lief", "catch": "fing einen Pass", "pass": "warf einen Pass", "fg": "traf ein Field Goal", "pat": "traf den Extrapunkt", "def": "punktete",
            "2pt": "verwandelte zwei Punkte"}
    short = lambda i: S.P[i]["n"].replace(" (D/ST)", "") if S.P[i]["p"] == "DEF" else S.P[i]["n"].split(" ", 1)[-1]
    sel = sorted([r for r in rows if r["mins"] <= 120], key=lambda r: r["mins"])[:8]
    body = [tr([r["w"] + 1, td(S.n(r["win"]), "g"), td(S.n(r["lose"]), "b"), f"{DAY[when(r['e']).weekday()][:2]} {when(r['e']):%H:%M}",
                f"{esc(short(r['e']['i']))}, {label[r['e']['k']]}", f"{de(r['before'], 2)} → {de(r['after'], 2, True)}", r["mins"]]) for r in sel]
    b = (table(th("Wo.", "Sieger", "Verlierer", "Wendepunkt (ET)", "Spielzug", "Stand", "Min. bis Ende"), body, "small") if body else
         "<p>In dieser Saison drehte kein Duell in den letzten zwei Stunden.</p>")
    b += "\n" + src("„Min. bis Ende“: Abstand zwischen Wendepunkt und dem letzten Punkte-Play des Duells. Nur Duelle, in denen der Sieger zuvor hinten lag und der Abstand "
                    "höchstens 2 Stunden beträgt. ET = Uhrzeit an der US-Ostküste.")
    spaet = slide("spaet", "Glück & Pech", "Spät gedreht, echte Uhrzeit", "Wann das Duell wirklich entschieden wurde", b)

    def story(r):
        e, t = r["e"], when(r["e"])
        after = ("Danach fiel im ganzen Duell kein Punkt mehr." if r["rest"] == 0 else "Danach folgte noch ein Punkte-Play." if r["rest"] == 1 else f"Danach folgten noch {r['rest']} Punkte-Plays.")
        return (f"gegen {S.n(r['lose'])}. {S.pn(e['i'])} {verb[e['k']]}, {DAY[t.weekday()]} {t:%H:%M} ET, {e['q']}. Viertel, {e['clock']}, für {de(e['pts'], 1, True)} "
                f"(von {de(r['before'], 2)} auf {de(r['after'], 2, True)}). {after}")
    final = lambda r: f"{de(S.pts[r['win']][r['w']], 2)} – {de(S.pts[r['lose']][r['w']], 2)}"
    first = [r for r in rows if r["rest"] == 0]
    others = sorted([r for r in rows if r["rest"] > 0], key=lambda r: r["mins"])[:2]
    left = [f'<div class="card"><h3>Woche {r["w"] + 1} · {S.n(r["win"])}</h3><p class="num">{final(r)}</p><p>{story(r)}</p></div>' for r in first[:3]] or [
        '<div class="card"><h3>Niemand</h3><p class="num">0</p><p>Kein Duell wurde vom allerletzten Punkte-Play gedreht.</p></div>']
    right = [f'<div class="card"><h3>Woche {r["w"] + 1} · {S.n(r["win"])}</h3><p class="num">{final(r)}</p><p>{story(r)}</p></div>' for r in others]
    right.append(f'<div class="card"><h3>Die Zahl der Saison</h3><p class="num">{len(first)}</p><p>{"Duell" if len(first) == 1 else "Duelle"}, in '
                 f'{"dem" if len(first) == 1 else "denen"} der allerletzte Punkte-Play den Sieger vom Verlierer zum Gewinner machte.</p></div>')
    b = (f'<div class="cols">\n<div class="col"><h3>Mit dem allerletzten Punkte-Play</h3>{"".join(left)}</div>\n'
         f'<div class="col"><h3>Auch spät gedreht</h3>{"".join(right)}</div>\n</div>\n' +
         src("Echte Uhrzeit der Plays aus öffentlichen NFL-Daten, Fantasy-Punkte pro Spielzug mit unseren Ligaregeln nachgerechnet. Kicker und Defense: "
             "Punkte, die sich keinem Spielzug zuordnen lassen (z. B. zugelassene Punkte), zählen zum Spielende."))
    return [slide("lastplay", "Glück & Pech", "Der letzte Spielzug", "Gedreht in den letzten 2 Spielminuten" if first else "Wann wurde es spät?", b), spaet], lp


# ---------- Spielplan ----------
def playoff_counts(WW, pf):
    """In wie vielen der 10! Verteilungen der Spielpläne landet jedes Team in den Top 6?"""
    key = [[(WW[t][x], pf[t]) for x in range(10)] for t in range(10)]
    yes = [0] * 10
    for perm in itertools.permutations(range(10)):
        k = [key[t][perm[t]] for t in range(10)]
        cut = sorted(k, reverse=True)[5]
        for t in range(10):
            yes[t] += k[t] >= cut
    return yes, 3628800

def schedule(S):
    out = []
    # Saisonbestwerte der gegnerischen Starter (mindestens 15 Punkte)
    best = {}
    for t in S.T:
        hits = []
        for w in range(WEEKS):
            o = S.opp[t][w]
            for i in S.starters(o, w):
                v = S.pw(i, w)
                if v >= 15 and v == max(S.P[i]["w"][:WEEKS]):
                    hits.append((v, i, w, o))
        best[t] = sorted(hits, reverse=True)
    cnt = [len(best[t]) for t in S.T]
    lo, hi = min(cnt), max(cnt)
    lows, highs = [t for t in S.T if cnt[t] == lo], [t for t in S.T if cnt[t] == hi]
    ex = lambda t: listing(f"{S.pn(i)} {de(v)} (Woche {w + 1}, {S.n(o)})" for v, i, w, o in best[t][:3])
    b = cols("Rückenwind", [card(" · ".join(S.n(t) for t in lows), lo, f"{'Je ' if len(lows) > 1 else ''}{lo} gegnerische Starter mit ihrem Saisonbestwert. Das war der Ligatiefstwert.", "g")],
             "Free Real Estate", [card(" · ".join(S.n(t) for t in highs), hi, f"Die größten: {ex(highs[0])}.", "o")])
    b += "\n" + src("Gezählt werden gegnerische Starter, die genau gegen dieses Team ihren Saisonbestwert holten (mindestens 15 Punkte).")
    out.append(slide("gegner", "Spielplan", "Gegner-Rekorde", "Wer erwischte die meisten Saisonbestwerte gegen sich?", b))

    # Spielplan-Tausch: Team y spielt den Plan von x
    def wins_with(y, x):
        n = 0
        for w in range(WEEKS):
            o = S.opp[x][w]
            o = x if o == y else o
            n += S.pts[y][w] > S.pts[o][w]
        return n
    WW = [[wins_with(y, x) for x in S.T] for y in S.T]
    hard = [statistics.mean(WW[y][x] for y in S.T if y != x) for x in S.T]
    order = sorted(S.T, key=lambda x: -hard[x])
    groups = lambda ts: [(v, [t for t in ts if round(hard[t], 1) == v]) for v in sorted({round(hard[t], 1) for t in ts}, key=lambda v: -v)]
    easy = [t for t in order if round(hard[t], 1) >= round(hard[order[1]], 1)]
    tough = [t for t in order if round(hard[t], 1) <= round(hard[order[-2]], 1)]
    b = ('<p class="intro">Ø Siege, die die anderen neun Teams gegen diesen Spielplan geholt hätten. Niedrig = schwer.</p>\n' +
         cols("Easy Mode", [f'<div class="card"><h3>{" · ".join(S.n(t) for t in ts)}</h3><p class="num g">{de(v)}</p></div>' for v, ts in groups(easy)][:2],
              "Nightmare Mode", [f'<div class="card"><h3>{" · ".join(S.n(t) for t in ts)}</h3><p class="num o">{de(v)}</p></div>' for v, ts in groups(tough)[::-1]][:2]))
    out.append(slide("spielplan", "Spielplan", "Schedule-Tausch", "Wie schwer war der Spielplan?", b))

    E, H = order[0], order[-1]

    def place_with(t, wins):
        return 1 + sum((S.wins[o], S.pf[o]) > (wins, S.pf[t]) for o in S.T if o != t)
    a1, a2 = WW[H][E], WW[E][H]
    b = (f'<div class="pair">\n<div class="card"><span class="tag g">{S.n(H)} mit Plan der {S.n(E)}</span><p class="num g">{S.wins[H]} → {a1}</p>'
         f'<p>Siege. Statt Platz {S.place[H]} wäre es Platz {place_with(H, a1)}.</p></div>\n'
         f'<div class="card"><span class="tag b">{S.n(E)} mit Plan der {S.n(H)}</span><p class="num o">{S.wins[E]} → {a2}</p>'
         f'<p>Siege. Statt Platz {S.place[E]} wäre es Platz {place_with(E, a2)}.</p></div>\n</div>')
    top = S.table[0] if S.table[0] != H else S.table[1]
    b += f'\n<p class="after">{S.n(top)} mit Plan der {S.n(H)}: {S.wins[top]} → {WW[top][H]} Siege.</p>'
    out.append(slide("tausch", "Spielplan", "Was wäre wenn", "Der Spielplan-Tausch", b))

    def col_rank(x):
        vals = {y: WW[y][x] for y in S.T}
        return {y: 1 + sum((vals[o], S.pf[o]) > (vals[y], S.pf[y]) for o in S.T if o != y) for y in S.T}, vals
    rh, vh = col_rank(H)
    re_, ve = col_rank(E)
    cell = lambda w, p: td(f"{times(w, 'Sieg', 'Siege')} · Platz {p}", "g" if p <= 6 else "")
    body = [tr([S.n(t), cell(S.wins[t], S.place[t]), cell(vh[t], rh[t]), cell(ve[t], re_[t])]) for t in S.table]
    out.append(slide("alttabelle", "Spielplan", "Was wäre wenn", "Die Tabelle mit anderem Spielplan",
                     table(th("Team", "Tatsächlich", f"Plan der {S.n(H)}", f"Plan der {S.n(E)}"), body) + "\n" +
                     src("Jede Spalte: alle Teams spielen denselben Plan, Platz innerhalb der Spalte. Grün = unter den ersten sechs (Playoff-Plätze). Bei Gleichstand zählen die Gesamtpunkte.")))

    rnd = random.Random(int(S.year))
    perm = list(S.T)
    while any(perm[t] == t for t in S.T[:6]):
        rnd.shuffle(perm)
    w2 = {t: WW[t][perm[t]] for t in S.T}
    new = sorted(S.T, key=lambda t: (-w2[t], -S.pf[t]))
    body = [tr([td(f"{k + 1}. {S.n(t)}", "g" if k < 6 else ""), "eigener Plan" if perm[t] == t else f"Plan: {S.n(perm[t])}", times(w2[t], "Sieg", "Siege"),
                f"war {S.place[t]}. mit {S.wins[t]}"]) for k, t in enumerate(new)]
    out.append(slide("auslosung", "Spielplan", "Was wäre wenn", "Eine andere Auslosung",
                     table(th("Neue Tabelle", "Spielplan", "Bilanz", "Tatsächlich"), body) + "\n" +
                     src("Eine zufällig gezogene Verteilung der zehn Spielpläne. Grün = Playoffs (Top 6). Bei Gleichstand zählen die Gesamtpunkte.")))

    # alle 3.628.800 Verteilungen der Spielpläne
    yes, total = playoff_counts(WW, S.pf)
    body = []
    for t in sorted(S.T, key=lambda t: -yes[t]):
        q = yes[t] / total * 100
        c = cls(yes[t], list(yes))
        body.append(tr([S.n(t), td(de(int(yes[t]), 0), c), de(int(total - yes[t]), 0), td(de(q) + " %", c),
                        f"{S.place[t]}. · {'Playoffs' if S.place[t] <= 6 else 'draußen'}"]))
    out.append(slide("chancen", "Spielplan", "3.628.800 Auslosungen", "Wie wahrscheinlich waren die Playoffs?",
                     table(th("Team", "Mit Playoffs", "Ohne Playoffs", "Anteil", "Tatsächlich"), body) + "\n" +
                     src("Anzahl der 3.628.800 möglichen Verteilungen der 10 Spielpläne auf die 10 Teams, in denen das Team unter den Top 6 landet.")))

    # Power-Punkte: Wochenrang 10 bis 1, für sich und gegen sich
    rp = [[1 + sum(S.pts[o][w] < S.pts[t][w] for o in S.T) for w in range(WEEKS)] for t in S.T]
    own = [sum(rp[t]) for t in S.T]
    agn = [sum(rp[S.opp[t][w]][w] for w in range(WEEKS)) for t in S.T]
    dif = [own[t] - agn[t] for t in S.T]
    body = [tr([S.n(t), td(own[t], cls(own[t], own)), td(agn[t], cls(agn[t], agn, False)), td(de(dif[t], 0, dif[t] > 0), cls(dif[t], dif)),
                f"{S.wins[t]}-{WEEKS - S.wins[t]}"]) for t in sorted(S.T, key=lambda t: -dif[t])]
    out.append(slide("powerpunkte", "Spielplan", "Power-Punkte", "Rangpunkte: für sich, gegen sich",
                     table(th("Team", "Eigene Punkte", "Punkte der Gegner", "Differenz", "Bilanz"), body) + "\n" +
                     src("Pro Woche: Platz 1 = 10 Punkte bis Platz 10 = 1 Punkt, für das Team und für seinen Gegner.")))

    # Gegen die Besten der Woche
    top_n = lambda w, n: sorted(S.T, key=lambda t: -S.pts[t][w])[:n]
    r3 = {t: [w for w in range(WEEKS) if S.opp[t][w] in top_n(w, 3)] for t in S.T}
    r2 = {t: [w for w in range(WEEKS) if S.opp[t][w] in top_n(w, 2)] for t in S.T}
    v = lambda ws, t: (sum(S.win[t][w] for w in ws), sum(not S.win[t][w] for w in ws))
    l3_ = [v(r3[t], t)[1] for t in S.T]
    l2_ = [v(r2[t], t)[1] for t in S.T]
    body = []
    for t in sorted(S.T, key=lambda t: (-len(r3[t]), v(r3[t], t)[0])):
        a, b_ = v(r3[t], t)
        c, d_ = v(r2[t], t)
        body.append(tr([S.n(t), len(r3[t]), a, td(b_, cls(b_, l3_, False)), len(r2[t]), c, td(d_, cls(d_, l2_, False))]))
    most = max(S.T, key=lambda t: len(r3[t]))
    out.append(slide("topwoche", "Spielplan", "Spielplan-Härte", "Gegen die Besten der Woche",
                     table(th("Team", "Spiele gegen Top 3", "Siege", "Niederl.", "davon Top 2", "Siege", "Niederl."), body) + "\n" +
                     src(f"Top 3 / Top 2 = die punktbesten Teams der jeweiligen Woche. {S.n(most)}: {len(r3[most])} Spiele, {times(v(r3[most], most)[0], 'Sieg', 'Siege')}.")))
    top3 = S.table[:3]
    tt = {t: [w for w in range(WEEKS) if S.opp[t][w] in top3] for t in S.T}
    wn = [v(tt[t], t)[0] for t in S.T]
    body = [tr([S.n(t), len(tt[t]), td(v(tt[t], t)[0], cls(v(tt[t], t)[0], wn)), v(tt[t], t)[1]]) for t in sorted(S.T, key=lambda t: (-len(tt[t]), v(tt[t], t)[0]))]
    out.append(slide("toptabelle", "Spielplan", "Spielplan-Härte", "Gegen die Top 3 der Tabelle",
                     table(th("Team", "Spiele", "Siege", "Niederl."), body) + "\n" +
                     src(f"Top 3 der Tabelle: {listing(S.n(t) for t in top3)}. Wer selbst dazugehört, kann nicht gegen sich spielen.")))
    return out


# ---------- Serien & Wochen ----------
def series(S):
    def streak(t, val):
        best, cur, end = 0, 0, 0
        for w in range(WEEKS):
            cur = cur + 1 if S.win[t][w] == val else 0
            if cur > best:
                best, end = cur, w
        return best, end - best + 2, end + 1
    ws = {t: streak(t, True) for t in S.T}
    ls = {t: streak(t, False) for t in S.T}
    bw, bl = max(x[0] for x in ws.values()), max(x[0] for x in ls.values())
    king = [max(S.T, key=lambda t: S.pts[t][w]) for w in range(WEEKS)]
    cell = [min(S.T, key=lambda t: S.pts[t][w]) for w in range(WEEKS)]
    kc, cc = collections.Counter(king), collections.Counter(cell)
    mk, mc = max(kc.values()), max(cc.values())
    oa = [S.pa[t] / WEEKS for t in S.T]
    tile = lambda tag, num, text: f'<div class="tile"><span class="tag {"g" if tag == "Elite" else "b"}">{tag}</span><p class="num {"g" if tag == "Elite" else "o"}">{num}</p><p>{text}</p></div>'
    names = lambda ts: listing(S.n(t) for t in ts)
    hi_o, lo_o = max(S.T, key=lambda t: oa[t]), min(S.T, key=lambda t: oa[t])
    b = ('<div class="tiles">\n' +
         tile("Elite", bw, "Siege in Folge: " + ", ".join(f"{S.n(t)} (Woche {ws[t][1]}–{ws[t][2]})" for t in S.T if ws[t][0] == bw)) + "\n" +
         tile("Trash", bl, "Niederlagen in Folge: " + ", ".join(f"{S.n(t)} (Woche {ls[t][1]}–{ls[t][2]})" for t in S.T if ls[t][0] == bl)) + "\n" +
         tile("Trash", f"{mc}×", "Wochenletzter: " + names(t for t in S.T if cc[t] == mc)) + "\n" +
         tile("Elite", f"{mk}×", "Wochenbester: " + names(t for t in S.T if kc[t] == mk)) + "\n" +
         tile("Trash", de(oa[hi_o]), f"Ø Gegnerpunkte, Ligahöchstwert: {S.n(hi_o)}") + "\n" +
         tile("Elite", de(oa[lo_o], 2), f"Ø Gegnerpunkte, Ligabestwert: {S.n(lo_o)}") + "\n</div>")
    out = [slide("serien", "Serien & Wochen", "Serien", "On Fire & Gottlose Serie", b)]
    body = [tr([w + 1, td(S.n(king[w]), "g"), de(S.pts[king[w]][w], 2), S.n(S.opp[king[w]][w]), td(S.n(cell[w]), "b"), de(S.pts[cell[w]][w], 2), S.n(S.opp[cell[w]][w])])
            for w in range(WEEKS)]
    out.append(slide("wochen", "Serien & Wochen", "Wochenbeste und Wochenletzte", "Alle 14 Wochen",
                     table(th("Wo.", "King", "Pkt.", "gegen", "Kellerkind", "Pkt.", "gegen"), body, "small")))
    sd = {t: statistics.pstdev(S.pts[t]) for t in S.T}
    order = sorted(S.T, key=lambda t: sd[t])
    def txt(t):
        lo = min(range(WEEKS), key=lambda w: S.pts[t][w]); hi = max(range(WEEKS), key=lambda w: S.pts[t][w])
        return f"Von {de(S.pts[t][lo])} (Woche {lo + 1} gegen {S.n(S.opp[t][lo])}) bis {de(S.pts[t][hi])} (Woche {hi + 1} gegen {S.n(S.opp[t][hi])})."
    b = ('<p class="intro">Die Streuung zeigt, wie stark die Wochenpunkte um den eigenen Schnitt schwanken. Hoch heißt Achterbahn, niedrig heißt Uhrwerk.</p>\n' +
         cols("Cruise Control", [card(S.n(t), de(sd[t]), txt(t), "g") for t in order[:2]], "Jekyll & Hyde", [card(S.n(t), de(sd[t]), txt(t), "o") for t in order[::-1][:2]]))
    out.append(slide("streuung", "Serien & Wochen", "Streuung", "Wie wechselhaft war das Team?", b))
    return out


# ---------- Spieler (aus stats.py) ----------
def elite_trash(S, v, high=True, d=0, unit=""):
    best = max(v) if high else min(v)
    worst = min(v) if high else max(v)
    names = lambda x: [S.n(t) for t in S.T if v[t] == x]
    fmt = lambda x: de(x, d) + unit
    one = lambda x: f"{listing(names(x))} · {'je ' if len(names(x)) > 1 else ''}{fmt(x)}"
    return td(one(best), "g"), td(one(worst), "b")


def places(S, v, high=True, note=None, d=0, unit=""):
    """Platz 1, 2, 9 und 10 als Zellen."""
    order = sorted(S.T, key=lambda t: -v[t] if high else v[t])
    out, shown = [], set()
    for pos in (0, 1, 8, 9):
        x = v[order[pos]]
        same = [t for t in S.T if v[t] == x]
        if x in shown:
            out.append(td("–"))
            continue
        shown.add(x)
        if len(same) > 1:
            txt = f"{listing(S.n(t) for t in same)} je {de(x, d)}{unit}"
        else:
            txt = f"{S.n(order[pos])} {de(x, d)}{unit}" + (f" ({note(order[pos])})" if note else "")
        out.append(td(txt, "g" if pos < 2 else "b"))
    return out


def players(S, X):
    out, ts, sp, pk = [], S.d["ts"], S.d["sp"], S.d["pk"]
    rows = [("Offense-Touchdowns", ts["td"], True), ("Rushing-Touchdowns", ts["rushtd"], True), ("Rushing Yards der RBs", ts["rbyd"], True),
            ("Receiving Yards der WRs", ts["wryd"], True), ("Fumbles", ts["fum"], False), ("Fumbles verloren", ts["fuml"], False), ("QB-Interceptions", ts["int"], False)]
    body = [tr([n, *elite_trash(S, v, hi)]) for n, v, hi in rows]
    out.append(slide("zahlen", "Spieler", "Spieler-Statistiken", "Touchdowns, Yards, Fumbles",
                     table(th("Kategorie", "Elite", "Trash"), body) + "\n" + src("Alle Werte: gestartete Spieler, Woche 1 bis 14.")))
    q = [ts["fgm"][t] / ts["fga"][t] * 100 if ts["fga"][t] else 0 for t in S.T]
    rows = [("Field Goals gemacht", ts["fgm"], True, 0, ""), ("Trefferquote", q, True, 1, " %"), ("Getroffen aus 50 Yards oder mehr", ts["fg50"], True, 0, ""),
            ("Getroffen aus 55 Yards oder mehr", ts["fg55"], True, 0, ""), ("Defense: Interceptions", ts["dint"], True, 0, ""),
            ("Defense: Sacks", ts["sack"], True, 0, ""), ("Defense: Touchdowns", ts["deftd"], True, 0, "")]
    body = [tr([n, *elite_trash(S, v, hi, d, u)]) for n, v, hi, d, u in rows]
    out.append(slide("kicker", "Spieler", "Kicker und Defense", "Zwischen Torpfosten und Pick-Six",
                     table(th("Kategorie", "Elite", "Trash"), body, "text") + "\n" +
                     src("Zählt immer für das Team, in dessen Startelf der Kicker oder die Defense in der Woche stand.")))
    rows = [("QB-Completions", ts["cmp"], None), ("RB-Targets (Catches)", ts["tgt_RB"], lambda t: ts["rec_RB"][t]),
            ("WR-Targets (Catches)", ts["tgt_WR"], lambda t: ts["rec_WR"][t]), ("TE-Targets (Catches)", ts["tgt_TE"], lambda t: ts["rec_TE"][t])]
    body = [tr([n, *places(S, v, True, nt)]) for n, v, nt in rows]
    out.append(slide("targets", "Spieler", "Wer wurde angeworfen?", "Completions, Targets und Catches der Startelf",
                     table(th("Statistik", "Platz 1", "Platz 2", "Platz 9", "Platz 10"), body, "text") + "\n" +
                     src("Nur Spieler in der Startelf der jeweiligen Woche. Quelle: NFL-Play-by-Play, Pässe auf den Spieler (ohne Zwei-Punkte-Versuche).")))
    rzq = [ts["rztd"][t] / ts["rz"][t] * 100 if ts["rz"][t] else 0 for t in S.T]
    rows = [("Red-Zone-Touches gesamt", ts["rz"], None, 0, ""), ("davon Running Backs", ts["rz_RB"], None, 0, ""), ("davon Wide Receiver", ts["rz_WR"], None, 0, ""),
            ("davon Tight Ends", ts["rz_TE"], None, 0, ""), ("Touchdown-Quote der Touches", rzq, lambda t: f"{ts['rztd'][t]} von {ts['rz'][t]}", 1, " %")]
    body = [tr([n, *places(S, v, True, nt, d, u)]) for n, v, nt, d, u in rows]
    out.append(slide("redzone", "Spieler", "Red Zone", "Wer war vor dem Touchdown aktiv?",
                     table(th("Statistik", "Platz 1", "Platz 2", "Platz 9", "Platz 10"), body, "text") + "\n" +
                     src("Red Zone = die letzten 20 Yards vor der Endzone. Touch = Lauf oder gefangener Pass eines Starters.")))
    ezq = [ts["eztd"][t] / ts["ez"][t] * 100 if ts["ez"][t] else 0 for t in S.T]
    rows = [("Würfe in die Endzone gesamt", ts["ez"], lambda t: ts["eztd"][t], 0, ""), ("davon auf Wide Receiver", ts["ez_WR"], lambda t: ts["eztd_WR"][t], 0, ""),
            ("davon auf Tight Ends", ts["ez_TE"], lambda t: ts["eztd_TE"][t], 0, ""), ("davon auf Running Backs", ts["ez_RB"], lambda t: ts["eztd_RB"][t], 0, ""),
            ("Touchdown-Quote der Würfe", ezq, lambda t: f"{ts['eztd'][t]} von {ts['ez'][t]}", 1, " %")]
    body = [tr([n, *places(S, v, True, nt, d, u)]) for n, v, nt, d, u in rows]
    out.append(slide("endzone", "Spieler", "Endzone", "Würfe in die Endzone",
                     table(th("Statistik", "Platz 1", "Platz 2", "Platz 9", "Platz 10"), body, "text") + "\n" +
                     src("Endzone-Wurf = Pass, dessen Air Yards bis in die Endzone reichen, egal ob gefangen. In Klammern: wie viele davon ein Touchdown wurden. Nur Starter.")))
    rows = [("Gestoppt vor der Endzone gesamt", sp["all"]), ("davon Runs der Running Backs", sp["run_RB"]), ("davon Catches der Wide Receiver", sp["pass_WR"]),
            ("davon Catches der Tight Ends", sp["pass_TE"]), ("davon Läufe der Quarterbacks", sp["run_QB"]), ("Genau an der 1-Yard-Linie gestoppt", sp["one"])]
    body = []
    for n, v in rows:
        cells = places(S, v, True)
        body.append(tr([n] + [c.replace('class="g"', 'class="X"').replace('class="b"', 'class="g"').replace('class="X"', 'class="b"') for c in cells]))
    st = pk.get("stop") or []
    tip = ""
    if st:
        v0, i0, t0, _ = st[0]
        tip = (f'<div class="cols tcards"><div class="col"><div class="card"><h3>Meiste Stopps eines Spielers</h3><p>{S.pn(i0)} ({S.n(t0)}) {v0} Mal. Dahinter '
               f'{listing(f"{S.pn(i)} ({S.n(t)}) {v}" for v, i, t, _ in st[1:3])}.</p></div></div></div>\n')
    out.append(slide("goalline", "Spieler", "Kurz vor dem Ziel", "Gestoppt in den letzten 5 Yards",
                     table(th("Statistik", "Platz 1", "Platz 2", "Platz 9", "Platz 10"), body, "text") + "\n" + tip +
                     src("Gestoppt = Lauf oder Catch endet innerhalb der gegnerischen 5 ohne Touchdown, nur Starter. Orange = am häufigsten gestoppt.")))
    swap = lambda cells: [c.replace('class="g"', 'class="X"').replace('class="b"', 'class="g"').replace('class="X"', 'class="b"') for c in cells]
    body = [tr(["Drives mit Stopp in den letzten 5 Yards, die ohne Touchdown endeten"] + swap(places(S, ts["stopnotd"], True, lambda t: f"von {ts['drv'][t]} Drives"))),
            tr(["Dasselbe, nur Stopps an der 1-Yard-Linie"] + swap(places(S, ts["stopnotd1"], True, lambda t: f"von {ts['drv1'][t]}")))]
    out.append(slide("goalline2", "Spieler", "Kurz vor dem Ziel · Teil 2", "Wirklich verschenkt?",
                     table(th("Statistik", "Platz 1", "Platz 2", "Platz 9", "Platz 10"), body, "text") + "\n" +
                     src("Zwei Stopps im selben Drive kosten höchstens einen Touchdown. Darum zählen hier Drives, nicht einzelne Spielzüge. "
                         "Orange = am häufigsten ohne Touchdown, Grün = am seltensten. Nur Starter.")))
    keys = ["drv", "tdsame", "tdother", "sneak", "sneakopp", "stopnotd"]
    good = {"tdsame": True, "sneak": False, "sneakopp": False, "stopnotd": False}
    body = []
    for t in sorted(S.T, key=lambda t: -ts["drv"][t]):
        body.append(tr([S.n(t)] + [td(ts[k][t], cls(ts[k][t], ts[k], good[k]) if k in good else "") for k in keys]))
    most = max(S.T, key=lambda t: ts["sneak"][t]); least = min(S.T, key=lambda t: ts["sneak"][t])
    out.append(slide("goalline3", "Spieler", "Kurz vor dem Ziel · Teil 3", "Und dann? Wer machte den Touchdown?",
                     table(th("Team", "Drives mit Stopp", "TD selber Spieler", "TD anderer Starter", "TD gesneakt", "davon vom Gegner", "Kein TD"), body, "mid") + "\n" +
                     src(f"Drive mit Stopp in den letzten 5 Yards, gezählt pro Drive. Gesneakt = Touchdown eines NFL-Spielers, der nicht in deiner Startelf stand. "
                         f"Vom Gegner = dieser Spieler stand in der Startelf deines direkten Gegners. {S.n(most)} wurde {ts['sneak'][most]} Mal gesneakt, "
                         f"{S.n(least)} nur {ts['sneak'][least]} Mal. Grün = beste, Orange = schlechteste Werte der Spalte. Nur Starter.")))
    dr = ts["drops"]
    order = sorted(S.T, key=lambda t: dr[t])
    rest = lambda ts_: ", ".join(f"{S.n(t)} {dr[t]}" for t in ts_)
    b = cols("Sekundenkleber: die wenigsten Drops", [card(S.n(order[0]), dr[order[0]], f"Dahinter {rest(order[1:4])}.", "g")],
             "Drop It Like It’s Hot: die meisten Drops", [card(S.n(order[-1]), dr[order[-1]], f"Dahinter {rest(order[-2:-5:-1])}.", "o")])
    dp = pk.get("drops") or []
    if dp:
        b += f'\n<div class="card"><h3>Einzelspieler: Drops pro Team</h3><p>{"; ".join(f"{S.pn(i)} ({S.n(t)}) {v}" for v, i, t, _ in dp[:6])}.</p></div>'
    out.append(slide("drops", "Spieler", "Drops", "Wer ließ den Ball fallen?", b + "\n" + src("Drops laut Pro Football Reference, nur Spieler in der Startelf der jeweiligen Woche.")))

    # Verletzungen, Snaps, Geisterspiele
    q_, out_, dip = [0] * 10, [0] * 10, [0] * 10
    ghost, early, listed_out = [], [], []
    for t in S.T:
        for w in range(WEEKS):
            for i in S.roster(t, w):
                st_ = X.injury(i, w)
                if st_ in ("Out", "Doubtful"):
                    out_[t] += 1
                if i not in S.starters(t, w) or S.P[i]["p"] in ("K", "DEF"):
                    continue
                if st_ == "Questionable":
                    q_[t] += 1
                snaps, share, usual = X.snaps(i, w)
                if snaps is None:
                    continue
                if snaps == 0:
                    why = ("Bye Week" if X.bye(i, w) else f"laut Bericht {st_}" if st_ in ("Out", "Doubtful") else
                           "Questionable, nicht gespielt" if st_ == "Questionable" else "nicht gespielt, ohne Meldung")
                    ghost.append((t, i, w, why))
                    if st_ == "Out":
                        listed_out.append((t, i, w))
                elif usual and share < usual * 0.5:
                    dip[t] += 1
                    if share < usual * 0.3:
                        early.append((t, i, w, snaps))
    body = [tr([S.n(t), td(q_[t], cls(q_[t], q_, False)), td(out_[t], cls(out_[t], out_, False)), td(dip[t], cls(dip[t], dip, False))])
            for t in sorted(S.T, key=lambda t: -out_[t])]
    b = table(th("Team", "Starter fraglich", "Kader Out/Doubtful", "Snap-Einbruch"), body, "small")
    if listed_out:
        t, i, w = listed_out[0]
        b += (f'\n<div class="cols"><div class="col"><div class="card"><span class="tag b">Geisterfahrer-Award</span><h3>{S.n(t)}</h3><p>{S.pn(i)} stand als Out gemeldet '
              f'in der Aufstellung: Woche {w + 1} gegen {S.n(S.opp[t][w])}, {de(S.pw(i, w))} Punkte, {S.result(t, w)}.</p></div></div></div>')
    b += "\n" + src("Fraglich = Questionable. Out/Doubtful = fällt aus bzw. sehr wahrscheinlich aus (ganzer Kader, Spieler-Wochen). Snap-Einbruch = Starter spielt "
                    "weniger als die Hälfte seines üblichen Snap-Anteils.")
    out.append(slide("verletzt", "Spieler", "Verletzungen", "Wer humpelte durch die Saison?", b))

    def flip(t, w, i, value):
        return (S.pts[t][w] - S.pw(i, w) + value > S.pts[S.opp[t][w]][w]) != S.win[t][w]
    early.sort(key=lambda x: S.pw(x[1], x[2]) - S.avg(x[1], x[2]))
    cards = []
    for t, i, w, n in early[:6]:
        a = S.avg(i, w)
        end = ("Hätte gedreht." if flip(t, w, i, a) else f"trotzdem {S.score(t, w)} gewonnen." if S.win[t][w] else "Auch mit seinem Schnitt verloren.")
        cards.append(f'<div class="card"><h3><b class="tn">{S.n(t)}</b> · <b class="pn">{S.pn(i)}</b></h3><p class="num o">{de(S.pw(i, w))}</p>'
                     f'<p>{times(n, "Snap", "Snaps")}, Ø {de(a)}. Woche {w + 1} gegen {S.n(S.opp[t][w])}' +
                     (f": {S.score(t, w)}. {end}" if not S.win[t][w] else f", {end}") + "</p></div>")
    half = (len(cards) + 1) // 2
    b = (f'<div class="cols">\n<div class="col">\n' + "\n".join(cards[:half]) + '</div>\n<div class="col">\n' + "\n".join(cards[half:]) + "</div>\n</div>\n"
         if cards else "<p>Kein Starter fiel früh aus.</p>\n")
    out.append(slide("frueh", "Spieler", "Bitterste Pille", "Nach dem ersten Drive Feierabend", b + src(
        "Starter, die weniger als 30 % ihres üblichen Snap-Anteils spielten. Ob es eine Verletzung war, ist nicht öffentlich markiert. "
        "„Hätte gedreht“: mit seinem Saisonschnitt wäre das Duell gekippt.")))
    ghost.sort(key=lambda x: ({"laut Bericht Out": 0, "laut Bericht Doubtful": 0, "Questionable, nicht gespielt": 1, "Bye Week": 2}.get(x[3], 3), x[2]))
    body = [tr([S.n(t), S.pn(i), w + 1, why, S.n(S.opp[t][w]), S.result(t, w)]) for t, i, w, why in ghost[:12]]
    b = (table(th("Team", "Spieler", "Woche", "Grund", "Gegner", "Ergebnis"), body, "small") if body else "<p>Kein Starter ohne Einsatz.</p>")
    out.append(slide("geister", "Spieler", "Geisterspiele", "Aufgestellt, aber nie auf dem Platz", b + "\n" + src(
        f"{'Alle' if len(ghost) <= 12 else f'{len(ghost)} Fälle, hier die ersten 12. Alle'} standen in der Startaufstellung und hatten 0 Offense-Snaps. "
        "Grund laut offiziellem Verletzungsbericht bzw. Spielplan.")))

    # Ausreißer nach oben und unten
    perf = [(S.pw(i, w) - S.avg(i, w), t, i, w) for t in S.T for w in range(WEEKS) for i in S.starters(t, w) if S.P[i]["p"] not in ("K", "DEF")]
    def row(t, i, w, up):
        a = S.avg(i, w)
        o = S.opp[t][w]
        if flip(t, w, i, a):
            res = td("ohne Ausreißer verloren" if up else "hätte gedreht", "g" if up else "b")
        else:
            res = td("trotzdem gewonnen" if S.win[t][w] else "trotzdem verloren", "" if S.win[t][w] == up else ("b" if up else ""))
        return tr([S.n(t), S.pn(i), w + 1, td(de(S.pw(i, w)), "g" if up else "b"), de(a), f"{S.n(o)} {S.score(t, w)}", res])
    up = sorted(perf, key=lambda x: -x[0])[:6]
    out.append(slide("ueber", "Spieler", "Beast Mode", "Der Spieler, der sich selbst übertraf",
                     table(th("Team", "Spieler", "Woche", "Punkte", "Sonst Ø", "Gegner und Ergebnis", "Folge"), [row(t, i, w, True) for _, t, i, w in up], "small") + "\n" +
                     src("Größter Abstand zum eigenen Schnitt (ohne die Woche selbst). „Ohne Ausreißer“: der Spieler hätte nur seinen Schnitt gebracht.")))
    down = sorted([x for x in perf if S.avg(x[2], x[3]) >= 12], key=lambda x: x[0])[:6]
    out.append(slide("unter", "Spieler", "Ghost Mode", "Der Spieler, der komplett abtauchte",
                     table(th("Team", "Spieler", "Woche", "Punkte", "Sonst Ø", "Gegner und Ergebnis", "Folge"), [row(t, i, w, False) for _, t, i, w in down], "small") + "\n" +
                     src("Größter Abstand unter dem eigenen Schnitt (Starter mit Ø ab 12).")))
    neg = sorted([(S.pw(i, w), t, i, w) for t in S.T for w in range(WEEKS) for i in S.starters(t, w) if S.pw(i, w) < 0])
    body = [tr([S.n(t), f"{S.pn(i)}" + ("" if S.P[i]["p"] == "DEF" else f" ({SLOTS.get(S.P[i]['p'], S.P[i]['p'])})"), w + 1, td(de(v), "b"),
                f"{S.n(S.opp[t][w])} {S.result(t, w)}"]) for v, t, i, w in neg[:10]]
    out.append(slide("minus", "Spieler", "Der Minus-Club", "Aufgestellt und Punkte abgegeben",
                     (table(th("Team", "Spieler", "Woche", "Punkte", "Gegner und Ergebnis"), body, "mid") if body else "<p>Kein Starter mit Minuspunkten.</p>") + "\n" +
                     src(f"Starter mit weniger als 0 Punkten{', die zehn schlimmsten' if len(neg) > 10 else ''}.")))

    # Hassspieler und Lieblingsgegner
    body = []
    for t in S.T:
        vs = collections.defaultdict(list)
        for w in range(WEEKS):
            o = S.opp[t][w]
            for i in S.starters(o, w):
                if S.P[i]["p"] not in ("K", "DEF"):
                    vs[i].append((w, o))
        tot = {i: sum(S.pw(i, w) for w, _ in l) for i, l in vs.items()}
        h = max(tot, key=tot.get)
        two = {i: v for i, v in tot.items() if len(vs[i]) >= 2}
        lo = min(two, key=two.get) if two else None
        det = lambda i: (f"Woche {listing(f'{w + 1} ({de(S.pw(i, w))})' for w, _ in vs[i])}, für " + listing(dict.fromkeys(S.n(o) for _, o in vs[i])))
        body.append((tot[h], tr([S.n(t), f'<td>{S.pn(h)} <b class="b">{de(tot[h])}</b><br><span class="sm">{det(h)}</span></td>',
                                 f'<td>{S.pn(lo)} <b class="g">{de(two[lo])}</b><br><span class="sm">{det(lo)}</span></td>' if lo else "–"])))
    body = [r for _, r in sorted(body, key=lambda x: -x[0])]
    out.append(slide("hass", "Spieler", "Hassspieler und Lieblingsgegner", "Wer hat euch am meisten wehgetan?",
                     table(th("Team", "Hassspieler: die meisten Punkte gegen das Team", "Lieblingsgegner: die wenigsten Punkte gegen das Team"), body, "vs") + "\n" +
                     src("Gezählt werden die Punkte, die ein Spieler in den Startelfen der Gegner gegen dieses Team gemacht hat, Woche 1 bis 14, ohne Kicker und Defense. "
                         "Als Lieblingsgegner zählt nur, wer mindestens zweimal gegen das Team in der Startelf stand.")))
    allp = sorted([(S.pw(i, w), t, i, w) for t in S.T for w in range(WEEKS) for i in S.starters(t, w)])
    line = lambda v, t, i, w: f'<p class="lines2">{S.n(t)}: {S.pn(i)} {de(v)} (Woche {w + 1} gegen {S.n(S.opp[t][w])})</p>'
    hi, lo = allp[::-1][:3], allp[:3]
    b = ('<div class="pair">\n'
         f'<div class="card"><span class="tag g">Nuke Game</span><p class="team">{S.n(hi[0][1])}</p><h3>{S.pn(hi[0][2])} · {de(hi[0][0])}</h3>'
         f'<p>Woche {hi[0][3] + 1} gegen {S.n(S.opp[hi[0][1]][hi[0][3]])}. Dahinter:</p>{"".join(line(*x) for x in hi[1:])}</div>\n'
         f'<div class="card"><span class="tag b">Dispo Überzogen</span><p class="team o">{S.n(lo[0][1])}</p><h3>{S.pn(lo[0][2])} · {de(lo[0][0])}</h3>'
         f'<p>Woche {lo[0][3] + 1} gegen {S.n(S.opp[lo[0][1]][lo[0][3]])}. Dahinter:</p>{"".join(line(*x) for x in lo[1:])}</div>\n</div>')
    out.append(slide("einzel", "Spieler", "Einzelleistungen", "Himmel und Hölle", b))
    return out


# ---------- Waiver ----------
def waiver(S):
    drafted = {p["id"]: p["t"] for p in S.d["draft"]}
    pick, stint = {}, []
    for t in S.T:
        for w in range(1, WEEKS):
            for i in S.roster(t, w):
                if i not in S.roster(t, w - 1) and drafted.get(i) != t and (i, t) not in pick:
                    pick[i, t] = w
    rows = []
    for (i, t), w0 in pick.items():
        pts = sum(S.pw(i, w) for w in range(w0, WEEKS) if i in S.starters(t, w))
        best = max((S.pw(i, w), w) for w in range(w0, WEEKS) if i in S.starters(t, w)) if any(i in S.starters(t, w) for w in range(w0, WEEKS)) else (0, 0)
        rows.append((pts, i, t, w0, best))
    rows.sort(reverse=True)
    pos = lambda i: "" if S.P[i]["p"] == "DEF" else f" ({S.P[i]['p']})"
    body = [tr([S.n(t), S.pn(i) + pos(i), w0 + 1, td(de(v), "g")]) for v, i, t, w0, _ in rows[:5]]
    top1 = max(rows, key=lambda r: r[4][0])
    per = collections.Counter()
    for v, i, t, *_ in rows:
        per[t] += v
    pt = per.most_common(2)
    b = (table(th("Team", "Spieler", "ab Woche", "Punkte"), body) + "\n" +
         f'<p class="after">Pickup mit dem höchsten Einzelscore: {S.pn(top1[1])} ({S.n(top1[2])}), {de(top1[4][0])} Punkte in Woche {top1[4][1] + 1}.</p>\n' +
         src(f"Punkte der gestarteten Spiele seit dem Pickup. Meiste Starterpunkte aus Pickups: {listing(f'{S.n(t)} ({de(v, 0)})' for t, v in pt)}."))
    out = [slide("waiver", "Waiver", "Waiver Wire · Elite", "Rares Ist Bares", b)]

    # gedroppte Spieler: echter Verlust gegen den schwächsten verdrängbaren Starter
    slots = {"QB": ("QB",), "RB": ("RB", "WR", "TE"), "WR": ("RB", "WR", "TE"), "TE": ("TE", "RB", "WR"), "K": ("K",), "DEF": ("DEF",)}
    drops = []
    for t in S.T:
        for w in range(1, WEEKS):
            for i in S.roster(t, w - 1):
                if i in S.roster(t, w) or any(i in S.roster(o, w) for o in S.T if o != t) or S.P[i]["p"] not in slots:
                    continue
                after = sum(S.pw(i, x) for x in range(w, WEEKS))
                loss = 0
                for x in range(w, WEEKS):
                    cand = [S.pw(j, x) for j in S.starters(t, x) if S.P[j]["p"] in slots[S.P[i]["p"]]]
                    if cand:
                        loss += max(0, S.pw(i, x) - min(cand))
                drops.append((loss, after, i, t, w))
    drops.sort(reverse=True)
    body = [tr([S.n(t), S.pn(i) + pos(i) + f" in Woche {w + 1} gedroppt", de(a), td(de(l), "b")]) for l, a, i, t, w in drops[:8]]
    note = ""
    gap = max(drops[:8], key=lambda r: r[1] - r[0]) if drops else None
    if gap and gap[1] - gap[0] > 20:
        note = f" {S.pn(gap[2])}: {de(gap[1])} Punkte, aber nur {de(gap[0])} echter Verlust, weil die Starter der {S.n(gap[3])} auf seiner Position stark waren."
    out.append(slide("waiver2", "Waiver", "Waiver Wire · Trash", "Ex Vermisst",
                     table(th("Team", "Aktion", "Punkte danach, gesamt", "Echter Verlust"), body, "mid") + "\n" +
                     src("Echter Verlust: Für jede Woche nach dem Drop zählt nur der Vorsprung des Gedroppten vor dem schwächsten Starter, den er hätte verdrängen können "
                         "(QB: der Quarterback, RB und WR: die eigenen Plätze plus Flex, TE: TE plus Flex)." + note)))
    return out


# ---------- NFL-Daten (Snaps, Verletzungen, Byes, Spielzüge) ----------
class NFL:
    def __init__(self, S, ids):
        self.S = S
        sl, pfr, byname = ids[:3]
        y = S.year
        self.gs = {}
        for i, p in S.P.items():
            g = sl.get(i)
            if not g:
                c = byname.get((nfl.norm(p["n"]), p["p"]), set())
                g = next(iter(c)) if len(c) == 1 else None
            if g:
                self.gs[i] = g
        to_pfr = collections.defaultdict(str)
        for k, g in pfr.items():
            to_pfr[g] = to_pfr[g] or k
        self.snap, self.team, played = {}, collections.defaultdict(dict), collections.defaultdict(set)
        for r in nfl.rows(nfl.fetch("snaps", y)):
            if r["game_type"] != "REG":
                continue
            w = int(r["week"]) - 1
            played[w].add(r["team"])
            self.snap[r["pfr_player_id"], w] = (int(nfl.num(r["offense_snaps"])), nfl.num(r["offense_pct"]))
            self.team[r["pfr_player_id"]][w] = r["team"]
        self.played = played
        self.pfr = {i: to_pfr.get(g) for i, g in self.gs.items()}
        self.inj = {}
        for r in nfl.rows(nfl.fetch("injuries", y)):
            if r["game_type"] == "REG" and r["report_status"]:
                self.inj[r["gsis_id"], int(r["week"]) - 1] = r["report_status"]
        self.ids = ids

    def nflteam(self, i, w):
        k = self.pfr.get(i)
        if self.S.P[i]["p"] == "DEF":
            return i
        if not k or not self.team.get(k):
            return None
        tw = self.team[k]
        before = [x for x in tw if x <= w]
        return tw[max(before)] if before else tw[min(tw)]

    def bye(self, i, w):
        t = self.nflteam(i, w)
        return bool(t) and t not in self.played[w] and bool(self.played[w])

    def injury(self, i, w):
        return self.inj.get((self.gs.get(i), w))

    def snaps(self, i, w):
        k = self.pfr.get(i)
        if not k or self.nflteam(i, w) is None:
            return None, None, None
        if self.bye(i, w):
            return 0, 0, None
        if (k, w) not in self.snap:
            if self.nflteam(i, w) in self.played[w]:
                return 0, 0, None
            return None, None, None
        n, share = self.snap[k, w]
        other = [v[1] for (kk, ww), v in self.snap.items() if kk == k and ww != w and v[0] > 0]
        return n, share, statistics.median(other) if other else None

    def timeline(self):
        """Fantasy-Punkte jedes Starters pro Spielzug, mit echter Uhrzeit. Rest (z. B. zugelassene Punkte) zum Spielende."""
        S, y = self.S, self.S.year
        start, kick, defs = collections.defaultdict(dict), collections.defaultdict(dict), collections.defaultdict(dict)
        abbr = {"LAR": "LA", "JAC": "JAX", "WSH": "WAS"}
        for w in range(WEEKS):
            for t in S.T:
                for i in S.starters(t, w):
                    if S.P[i]["p"] == "DEF":
                        defs[w][abbr.get(i, i)] = (t, i)
                    elif i in self.gs:
                        start[w][self.gs[i]] = (t, i)
        ev = collections.defaultdict(list)
        got = collections.defaultdict(float)
        ends, game_of = {}, {}
        num = nfl.num
        for r in nfl.rows(nfl.fetch("pbp", y)):
            if r["season_type"] != "REG" or int(r["week"]) > WEEKS or not r["time_of_day"]:
                continue
            w = int(r["week"]) - 1
            tm = datetime.datetime.fromisoformat(r["time_of_day"].replace("Z", "+00:00"))
            g = r["game_id"]
            ends[g] = max(ends.get(g, tm), tm)
            base = dict(time=tm, q=r["qtr"], clock=(r["time"][1:] if r["time"][:1] == "0" else r["time"]) or "0:00", fix=False)
            two = r["two_point_conv_result"] == "success"

            def add(pid, pts, k):
                if pid in start[w] and pts:
                    t, i = start[w][pid]
                    ev[w].append(dict(base, t=t, i=i, pts=round(pts, 2), k=k))
                    got[w, i] += pts
                    game_of[w, i] = g
            if num(r["two_point_attempt"]):
                if two:
                    for c, k in (("rusher_player_id", "2pt"), ("receiver_player_id", "2pt"), ("passer_player_id", "2pt")):
                        add(r[c], 2, k)
            else:
                add(r["passer_player_id"], num(r["passing_yards"]) * 0.04 + 4 * num(r["pass_touchdown"]) - 2 * num(r["interception"]), "pass")
                add(r["rusher_player_id"], num(r["rushing_yards"]) * 0.1 + 6 * num(r["rush_touchdown"]), "run")
                add(r["receiver_player_id"], 0.5 * num(r["complete_pass"]) + num(r["receiving_yards"]) * 0.1 + 6 * num(r["pass_touchdown"]), "catch")
                if num(r["fumble_lost"]):
                    add(r["fumbled_1_player_id"], -3, "run" if r["fumbled_1_player_id"] == r["rusher_player_id"] else "catch" if r["fumbled_1_player_id"] == r["receiver_player_id"] else "pass")
                if r["field_goal_result"] == "made":
                    d_ = num(r["kick_distance"])
                    add(r["kicker_player_id"], 5 if d_ >= 50 else 4 if d_ >= 40 else 3, "fg")
                if r["extra_point_result"] == "good":
                    add(r["kicker_player_id"], 1, "pat")
            dt = defs[w].get(r["defteam"])
            if dt:
                p = num(r["sack"]) + 2 * num(r["interception"]) + 2 * (num(r["fumble_lost"]) and r["fumble_recovery_1_team"] == r["defteam"]) + 2 * num(r["safety"])
                if r["td_team"] == r["defteam"]:
                    p += 6
                if p:
                    t, i = dt
                    ev[w].append(dict(base, t=t, i=i, pts=p, k="def"))
                    got[w, i] += p
                game_of[w, dt[1]] = g
            for side in (r["home_team"], r["away_team"]):
                if side in defs[w]:
                    game_of[w, defs[w][side][1]] = g
        # Rest zum Spielende
        for w in range(WEEKS):
            for t in S.T:
                for i in S.starters(t, w):
                    rest = S.pw(i, w) - got[w, i]
                    g = game_of.get((w, i))
                    if abs(rest) > 0.01 and g:
                        ev[w].append(dict(time=ends[g], q="4", clock="0:00", fix=True, t=t, i=i, pts=round(rest, 2), k="def" if S.P[i]["p"] == "DEF" else "fg"))
        return ev


class NoNFL:
    """Ersatz ohne Snaps und Verletzungsberichte (für die Folien, die nur stats.py-Werte brauchen)."""
    bye = lambda self, i, w: False
    injury = lambda self, i, w: None
    snaps = lambda self, i, w: (None, None, None)


def refresh_current(d):
    """2026: Folien sind von Hand getextet. Nur die Zahlen aus stats.py werden angeglichen."""
    d.setdefault("season", "2026")
    new = {s["id"]: s for s in players(Season(d), NoNFL())}
    for k, s in enumerate(d["slides"]):
        if s["id"] in ("drops", "zahlen", "goalline3"):
            d["slides"][k] = dict(s, b=new[s["id"]]["b"])
        elif s["id"] == "goalline2":  # Tabelle neu, Beispielkarten bleiben
            table_new = re.search(r"<table.*?</table>", new["goalline2"]["b"], re.S).group(0)
            d["slides"][k] = dict(s, b=re.sub(r"<table.*?</table>", lambda m: table_new, s["b"], count=1, flags=re.S))
    del d["season"]


def main():
    ids = nfl.id_tables()
    want = set(sys.argv[1:])
    for path in [ROOT / "data.json"] + sorted(ROOT.glob("data-*.json")):
        d = json.loads(path.read_text(encoding="utf-8"))
        year = d.get("season", "2026")
        if want and year not in want:
            continue
        if path.name == "data.json":
            refresh_current(d)
            msg = f"{year}: Drops, Spieler-Statistiken und Kurz vor dem Ziel 2 und 3 angeglichen."
        else:
            S = Season(d)
            X = NFL(S, ids)
            out, _ = teampos(S)
            out += draft(S)
            lp_slides, lp = lastplays(S, X)
            g = luck(S, X)
            k = next(n for n, s in enumerate(g) if s["id"] == "fumble") + 1
            out += g[:k] + lp_slides + g[k:]
            out += schedule(S) + series(S) + players(S, X) + waiver(S)
            d["slides"], d["lp"] = out, lp
            msg = f"{year}: {len(out)} Folien, {len(lp)} Duelle mit dem letzten Spielzug gedreht."
        text = json.dumps(d, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
        path.write_text(text, encoding="utf-8")
        print(msg)


if __name__ == "__main__":
    main()
