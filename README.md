# Premier League

App der Fantasy-Liga, Saisons 2024 bis 2026. Projektstand und offene Punkte: [STATUS.md](STATUS.md). Live: https://qualinga.github.io/FF-PremierLeague/

## Aufbau

| Ordner / Datei | Inhalt | Selbst ändern? |
|---|---|---|
| `src/template.html` | Design und Funktionen | ja |
| `src/info.js` | Infotexte | ja |
| `src/data.json` | Saison 2026, Awards, Teamlogos | nur gezielt |
| `src/data-JAHR.json` | Vorjahre (aus `history.py`) | nein |
| `src/teams.json` | Coach und Motto je Team | ja |
| `src/hall.json` | Hall of Fame | ja |
| `update.py`, `history.py` | Daten von Sleeper holen | selten |
| `stats.py` | Spielzug-Werte aller Saisons (Red Zone, Stopps, Drops, Drives) von nflverse | nach jedem Update |
| `slides.py` | Auswertungen (Folien) 2024/2025, gleicht 2026-Zahlen an | nach `stats.py` |
| `awards.py` | Awards nach festen Regeln, läuft beim Bauen mit | selten |
| `src/favs.json` | Lieblings-Awards je Saison | ja |
| `tools/awardsdata.py` | Verletzungen und Bye Weeks nach `src/awardsdata.json` | selten |
| `tools/alt/` | alte Spielzug-Skripte, ersetzt durch `stats.py` | nein |
| `src/fonts.css` | eingebettete Schriften | nein |
| `assets/` | Original-Logo | ja |
| `docs/` | fertige App, wird veröffentlicht | nur Icons und manifest.json |
| `build.py` | baut eine Seite je Saison in `docs/` | selten |

Die HTML-Dateien in `docs/` nie direkt bearbeiten, sie werden beim Bauen überschrieben.

## Ablauf

1. In `src/` ändern.
2. `python3 build.py`
3. `docs/index.html` im Browser öffnen und prüfen.
4. Bei GitHub hochladen (Commit + Push).

## Andere Plattformen

`docs/` ist eine reine statische Website und läuft bei jedem Webhoster (z. B. Netlify, Vercel, Cloudflare Pages).

## Automatische Updates

`update.py` holt die Daten von Sleeper, der Ablauf `.github/workflows/update.yml` startet es dienstags und donnerstags.
Die Liga-ID steht nicht im Code, sondern bei GitHub unter Settings → Secrets and variables → Actions als `SLEEPER_LEAGUE_ID`.

Noch nicht automatisch: Folientexte 2026, `stats.py` und `slides.py` (von Hand nach einem Update: `python3 stats.py`, `python3 slides.py`, `python3 build.py`) und der Wechsel auf eine neue Saison.

Nach einem automatischen Update zuerst in GitHub Desktop "Fetch origin" und "Pull", dann erst selbst ändern.
