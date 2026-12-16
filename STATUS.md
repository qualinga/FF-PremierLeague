# Projektstand (16.12.2026)

Zuerst lesen. Ergänzt README.md. Dieses Repository ist öffentlich: keine Liga-ID, keine Benutzernamen, keine echten Namen eintragen.

## Was die App kann
- Drei Jahre: docs/index.html (2026), docs/2025.html, docs/2024.html, Umschalter auf der Startseite. Gleiche Vorlage für alle.
- Menü: Start, Team, Duell, Spiele, Spieler, Awards (nur 2026), Utopia, Statistik, Historie (Hall of Fame, Ewige Tabelle mit Jahreswahl).
- Teamseite: Kacheln mit Platzierung, Team-Einstellungen (Farbe, Coach, Motto; nur lokal, für alle über src/teams.json).
- Spielerliste mit Fantasy-Team, Logo und Teamfarbe (Kader Woche 14).
- Start-Tour (intro) erklärt jede Rubrik. Beim Jahreswechsel (#y) wird sie übersprungen.

## Daten
- update.py: aktuelle Saison nach src/data.json (Umgebungsvariable SLEEPER_LEAGUE_ID).
- history.py: Vorjahre nach src/data-2024.json und data-2025.json.
- build.py: baut alle Seiten, rechnet die Ewige Tabelle, setzt teams.json und hall.json ein.
- Teamnummer 0-9 ist in allen Jahren dasselbe Team (Zuordnung über Sleeper-Besitzer). Namen je Jahr, Logos und Farben gleich.
- Fest aus 2026 (nicht automatisch): Awards, Folientexte, ts (Spielzug-Teamwerte), sp (Stopps), pk ausser "pts", sechs Karten in notable(), Drive-Zahlen im STATS-Block der Vorlage. Vorjahre haben diese Werte nicht (PAST in template.html).
- Alte Berechnungen als Vorlage: tools/alt/.

## Wünsche und Regeln
- Keine Doppelungen: jede Statistik gibt es genau einmal, alle Knöpfe führen dorthin. Ein Name je Statistik (Award-Spitzname).
- Einheitliches Layout, jede Tabelle einzeln prüfen (auch 320 px breit). Teamkacheln mittig, Bilanz auf gleicher Höhe.
- Kurze, freche Texte auf Deutsch. Antippen zeigt kurz eine Rückmeldung, ohne spürbare Wartezeit.
- Grün und Orange nur für gut und schlecht.
- Design: Navy #04263A, Karten #0E3550, Gold #D2A346, Weinrot #672436 (sparsam, nie als Text auf Navy), Creme #F2F0E4; Schriften Anton und Inter.
- Jede neue Rubrik auch in die Start-Tour und bei Bedarf in die Hinweise (HINT) aufnehmen.

## Arbeitsweise
- Diese Datei ist der einzige Ort für den Projektstand. Nach jeder Änderung "Was die App kann", "Offen" und "Bekannt" nachziehen.
- Nur src/ ändern, dann python3 build.py. Versionsstempel "Stand TT.MM., HH:MM" in template.html hochsetzen.
- Alle drei Seiten testen (Browser-Konsole ohne Fehler, kein "NaN"/"undefined").
- Der Betreiber committet und pusht selbst mit GitHub Desktop. Vorher "Fetch origin".

## Offen
1. Drops, Red Zone, Stopps, Entscheidungen in letzter Minute für alle Jahre.
2. Awards für alle Jahre nach festen Regeln; Teams stimmen über Favoriten ab; Übersicht zeigt Favoriten, Knopf zu allen.
3. Hall of Fame: NFL-Fantasy-Jahre ergänzen (hall.json). Die alte NFL-Schnittstelle leitet nur noch um; der Betreiber liefert die Meister. ESPN-Import (espn.com/importnfl) ungeprüft.
4. Vor September 2027: neue Saison und weniger als 14 Wochen (feste 14 und 126 in der Vorlage).
5. Automatik: Workflow "Daten aktualisieren" ist noch nie gelaufen (Stand 16.12.). Secret SLEEPER_LEAGUE_ID prüfen, einmal "Run workflow".
6. Playoffs sind nirgends ausgewertet ausser in der Hall of Fame.

## Bekannt
- 2024: Jeanty From The Block hat 1 Punkt mehr als in Sleepers eigener Tabelle.
- 2024/2025: Teams ohne Teamnamen bei Sleeper tragen den heutigen Namen. Vorjahre zeigen kein NFL-Team beim Spieler.
- Die Stats-Adresse von Sleeper (/v1/stats/nfl/...) steht nicht in der offiziellen Doku.
