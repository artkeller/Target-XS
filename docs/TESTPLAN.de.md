# Target-XS P1V1R20 - Testplan

<!-- Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime> | (C) 2026 Thomas Walloschke, secon trust consult -->

English: [TESTPLAN.md](TESTPLAN.md)

Alles, was noch kein echtes Board oder kein echter Gebrauch bestätigt hat. Das Wichtigste steht vorn: erst A, dann B, der Rest in beliebiger Reihenfolge. Ein bestandener Test nimmt sein Zeichen im [Datenblatt](DATASHEET.de.md) weg.

**Ausfüllen:** in jedes Feld `ok` oder was du gesehen hast. `-` heißt, das Board hat das nicht. Eine kurze Nachricht genügt: `A4 ws43b: Bild nach links verschoben`. Bei einem Fehler helfen die letzten 30 Zeilen aus `factory.cmd log`.

## Vorher

1. Jedes Board hat seine Sicherung: `factory.cmd list` sagt `ok`.
2. A, D und E benutzen Test-Apps. Ihre Images liegen nicht im Repository: die Testbilder zu diesem Plan nehmen oder selbst bauen: `./build.sh --app tests/idle_app --all`, ebenso mit `tests/keys_app` und `tests/cpp_app/app`.
3. Unter Linux heißt es `./factory.sh` und `/` statt `factory.cmd` und `\`.

**Rettung.** Antwortet ein Board am PC nicht mehr: BOOT halten, RESET drücken, BOOT loslassen, dann neu flashen. Das geht unabhängig davon, was die App tut, auch wenn sie schläft.

## A Schlafen und Aufwachen

Die Test-App `idle_app` geht nach 2 s auf 5 % und schläft nach 5 s. Sie zeigt die Uhrzeit mit Sekunden und eine Taste.

`factory.cmd flash --app tests\idle_app`

**Die Waveshare-Boards schlafen nur ohne PC.** Flashen, dann an ein Netzteil stecken. Eine Powerbank kann abschalten, weil ein schlafendes Board zu wenig Strom zieht. Die Freenove-Boards schlafen auch am PC; dort `factory.cmd log` laufen lassen.

| | tun | erwartet | fnk0114b | fnk0114s | ws28b | ws43b |
|---|---|---|---|---|---|---|
| A1 | 2 s nichts berühren | Das Licht geht weich zurück. ws43b: bleibt hell, es kann nicht dimmen | ☐ | ☐ | ☐ | ☐ |
| A2 | 5 s nichts berühren | Der Bildschirm ist dunkel. Freenove, Log: `idle: asleep after 5 s without a sign of life`, danach keine `tick`-Zeilen mehr | ☐ | ☐ | ☐ | ☐ |
| A3 | Beim schlafenden Board auf die Taste tippen | Es wacht in etwa einer halben Sekunde auf. Dieser Tipp löst nichts aus: kein `tapped at` im Log (Freenove), die Taste leuchtet nicht auf. Der nächste Tipp zählt | ☐ | ☐ | ☐ | ☐ |
| A4 | **Das Bild nach dem Aufwachen ansehen**, zehnmal hintereinander | Dasselbe Bild wie vorher: nicht verschoben, keine Streifen, richtige Farben, kein Neustart. Am wichtigsten bei ws28b und ws43b | ☐ | ☐ | ☐ | ☐ |
| A5 | Mit der BOOT-Taste wecken | Es wacht auf; danach stimmt das Bild. Beim ws43b teilt sich BOOT den Pin mit dem Display, also genau hinsehen | ☐ | ☐ | ☐ | ☐ |
| A6 | Durch Bewegen des Boards wecken | Es wacht beim Hochnehmen auf und auf einem ruhigen Tisch nicht von allein | - | - | ☐ | - |
| A7 | 10 Minuten schlafen lassen, wecken, Uhrzeit mit dem PC vergleichen | Waveshare: auf die Sekunde richtig. Freenove hat keinen Uhrenchip: Abweichung in Sekunden notieren | ☐ | ☐ | ☐ | ☐ |
| A8 | Zurück an den PC: im Schlaf einstecken, Bildschirm berühren, dann `factory.cmd ports` | Das Board steht in der Liste. Wenn nicht: Rettung, siehe oben | - | - | ☐ | ☐ |
| A9 | Log mit Strg+C beenden, schlafen lassen, dann `factory.cmd settime` | Das Board wacht auf, und seine Uhr ist gestellt | ☐ | ☐ | - | - |

## B Die Uhr

`factory.cmd flash --app clock`

| | tun | erwartet | fnk0114b | fnk0114s | ws28b | ws43b |
|---|---|---|---|---|---|---|
| B1 | Das Bild ansehen | Seidenbild ohne Stufen und falsche Farben; jeder Text gut lesbar; `9° clear` mit dem Wort *demo* | ☐ | ☐ | ☐ | ☐ |
| B2 | Uhrzeit, Wochentag und Datum mit dem PC vergleichen | Alles richtig, und die Minute springt mit der des PCs | ☐ | ☐ | ☐ | ☐ |
| B3 | Kurz den Strom wegnehmen | Kein Uhrenchip: Striche statt einer Zeit, bis `factory.cmd settime` | ☐ | ☐ | - | - |
| B4 | 10 s warten, dann am unteren Rand tippen | Die Copyright-Zeile geht weg und kommt zurück. ws28b: auch beim Bewegen | ☐ | ☐ | ☐ | ☐ |
| B5 | 2 Minuten nichts berühren, dann berühren | Geht auf 20 % zurück, dann sofort wieder hell. ws43b: bleibt hell | ☐ | ☐ | ☐ | ☐ |

## C Smoketest

`factory.cmd flash`

| | tun | erwartet | fnk0114b | fnk0114s | ws28b | ws43b |
|---|---|---|---|---|---|---|
| C1 | Die LED eine Runde lang ansehen | Aus, Rot, Grün, Blau, in dieser Reihenfolge und nicht vertauscht | ☐ | ☐ | - | - |
| C2 | Ihre Helligkeit beurteilen | Gut zu sehen, blendet nicht. Sind 40 % richtig? Lieber mehr oder weniger? | ☐ | ☐ | - | - |
| C3 | Oben tippen: Seite 2. Dann in jede Ecke der Balken tippen | Die Seite wechselt; der Punkt ist dort, wo der Finger ist | ☐ | ☐ | ☐ | ☐ |
| C4 | Mit Akku: `BAT` mit einem Multimeter vergleichen | Beide Werte notieren. Nach 10 Minuten steht dort charging, steady oder discharging, und das stimmt | - | - | ☐ | - |
| C5 | Seite 2: 10 s warten, dann das Board bewegen | Das kleine Logo wandert; beim Bewegen kommt die Copyright-Zeile zurück | - | - | ☐ | - |

## D Tasten und Lauftext

`factory.cmd flash --app tests\keys_app`

| | tun | erwartet | fnk0114b | fnk0114s | ws28b | ws43b |
|---|---|---|---|---|---|---|
| D1 | `C0DE1234` tippen, dann CLR | Jede Taste wird beim ersten Mal mit dem Finger getroffen (Freenove: fest drücken oder Stift) | ☐ | ☐ | ☐ | ☐ |
| D2 | „How it works“: Text ziehen, A+ und A- drücken, dann back | Läuft mit dem Finger mit; Buchstaben werden größer und kleiner; die oberste Zeile bleibt oben | ☐ | ☐ | ☐ | ☐ |

## E C++, zweiter Kern, mehrere Finger, Ton

`factory.cmd flash --app tests\cpp_app\app`, dann `factory.cmd log`

| | tun | erwartet | fnk0114b | fnk0114s | ws28b | ws43b |
|---|---|---|---|---|---|---|
| E1 | 5 Minuten laufen lassen | Die Zahl steigt um etwa 1000 je Sekunde; „behind“ bleibt klein und wächst nicht. Letzten Wert notieren | ☐ | ☐ | ☐ | ☐ |
| E2 | Den QR-Code mit dem Handy lesen | `Target-XS` | ☐ | ☐ | ☐ | ☐ |
| E3 | Zwei Finger auflegen | Im Log steht `two fingers` | - | - | ☐ | ☐ |
| E4 | Die Taste „sent“ tippen | Der Zähler auf der Taste steigt um eins, dazu zwei kurze Töne. ws43b hat keinen Ton. Freenove: Ein Lautsprecher muss angesteckt sein | ☐ | ☐ | ☐ | ☐ |

## F Zeitzonen, Uhrenbatterie, Einstellungen

Mit der Uhr (B) auf dem Board.

| | tun | erwartet | fnk0114b | fnk0114s | ws28b | ws43b |
|---|---|---|---|---|---|---|
| F1 | `factory.cmd settime --zone Asia/Tokyo`, dann einmal `factory.cmd settime` | Im Winter 8 Stunden vor Berlin, auch nach dem zweiten Befehl. Abends steht schon das Datum von morgen da | ☐ | ☐ | ☐ | ☐ |
| F2 | `factory.cmd settime --zone auto` | Wieder die Zeit des PCs | ☐ | ☐ | ☐ | ☐ |
| F3 | `docs/settime.html` in Chrome oder Edge: Board wählen und stellen | Es sagt, wie die Uhr ging und dass sie gestellt ist. Erlaubt der Doppelklick auf die Datei den Port nicht, braucht sie einen Webserver; bitte melden | ☐ | ☐ | ☐ | ☐ |
| F4 | Mit passender Zelle: Uhr stellen, mehr als 1 Stunde stromlos, dann `factory.cmd settime` | `RTC battery: ok`. Welche Zelle: [HARDWARE.md](HARDWARE.md), **vor dem Einstecken lesen** | - | - | ☐ | ☐ |
| F5 | `--zone Asia/Tokyo` setzen, dann Smoketest und wieder die Uhr flashen | Zone behalten; Freenove: keine neue Kalibrierung | ☐ | ☐ | ☐ | ☐ |
| F6 | `factory.cmd settime --zone Australia/Sydney`, dann `--zone auto` | 10 Stunden vor Berlin: Dort ist jetzt Sommerzeit. So lässt sie sich im Winter prüfen | ☐ | ☐ | ☐ | ☐ |

## G Am PC

Ohne Board, außer bei G4. Ein Ergebnis genügt, nicht eins je Board.

| | tun | erwartet | Ergebnis |
|---|---|---|---|
| G1 | R20 in WSL in einen neuen Ordner auspacken: `./build.sh --app clock ws43b` | Läuft durch; am Ende stehen Name und Größe des Images: 1518672 Bytes | ☐ |
| G2 | `./build.sh --all` | Baut Smoketest, Clock und Analyzer für alle Boards | ☐ |
| G3 | Denselben Ordner nacheinander aus Windows und aus WSL benutzen | Keiner macht dem anderen die Python-Umgebung kaputt | ☐ |
| G4 | Neue App im Studio anlegen, dann `factory.cmd flash --app ..\<app>`, ohne zu bauen | Eine Meldung mit den zwei Zeilen für WSL. Dort eingefügt bauen sie das Image, danach klappt derselbe Flash-Befehl | ☐ |
| G5 | Studio unter Windows: Startseite, App aus einem anderen Ordner, Ordner-Knopf | Alle Apps stehen da; der Ordner geht auf, oder die Seite sagt, was passiert ist | ☐ |
| G6 | `factory.cmd -q list`, `factory.cmd -v list` und Doppelklick auf `docs/live-clock.html` | `-q` sagt weniger, `-v` mehr; die Uhr läuft im Browser auf fünf Boards | ☐ |
| G7 | GitHub, Actions, „time zones“: Run workflow | Grün, mit `nothing new` oder einem Pull Request. Muss einmal unter Settings, Actions erlaubt sein | ☐ |

## H Rückweg und abweichende Boards

H1 zuletzt: Es ersetzt die App durch die Werks-Firmware.

| | tun | erwartet | fnk0114b | fnk0114s | ws28b | ws43b |
|---|---|---|---|---|---|---|
| H1 | `factory.cmd verify --no-board`, dann `factory.cmd restore`, dann `factory.cmd verify` | Die Werks-Firmware startet; verify findet keinen Fehler. Ein Waveshare und ein Freenove genügen | ☐ | ☐ | ☐ | ☐ |
| H2 | `factory.cmd recal`, dann RECAL tippen | Fragt wieder die vier Ecken ab; danach folgt der Punkt dem Finger | ☐ | ☐ | - | - |
| H3 | `factory.cmd doctor` | Alle deine Boards: bekannt. Der Fall „zum Arzt“ braucht ein Board, das wirklich abweicht, etwa ein später gekauftes | ☐ | ☐ | ☐ | ☐ |

## I Nur mit vorhandenem Teil

Kann warten.

| | tun | erwartet | fnk0114b | fnk0114s | ws28b | ws43b |
|---|---|---|---|---|---|---|
| I1 | MAX17048 mit Akku am I2C-Stecker, dann `factory.cmd options` | `found`, und der Smoketest zeigt Prozent. Am fnk0114b nicht möglich; ws43b nur mit Adressumsetzer. **Erst die Polung prüfen** | - | ☐ | ☐ | - |

## J Neu in R20

Ergebnisse aus dem Plan für R19 gelten weiter: Von dem, was A bis I prüfen, hat R20 zwei Dinge geändert: Die Seite steht still, und Boards mit Touch-Interrupt wachen darüber auf. Das Yellow Board (`cyd2usb`) steht hier vorn.

| | tun | erwartet | cyd2usb | fnk0114b | fnk0114s |
|---|---|---|---|---|---|
| J1 | Die Uhr mit der Onboarding-Seite aufspielen. Das Board quer halten, die USB-Seite links | Das Bild steht richtig herum und füllt das Display; Wochentag und Datum unter der Uhrzeit; ein Tipp am unteren Rand holt die Copyright-Zeile zurück. Die Ecken werden noch einmal abgefragt | ☐ | - | - |
| J2 | `factory.cmd flash --app tests\idle_app`, 5 s in Ruhe lassen, dann tippen | Es wacht sofort auf, und dieser Tipp löst nichts aus. Der Befehl schickt das Board zuerst zum Arzt: das Bild ansehen, dann `factory.cmd release <letzte 4 Stellen der MAC>` | ☐ | - | - |
| J3 | `docs/onboard.html#show` („Zeig es auf deinem Board“), einmal ohne und einmal mit Beweis | Unser Bild steht auf dem Display; danach startet deine App wieder. Mit Beweis: Die Prüfsumme ist vorher und nachher gleich. Es dauert etwa eine Minute länger | ☐ | ☐ | ☐ |
| J4 | Die ganze Onboarding-Seite an einem Freenove | Erkannt; Bild, Ecken, Farben; Sicherung; die Uhr läuft | - | ☐ | ☐ |
| J7 | Uhr: warten, bis die Copyright-Zeile weg ist, dann über das Display ziehen | Die Seite steht still, nach oben wie nach unten | ☐ | ☐ | ☐ |

Einmal, am PC:

| | tun | erwartet | Ergebnis |
|---|---|---|---|
| J5 | GitHub, Actions, „website“ nach dem Push. Einmal davor: Settings, Pages, Source „GitHub Actions“ | Grün, und der letzte Schritt sagt `online: ... shows P1V1R20` | ☐ |
| J6 | Die Website in Chrome, auch auf einem Handy, in drei Sprachen | Die Uhr läuft auf allen fünf Boards; eine der 26 Zeilen lässt ihre Stelle aufleuchten | ☐ |

## Auf Boards schon bestätigt, braucht keine Wiederholung

- LVGL und die Uhr auf allen vier Boards (R9); Smoketest mit beiden Seiten (R10, R11).
- Probe auf vier Boards, schreibt nichts (R13).
- Ein falsches Image hält bei der Board-Prüfung an; kleinere Stacks (R14).
- Live-Seite, Studio unter Windows ARM64, Wort der Board-Prüfung nach dem Flashen (R15).
- Studio mit seinen Dateien; `factory options` auf fnk0114s und ws43b (R16).
- Analyzer, Flashen und `settime` auf ws43b: Uhr richtig, Batterie „fehlt oder leer“ ohne Zelle (R18).
- Bau einer eigenen App in WSL für ws43b (R18 mit der Korrektur).
- cyd2usb: Display-Test, Sicherung, Uhr und Smoketest, Uhr stellen, alles im Browser, noch hochkant (Zwischenstand 2 von R20, 01.01.2027).

## In R20 nichts zu testen

Kartenschacht, CAN, RS485, digitale Ein- und Ausgänge: Die Boards haben sie, das Release bietet dafür nichts an. Für diesen Plan dort nichts anschließen.

(C) 2026 Thomas Walloschke, secon trust consult
