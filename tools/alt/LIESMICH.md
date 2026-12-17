# Alte Spielzug-Skripte (nur Vorlage)

Ersetzt durch `stats.py` im Projektordner (rechnet alle Saisons nach denselben Regeln). Diese Dateien nur noch zum Nachschlagen.

So wurden 2026 Red Zone, Endzone, Stopps und Spieler-Ranglisten berechnet. Nicht direkt lauffähig:
sie erwarten lokale Dateien unter /tmp/nfl/ und feste Pfade. Für alle Jahre neu aufbauen.

| Datei | Zweck |
|---|---|
| sim.py | Zuordnung Sleeper-ID zu NFL-ID, Grundlage für stops.py und prank.py |
| pbp.py | Red Zone, Endzone, Targets, Stopps je Team |
| teamstats.py | src/data.json Feld "ts" |
| stops.py | src/data.json Feld "sp" |
| prank.py | src/data.json Feld "pk" (fum, stop, catch) |

Eingaben (Herkunft vermutlich, vor Nutzung prüfen):
- pbp.csv.gz: nflverse Play-by-Play der Saison
- ids.csv: nflverse players.csv
- ff.csv: DynastyProcess-Spieler-ID-Tabelle (hat sleeper_id und gsis_id)
- players.json: Sleeper /v1/players/nfl, m1..m14.json: Liga-Matchups je Woche, stats.json: Sleeper-Wochenwerte

Von Hand eingetragen: Drops (Pro Football Reference).
Für "in letzter Minute entschieden" gibt es kein Skript mehr, nur die fertigen Ergebnisse in data.json (Folien lastplay, spaet).
