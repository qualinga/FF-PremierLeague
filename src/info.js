const star=(x,y,r)=>Array.from({length:10},(_,i)=>{const a=i*Math.PI/5-Math.PI/2,q=i%2?r*.42:r;return (x+q*Math.cos(a)).toFixed(1)+','+(y+q*Math.sin(a)).toFixed(1)}).join(' ');
const LOGO={stars:`<svg viewBox="0 0 100 100" aria-hidden="true"><circle cx="50" cy="50" r="50" fill="#672436"/><circle cx="50" cy="50" r="45" fill="none" stroke="#D2A346" stroke-width="3"/><polygon points="${star(50,45,29)}" fill="#D2A346"/><polygon points="${star(24,70,7)}" fill="#fff"/><polygon points="${star(50,81,7)}" fill="#fff"/><polygon points="${star(76,70,7)}" fill="#fff"/></svg>`,
willi:`<svg viewBox="0 0 100 100" aria-hidden="true"><circle cx="50" cy="50" r="50" fill="#0f3a4a"/><circle cx="50" cy="50" r="45" fill="none" stroke="#D2A346" stroke-width="3"/><path d="M26 80V47a24 24 0 0 1 48 0v33l-8-7-8 7-8-7-8 7-8-7z" fill="#F2F0E4"/><circle cx="41" cy="46" r="5" fill="#04263A"/><circle cx="59" cy="46" r="5" fill="#04263A"/><g transform="rotate(-18 50 62)"><path d="M32 62Q50 45 68 62Q50 79 32 62Z" fill="#9c4a22" stroke="#5c2a12" stroke-width="1.2"/><path d="M42 59h16M43 56.5v5M46.5 56.5v5M50 56.5v5M53.5 56.5v5M57 56.5v5" stroke="#fff" stroke-width="1.3" stroke-linecap="round"/></g></svg>`};
const EXPL={
'The Red Wedding':'Der höchste Sieg der Saison: der größte Vorsprung auf den Gegner in einem Spiel, Woche 1 bis 14. Eingeladen, bewirtet, abgeschlachtet.',
'Statthalter von Minas Morgul':'Die wenigsten Punkte, mit denen ein Team trotzdem gewonnen hat, Woche 1 bis 14. Hässlich, aber es hat gereicht.',
'Jon Snow':'Nach Woche 7 oder später auf Platz 8 oder schlechter, am Ende trotzdem in den Top 6 und in den Playoffs. Totgesagt, zurückgekommen. Erfüllt das kein Team, gibt es den Award in dieser Saison nicht.',
'Arthur Spooner':'Die meisten Wochen als Tabellenletzter, gezählt wird die Tabelle nach jeder Woche 1 bis 14. Wohnt im Keller und beschwert sich trotzdem.',
'Kingslayer':'Wer als Erster in der Saison den Titelverteidiger, also den Meister der Vorsaison, geschlagen hat. Ohne bekannten Vorjahresmeister gibt es den Award nicht.',
'Der Spielmacher':'Meiste Fantasy-Punkte von gestarteten Quarterbacks in Woche 1 bis 14.',
'Der Kilometerfresser':'Meiste Punkte pro gestartetem Running Back. Es zählt der Schnitt, damit niemand gewinnt, nur weil öfter ein Running Back auf Flex steht.',
'Die Fangmaschine':'Meiste Punkte pro gestartetem Wide Receiver. Es zählt der Schnitt, damit niemand gewinnt, nur weil öfter ein Wide Receiver auf Flex steht.',
'Der Turm':'Meiste Punkte pro gestartetem Tight End. Es zählt der Schnitt, auch für Tight Ends auf Flex.',
'Der Punktefuß':'Meiste Punkte von gestarteten Kickern.',
'Die Betonmauer':'Meiste Punkte von gestarteten Defenses.',
'Der Draft King':'Alle 15 gedrafteten Spieler zusammen haben die meisten Saisonpunkte gemacht, egal in welchem Team sie später standen.',
'Der Doppelschlag':'Die Spieler aus Runde 1 und 2 des Drafts haben zusammen die meisten Saisonpunkte geholt.',
'Die Sternstunde':'Das beste Wochenergebnis aller 15 Draft-Picks zusammen.',
'Der Waiver-Zauberer':'Der ertragreichste Pickup: ein Spieler, der erst nach dem Draft vom Waiver Wire geholt wurde. Gezählt werden seine Punkte in der Startelf seit dem Pickup.',
'Der Platzhirsch':'All-Play: Jede Woche wird das Team mit allen neun anderen verglichen, als hätte es gegen jedes gespielt. Das zeigt die Stärke ohne Spielplan-Glück.',
'Die Touchdown-Maschine':'Meiste Touchdowns der Startelf: Lauf-, Fang- und Pass-Touchdowns, ohne Defense.',
'Die Explosion':'Höchste Punktzahl eines Teams in einer einzelnen Woche.',
'Die Welle':'Längste Siegesserie der Regular Season.',
'Kleeblatt-Kapitän':'Das Glückskonto ist der Schnitt aus vier Werten, gemessen in Siegen: Siege gegenüber den erwarteten Siegen, Glückssiege minus Pechniederlagen, knappe Siege minus knappe Niederlagen, und Duelle, die ein einzelner Ausreißer gedreht hat.',
'Der Bye-Profiteur':'Bye-Glück: Ø-Punkte der Stars, die den Gegnern fehlten, minus Ø-Punkte der eigenen fehlenden Stars. Stars sind die drei punktstärksten Spieler eines Teams.',
'Der Nervendompteur':'Bilanz in Duellen, die mit weniger als 10 Punkten entschieden wurden.',
'Der Ein-Mann-Held':'Siege, die verloren gegangen wären, wenn ein bestimmter Spieler nur seinen Saisonschnitt geholt hätte.',
'Der Buzzer-Beater':'Der allerletzte Spielzug mit Punkten in diesem Duell hat den Verlierer zum Sieger gemacht.',
'Die freie Fahrt':'Leichtester Spielplan: Mit diesem Plan hätten die anderen neun Teams im Schnitt die meisten Siege geholt.',
'Die sichere Bank':'Die zehn Spielpläne wurden auf alle 3.628.800 möglichen Arten verteilt. Der Wert zeigt, wie oft das Team dabei unter den besten sechs landet.',
'Der Riesentöter':'Siege gegen ein Team, das in dieser Woche zu den drei punktbesten gehörte.',
'Hot Potato':'Die meisten Fumbles eines einzelnen Spielers in der Startelf, Woche 1 bis 14.',
'Sneaky Pete':'Ein Starter eines anderen Teams wird in den letzten 5 Yards gestoppt, und dann holt sich ein eigener Starter den Touchdown. Den Award bekommt das Team, dem das am häufigsten gelungen ist, je Drive einmal, Woche 1 bis 14.',
'So close, Bro':'Die meisten Stopps eines Spielers: Lauf oder Catch endet in den letzten 5 Yards, ohne Touchdown. Nur Wochen in der Startelf.',
'Return to Sender':'Schlechteste Catch-Quote eines Spielers mit mindestens 30 Anspielen in der Startelf.',
'Fäustlinge':'Anteil gefangener Anspiele aller gestarteten Running Backs, Wide Receiver und Tight Ends zusammen.',
'Die Fanghände':'Wenigste Drops (fallen gelassene, fangbare Pässe) in der Startelf. Quelle: Pro Football Reference.',
'Klebehand-Kommissar':'Wenigste Fumbles (Ball verloren oder fallen gelassen) in der Startelf.',
'Der Eiskalte':'Red Zone sind die letzten 20 Yards vor der Endzone. Die Quote zeigt, wie oft ein Ballkontakt dort zum Touchdown wurde.',
'Der Endzone-Sniper':'Pässe, die bis in die Endzone geworfen wurden, und wie viele davon ein Touchdown wurden.',
'Der Vollstrecker':'Drive = eine Angriffsserie. Gezählt werden Drives, in denen ein Starter in den letzten 5 Yards gestoppt wurde und danach gar kein Touchdown mehr fiel. Wenig ist gut.',
'Der Überflieger':'Größter Ausschlag eines Starters nach oben im Vergleich zu seinem eigenen Schnitt (ohne diese Woche, nur Wochen, in denen er gespielt hat).',
'Die Rakete':'Höchste Punktzahl eines einzelnen gestarteten Spielers in einer Woche.',
'Die Traumehe':'Der Spieler, der für sein Team in der Startelf die meisten Punkte der ganzen Liga geholt hat.',
'Der Fernschütze':'Meiste verwandelte Field Goals. 50+ sind Schüsse aus mindestens 50 Yards.',
'Der Scharfschütze':'Beste Trefferquote bei Field Goals.',
'Der Pick-Dieb':'Meiste Interceptions (abgefangene Pässe) durch die gestartete Defense.',
'Die Quarterback-Jäger':'Meiste Sacks: Die Defense bringt den Quarterback hinter der Linie zu Boden.',
'Die Eisernen':'Wenigste Ausfälle: gezählt wird jede Woche, in der ein Spieler im Kader als Out oder Doubtful gemeldet war.',
'Das Schachgehirn':'Am wenigsten Punkte auf der Bank liegen gelassen, also am nächsten an der bestmöglichen Aufstellung.',
'Das Uhrwerk':'Die Streuung misst, wie stark die Wochenpunkte um den eigenen Schnitt schwanken. Niedrig heißt konstant.',
'Der Ehrenmann':'Wenn verloren wurde, dann knapp: kleinster durchschnittlicher Rückstand in Niederlagen.',
'Der Rohrkrepierer':'Wenigste Punkte von gestarteten Quarterbacks.',
'Die Sackgasse':'Wenigste Punkte pro gestartetem Running Back. Es zählt der Schnitt, auch für Running Backs auf Flex.',
'Die Luftnummer':'Wenigste Punkte pro gestartetem Wide Receiver. Es zählt der Schnitt, auch für Wide Receiver auf Flex.',
'Das Phantom':'Wenigste Punkte pro gestartetem Tight End. Es zählt der Schnitt, auch für Tight Ends auf Flex.',
'Der Wackelfuß':'Wenigste Punkte von gestarteten Kickern.',
'Das Scheunentor':'Wenigste Punkte von gestarteten Defenses.',
'Der Draft Noob':'Die 15 gedrafteten Spieler haben zusammen die wenigsten Saisonpunkte gemacht.',
'Der Fehlzünder':'Die Spieler aus Runde 1 und 2 haben zusammen am wenigsten geholt.',
'Der Stromausfall':'Das schwächste Wochenergebnis aller 15 Draft-Picks zusammen.',
'Der Griff ins Klo':'Reach: ein Pick bis Runde 10, den mindestens fünf später gedraftete Spieler derselben Position überboten haben.',
'Die Handbremse':'Niedrigster Punkteschnitt pro Woche.',
'Der Fußabtreter der Liga':'Höchste Niederlage in einem einzelnen Duell.',
'Der Kellerbesuch':'Niedrigste Punktzahl eines Teams in einer einzelnen Woche.',
'Dauerparker auf dem Pannenstreifen':'Längste Niederlagenserie der Regular Season.',
'Schwarze-Katzen-Beauftragter':'Niedrigstes Glückskonto. Das ist der Schnitt aus vier Werten in Siegen: Spielplan-Glück, Glückssiege und Pechniederlagen, knappe Duelle, Duelle durch einen Ausreißer.',
'Der Bye-Pechvogel':'Niedrigstes Bye-Glück: Den Gegnern fehlten selten Stars, dem eigenen Team dafür öfter.',
'Der Herzschmerz':'Schwächste Bilanz in Duellen mit weniger als 10 Punkten Abstand.',
'Um Haaresbreite':'Niederlagen, die Siege gewesen wären, wenn ein bestimmter Spieler seinen Saisonschnitt geholt hätte.',
'Die Zielscheibe':'So oft hat ein gegnerischer Starter genau gegen dieses Team sein Saisonbestes erzielt (mindestens 15 Punkte).',
'Der Hindernislauf':'Härtester Spielplan: Mit diesem Plan hätten die anderen Teams im Schnitt die wenigsten Siege geholt.',
'Der Außenseiter':'Die zehn Spielpläne wurden auf alle 3.628.800 möglichen Arten verteilt. Nur selten landet das Team dabei unter den besten sechs.',
'Das Kanonenfutter':'Bilanz gegen Teams, die in der jeweiligen Woche zu den drei punktbesten gehörten.',
'Drop It Like It’s Hot':'Meiste Drops (fallen gelassene, fangbare Pässe) in der Startelf. Quelle: Pro Football Reference.',
'Die Butterfinger-Fabrik':'Meiste Fumbles in der Startelf.',
'Der Geschenkeverteiler':'Meiste Interceptions der eigenen Quarterbacks.',
'Das Streufeuer':'Kleinster Anteil der Endzonen-Würfe, die zum Touchdown wurden.',
'Das Sneak-Opfer':'Das Spiegelbild von Littlefinger: Ein eigener Starter wird in den letzten 5 Yards gestoppt, und ein Starter eines anderen Teams holt sich im selben Drive den Touchdown. Den Award bekommt das Team, dem das am häufigsten passiert ist, Woche 1 bis 14.',
'Der Türöffner':'Ein eigener Starter wird in den letzten 5 Yards gestoppt, und den Touchdown macht irgendein anderer: Bank, Free Agent oder Starter eines anderen Teams. Den Award bekommt das Team, dem das am häufigsten passiert ist, Woche 1 bis 14.',
'Knapp vorbei':'Meiste Drives, in denen ein Starter in den letzten 5 Yards gestoppt wurde und danach kein Touchdown mehr fiel.',
'Der Tauchgang':'Größter Absturz eines Starters im Vergleich zu seinem eigenen Schnitt (ohne diese Woche). Zählt nur bei Spielern mit mindestens 12 Punkten im Schnitt.',
'Der Rückwärtsgang':'Niedrigste Punktzahl eines Starters in einer Woche.',
'Die Achterbahn':'Größte Streuung: Die Wochenpunkte schwanken am stärksten um den eigenen Schnitt.',
'Das Lazarett':'Meiste Spieler-Wochen im Kader mit dem Status Out oder Doubtful.',
'Der Albtraum':'Kein gegnerischer Spieler hat gegen ein Team in Summe mehr Punkte gemacht.',
'Bank-Flüsterer':'Meiste Punkte auf der Bank liegen gelassen im Vergleich zur bestmöglichen Aufstellung.',
'Der Reue-Drop':'Der teuerste abgegebene Spieler. Gezählt wird nur, was er mehr gebracht hätte als der schwächste Starter auf seinem Platz.',
'Der Münzwerfer':'Die teuerste einzelne Start-oder-Bank-Entscheidung: größter Punkteabstand in einer Woche zwischen einem Bankspieler und einem gestarteten Spieler derselben Position.',
'Der Geisterfahrer':'Ein Spieler stand in der Startelf, obwohl er vorab als Out gemeldet war.',
'Der Bye-Week-Blindflug':'Spieler standen in der Startelf, obwohl ihr NFL-Team in der Woche spielfrei hatte.'};
/* Warum heißt der Award so? Schlüssel = interner Titel aus awards.py */
const NAMEWHY={
'Der Spielmacher':'Maradona hatte 1986 die „Hand Gottes“. Dein Quarterback hat den Arm dazu, und im Gegensatz zu Maradona ist hier alles regelkonform.',
'Der Kilometerfresser':'Terry Jeffords aus Brooklyn Nine-Nine: Oberarme wie Baumstämme, redet von sich in der dritten Person. Terry läuft durch Verteidiger wie durch Joghurt.',
'Die Fangmaschine':'Die Air Force One ist das Flugzeug des US-Präsidenten. Deine Receiver fliegen genauso, nur mit weniger Sicherheitspersonal.',
'Der Turm':'Brienne von Tarth aus Game of Thrones ist größer als fast alle Ritter in Westeros und lässt sich von niemandem umwerfen. Genau so ein Tight End.',
'Der Punktefuß':'Im Fußball bekommt der beste Torschütze den Goldenen Schuh. Hier bekommt ihn ausnahmsweise mal jemand, der in der NFL wirklich mit dem Fuß spielt.',
'Die Betonmauer':'Die Nachtwache aus Game of Thrones bewacht die Mauer, an der nichts vorbeikommt. Die Defense auch, und sie friert dabei nicht mal.',
'Der Doppelschlag':'Links, rechts, liegt. Runde 1 und Runde 2 haben eingeschlagen wie im Boxring.',
'Die Sternstunde':'Eine Woche, in der jeder Draft-Pick brannte. Der Draft-Abend hat sich ausnahmsweise mal gelohnt.',
'Der Waiver-Zauberer':'Wie bei „Bares für Rares“, nur andersrum: Auf dem Flohmarkt namens Waiver Wire was Unscheinbares geholt, und plötzlich war es Gold wert.',
'Der Platzhirsch':'Der letzte Gegner im Videospiel, an dem alle scheitern. Gegen jeden gespielt, fast jeden geschlagen.',
'Die Touchdown-Maschine':'Die Endzone ist für dieses Team kein Ziel, sondern ein Kumpel, bei dem man jederzeit vorbeischaut.',
'Die Explosion':'Eine Woche, in der alles gleichzeitig getroffen hat. Der Gegner hat bis heute Tinnitus.',
'Die Welle':'„Run, Forrest, run!“ Forrest Gump hat einfach nicht aufgehört zu laufen, dieses Team einfach nicht aufgehört zu gewinnen.',
'Kleeblatt-Kapitän':'Glück ist keine Fähigkeit, aber hier gibt es trotzdem einen Pokal dafür. Glückwunsch, du Glückspilz.',
'Der Bye-Profiteur':'„Bye Bye Bye“ von *NSYNC: Ausgerechnet wenn es gegen dich ging, haben sich die Stars der Gegner verabschiedet.',
'Der Nervendompteur':'Der Basketball-Jubel mit dem Finger am Unterarm: Eiswasser statt Blut. Knappe Spiele? Kein Puls.',
'Der Ein-Mann-Held':'Wie im Film: einer reißt das ganze Spiel an sich, der Rest ist Statist.',
'Der Buzzer-Beater':'Im Basketball fällt der Siegwurf, während die Schlusssirene schon läuft. Hier entschied der allerletzte Spielzug, und auf der anderen Seite flog ein Handy durchs Zimmer.',
'Die freie Fahrt':'Der Schwierigkeitsgrad für Leute, die nur die Story sehen wollen. Der Spielplan hat einen roten Teppich ausgerollt.',
'Die sichere Bank':'Egal wie man die Spielpläne mischt, dieses Team landet in den Playoffs. Gesetzt, Digga, da gibt es nichts zu diskutieren.',
'Der Riesentöter':'David gegen Goliath, mehrmals. Wer die Wochenbesten schlägt, darf sich ruhig ein bisschen feiern.',
'Die Fanghände':'Was die Receiver einmal anfassen, kriegt man nur noch mit Lösungsmittel wieder ab.',
'Klebehand-Kommissar':'Gollum lässt seinen „Schatz“ nicht los, nie, nimmer. Dieses Team den Ball auch nicht.',
'Der Eiskalte':'In der Red Zone wird nicht gezögert. Ein Raubtier riecht Blut, dieses Team riecht die Endzone.',
'Der Endzone-Sniper':'Legolas aus Herr der Ringe trifft alles, auch im Fallen und auf einem Olifanten. Diese Würfe in die Endzone auch.',
'Der Vollstrecker':'Der Bluthund aus Game of Thrones kennt keine Gnade und keine halben Sachen. Steht der Ball vor der Endzone, wird er auch reingetragen.',
'Der Überflieger':'Aura Farming: so tun, als wäre es ganz normal, plötzlich die Woche seines Lebens zu haben. Lässig Coolness-Punkte sammeln.',
'Die Rakete':'Ein Spieler, eine Woche, ein Atompilz auf dem Scoreboard.',
'Die Traumehe':'Spieler und Team, eine Liebesgeschichte. Den gibt man nicht mehr her, der gehört zur Familie.',
'Der Fernschütze':'Ein Bein wie Megatron, der Anführer der Decepticons aus Transformers. Aus 50 Yards fragt der Kicker nur: „Ist das alles?“',
'Der Scharfschütze':'Im Videospiel ist der Aimbot ein Cheat, der nie danebenschießt. Hier ist es der Kicker, und er ist leider völlig legal.',
'Der Pick-Dieb':'Robin Hood nimmt den Reichen und behält es diesmal selbst. Die Quarterbacks der Liga haben die Bälle freiwillig hergegeben.',
'Die Quarterback-Jäger':'Die Blindside ist die Seite, die der Quarterback nicht sieht. Genau von dort kommt diese Familie, und sie bringt keine Blumen mit.',
'Die Eisernen':'Andere haben Zerrungen, diese Spieler haben einfach keine. Anders gebaut.',
'Das Schachgehirn':'Die Aufstellung war so gut, dass die Bank nur Deko war. 200 IQ, mindestens.',
'Das Uhrwerk':'Jede Woche fast dieselbe Punktzahl. Tempomat rein, zurücklehnen, gähnen.',
'Der Ehrenmann':'Verliert, aber mit Stil und immer knapp. Ein Ehrenmann geht nicht unter, er sinkt elegant.',
'Der Rohrkrepierer':'Online bestellt, sah auf dem Foto super aus, geliefert wurde dann ein Quarterback aus Pappe.',
'Die Sackgasse':'Die Running Backs stehen im Plan, kommen aber nicht vom Fleck. Wie ein Zug, der laut Anzeige gleich kommt.',
'Die Luftnummer':'Air Force One in schlecht. Die Receiver heben nicht ab, sie rollen höchstens.',
'Das Phantom':'„Valar Morghulis“ heißt in Game of Thrones „Alle Menschen müssen sterben“. Die Tight Ends dieses Teams haben das sehr wörtlich genommen.',
'Der Wackelfuß':'Kreisklasse-Kicker mit Premium-Namen, wie ein Handy mit „Pro Max“ hinten dran, das trotzdem nicht telefonieren kann.',
'Das Scheunentor':'Die Defense hat die Türen aufgemacht und Kaffee angeboten. Jeder durfte rein, keiner musste klingeln.',
'Der Draft King':'Am Draft-Abend die Krone aufgesetzt und sie die ganze Saison nicht mehr abgenommen.',
'Der Draft Noob':'Draft-Abend mit Anfängerfehlern. Hat vermutlich nach Lieblingsfarbe gepickt.',
'Der Fehlzünder':'Zweimal ausgeholt, zweimal nur Luft getroffen. Runde 1 und 2 waren zwei Luftlöcher.',
'Der Griff ins Klo':'Draft wie eine Temu-Bestellung: viel zu früh zugeschlagen, und was ankam, sah nicht aus wie auf dem Bild.',
'Die Handbremse':'Relaxo ist das Pokémon, das fast nur schläft und den Weg blockiert. Diese Offense hat auch die ganze Saison geschlafen.',
'Der Fußabtreter der Liga':'Robb Stark wurde in Game of Thrones bei der Roten Hochzeit völlig überrumpelt. Diese Niederlage war genauso, nur ohne Musik.',
'Der Kellerbesuch':'Ganz unten angekommen. Tiefer geht es nur noch mit Schaufel.',
'Dauerparker auf dem Pannenstreifen':'Wie Cersei in Game of Thrones, nur Woche für Woche: der lange Gang der Schande, und alle schauen zu.',
'Schwarze-Katzen-Beauftragter':'Wie die ESPN-Rubrik „C’mon Man!“ für die peinlichsten Szenen der Woche. Pech gehabt, wieder und wieder. Ach komm, Mann.',
'Der Bye-Pechvogel':'Wenn deine Stars spielfrei hatten, hatten die Gegner ihre alle dabei. Das Universum mag dich nicht.',
'Der Herzschmerz':'„Oh mein Gott, sie haben Kenny getötet!“ In South Park stirbt Kenny ständig, dieses Team in knappen Spielen auch.',
'Um Haaresbreite':'Ein 31er ist ein Verräter. Ein eigener Spieler hat genau dann versagt, als es drauf ankam.',
'Die Zielscheibe':'„It’s free real estate“: Gegnerische Spieler holen sich ihren Saisonbestwert ausgerechnet hier. Kostenlos, ohne Makler.',
'Der Hindernislauf':'Der Spielplan war die höchste Schwierigkeitsstufe, ohne Speicherpunkt.',
'Der Außenseiter':'In fast keiner Auslosung reicht es für die Playoffs. Ein hoffnungsloser Fall, aber ein sympathischer.',
'Das Kanonenfutter':'NPCs sind die Figuren im Videospiel, die nur da sind, damit die Helden glänzen können. Gegen die Top-Teams war dieses Team genau das.',
'Die Butterfinger-Fabrik':'Hände wie mit Butter eingerieben, und die Fabrik produziert im Akkord.',
'Der Geschenkeverteiler':'Ein Gönnjamin gönnt allen etwas. Dieser Quarterback hat der gegnerischen Defense einen Ball nach dem anderen geschenkt.',
'Das Streufeuer':'Augen zu, abdrücken und hoffen. Die Endzone wurde oft anvisiert und selten getroffen.',
'Das Sneak-Opfer':'Der eigene Spieler macht die ganze Arbeit, und ein anderer kassiert den Touchdown. Klassisch verpetzt und abgezockt.',
'Der Türöffner':'Doug Heffernan aus King of Queens fährt Pakete aus. Dieses Team liefert den Ball bis an die Haustür, und jemand anderes macht auf.',
'Knapp vorbei':'Bis kurz vor der Endzone alles aufgebaut, und dann: nichts. Mehr Frust geht nicht.',
'Der Tauchgang':'Missing in Action: Der Star war aufgestellt, aber irgendwie nicht da.',
'Der Rückwärtsgang':'Minuspunkte, also mehr ausgegeben als auf dem Konto war. Dispo überzogen, die Bank ruft an.',
'Die Achterbahn':'Dr. Jekyll und Mr. Hyde: eine Woche Gentleman, eine Woche Monster. Man weiß nie, wer zum Spiel kommt.',
'Das Lazarett':'Der gelbe Schein vom Arzt, aber für den halben Kader. Das Team ist eher Wartezimmer als Mannschaft.',
'Der Albtraum':'Jeder hat diesen einen Gegner-Spieler, der einen persönlich hasst. Hier ist es offiziell: eine Erzfeindschaft.',
'Bank-Flüsterer':'Der Drache Smaug aus dem Hobbit liegt auf einem riesigen Goldschatz und macht nichts damit. Genau so viele Punkte lagen auf der Bank.',
'Der Reue-Drop':'Entlassen, und dann blüht er bei jemand anderem auf. Wie der Ex, der plötzlich Sport macht.',
'Der Münzwerfer':'„Halt mal mein Bier“ sagt man kurz bevor man etwas sehr Dummes tut. Diese Start-oder-Bank-Entscheidung war genau so ein Moment.',
'Der Geisterfahrer':'Der Spieler war als Out gemeldet, hat sich einfach nicht mehr gemeldet, und stand trotzdem in der Startelf.',
'Der Bye-Week-Blindflug':'Der Spieler hatte frei wie an einem Brückentag, stand aber trotzdem in der Startelf. Urlaubsplan nicht gelesen.',
'So close, Bro':'Gimli ist ein Zwerg, und auch dieser Spieler kam immer ein kleines Stück zu kurz. Die Endzone war schon in Sichtweite.',
'Sneaky Pete':'Kleinfinger aus Game of Thrones lässt andere die Arbeit machen und kassiert am Ende. „Chaos ist eine Leiter.“ Hier ist es eher eine 5-Yard-Linie.',
'The Red Wedding':'Bei der Roten Hochzeit in Game of Thrones wurden die Gäste erst bewirtet und dann abgeschlachtet. Dieser Sieg war genauso höflich.',
'Statthalter von Minas Morgul':'Minas Morgul ist die gruseligste Festung in Herr der Ringe, aber sie hält. So war dieser Sieg: hässlich, unheimlich und trotzdem gewonnen.',
'Jon Snow':'Jon Snow wurde in Game of Thrones schon für tot erklärt und ist zurückgekommen. Dieses Team auch, aus dem Tabellenkeller bis in die Playoffs.',
'Arthur Spooner':'Arthur Spooner aus King of Queens wohnt im Keller und beschwert sich trotzdem über alles. Dieses Team hat auch im Keller gewohnt, Woche für Woche.',
'Kingslayer':'Jaime Lannister heißt in Game of Thrones Königsmörder, weil er den König getötet hat. Hier wird der Titelverteidiger gestürzt, zum ersten Mal in der Saison.',
'Hot Potato':'Ein Spieler, der den Ball behandelt wie eine heiße Kartoffel: bloß nicht festhalten.',
'Return to Sender':'Wie das Lied von Elvis: zurück an den Absender. Die Pässe kamen an und gingen gleich wieder.',
'Fäustlinge':'Mit Fäustlingen fängt man Schneebälle, aber keine Footballs. Diese Receiver haben es trotzdem versucht.',
'Drop It Like It’s Hot':'Der Song von Snoop Dogg war als Partyhit gedacht, nicht als Anleitung für Receiver.'};

/* rankings over all ten teams: [column title, value per team, decimals, lower is better] */
const wk=t=>G[t].map(g=>g.me.pts),mean=a=>a.reduce((s,x)=>s+x,0)/a.length,sd=a=>{const m=mean(a);return Math.sqrt(mean(a.map(x=>(x-m)**2)))};
const streak=(t,win)=>{let c=0,m=0;G[t].forEach(g=>{c=(g.me.pts>g.op.pts)===win?c+1:0;m=Math.max(m,c)});return m};
const starts=(t,fn)=>fn(G[t].flatMap((g,w)=>g.me.s.map(i=>P[i].w[w])));
const R=(title,fn,d=0,low=false,note)=>({title,v:T.map(x=>fn(x.t)),d,low,note});
/* Zusatzzeile in der Rangliste: welcher Spieler, welche Woche, gegen wen */
const topStart=(t,hi)=>{let b=null;G[t].forEach((g,w)=>g.me.s.forEach(i=>{const v=P[i].w[w];if(!b||(hi?v>b.v:v<b.v))b={i,w,v}}));return b};
const startNote=hi=>t=>{const b=topStart(t,hi);return b?`${esc(P[b.i].n)} · Woche ${b.w+1}`:''};
const weekNote=(val,hi)=>t=>{const a=G[t].map(val),w=a.indexOf(hi?Math.max(...a):Math.min(...a));return w<0?'':`Woche ${w+1} gegen ${esc(N[G[t][w].op.t])}`};
const PR={'Der Spielmacher':'QB','Der Kilometerfresser':'RB','Die Fangmaschine':'WR','Der Turm':'TE','Der Punktefuß':'K','Die Betonmauer':'DEF','Der Rohrkrepierer':'QB','Die Sackgasse':'RB','Die Luftnummer':'WR','Das Phantom':'TE','Der Wackelfuß':'K','Das Scheunentor':'DEF'};
const close=t=>G[t].reduce((s,g)=>{const d=g.me.pts-g.op.pts;return Math.abs(d)<10?s+Math.sign(d):s},0),sched=t=>N.reduce((s,_,o)=>o===t?s:s+rec(o,t).W,0)/9;
const RANK={
'Der Nervendompteur':()=>R('Knappe Siege minus knappe Niederlagen',close),
'Der Herzschmerz':()=>R('Knappe Siege minus knappe Niederlagen',close,0,true),
'Die freie Fahrt':()=>R('Ø Siege der anderen mit diesem Spielplan',sched,1),
'Der Hindernislauf':()=>R('Ø Siege der anderen mit diesem Spielplan',sched,1,true),
'Der Platzhirsch':()=>R('Siege gegen alle (von 126)',t=>T[t].all),
'Die Touchdown-Maschine':()=>R('Touchdowns der Startelf',t=>D.tm[t].td),
'Die Explosion':()=>R('Beste Woche',t=>Math.max(...wk(t)),2,false,weekNote(g=>g.me.pts,1)),
'Der Kellerbesuch':()=>R('Schwächste Woche',t=>Math.min(...wk(t)),2,true,weekNote(g=>g.me.pts,0)),
'Die Welle':()=>R('Längste Siegesserie',t=>streak(t,true)),
'Dauerparker auf dem Pannenstreifen':()=>R('Längste Niederlagenserie',t=>streak(t,false),0,false),
'Die Handbremse':()=>R('Punkte pro Woche',t=>mean(wk(t)),1,true),
'Der Fußabtreter der Liga':()=>R('Höchste Niederlage',t=>Math.max(...G[t].map(g=>g.op.pts-g.me.pts)),2,false,weekNote(g=>g.op.pts-g.me.pts,1)),
'Das Uhrwerk':()=>R('Streuung',t=>sd(wk(t)),1,true),
'Die Achterbahn':()=>R('Streuung',t=>sd(wk(t)),1),
'Die Rakete':()=>R('Bester Einzelstarter',t=>starts(t,a=>Math.max(...a)),1,false,startNote(1)),
'Der Rückwärtsgang':()=>R('Schwächster Einzelstarter',t=>starts(t,a=>Math.min(...a)),1,true,startNote(0)),
'Klebehand-Kommissar':()=>R('Fumbles',t=>D.tm[t].fum,0,true),
'Die Butterfinger-Fabrik':()=>R('Fumbles',t=>D.tm[t].fum),
'Der Geschenkeverteiler':()=>R('QB-Interceptions',t=>D.tm[t].int),
'Der Fernschütze':()=>R('Verwandelte Field Goals',t=>D.tm[t].fgm),
'Der Scharfschütze':()=>R('Field-Goal-Quote in %',t=>D.tm[t].fgm/D.tm[t].fga*100,1),
'Der Pick-Dieb':()=>R('Defense-Interceptions',t=>D.tm[t].dint),
'Die Quarterback-Jäger':()=>R('Sacks',t=>D.tm[t].sack)};
/* awards whose full table already exists in a slide */
const SL={'Der Draft King':'draft2','Der Draft Noob':'draft2','Der Doppelschlag':'draft1','Der Fehlzünder':'draft1','Die Sternstunde':'draftwochen','Der Stromausfall':'draftwochen','Der Griff ins Klo':'draft3','Der Waiver-Zauberer':'waiver','Kleeblatt-Kapitän':'verdient','Schwarze-Katzen-Beauftragter':'verdient','Der Bye-Profiteur':'bye','Der Bye-Pechvogel':'bye','Der Nervendompteur':'knapp','Der Herzschmerz':'knapp','Der Ein-Mann-Held':'flips','Um Haaresbreite':'flips','Der Buzzer-Beater':'lastplay','Die freie Fahrt':'spielplan','Der Hindernislauf':'spielplan','Die sichere Bank':'chancen','Der Außenseiter':'chancen','Der Riesentöter':'topwoche','Das Kanonenfutter':'topwoche','Die Fanghände':'drops','Drop It Like It’s Hot':'drops','Der Eiskalte':'redzone','Der Endzone-Sniper':'endzone','Das Streufeuer':'endzone','Der Vollstrecker':'goalline2','Knapp vorbei':'goalline2','Das Sneak-Opfer':'goalline3','Der Überflieger':'ueber','Die Traumehe':'hass','Der Albtraum':'hass','Die Eisernen':'verletzt','Das Lazarett':'verletzt','Der Ehrenmann':'verlieren','Der Tauchgang':'unter','Der Reue-Drop':'waiver2','Der Geisterfahrer':'geister','Der Bye-Week-Blindflug':'geister','Die Zielscheibe':'gegner','Das Schachgehirn':null,'Bank-Flüsterer':null,'Der Münzwerfer':null};
const bench=t=>G[t].reduce((s,g,w)=>{const pool=[...g.me.s,...g.me.b].sort((a,b)=>P[b].w[w]-P[a].w[w]),used=new Set();let best=0;for(const slot of ['QB','RB','RB','WR','WR','TE','FLEX','K','DEF']){const i=pool.find(i=>!used.has(i)&&(slot==='FLEX'?['RB','WR','TE'].includes(P[i].p):P[i].p===slot));if(i){used.add(i);best+=P[i].w[w]}}return s+best-g.me.pts},0);
const rankOf=name=>{if(PR[name]){const k=PR[name],e=(D.kz||{})['posavg_'+k];if(e&&['RB','WR','TE'].includes(k))return R(e.n,t=>e.v[t],1,['Die Sackgasse','Die Luftnummer','Das Phantom'].includes(name));return R('Punkte '+POS[k],t=>T[t].pos[k],0,['Der Rohrkrepierer','Die Sackgasse','Die Luftnummer','Das Phantom','Der Wackelfuß','Das Scheunentor'].includes(name))}if(name==='Das Schachgehirn')return R('Punkte auf der Bank liegen gelassen',bench,0,true);if(name==='Bank-Flüsterer')return R('Punkte auf der Bank liegen gelassen',bench);return RANK[name]?.()};
const rankTable=(r,hl,bad)=>{const s=r.low?1:-1;return `<table><tr><th>Platz</th><th>Team</th><th>Wert</th></tr>${T.map(x=>x.t).sort((a,b)=>s*(r.v[a]-r.v[b])).map(t=>{const p=1+r.v.filter(v=>s*(v-r.v[t])<0).length;return `<tr${t===hl?' class="me"':''}><td>${rp(bad?11-p:p,p+'.')}</td><td>${lg(t)}${esc(N[t])}</td><td>${f(r.v[t],r.d)}</td></tr>`}).join('')}</table>`};
function openSheet(title,body){const s=$('#sheet');s.innerHTML=`<div role="dialog" aria-modal="true" aria-label="${esc(title)}"><button data-close style="float:right" aria-label="Schließen">✕</button><h2>${esc(title)}</h2>${body}</div>`;s.hidden=false;decorate()}
function closeSheet(){$('#sheet').hidden=true}
function openAward(i){const a=D.awards[i];S.hl=a.team;const has=rankOf(a.title)||SL[a.title],kz=kzOf(a.title);
if(kz){openSheet(nick(a.title),`${NAMEWHY[a.title]?`<p class="nwhy">${NAMEWHY[a.title]}</p>`:''}<p class="row">${lg(a.team,44)}<span><b>${esc(N[a.team])}</b><br><span class="${a.bad?'o':'g'}">${esc(a.why)}</span></span></p><p>${EXPL[a.title]||''}</p><button class="on" data-kz="${kz}" style="width:100%">Details: alle Teams und Einzelfälle →</button>`);return}
const plid=PRANK[a.title]&&((D.pk||{})[PRANK[a.title][0]]||[]).find(x=>x[2]===a.team)?.[1];
openSheet(nick(a.title),`${NAMEWHY[a.title]?`<p class="nwhy">${NAMEWHY[a.title]}</p>`:''}<p class="row">${lg(a.team,44)}<span><b>${esc(N[a.team])}</b><br><span class="${a.bad?'o':'g'}">${esc(a.why)}</span></span></p><p>${EXPL[a.title]||''}</p>${PRANK[a.title]?`<button class="on" data-prank="${esc(a.title)}" style="width:100%;margin-bottom:8px">Zur Rangliste →</button>`:''}${plid?`<button class="on" data-pl="${plid}" style="width:100%">Zum Spieler →</button>`:a.title==='Fäustlinge'?`<button class="on" data-stat="cqall" style="width:100%">Alle 10 Teams →</button>`:has?`<button class="on" data-to="${i}" style="width:100%">Zur Rangliste →</button>`:`<button class="on" data-go="wochen" style="width:100%" onclick="S.week=7">Zu Woche 8 →</button>`}`)}
function toTable(i){const a=D.awards[i];closeSheet();mark();const k=statOf(a.title),z=kzOf(a.title)||(k&&kzFor(k));if(z){S.kz=z;S.kv='team';S.kzt=a.team;view='kz'}else if(k){S.stat=k;view='stat'}else{S.slide=SL[a.title];view='slide'}render(true)}
const slideHelp={tabelle:'Endstand: Bilanz aus Siegen und Niederlagen, eigene Punkte und Punkte der Gegner. Platz 1 bis 6 kommen in die Playoffs.',glueck:'Spielplan-Glück: echte Siege minus erwartete Siege. Erwartet ist, wie oft deine Wochenpunkte im Schnitt gegen alle anderen gereicht hätten.',gluecks2:'Glückssieg: gewonnen mit unterdurchschnittlichen Punkten. Pechniederlage: verloren trotz starker Punkte.',knapp:'Alle Duelle mit weniger als 10 Punkten Abstand.',haette:'Duelle, die an einem einzigen Spieler hingen, verglichen mit seinem Saisonschnitt.',fumble:'Duelle, die ohne die Fumbles (verlorene Bälle) anders ausgegangen wären.',konto:'Vier Arten von Glück, jeweils in Siegen gemessen und gleich gewichtet. Plus heißt Glück, Minus heißt Pech.',tausch:'Was passiert, wenn zwei Teams ihre Spielpläne tauschen.',auslosung:'Eine alternative Verteilung der Spielpläne, bei gleichen Wochenpunkten.',serien:'Längste Serien und häufigste Wochenbeste oder -letzte.',wochen:'Das punktbeste und das punktschwächste Team jeder Woche.',positionen:'Pro Position das beste und das schwächste Team.',einzel:'Die höchste und die niedrigste Punktzahl eines einzelnen Starters.'};
function openHelp(id){const s=D.slides.find(s=>s.id===id),d=document.createElement('div');d.innerHTML=s.b;const note=[...d.querySelectorAll('.src,.intro,.after')].map(e=>e.textContent).join(' ');openSheet(s.h,`<p>${esc(slideHelp[id]||'')}</p><p>${esc(note)}</p><p class="mut">Neongrün = gut, Neonorange = schlecht. Die Platzkästchen laufen von Grün (Platz 1) bis Rot (Platz 10).</p>`)}
const TILES=[['Platz','Endplatzierung nach Woche 14. Zuerst zählen die Siege, bei Gleichstand die Punkte. Platz 1 bis 6 kommen in die Playoffs.'],['Bilanz','Siege und Niederlagen in 14 Wochen.'],['Punkte','Summe aller Punkte deiner Startelf.'],['Gegnerpunkte','Summe der Punkte, die deine Gegner gegen dich gemacht haben. Viel heißt: schwerer Spielplan.'],['Gegen alle','Jede Woche gegen alle neun anderen Teams verglichen. Zeigt die Stärke ohne Spielplan-Glück.'],['Awards','Grün: Elite-Awards. Orange: Trash-Awards.']];
const perf=(ids,w)=>ids.reduce((s,[,i])=>s+P[i].w[w],0);
const starList=(ids,w)=>ids.map(([slot,i])=>{const o=D.weeks[w].flat().find(g=>g.s.includes(i)||g.b.includes(i));return `<div class="row" data-pl="${i}" style="padding:4px 0">${o?lg(o.t,24):'<span style="width:24px;text-align:center">✦</span>'}<span><span class="mut">${slot}</span> ${esc(P[i].n)}<br><span class="mut">${o?esc(N[o.t])+(o.s.includes(i)?' · Startelf':' · Bank'):'war frei verfügbar'}</span></span><b>${f(P[i].w[w],2)}</b></div>`}).join('');
V.stars=()=>{const m=S.mode||'stars',w=S.sw??D.stars.length-1,key=m==='stars'?'all':'free';const sc=D.stars.map((s,i)=>perf(s[key],i));
let h=`<div class="hero tb">${LOGO[m]}</div><h2 style="text-align:center">${m==='stars'?'Pro Bowler':'Waiver-Willi'}</h2><div class="chips"><button data-mode="stars" class="${m==='stars'?'on':''}">Pro Bowler der Woche</button><button data-mode="willi" class="${m==='willi'?'on':''}">Waiver-Willi</button></div>`;
h+=m==='stars'?'<p class="mut">Die punktbeste mögliche Aufstellung jeder Woche aus allen NFL-Spielern, egal ob gedraftet oder frei. Mehr ging nicht. Erst im Nachhinein bekannt.</p>':'<div class="card"><h3>Der elfte Manager</h3><p>Waiver-Willi stellt jede Woche nur aus Spielern auf, die in keinem Kader standen. Er weiß allerdings vorher, wer punktet.</p></div>';
h+=`<div class="chips">${sc.map((_,i)=>`<button data-sw="${i}" class="${i===w?'on':''}">W${i+1}</button>`).join('')}</div><div class="box"><div class="row"><h3>Woche ${w+1}</h3><b class="num">${f(sc[w],2)}</b></div>${starList(D.stars[w][key],w)}</div>`;
const res=D.weeks[w].flat().slice().sort((a,b)=>b.pts-a.pts);
if(m==='stars')h+=`<h3>So nah kamen die Teams</h3><div class="scroll"><table><tr><th>Team</th><th>Punkte</th><th>vom Maximum</th></tr>${res.map(g=>`<tr><td>${esc(N[g.t])}</td><td>${f(g.pts,2)}</td><td>${f(g.pts/sc[w]*100)} %</td></tr>`).join('')}</table></div>`;
else{const lost=res.filter(g=>g.pts<sc[w]);h+=`<h3>Woche ${w+1}: ${lost.length} von 10 hätten verloren</h3><div class="scroll"><table><tr><th>Team</th><th>Punkte</th><th>gegen Willi (${f(sc[w],1)})</th></tr>${res.map(g=>`<tr><td>${esc(N[g.t])}</td><td>${f(g.pts,2)}</td><td class="${g.pts>sc[w]?'g':'b'}">${g.pts>sc[w]?'Sieg':'Niederlage'}</td></tr>`).join('')}</table></div>`;
const tot=sc.reduce((a,b)=>a+b,0),beat=T.map(x=>({t:x.t,n:G[x.t].filter((g,i)=>g.me.pts>sc[i]).length})).sort((a,b)=>b.n-a.n),ww=sc.reduce((s,v,i)=>s+D.weeks[i].flat().filter(g=>v>g.pts).length,0);
h+=`<h3>Ganze Saison</h3><div class="stat"><div><b>${ww}–${140-ww}</b><span>Willi gegen alle</span></div><div><b>${f(tot,0)}</b><span>Punkte</span></div><div><b>${1+T.filter(x=>x.pf>tot).length}.</b><span>Rang nach Punkten von 11</span></div></div><div class="scroll"><table><tr><th>Team</th><th>Siege gegen Willi</th><th>Niederlagen</th></tr>${beat.map(x=>`<tr><td>${esc(N[x.t])}</td><td>${x.n}</td><td>${14-x.n}</td></tr>`).join('')}</table></div>`}
return h};
