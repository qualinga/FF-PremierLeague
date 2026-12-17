# Projektstand (17.12.2026)

Zuerst lesen. Ergänzt README.md. Dieses Repository ist öffentlich: keine Liga-ID, keine Benutzernamen, keine Nachnamen. Vornamen oder Spitznamen der Coaches sind erlaubt (Betreiber, 17.12.).

## Was die App kann
- Drei Jahre: docs/index.html (2026), docs/2025.html, docs/2024.html. Umschalter groß auf der Startseite und klein oben auf jeder Seite (außer Historie und Mehr); man bleibt im selben Reiter. Gleiche Vorlage für alle.
- Teamnamen: jede Saison zeigt den Namen, der damals galt, mit dem Coach der Saison in Klammern, z. B. „Carlsbad Cougars (Schawa)“ (Wunsch Betreiber 17.12.). build.py setzt das aus teams.json ein, auch in Folien- und Award-Texten. In der App übernimmt withCoach() eine eigene Coach-Änderung sofort. D.then = Namen ohne Coach (Teamseite h1, WhatsApp-Text). Startkacheln haben feste Zeilen: Name (Platz für zwei Zeilen), Coach, Bilanz, Playoffs, jede Angabe in eigener Zeile, damit alles in jeder Kachel auf gleicher Höhe steht. Ewige Tabelle und Hall of Fame: heutiger Name mit heutigem Coach (nowName), Jahreszeilen der Hall of Fame: damaliger Name mit damaligem Coach. Hall of Fame zeigt weiter „heute: …“.
- Menü (seit UX-Check 17.12.): fünf Knöpfe unten: Start, Mein Team, Spiele, Awards (alle Jahre, Reiter Favoriten), Mehr. Unter „Mehr“ (V.more, Liste MORE): Duell, Spieler, Playoffs, Utopia, Statistik, Historie (Hall of Fame, Ewige Tabelle mit Jahreswahl) und „Start-Tour ansehen“. Neue Rubriken in tabs oder MORE eintragen. Zurück-Pfeil nur auf Unterseiten, nicht auf den fünf Hauptreitern. Jede Seite hat genau eine h1 (render macht die erste h2 zur h1.pt).
- Startseite (17.12.): kompakter Kopf (kleines Logo, Saison, Jahres-Umschalter). Mit gewähltem Team die Karte „Dein Team“ (myCard: Platz, Bilanz, Punkte, letztes Spiel inkl. Playoffs, nächstes Playoff-Spiel). Playoff-Kasten oben, zeigt die früheste noch offene Runde. Danach Teamkacheln, Suche. „Mein Team“ ohne gewähltes Team zeigt die Auswahl „Welches Team bist du?“ (pick).
- Spiele und Utopia öffnen die neueste Woche; das eigene Spiel steht oben, gold umrandet (match.mine). Awards haben die Plakette Elite/Trash (nicht nur Farbe). Duell-Diagramm: zweites Team türkis (#5BC8E0). Statistik > Ranglisten: oben „Deine Stärken/Schwächen“ (strong), Gruppen einklappbar (grp, erste offen). Team-Einstellungen stehen am Ende der Teamseite.
- Mein Team (17.12.): myT = gespeichertes Team (localStorage pl26me, je Gerät und Browser, gilt für alle Jahre), me = gerade angezeigtes Team. Erste Wahl speichert (Kachel oder Auswahl pick), weitere Kacheln zeigen das Team nur an; die Teamseite sagt dann „Du schaust dir … an“ mit „Zu meinem Team“ und „Als mein Team speichern“. Menü „Mein Team“ springt immer zu myT. „Team wechseln“ in der Karte „Dein Team“ öffnet pick (setMine).
- Startseite: Abschnitte Dein Team, Playoffs, Tabelle JAHR, Utopia (je mit Überschrift).
- Suche (17.12.): runde Lupe unten rechts auf jeder Seite (#fab, openFind), Vollbild-Suchfenster mit Awards, Ranglisten, Auswertungen, Teams und Spielern (hits). Kein eigenes Suchfeld mehr auf Start und Statistik.
- Matchup (18.12., V.match, S.mt): Aufruf über data-mt="Woche,TeamA,TeamB" (Woche ab 0) oder "pINDEX" (Playoff-Spiel aus PO). Zeigt beide Startelfs je Slot (SLOT), Punkte und Schnitt davor (avgTo), Prognose = Summe der Schnitte der Starter aus den Wochen davor, Gewinnchance = Normalverteilung mit der Wochen-Streuung beider Teams (sdT). Playoff-Aufstellungen sind nicht gespeichert: dort Startelf Woche 14 mit Saisonschnitt, so in der App erklärt. Aufrufbar aus Karte „Dein Team“, Playoff-Karten und jedem Spiel in Spiele.
- Spiele (18.12.): Reiter W1–W14 plus „Playoffs“ (S.week='po', zeigt V.playoffs); Standard ist Playoffs, sobald es Playoff-Daten gibt.
- Suche als Panel über dem Menü (#find), Treffer-Farbe je Typ (TYPEC, Teams in Teamfarbe). Endspiel-Sätze FLOETE und OLYMP in template.html. Beispiel-Mottos je Team in MOTTO. iPhone: viewport-fit=cover, Abstände mit env(safe-area-inset-*).
- Erklärtexte (HINT): beim ersten Besuch eines Reiters mit „Verstanden, ausblenden“ (localStorage pl-hint-REITER), danach ⓘ-Knopf neben der Überschrift.
- Lesbarkeit (17.12.): kleinste Schrift 11–12 px, Menü 11 px, Tippflächen mind. 44 px, Kontrast WCAG AA (axe ohne Befund in allen Reitern aller Jahre), Fokusrahmen für Tastatur.
- Award-Details (V.kz, 17.12.): Award antippen, dann "Details" öffnet die Kennzahl-Seite: Award-Gewinner, Umschalter Teams / Gegen wen bzw. Von wem / Spieler, Team antippen zeigt die Einzelfälle, darunter Gegenstück und Verwandt. Begriffe: Team = eines der 10 Fantasy-Teams, Spieler = echter NFL-Spieler. Reihenfolge immer Team, dann von wem, dann Spieler. Ausnahme ohne Katalog: Buzzer-Beater 2026 (kein Feld lp).
- Sneaky Pete (seit 17.12. Team-Award): das Team, dessen Starter am häufigsten einen Touchdown geklaut haben, nachdem ein Starter eines anderen Teams in den letzten 5 Yards gestoppt wurde (ts.steal, je Drive einmal). Details zeigen, von welchem Team, ob im direkten Duell und welcher Spieler. Gegenstück: Snitched (Das Sneak-Opfer), seit 17.12. genaues Spiegelbild (ts.robbed: Schütze war Starter eines anderen Teams). Die breite Variante (Touchdown nach Stopp von irgendwem außerhalb der eigenen Startelf, ts.sneak) ist der Trash-Award „Doorman“ (intern Der Türöffner, Name vorläufig).
- Teamseite: Kacheln mit Platzierung, Team-Einstellungen (Farbe, Coach, Motto). Coach und Motto gelten je Saison: lokal unter pl-team-JAHR, für alle über src/teams.json {"JAHR":{"Teamnr":{"coach","motto"}}}. Teams schicken neue Namen per Knopf, der Betreiber trägt sie ein.
- Hall of Fame zeigt den Coach des jeweiligen Jahres (aus teams.json).
- Spielerliste mit Fantasy-Team, Logo und Teamfarbe als Streifen (Kader Woche 14), zwei Zeilen je Spieler, Filter „Mein Team“. Free Agents gleich gebaut, graue Farbe und FA-Plakette.
- Start-Tour (intro) erklärt jede Rubrik, nur beim allerersten Besuch (solange pl-seen-v fehlt). Danach zeigt die App nur noch Updates (NEWS, neue Daten). Wieder aufrufbar über „Start-Tour ansehen“ unter Mehr und unten auf Start.
- Update-Hinweis: Neue Funktionen stehen in NEWS (template.html, neuester Eintrag oben, eindeutiger Schlüssel). Neue Daten erkennt die App an ALL.updated (Datum der aktuellen Saison). Gesehenes merkt sie unter pl-seen-v und pl-seen-d. Mit Tour: Kasten „Neu seit deinem letzten Besuch“ oben in der Tour, ohne Tour: eigenes Fenster.
- Detailseiten (17.12.): Name, Erklärung und Satz mit Wert je Kennzahl zentral in kennzahlen.py (TEXT, COLS), einfache Sprache. Spalten, die in allen Einzelfällen gleich sind, blendet die App aus. Einzelfall-Karten: gleiches Raster in jeder Karte. Drives-Einzelfälle zeigen Viertel und immer den Schützen (Name aus nflverse, auch wenn er nie Starter war).
- Ranglisten Bester/Schwächster Einzelstarter zeigen Spieler und Woche, Beste/Schwächste Woche und Höchste Niederlage Woche und Gegner (5. Feld note in R(), info.js).

## Daten
- Eine Quelle je Statistik (17.12.): Touchdowns nach Sleeper (tm), Fumbles und verlorene Fumbles nach den Spielzügen (ts). stats.one_source() gleicht beides an, build.py ruft es beim Bauen auf. Gibt es eine Rangliste auch als Kennzahl (gleiche Werte), führt jeder Knopf auf die Detailseite (kzFor in template.html); Kennzahlen ohne Rangliste stehen unten in Ranglisten. Bauen ist deterministisch (feste Reihenfolge bei Gleichstand).
- Positionen (17.12.): Kennzahlen posavg_QB … posavg_DEF = Punkte pro Start (Flex macht Gesamtpunkte ungleich). Steht im Award-Text der Positions-Awards, in der Spalte „Ø je Start“ der Spielertabellen, als Ranglisten-Gruppe „Punkte pro Start“ und auf der Teamseite (Positionen im Ligavergleich). sum() in awards.py/kennzahlen.py nutzt math.fsum, damit jede Python-Version gleich rechnet.
- update.py: aktuelle Saison nach src/data.json (Umgebungsvariable SLEEPER_LEAGUE_ID).
- history.py: Vorjahre nach src/data-2024.json und data-2025.json.
- build.py: baut alle Seiten, rechnet die Ewige Tabelle, setzt teams.json und hall.json ein.
- awards.py: rechnet beim Bauen alle Awards je Saison nach festen Regeln (Regeln oben in der Datei, Erklärtexte in info.js). Gleichstand = alle bekommen den Award. Fehlen Daten, entfällt der Award (Ausnahme: Buzzer-Beater 2026 bleibt der gespeicherte, weil data.json kein Feld lp hat). `python3 awards.py` zeigt Abweichungen zu den gespeicherten Awards.
- src/awardsdata.json: Verletzungen (Out/Doubtful) und Bye Weeks je Saison von nflverse, erzeugt mit tools/awardsdata.py.
- src/favs.json: Lieblings-Awards je Saison (Award-Titel wie in info.js, z. B. "Der Platzhirsch"). Seit 17.12. 26 Favoriten des Betreibers, gleiche Liste für alle drei Jahre.
- Teamnummer 0-9 ist in allen Jahren dasselbe Team (Zuordnung über Sleeper-Besitzer). Namen je Jahr, Logos und Farben gleich.
- stats.py: Spielzug-Werte für alle drei Saisons nach denselben Regeln (nflverse Play-by-Play, Drops von Pro Football Reference): ts (Teamwerte inkl. Drives drv/stopnotd/tdsame/tdother/sneak/sneakopp/drv1/stopnotd1), sp (Stopps), pk fum/stop/catch/drops/sneak (sneak: Starter holt den TD, nachdem ein Starter eines anderen Teams in den letzten 5 Yards gestoppt wurde, je Drive einmal; Award Sneaky Pete), nb (Karten in Notable Stats). Läuft ohne Liga-ID, lädt die Dateien in einen Temp-Ordner. Nach update.py erneut laufen lassen. Schreibt zusätzlich src/events-JAHR.json (Einzelfälle: Drops, Fumbles, Interceptions, Field Goals, Red Zone, Endzone, Stopps mit Art run/pass, Drives, Sacks, Defense-INT, Defense-TD; ply = Summen je Spieler und Team: Targets, Catches, WR-Yards, RB-Yards, Rush-TD, Completions, Versuche) als Belege für kennzahlen.py; nicht in den App-Seiten.
- kennzahlen.py: Kennzahlen-Katalog. build.py rechnet ihn beim Bauen und legt ihn als D.kz in jede Seite. Jede Statistik genau einmal: Wert je Team, Belege (Einzelfälle mit Woche, Gegner, Spieler; Teams als Nummer, Spaltentyp ct), Gegenstück (pair), Verwandt (rel, auch "folie:ID"), zugehörige Awards (aw), Umschalter (views: Gegen wen / Von wem / Spieler), Spalte für direktes Duell (duel). Spielerwerte zählen für das Team, in dessen Startelf der Spieler in der Woche stand (Team zuerst). `python3 kennzahlen.py` = Gegenprobe: der Katalog vergibt dieselben Awards wie awards.py. Plan: Claude Doc "Plan: Statistik-Datenbank mit Detailansichten" (Etappen 0-5, erledigt: 0, 1, 2).
- slides.py: baut alle 50 Auswertungen (Folien) für 2024 und 2025 aus Liga-Daten und nflverse (Snaps, Verletzungsberichte, Uhrzeit je Spielzug) plus Feld lp (Duelle, die der letzte Punkte-Spielzug drehte). 2026: Folien bleiben handgetextet, nur Drops, Spieler-Statistiken und Kurz vor dem Ziel 2/3 werden an stats.py angeglichen. Reihenfolge: stats.py, slides.py, build.py.
- Fest aus 2026 (nicht automatisch): die übrigen Folientexte 2026.
- Alte Berechnungen (nur noch Nachschlagen): tools/alt/.
- Automatik: Workflow 'Daten aktualisieren' läuft Di+Do 14:23 UTC, Secret SLEEPER_LEAGUE_ID gesetzt, erster manueller Lauf am 17.12. grün (keine Änderungen).

## Wünsche und Regeln
- Keine Doppelungen: jede Statistik gibt es genau einmal, alle Knöpfe führen dorthin. Ein Name je Statistik (Award-Spitzname).
- Einheitliches Layout, jede Tabelle einzeln prüfen (auch 320 px breit). Teamkacheln mittig, Bilanz auf gleicher Höhe.
- Kurze, freche Texte auf Deutsch. Antippen zeigt kurz eine Rückmeldung, ohne spürbare Wartezeit.
- Grün und Orange nur für gut und schlecht.
- Design: Navy #04263A, Karten #0E3550, Gold #D2A346, Weinrot #672436 (sparsam, nie als Text auf Navy), Creme #F2F0E4; Schriften Anton und Inter.
- Jede neue Rubrik auch in die Start-Tour und bei Bedarf in die Hinweise (HINT) aufnehmen.
- Jede sichtbare Neuerung als Eintrag in NEWS (template.html) mit neuem Schlüssel, sonst sieht niemand den Update-Hinweis.

## Arbeitsweise
- Diese Datei ist der einzige Ort für den Projektstand. Nach jeder Änderung "Was die App kann", "Offen" und "Bekannt" nachziehen.
- Nur src/ ändern, dann python3 build.py. Versionsstempel "Stand TT.MM., HH:MM" in template.html hochsetzen.
- Alle drei Seiten testen (Browser-Konsole ohne Fehler, kein "NaN"/"undefined").
- Der Betreiber committet und pusht selbst mit GitHub Desktop. Vorher "Fetch origin".

## Offen
1. Folientexte 2024/2025 sind aus Textbausteinen, schlichter als 2026. Bei Bedarf einzelne Folien von Hand nachschärfen.
2. Award-Favoriten: vorläufig die Liste des Betreibers. Stimmt die Liga anders ab, src/favs.json anpassen.
3. Hall of Fame: NFL-Fantasy-Jahre bis 2023 ergänzen (hall.json). Sleeper beginnt 2024, NFL.com hat keine Fantasy-Ligen mehr. Der Commissioner (Wild Hogs) prüft den ESPN-Import; danach ESPN-Schnittstelle (Liga-ID plus Cookies espn_s2 und SWID, nur lokal) oder Daten von Hand. Coach-Namen der alten Jahre dann in teams.json.
4. Vor September 2027: neue Saison und weniger als 14 Wochen (feste 14 und 126 in der Vorlage).
5. Playoffs sind nirgends ausgewertet ausser in der Hall of Fame.

## Bekannt
- 2024: Jeanty From The Block hat 1 Punkt mehr als in Sleepers eigener Tabelle.
- 2024/2025: Teams ohne Teamnamen bei Sleeper tragen den heutigen Namen. Vorjahre zeigen kein NFL-Team beim Spieler.
- Awards: Waiver-Zauberer und Reue-Drop werden aus den Kadern je Woche abgeleitet (Sleeper-Transaktionen sind nicht gespeichert); Tausche werden nur grob erkannt.
- Awards 2026: Bye-Week-Blindflug entfällt, laut Daten stand kein Starter mit Bye in der Startelf (alter Wert war falsch). Geisterfahrer gibt es 2024/2025 nicht (kein Starter mit Out).
- 2026 neu gerechnet (17.12.): Drops je Team 1-2 höher als vorher (Pro Football Reference hat nachgezählt), Drive-Zahlen weichen um 1-3 ab, dazu kleine Abweichungen bei Fumbles (Pasi Falcons), Touchdowns (Chaos Crew), Red-Zone-TD (Greece Saints), WR-Yards.
- Folien "Der letzte Spielzug" und "Spät gedreht": Fantasy-Punkte pro Spielzug sind nachgerechnet (Half-PPR, Fumble verloren −3). Kicker- und Defense-Punkte ohne eigenen Spielzug zählen zum Spielende; solche Fälle gelten nie als Wendepunkt.
- Die Stats-Adresse von Sleeper (/v1/stats/nfl/...) steht nicht in der offiziellen Doku.
- Playoffs (17.12.): playoffs.py holt Turnierbaum und Punkte der Playoff-Wochen aller Sleeper-Saisons nach src/playoffs.json (läuft im Workflow nach update.py). build.py hängt D.po (Saison) und ALL.po (alle) an. Anzeige: V.playoffs, Kasten auf der Startseite, Team > Spiele, Historie (Finale + Flöten-Bowl, Links auf JAHR.html#tN).
- Spielerseite (17.12.): spielerwochen.py (nflverse pbp + Snap Counts, Yards/Catches/Targets von Sleeper) schreibt src/pw-JAHR.json, build.py hängt D.pw an. Reihenfolge: stats.py → spielerwochen.py → slides.py → build.py.
- Grundlogik Statistik (18.12.): jede Rangliste = alle 10 Teams, Team antippen = Spieler dahinter (Summe je Spieler) bzw. bei seltenen Ereignissen eine Zeile je Fall (Woche, Gegner, Spieler). Alle Ranglisten außer „Platz und Bilanz“ haben dafür eine Kennzahl (kennzahlen.py, per_player); Summen = Teamwerte aus stats.py (geprüft). Einzelfälle bis 5 Spalten als kompakte Tabelle (kzTable, Klasse kzt, Teams als Logo); passt sie nicht in 320 px, wird sie zur Karte (cards). „Deine Stärken/Schwächen“ zeigen Wert und Platz.
- Was wäre wenn (18.12., V.wasw, unter Mehr und auf der Playoff-Seite): Spiele der Regular Season umdrehen (S.flip, flipKey), wifSim rechnet Bilanz neu (Gleichstand: Punkte) und spielt die Playoffs mit den echten Punkten der Playoff-Wochen (D.po.pts) nach: Platz 1+2 Freilos, Runde 1 4–5 und 3–6, Halbfinale 1 gegen Sieger 4–5, 2 gegen Sieger 3–6, Finale; Flöten-Bowl 7–10 und 8–9, Verlierer ins Flöten-Finale, dessen Verlierer = Goldene Flöte. Ohne Umdrehen ergibt die Simulation 2024 und 2025 genau die echten Sieger.
