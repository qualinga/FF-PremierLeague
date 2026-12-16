# Premier League · Saison 2026

Rückblick-App der Fantasy-Liga. Live: https://qualinga.github.io/FF-PremierLeague2026/

## Aufbau

| Ordner / Datei | Inhalt | Selbst ändern? |
|---|---|---|
| `src/template.html` | Design und Funktionen | ja |
| `src/info.js` | Infotexte | ja |
| `src/data.json` | Saisondaten, Awards, Teamlogos | nur gezielt |
| `src/fonts.css` | eingebettete Schriften | nein |
| `assets/` | Original-Logo | ja |
| `docs/` | fertige App, wird veröffentlicht | nur Icons und manifest.json |
| `build.py` | baut `docs/index.html` aus `src/` | selten |

`docs/index.html` nie direkt bearbeiten, sie wird beim Bauen überschrieben.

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

Noch nicht automatisch: Awards, Folientexte, Redzone-/Stopp-Werte und der Wechsel auf eine neue Saison.

Nach einem automatischen Update zuerst in GitHub Desktop "Fetch origin" und "Pull", dann erst selbst ändern.
