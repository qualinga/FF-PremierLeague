#!/usr/bin/env python3
"""Einmalig: holt abgeschlossene Vorjahre nach src/data-JAHR.json.
Aufruf: SLEEPER_LEAGUE_ID=<aktuelle Liga> python3 history.py"""
import json, os, sys
import update as u


def main():
    lid = os.environ.get("SLEEPER_LEAGUE_ID", "").strip() or sys.exit("SLEEPER_LEAGUE_ID fehlt.")
    now = json.loads(u.FILE.read_text(encoding="utf-8"))
    current = {r["owner_id"]: r["roster_id"] - 1 for r in u.get(f"league/{lid}/rosters")}
    meta = u.get("players/nfl")
    lid = u.get(f"league/{lid}")["previous_league_id"]
    while lid and lid != "0":
        league = u.get(f"league/{lid}")
        users = {x["user_id"]: x for x in u.get(f"league/{lid}/users")}
        team, names = {}, list(now["names"])
        for r in u.get(f"league/{lid}/rosters"):
            i = current[r["owner_id"]]
            team[r["roster_id"]] = i
            # nur Teamnamen, nie Benutzernamen
            names[i] = (users.get(r["owner_id"], {}).get("metadata") or {}).get("team_name") or names[i]
        base = {"players": {}, "pk": {}, "names": names, "logos": now["logos"], "mk": now["mk"]}
        data = u.compute(lid, league, u.LAST_WEEK, base, meta, team)
        for p in data["players"].values():
            p["t"] = ""  # Sleeper kennt nur das heutige NFL-Team
        data.update(season=league["season"], awards=[], slides=[], ts=None, sp=None)
        u.save(u.FILE.parent / f"data-{league['season']}.json", {}, data, f"{league['season']} gespeichert.")
        lid = league.get("previous_league_id")


if __name__ == "__main__":
    main()
