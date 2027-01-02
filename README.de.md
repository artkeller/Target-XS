# Target-XS

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/logo/target-xs-logo-dark.svg">
  <img src="docs/logo/target-xs-logo-light.svg" alt="Target-XS" width="420">
</picture>

![Target-XS: eine App auf fünf ESP32-Display-Boards mit demselben Bild](docs/hero.png)

**Von mir gebaut, mit KI als Werkzeug.** Wer was gemacht hat und warum du es nicht einfach glauben musst: [AI-DECLARATION.de.md](AI-DECLARATION.de.md)

**Ein Proof of Concept mit Anspruch.** Was es kann, wo es aufhört und wie Tester helfen können: [LIMITATIONS.de.md](LIMITATIONS.de.md)

**Sieh es laufen:** [artkeller.github.io/Target-XS](https://artkeller.github.io/Target-XS/?lang=de) - die Uhr auf fünf Boards in deinem Browser, und ein Weg, sie auf deinem zu sehen, ohne etwas daran zu ändern.

<!-- Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime> -->

**Die App weiß nicht, auf welchem Board sie läuft.** Dieselben Quellen laufen unverändert auf fünf Boards, von 240 × 320 bis
800 × 480 Pixel, mit resistivem oder kapazitivem Touch, mit oder ohne PSRAM.

Board-Unterstützung nach Fähigkeiten. Eine App sagt, was sie braucht - Display, Touch, eine Uhr - in Worten
eines gemeinsamen Katalogs; Target-XS entscheidet, welche Boards passen, sagt bei den anderen warum nicht,
erzeugt für jedes passende Board die Konfiguration der App, prüft beim Start, dass es das richtige Board ist,
und flasht es (vorher mit Sicherung der Werks-Firmware). Programme tragen kein eigenes Boardwissen.

Das Ziel ist Portabilität: ein Entwurf, der auf das nächste Board mitzieht. Seiten beschreibt man in Prozent, und die Pixel setzt Target-XS, mit Absicht. Wer lieber jeden Pixel selbst setzt, findet dafür sehr gute
Werkzeuge; beides ergänzt sich.

Was die Displays oben zeigen, ist nicht für das Bild gezeichnet: Es ist die Ausgabe der App, die hier folgt, aus einem Satz Quellen, die Boards
in ihrer echten Größe zueinander (`tools/preview.py`, `tools/mkhero.py`).

## Die App von oben, vollständig

Das ist das ganze Programm:

```c
// Clock - this is the whole program
// Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
// (C) 2026 Thomas Walloschke, secon trust consult
#include "tgxs_lvgl.h"

void app_main(void) {
    tgxs_start();
    tgxs_lvgl_run(NULL, NULL, 0);
}
```

Das ist das ganze Design:

```yaml
# Clock - this is the whole design
# Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
app: clock
name: Clock
ui: lvgl
copyright: "(C) 2026 Thomas Walloschke, secon trust consult"
requires: [display, backlight, touch]
optional: [rtc, imu]
demo: {weather: "9° clear"}
idle:
  dim: {after: 2 min, to: 20}
  wake: [touch, imu, boot]
design:
  kind: regions
  min_px: {short: 240, long: 320}
  background: {file: silk.png, focus: [54, 49]}
  portrait: &page
    - {name: weather,   x: 5, w: 90, h: 8, gap: 3, show: "{weather}", color: "#FFFFFF"}
    - {name: time,      x: 3, w: 94, h: 38, gap: 16, show: "{time}", align: center, color: "#FFFFFF"}
    - {name: day,       x: 5, w: 90, h: 9, show: "{weekday}, {date}", align: center, color: "#FFFFFF"}
    - {name: copyright, x: 2, w: 96, y: 94, h: 5, away: {after: 10, back: [touch, imu]}}
  landscape: *page
  ergonomics: {profile: handheld, mode: report}
```

Und so kommt sie auf ein Board:

```
./build.sh --app clock ws28b            nur nach einer Änderung; die Images dieser App sind bei Target-XS dabei (Linux oder WSL unter Windows)
factory.cmd flash --app clock           stellt fest, welches Board es ist, und flasht das passende Image
```

Die Arbeit ist nicht verschwunden. Sie steckt in Target-XS und wird dort einmal je Board gemacht statt in jeder App neu: die Display-Treiber, zwei Arten Touch, die passenden Schriften, das
Bild, für jeden Bildschirm zugeschnitten und dort abgedunkelt, wo ein Text es braucht, die Uhr mit ihren Zeitzonen, das Licht, das zurückgeht, wenn niemand da ist. Lege dein
eigenes Bild an die Stelle von `silk.png`, dann ist es deine Uhr.

Das Wetter ist erfunden, und der Bildschirm sagt das auch. Target-XS hat noch keinen Funk; sobald es ihn hat, ändert sich die Quelle des Wertes und die Seite nicht.

**Was dieses Release kann:** Das [Datenblatt zu P1V1R20](docs/DATASHEET.de.md) ist eine Tabelle aller Merkmale, von den 598 Zeitzonen bis zur Stückliste, und kennzeichnet, was ein echtes Board noch nicht bestätigt hat.
Was noch offen ist, steht im [Testplan](docs/TESTPLAN.de.md).

**Ohne Board ausprobieren:** [docs/live-clock.html](docs/live-clock.html) oder für den Boardtest [docs/live.html](docs/live.html) herunterladen und im Browser öffnen. Die App läuft dort auf allen fünf Boards zugleich, und
du kannst auf die Bildschirme tippen.

## Wegweiser

| du willst | hier |
|---|---|
| wissen, was in welchem Board steckt | [docs/BOARDS.md](docs/BOARDS.md) |
| wissen, welcher Stecker, Akku oder Zusatz wo passt und welche Boards kommen | [docs/HARDWARE.md](docs/HARDWARE.md) (englisch) |
| Werks-Firmware sichern, Board bestimmen, flashen | [Sicherung](#vor-jedem-flashen-sicherung-der-werks-firmware) |
| die ersten Schritte im Browser gehen: Display-Test, Sicherung, erste App | [die Onboarding-Seite](#die-ersten-schritte-im-browser) |
| die Uhr stellen | `factory settime`, [Die Uhr](#die-uhr) |
| Akku oder ein Zusatzteil nutzen | [Zusatzteile und Akku](#zusatzteile-und-akku) |
| eine App schreiben, selbst oder mit einer KI | [Eigene App](#eigene-app-selbst-oder-mit-einer-ki) |
| wissen, was in einem Image steckt | [Woraus ein Image besteht](#woraus-ein-image-besteht) |
| Target-XS selbst ändern | die README in jedem Ordner (englisch), am besten zuerst [boards/esp32](boards/esp32/README.md) und [tools](tools/README.md) |
| ein Board, Teil oder einen Stecker ergänzen | Ende von [docs/HARDWARE.md](docs/HARDWARE.md#adding-something) |

Drei Ebenen: `catalog/` und `schema/` (Namen der Fähigkeiten, Formate; plattformneutral), `apps/` oder das
eigene Repo der App (`requires.yaml`; plattformneutral) und `boards/esp32/` (Board-Dateien, Boardprüfung,
Analyzer, Treiber; dazu `tools/factory.py`). Eine Ebene für eine andere Plattform (RP2040, Raspberry Pi, ...)
käme daneben und nutzte denselben Katalog. Erste Apps: Smoketest in diesem Repo (ein Boardtest) und später
MCS4-Twin.

English (Standard): [README.md](README.md)

## Das Studio: eine App ändern und sofort sehen

```
factory.cmd studio                      alle Apps: eine öffnen, eine aus einem anderen Ordner dazunehmen, eine neue anfangen
factory.cmd studio smoketest            die App, die bei Target-XS dabei ist
factory.cmd studio ..\meine-app         deine eigene App: ihr Ordner         (Linux, macOS: ./factory.sh studio ...)
```

![Das Studio: links eine Datei der App, rechts die App auf vier Boards, mit dem eben orange gemachten Balken](docs/studio.png)

Es öffnet sich eine Seite im Browser. Du brauchst kein Board, kein Kabel und keine Entwicklungsumgebung; der erste Start holt einen Compiler (etwa 100 MB) in diesen Ordner.

- **Rechts ist die App selbst**, kein Bild von ihr. Sie läuft auf jedem Board, zu dem sie passt, alle im selben Maßstab, und du kannst auf die Bildschirme tippen.
- **Links sind die Dateien, aus denen sie besteht**, mit ihrem Ordner und einer Zeile, wofür jede da ist. Klicke eine an und ändere sie.
- **Speichern, und wenige Sekunden später zeigen es alle Boards.** Die App beginnt dabei von vorn.

Zum Ausprobieren: Öffne `main/page_smooth.c`, suche `{0xFF0000, "R"}`, mach daraus `{0xFF8000, "O"}` und speichere. Tippe oben auf ein Board, dann bist du auf Seite 2: Der
rote Balken ist orange, auf allen vier. „Zurück zum Anfang“ macht es rückgängig.

**Die Aufteilung des Bildschirms änderst du nur in `requires.yaml`.** Ein Feld verschieben, vergrößern, löschen, an ein Teil des Boards binden (`when: imu`), einen festen
Text dazusetzen (`show: "Hallo"`): Der Code bleibt, wie er ist, und die App wird gebaut. Was nicht mehr zusammenpasst, steht in einfachen Worten da, zum Beispiel, dass
der Code noch in ein Feld schreibt, das du gelöscht hast, und wo. Die Kommentare in der Datei sagen, was jeder Wert bedeutet.

Bei einem Fehler im Code steht die Meldung des Compilers über dem Text und führt zur Zeile; die letzte gute App läuft weiter. Unter jedem Board siehst du, ob das Layout dort gut zu
lesen ist und welcher Text abgeschnitten wird. So ist eine Änderung auf vier Boards geprüft, bevor du eines flashst.

**Eine neue App** beginnt mit drei Feldern: Kurzname, Name auf dem Bildschirm, dein Name. Das Studio legt einen Ordner mit einer kleinen App an, die sofort läuft: eine Uhr mit einem Knopf.

**Viele Boards.** Vier sind zu sehen, möglichst verschiedene. Der Knopf *Boards* öffnet die Liste aller Boards, zum Suchen und Auswählen. Die Boards, die gerade niemand ansieht,
werden nach den anderen gebaut; ein Fehler auf einem davon wird also auch gemeldet.

**Lesen.** Eine `.md` der App erscheint so, wie sie gelesen werden soll; *Text* führt zur Quelle. Auf der ersten Seite steht ebenso das Modell, `docs/target-xs-model.md`.

Jeder andere Editor geht auch: Das Studio merkt, wenn eine Datei gespeichert wird. Die Seite ist nur von deinem PC erreichbar, fasst nur die Dateien der offenen App und den Ordner einer neuen an und ist nach
Strg+C weg. Nötig ist Chrome oder Edge ab 137, Firefox ab 153 oder Safari ab 27.

## Boards

Siehe [docs/BOARDS.md](docs/BOARDS.md) (erzeugt): Waveshare ESP32-S3-Touch-LCD-2.8B (`ws28b`) und -4.3B
(`ws43b`), Freenove ESP32 Display FNK0114B 2,8″ (`fnk0114b`) und FNK0114S 4,0″ (`fnk0114s`).

## Gerätedatei

Jeder Wert sagt, woher er stammt: `grade: vendor` (Herstellerunterlagen oder -beispiele), `measured` (an
unserem Board gesehen) oder `derived` (abgeleitet, noch nicht bestätigt). `tested` heißt: eines unserer Boards
hat es gefahren. `extends` übernimmt eine andere Datei, `replace` ersetzt ganze Abschnitte. `guard` beschreibt,
woran ein Programm das Board erkennt, bevor es irgendetwas treibt; `safety.never_drive` nennt Pins, die
nie getrieben werden (4.3B: RS485 und CAN).

Neues Board: ähnlichste Datei kopieren, Abweichungen eintragen, jeden Wert graduieren, dann
`python tools/tgxs.py check` und `python tools/tgxs.py docs`.

## Fähigkeiten und Apps: was für welches Board gebaut wird

- **Statisch (beim Bau).** `tgxs.py caps <id>` beschreibt ein Board mit einem Katalog von Fähigkeiten
  (display, backlight, backlight_dim, touch, sound, led, imu, rtc, psram, storage, battery, di, do, can,
  rs485), jede mit ihrem grade. Was eine App braucht, steht in `apps/<app>/requires.yaml`: `requires` und
  `optional`. Fehlt einem Board eine Pflicht-Fähigkeit, wird es mit Begründung übersprungen und hat kein Image
  in der Freigabeliste (`firmware/release_smoketest_<version>.json`). Optionales, das fehlt, wird gar nicht
  eingebaut: kein Code, kein Ersatz, keine Bildschirmzeile.
- **Dynamisch (zur Laufzeit).** Boardprüfung, dann wird jedes eingebaute Teil einmal versucht und gemeldet:
  `ok`, `no answer` oder `not readable` (angesteuert, aber nichts zurückzulesen). Die Laufzeit fügt nie etwas
  hinzu, sie meldet nur ein eingebautes Teil, das nicht antwortet.

Die Smoketest-App verlangt Display, Backlight und Touch; Ton, LED, Bewegungssensor, RTC und Akkuspannung sind
optional.

## Die ersten Schritte im Browser

[docs/onboard.html](docs/onboard.html) braucht keine Installation: Chrome oder Edge auf einem Computer oder Firefox ab 151, von der [Website](https://artkeller.github.io/Target-XS/docs/onboard.html?lang=de) oder von diesem PC mit
`factory.cmd onboard`. Sie ist eine **Vorschau**, für die Boards mit klassischem ESP32: das Yellow Board (getestet), beide Freenove-Boards (an den Boards noch nicht probiert).

**Zeig es auf deinem Board.** Unser kleines Programm geht in den Arbeitsspeicher des Boards und zeichnet ein Bild. Der Flash wird weder ausgelesen noch beschrieben. Um das Board zu erkennen, fragt die Seite den Chip nach seinem Typ und
sieht sich die Pins an. Deine App hält solange an und startet danach neu; was sie nicht gespeichert hat, ist weg, wie bei jedem Neustart. Mit dem Haken beim Beweis rechnet der Chip die Prüfsumme seines ganzen Flash aus, vorher und nachher.

**Lerne dein Board kennen.** Bild, Ecken und Farben: Ein Mensch sagt, was zu sehen ist, weil bei manchen Boards keine Messung verrät, welches Display darauf sitzt. Dann die vollständige Sicherung der Hersteller-Software, die auf deinen
PC geht und nirgendwo sonst hin; dann eine App; dann die Uhr. Ohne Sicherung wird nichts aufgespielt. Die MAC-Adresse deines Boards verlässt nie deinen Browser.

**Ein Board, das wir noch nicht kennen.** Die Seite zeigt, was sie gemessen hat: Chip, Flash, wie die Pins beschaltet sind. Wenn du magst, bereitet sie damit eine Nachricht bei GitHub vor; du liest sie dort und schickst sie selbst
ab. Wir versuchen, das Board so bald wie möglich aufzunehmen. MAC-Adresse und Seriennummer sind nicht dabei.

**Das Yellow Board** wird unter demselben Namen mit einem von zwei Displays verkauft und sagt nicht, mit welchem. Deshalb schickt die Kommandozeile jedes zuerst zum Arzt (`factory doctor`, `factory release`), und die Seite bittet dich,
hinzusehen. Es liegt quer: Hochkant wird sein Bild schon nach wenigen Grad Kippen milchig.

## Vor jedem Flashen: Sicherung der Werks-Firmware

Ein Board mit Datenkabel anstecken, dann (Windows: `factory.cmd`, Linux/macOS: `./factory.sh`):

```
factory.cmd ports                       die seriellen Ports; das Board ist mit "board?" markiert
factory.cmd backup                      liest das eine gefundene Board (bei mehreren: --port COM5 dazu)
factory.cmd list                        die Sicherungen; "ok" = vollständig, SHA-256 stimmt; in Klammern die App, die darin startet
factory.cmd verify                      die neueste Sicherung: Inhalt geprüft, Bereich für Bereich mit dem Board verglichen
factory.cmd analyze                     flasht den Board-Analyzer: welches Board ist das? stellt Uhr und Zeitzone
factory.cmd probe                       welches Board ist das? schreibt nichts, braucht keine Sicherung
factory.cmd flash                       Analyse, dann die Smoketest-App für das gefundene Board
factory.cmd flash ws43b                 schreibt firmware/smoketest_ws43b_P1V1R20.bin direkt, meldet dann die Boardprüfung der App
                                        (beides ohne Sicherung dieses Boards verweigert)
factory.cmd flash --app ..\meine-app    dasselbe für eine andere App, gebaut mit build.sh --app
factory.cmd settime                     stellt die Uhr des Boards von diesem PC und sagt, wie sie ging; flasht nichts, braucht
                                        keine Sicherung (Firmware ab P1V1R7 auf dem Board); --zone Asia/Tokyo: Das
                                        Board behält diese Zone, auch wenn ein anderer PC die Uhr stellt; --zone auto: Es
                                        folgt wieder der Zone des PCs
factory.cmd options                     sucht Teile, die du angesteckt hast, und merkt das Ergebnis am Board; flasht nichts,
                                        braucht keine Sicherung (Firmware ab P1V1R8 auf dem Board)
factory.cmd recal                       löscht das NVS des Boards (dort liegen Touch-Kalibrierung und Zeitzone), nach
                                        Eingabe von RECAL; das Board startet neu und kalibriert erneut. Nur bei einem Board,
                                        das laut Board-Datei kalibriert (die Freenove-Boards); die laufende App nennt das Board
factory.cmd restore                     die Sicherung des angesteckten Boards, nach Eingabe der letzten 4 MAC-Ziffern; bei mehreren fragt es, welche
factory.cmd log                         der serielle Log des Boards, ohne Reset (Strg+C beendet);
                                        mit --reset startet das Board neu und der Log beginnt beim Start
```

Der erste Start in einem Ordner legt die Python-Umgebung an und sagt Schritt für Schritt, was er tut: welches
Python er gefunden hat (3.10 oder neuer, Windows x64 oder ARM64; kein C-Compiler nötig), wohin die Umgebung
kommt (`_local/venv`) und jedes Paket, während es aus dem Internet geladen wird (ein bis zwei Minuten). Der
Download-Cache von pip liegt in `_local/pip-cache`, nicht in AppData. Jedes neu entpackte Release lädt neu.
Wer die Umgebung zwischen Releases behalten will, sagt wo: `set TGXS_ENV=D:\tools\tgxs-env` (Linux: `export
TGXS_ENV=...`); die Umgebung liegt dann in `<ordner>\tgxs-venv`, und ein späteres Release nutzt sie wieder,
solange `tools/requirements.txt` gleich ist. Ohne TGXS_ENV bleibt nichts außerhalb des Release-Ordners.

Wie viel die Werkzeuge sagen: `-q` nur Fehler und Exit-Code (Rückfragen bleiben), ohne Schalter eine Zeile je
Schritt und das Ergebnis, `-v` dazu alles von pip und esptool. `TGXS_VERBOSITY=quiet|normal|verbose` gilt für
eine ganze Kette, `-q`/`-v` gehen vor. `build.sh` kennt dieselben Schalter (`-v`: die ESP-IDF-Ausgabe auch auf
dem Bildschirm, nicht nur in den Logdateien).

Antwortet ein Board nicht: BOOT halten, RESET drücken, BOOT loslassen, nochmal starten. Ist der Port belegt:
seriellen Monitor oder Browser-Tab schließen, der ihn hält.

**Flashen behält das NVS.** `flash` und `analyze` schreiben das Image ohne die Datenpartitionen (NVS,
PHY-Daten), die das Board schon an gleicher Stelle und in gleicher Größe hat; eine Touch-Kalibrierung übersteht
so ein Update und den Analyzer. Beim ersten Flashen über die Werks-Firmware (andere Partitionstabelle) wird
das Image ganz geschrieben, das NVS beginnt leer. Bewusst neu kalibrieren: `factory recal` oder beim Start
einen Finger auf das Display legen.

`verify` beantwortet „stimmt diese Sicherung?“ in drei Schritten: Die SHA-256 der Datei ist die vom
Sicherungszeitpunkt; der Inhalt ist, was ESP-IDF schreibt (Bootloader mit Prüfsumme und SHA-256,
Partitionstabelle mit MD5, jedes App-Image mit Prüfsumme und SHA-256, Name und Version der App); mit
angestecktem Board rechnet der Chip die MD5 jedes Bereichs seines Flashs, das Werkzeug vergleicht sie mit der
Datei. Dabei werden keine Flash-Daten übertragen: Sekunden, auch wo das Lesen langsam ist. Bereiche, die die
Firmware im Betrieb schreibt (NVS, PHY-Daten, Dateisysteme), dürfen nach einem Reset abweichen; sie werden
genannt, nicht als Fehler gewertet. Ein Unterschied in Bootloader, Partitionstabelle, App oder außerhalb der
Partitionen ist ein Fehler.

Das Lesen schreibt nichts aufs Board. Nichts liest, brennt oder ändert eFuses, nichts braucht Secure Boot.
Alles bleibt in diesem Ordner (`_local/`, `backups/`; anderswo nur der Ordner, den du in TGXS_ENV nennst):
kein Autostart, kein sudo; der serielle Port ist nur offen, solange ein Befehl läuft. `factory.cmd` fragt, bevor es Python mit
winget installiert.

## Eigene App, selbst oder mit einer KI

Eine App ist ein eigener Ordner - und ein eigenes Repository - mit `requires.yaml` und ihren C- oder C++-Quellen in `main/`. Keine Build-Dateien, keine Pins,
keine Größen: Das Manifest sagt, was die App braucht und wie ihr Bildschirm aufgeteilt ist, in Prozent; den Rest bringt Target-XS.

| was | wo |
|---|---|
| die ganze Beschreibung: Regeln, Manifest, Design, Schriften, Schnittstellen, eine kleine vollständige App | [docs/target-xs-model.md](docs/target-xs-model.md) (englisch) |
| der Prompt für eine KI: ein fester Rahmen und ein Teil für deine App | [prompt/app-prompt.de.md](prompt/app-prompt.de.md), [English](prompt/app-prompt.md) |

**Mit einer KI:** Prompt kopieren, Teil B ausfüllen, `docs/target-xs-model.md` anhängen. Die KI antwortet erst mit einem Konzept; nach „go“ liefert sie die
Dateien. Leg sie in einen Ordner neben diesen, dann:

```
./factory.sh fits ../meine-app                  welche Boards passen, Layout und Urteil auf jedem
./factory.sh studio ../meine-app                ihre Dateien neben der App selbst, die auf jedem Board läuft: ändern, speichern, sehen
./factory.sh preview ../meine-app               dasselbe als Bilder, mit Bericht: erst ansehen, dann flashen
./build.sh --app ../meine-app --all             die Images, nach ../meine-app/firmware
./factory.sh flash --app ../meine-app           bestimmt das Board und flasht das Image dafür
```

und gib der KI zurück, was sie sagen. `studio` und unter Windows auch `preview` holen sich ihren Compiler einmal selbst (etwa 100 MB); unter Linux nutzt
`preview` gcc. Alles liegt in `_local/`, installiert wird nichts.

**[Das Studio](#das-studio-eine-app-ändern-und-sofort-sehen)** zeigt sie beim Schreiben auf jedem Board. `./factory.sh live ../meine-app` macht daraus eine Datei, die
ohne Internet öffnet, zum Weitergeben oder für eine Website.

Die App ist C mit einer Endlosschleife, wie auf dem Board. Wo sie wartet (`tgxs_wait()` oder in `tgxs_lvgl_run()`), gibt sie an den Browser ab und macht im
nächsten Bild an derselben Stelle weiter. Zu sehen sind der Bildschirm und was ein Finger bewirkt, nicht das Tempo eines Boards und nicht seine anderen Teile.

**Was eine App außer LVGL nutzen kann:** Quellen, die sie mit einem anderen Programm teilt (`sources: [../core]`), einen Worker-Task neben
dem Bildschirm mit Ringpuffern zur Übergabe (`tgxs_worker.h`), Tonmuster, die nie warten (`snd_pattern`), mehrere Finger (`touch_points`), einen
Filter für die erste Berührung eines dunklen Bildschirms, QR-Codes, Bilder als C-Arrays und 3 MB (Freenove) oder 6 MB (Waveshare) für das Image.
`tgxs_mem()` sagt, was frei ist.

**Für größere Apps:** ein Tastenfeld (`keys: {cols: 4, rows: 5}`), in dem jede Taste einzeln als Berührungsziel beurteilt wird; Fließtext
(`flow`), der unter einem Finger scrollt, mit Zoomstufen ab dem ergonomischen Minimum; eigene Schriften der App (`fonts:`, erzeugt mit
`tools/mkuifont.py --own`); und Sonderfreigaben, die nur zu einer App gehören, in `approved-deviations/` neben ihrem Manifest.

**Was eine App belegt:** Jeder Build schreibt einen Bericht neben das Image, `firmware/<app>_<board>_<version>.size.md`: Flash je Teil und Schrift,
fester Speicher, Stacks. Die Symbole von LVGL (`LV_SYMBOL_...`) kommen nur ins Image, wenn die App welche zeichnet (`signs:` im Manifest sagt es, wo die
Quellen es nicht zeigen). Die Stacks sind nach Messung bemessen (`boards/esp32/app/stacks.yaml`: höchster Verbrauch auf einem Board plus die Hälfte,
mindestens 2 KB Reserve); braucht eine App mehr, fordert sie es mit `stack: 10240` an.

**LVGL.** Eine App mit `ui: lvgl` bekommt LVGL 9.4.0, einmal von GitHub nach `_local/` geholt und gegen seinen Commit geprüft. Jede Region des Layouts
nennt ihren längsten Text; der Resolver nimmt die größte Schrift, in die er passt, und beurteilt Lesbarkeit und Berührflächen auf jedem Board.

Ein Projekt, das nur die Board-Daten will (MCS4-Twin), erzeugt sie wie bisher aus seinem Manifest:
`python tools/tgxs.py gen ws28b out/gen --manifest ../mcs4-twin/esp32/requires.yaml`. Board-seitige Einstellungen einer App bleiben in der
Board-Datei unter `apps:`. Die genutzte Version von Target-XS wird in der App festgehalten.

## Smoketest-App

Zwei Seiten mit demselben Inhalt: Seite 1 direkt gezeichnet, in Klötzchenschrift; Seite 2 mit LVGL, um zu zeigen, wie glatt es geht. **Ein Tipp
auf den Kopf wechselt die Seite.**

Ein Programm für alle Boards: erst die Boardprüfung (schlägt sie fehl, wird nichts getrieben und der Grund
auf die serielle Konsole geschrieben), dann Farbbalken mit Namen, Boardname, Version und Teststatus, Marken
in den Ecken, ein Punkt, der dem Finger folgt (resistive Panels: einmal die vier Ecken antippen, in NVS
gespeichert, auch über ein Update; neu: Finger beim Start oder `factory recal`), Backlight-Rampe, LED-Wechsel, Piep beim Start und bei Berührung, je eine Zeile für
Bewegungssensor und RTC (Ortszeit; `RTC --:--:-- factory settime` in Orange: die Uhr muss gestellt werden; zwei von
acht Sekunden steht dort, ob die RTC-Batterie hält, sobald das feststeht) - alles nur, wo es eingebaut ist -, Copyright unten links. Auf der
seriellen Konsole: die eingebauten Teile mit Zustand und grade und der nie genutzte Teil des Stacks.

## Die Uhr

**Die RTC hält UTC. Die Ortszeit wird bei jeder Anzeige aus der Zeitzone berechnet**, die Sommerzeit läuft also von
selbst mit, auf jedem Board und weltweit. Eine Uhr, die ein früheres Release auf Ortszeit gestellt hat, wird beim
ersten Start auf UTC umgeschrieben.

**Die Zeitzonen** sind die IANA-Datenbank mit 598 Namen (`Europe/Berlin`, `Asia/Kathmandu`, ...). `tools/mktz.py`
macht daraus `catalog/timezones.json`, die Tabellen der Boards und die Webseite; keine Regel ist von Hand
eingetragen. Zonen, deren Umstellungen keiner Regel folgen (Kuba, Gaza, Hebron), führen sie einzeln. Ein Workflow
sucht jede Woche nach einem neuen IANA-Release, vergleicht jede Zone mit der Referenz und öffnet einen Pull Request
(einmal je Repository: GitHub Actions das Anlegen von Pull Requests erlauben). Ein Board mit älterer Firmware
übernimmt eine neuere Regel mit `settime` vom PC.

**Stellen.** USB bringt von sich aus keine Uhrzeit mit, am PC muss etwas sie schicken: `factory settime`, nebenbei
auch `analyze`, `flash` und `log`; ohne Installation `docs/settime.html` in Chrome oder Edge, geöffnet von einem
Webserver (GitHub Pages). Nichts läuft im Hintergrund, der Port ist danach wieder frei. `settime` sagt zuerst, wie
die Uhr ging:

| Meldung | Bedeutung |
|---|---|
| the RTC had stopped | nie gestellt oder ohne Strom: keine Batterie, leer, kein Kontakt |
| ganze Stunden vor oder nach | als Ortszeit gestellt oder von einer Uhr in einer anderen Zone |
| Sekunden oder Minuten vor oder nach | Drift des Quarzes seit dem letzten Stellen |

Es gilt die Zone des PCs, außer das Board behält eine eigene (`--zone Asia/Tokyo`); mit `--zone auto` folgt es wieder der Zone des PCs. Ein Board ohne RTC (Freenove) behält die
Zeit bis zum nächsten Neustart. Ein Board, das seine Zeit verloren hat, sagt das, statt eine falsche zu zeigen.

**Die RTC-Batterie.** Kein Board hier hat einen Anschluss, der sie misst. Die Firmware beurteilt sie an ihrer Wirkung:
*missing or empty*, wenn eine gestellte Uhr ihre Zeit verloren hat, *ok*, wenn sie ohne Strom am Board weiterlief.
Im Betrieb schreibt der Uhrdienst alle 10 s die Zeit in die unbenutzten Alarmregister der RTC; die Lücke beim nächsten
Start ist die Zeit ohne Strom. Sie zählt ab 5 Minuten (Restladung in Kondensatoren kann die Uhr eine Weile tragen),
wo das Board erkennt, dass der Strom weg war (2.8B: der Expander hat wieder seine Einschaltwerte), sonst ab einer
Stunde (4.3B). Dort kann ein Board, auf dem länger andere Firmware lief, für ausgeschaltet gehalten werden. Die 2.8B
hat einen Stecker für eine wiederaufladbare Zelle, die 4.3B einen Halter; welche Zelle passt und was zu beachten ist,
steht in [docs/HARDWARE.md](docs/HARDWARE.md).

Eine App nutzt das alles über `boards/esp32/timekeep` (`tk_start()`, `tk_local_text()`, `tk_battery()`).

## Zusatzteile und Akku

**Zusatzteile.** Ein Akku-Messchip am I2C-Anschluss gehört zu keinem Board, aber jedes Board mit freiem I2C kann einen
bekommen. `catalog/options/` beschreibt solche Teile, jede Board-Datei sagt, ob ihr I2C erreichbar ist und welche
Adressen belegt sind. `tgxs.py options` zeigt daraus, was wo passt - bevor etwas angesteckt wird.

Der Analyzer sucht sie nach drei Regeln: nie auf einer Adresse, die das Board selbst nutzt (auf der 4.3B belegt der
Expander 0x20-0x27 und 0x30-0x3F, ein Zugriff dort könnte seine Ausgänge schalten); er liest nur die Kennung; einmal.
Das Ergebnis bleibt als Profil am Board, eine App liest das Profil und sucht nie selbst. Später etwas angesteckt:
`factory options`. „no answer“ heißt: nicht da - oder kein Akku angeschlossen, denn der Messchip lebt vom Akku.

Erster Eintrag: MAX17048 (Adafruit 5580). **Ungetestet**: Der Treiber kennt bisher nur einen Ersatz im Emulator.

**Akku.** Der Smoketest zeigt ihn zwei von acht Sekunden in der RTC-Zeile und alle 5 s im Log: `BAT 3.87 V discharging`,
mit Messchip `BAT 3.87 V 65% -8.3%/h`. Die 2.8B braucht dafür nichts Zusätzliches (GPIO4 hinter 200 / 100 kOhm); ein
Messchip hat Vorrang. Die Tendenz ist eine Gerade durch die letzten zehn Minuten und kommt frühestens nach dreien, nur
wenn sie klar über dem Rauschen liegt. Unter 3,7 V folgt bei fallender Spannung eine grobe Restzeit. Zu wissen: Eine
geänderte Last (Bildschirm an oder aus) verschiebt die Spannung ebenfalls und kann einige Minuten wie eine Tendenz
aussehen; und ohne Akku kann der Lader seinen Ausgang bei 4,2 V halten, was wie ein voller Akku aussieht.

## Bauen

Fertige Images liegen in `firmware/` (Schreibadresse in der `.json`: 0x0 beim ESP32-S3, 0x1000 beim ESP32).
Gebaut mit ESP-IDF 5.5.6 unter Linux. Selbst bauen (Linux oder WSL unter Windows; ein build.cmd gibt es noch
nicht): `./build.sh <id>` oder `--all` (schreibt auch die Freigabeliste; übersprungene Boards mit Grund).
`build.sh` nimmt ESP-IDF von `idf.py` im PATH, sonst aus `IDF_PATH`, sonst aus seiner Kopie in `_local/`. Gibt
es nichts davon, installiert es ESP-IDF 5.5.6 einmalig selbst nach `_local/esp-idf` (Werkzeuge in
`_local/esp-tools`) und sagt, was es tut (braucht git, python3 mit venv, die Bibliothek libusb-1.0 und Internet;
kein sudo, nichts außerhalb des Ordners; einige GB). Eine andere ESP-IDF-Version baut auch, mit Warnung: deren Images sind nicht
byteidentisch mit den freigegebenen. Ein selbst gebautes Image ist eine
eigene Version (Name und Version siehe NOTICE.md). Nutzung der Images auf eigenes Risiko.

**Unter Windows** läuft es in WSL. Einmalig, in Ubuntu (tippe `wsl`): `sudo apt install git python3 python3-venv libusb-1.0-0`. Der Ordner darf derselbe sein wie unter Windows,
als `/mnt/c/Users/...`; jedes System hat dort seine eigene Python-Umgebung. Schneller geht es im Heimordner von Ubuntu. Findet `factory flash` kein Image deiner App, nennt es
die beiden Zeilen, die du tippen musst.

### Woraus ein Image besteht

Neben jedem Image liegt seine Software-Stückliste (SBOM), `<image>.cdx.json` (CycloneDX 1.6, mit den Eigenschaften der BSI-Richtlinie TR-03183-2), und bei den
freigegebenen eine Seite zum Ansehen, `<image>.sbom.html` (CycloneDX Sunshine; eine Datei, öffnet ohne Internet).

Sie zählt nicht auf, was drin sein könnte. Der Linker sagt, welche Objektdateien wirklich im Image sind, der Compiler, aus welcher Quelle jede stammt, und die
Quelle, unter welcher Lizenz sie steht. Bei jedem Teil steht, wie viele Bytes davon geblieben sind (`tgxs:bytes`). Eine fertige Bibliothek, die niemand
beschrieben hat, hält den Build an.

- Der Zeitstempel ist das Datum des Releases; dieselben Quellen ergeben dieselbe SBOM.
- Schwachstellen stehen nicht darin. Sie ändern sich, das Image nicht. Die Seite zählt sie, und ihre Nullen heißen „nicht nachgesehen“.
- Der Chip, sein ROM und die anderen Teile des Boards stehen nicht darin. Sie gehören zum Board, nicht zum Image.
- Bei einer eigenen App kommt die Lizenz aus der Zeile `SPDX-License-Identifier` in ihren Quellen. Fehlt sie, steht dort „not stated“.

Die SBOM-Dateien darf jeder für alles verwenden (CC0 1.0). `build.sh` schreibt die SBOM zu jedem Image, mit `--all` auch die Seiten.

### Woraus ein Board besteht

[docs/BOMS.md](docs/BOMS.md) listet die Teile jedes Boards, `boms/*.cdx.json` ist dasselbe für Programme. Ausgangspunkt ist, was ein echtes Board geantwortet hat: Chip und
Revision, Flash, Display- und Touch-Controller, die Adressen auf dem I2C-Bus. Was sich nicht fragen lässt, kommt aus dem Schaltplan des Herstellers. Bei jedem Teil
steht, was davon zutrifft. Das kann auseinandergehen: Der Schaltplan des Waveshare 2.8B nennt ein Flash von Winbond, unser Board hat eines von XMC.

Die **Integration BOM** führt beides zusammen: `<image>.<variante>.integration.cdx.json` neben jedem Image einer App sagt, welches Image auf welchem Board läuft, nennt
SBOM und Board-Stückliste mit Nummer und SHA-256 und sagt zu jedem Teil, ob dieses Image es benutzt.

- Keine Board-Liste ist vollständig, und die Datei sagt das auch: Widerstände, Stecker und das Glas des Displays fehlen.
- Nichts darin unterscheidet dein Board von einem anderen derselben Art: keine MAC-Adresse, keine Seriennummer.
- Schwachstellen stehen in keiner der drei Listen. Sie gehören in ein VEX-Dokument, das per BOM-Link auf jedes Teil zeigen kann.

## Was getestet ist (P1V1R20)

- P1V1R20 auf dem Yellow Board (01.01.2027, von Hand, Bild noch hochkant): Display-Test, Sicherung, Uhr und Smoketest, Kalibrierung, LED, Uhr stellen, alles aus dem Browser. Das Lesen lief mit 230.400 Baud bis etwa zur Hälfte und dann
  langsamer: Die Seite schaltet von selbst zurück. **Offen, auf den Boards:** das Bild im Querformat, die weckende Berührung, „Zeig es auf deinem Board“, die Seite mit beiden Freenove-Boards.
- P1V1R20, in den Tests: Die Onboarding-Seite in Chrome gegen einen emulierten ESP32: jede Antwort, ein falsches Board, ein gezogenes Kabel, ein beschädigtes Stück Bild; „Zeig es auf deinem Board“ lässt jedes Byte des Flash, wie es war,
  und der Bootloader bekommt keinen Befehl, der ihn liest oder beschreibt. Ein quer gehaltenes Board zeigt das Bild bei jeder Spiegelung richtig herum. Die Seite der Uhr steht beim Ziehen still, auf allen fünf Boards.
- P1V1R20: die Website (`tests/test_site.py`): jeder Link, die 26 Zeilen gegen die Dateien der Uhr, die Uhr läuft auf fünf Boards in drei Sprachen, auch in der Breite eines Handys. **Offen:** online.
- P1V1R19: Dimmen, Schlafen und Aufwachen in der Vorschau auf allen vier Boards (`tests/test_idle.py`): Die Berührung, die weckt, drückt nichts; eine App kann widersprechen und sich zu
  einer Zeit wecken lassen. In QEMU schläft die Firmware so weit ein, wie der Emulator folgen kann; den Schlaf des Chips kennt er nicht. **Offen, auf den Boards:** der Schlaf selbst und
  jeder Weg heraus: Berühren, Bewegen, BOOT; vor allem das Bild danach auf den beiden Boards mit RGB-Panel.
- P1V1R19: eine App, gebaut mit ESP-IDF 5.5.6, wie dessen Installer es unter WSL auf Windows ARM64 einrichtet (Ubuntu 26.04, Python 3.14; esptool 4, esp-idf-size 1), auf einem echten PC
  und mit Ersatzprogrammen in `tests/test_buildtools.py`: Das Image ist Byte für Byte dasselbe wie mit den neueren Helfern.
- P1V1R19: `tests/test_clockapp.py`: Was diese Seite abdruckt, ist das, was läuft; jeder Text der Uhr hebt sich auf allen vier Boards mindestens 4,5 : 1 von seinem Bild ab.
- P1V1R18: in der Vorschau: Die Copyright-Zeile rutscht nach ihrer Zeit weg, der Streifen bleibt, ein Finger am unteren Rand holt sie zurück; Boardnamen jeder Länge. Das Studio in
  Chrome: die erste Seite, eine neue App, eine `.md` mit Tabelle, Listen und Links, 24 Boards, von denen vier zu sehen sind. **Offen, auf den Boards:** wie hell die LED bei
  `led: {max: 40}` ist, und ob Bewegen des ws28b die Copyright-Zeile zurückholt.
- P1V1R17: `tests/test_cleaner.py`: der Smoketest, nur in `requires.yaml` geändert (ein Feld an ein Teil gebunden, gelöscht, umbenannt, neu) und jedes Mal übersetzt; 17
  Fehler, jeder mit einer verständlichen Meldung auf Englisch und Deutsch; eine App mit `#if` wird weiter gebaut. `docs/settime.html` in Chrome mit einem Ersatz für das Board.
- P1V1R16 auf den Boards (2026-12-30): das Studio mit seinen Dateien unter Windows ARM64; `factory options` nennt Board und Anschluss am Freenove 4,0″ und am 4.3B.
- P1V1R16: Das Studio mit seinen Dateien, in Chrome: ändern, speichern, ein Fehler und seine Zeile, zurück zum Anfang; es schreibt nichts außerhalb der App und nichts
  für die Seite eines anderen.
- P1V1R16: Board-Stücklisten und Integration BOMs gegen das Schema von CycloneDX 1.6; jede Verknüpfung stimmt in Nummer und SHA-256; ein Board, das anders antwortet,
  ergibt eine andere Liste. I2C des Freenove 4,0″ mit einem Ersatz für den Messchip. **Offen:** ein echtes Teil am Stecker P4.
- P1V1R15 auf den Boards (29.12.2026): die Live-Seite; das Studio unter Windows ARM64, eine Datei geändert und zurückgeändert; das Ergebnis von `factory flash` auf einem Freenove; `probe`.

- P1V1R15: Die Live-Vorschau in Chrome 159, alle vier Boards zugleich: beide Seiten des Smoketests, das Tippen auf den Kopf, der Punkt unter dem Finger; eine
  C++-App mit Worker; das Studio mit einer gespeicherten Datei, einem Tippfehler und seiner Korrektur. Mit Python für Windows (x64, unter Wine) entstehen Byte
  für Byte dieselben Programme wie unter Linux. In QEMU: Die Probe für den ESP32-S3 sagt ohne Seriell-Brücke nichts auf dem UART; ein Wort vom PC,
  während die App startet, hält sie nicht an.
- P1V1R14 an den Boards (28.12.2026): Das Image für das ws28b, absichtlich auf ein ws43b geflasht, hält bei der Boardprüfung an („GPIO 15 not pulled up“) und
  steuert nichts an; mit dem richtigen Image läuft das Board wieder. Smoketest mit dem kleineren Stack auf ws43b und fnk0114s, 3120 und 4736 von 7168 Bytes nie
  benutzt; der Ton-Task erstmals gemessen, 580 von 3072 Bytes benutzt; der Analyzer mit korrigiertem Lesen. Die Vorschau lief unter Windows ARM64.
- P1V1R14: Die SBOM aller acht Images gegen das Schema von CycloneDX 1.6; in den Tests gehört jede zu dem Image daneben, jedes Teil hat Version, Anbieter, Lizenz und
  Bytes, die Teile ergeben zusammen das Programm, und die Seiten laden nichts aus dem Internet. Dazu die SBOM einer eigenen App (C++, Quellen außerhalb ihres Ordners).
  Die Images selbst unterscheiden sich von P1V1R13 nur in der Version; an den Boards gibt es nichts Neues auszuprobieren.
- P1V1R13, in QEMU: Die Probe wird in den RAM eines emulierten ESP32 und ESP32-S3 geladen, meldet sich in allen drei Arten zu fragen, und jedes Byte des
  Flashs ist wie zuvor. In den Tests: Bei allen vier Boards sagen schon die Pins allein, welches es ist, kalt und warm; weicht ein Pin ab, wird nichts gefragt.
  Auf unseren vier Boards (28.12.2026): sechs Proben, auch über die eigene USB-Verbindung der ESP32-S3-Boards; jeder Marker gleicht dem des Analyzers, alle werden als die
  freigegebenen Varianten erkannt, und nach einem Reset lief auf jedem Board die Firmware von vorher. Der Analyzer notiert außerdem die Antwort auf die Panel-Frage des
  jeweils anderen Freenove-Boards; die Probe fragt nur das Board, das passt.
- P1V1R12: 19 Fingerabdrücke unserer vier Boards, am 28.12.2026 mit P1V1R11 aufgenommen, werden alle als die freigegebenen Varianten erkannt, ob vorher
  der Smoketest lief oder nicht. In den Tests: Ein anderer Flash-Hersteller, Pin, Panel oder Teil am Bus geht zum Arzt; erst wird ein Gerät freigegeben, dann alle
  seiner Art; kein Board und keine Variante ist mit einer anderen verwechselbar; Symbole und Stacks. Die Stackgrößen stammen aus den Logs der vier
  Boards vom selben Tag. **An den Boards: offen** - der Analyzer mit dem korrigierten Lesen, der Smoketest mit kleinerem Stack, der Stack der Ton-Task.
- P1V1R11 läuft auf den Boards (28.12.2026; Fließtext und eigene Tasten dort nicht probiert). In den Tests: Das Tastenfeld wird Taste für Taste beurteilt und auf allen vier Boards lückenlos geteilt; eine Sonderfreigabe der App deckt ihre
  Tasten und verfällt, wenn sie kleiner werden; die Zoomstufen beginnen beim Minimum; eine App mit Tasten, Fließtext und eigener Schrift ist in der Vorschau
  bedient, für alle vier Boards gebaut und in QEMU gelaufen. Der Analyzer nimmt in QEMU den Fingerabdruck eines ihm unbekannten Boards auf. `list` findet
  Sicherungen, deren MAC Buchstaben enthält.
- P1V1R10 läuft auf den Boards (27.12.2026; mehrere Finger nicht probiert). In den Tests: beide Seiten des Smoketests auf allen vier Boards, kein Element fällt durch; die Copyright-Zeile überall in Mikroschrift
  (Großbuchstaben 1,16 bis 1,24 mm); der Ringpuffer zwischen den Kernen mit zwei Millionen Einträgen und einer Prüfung auf Data Races; eine C++-App
  mit geteiltem Kern, Worker, QR-Code und Bild, für alle vier Boards ohne Warnungen gebaut. In QEMU auf einem Ersatz-Board: Smoketest, eine LVGL-App
  und die C++-App starten, laufen und beantworten `settime`; der Worker zählt auf dem zweiten Kern.
- Apps (P1V1R9), in den Tests: Regionen auf allen vier Boards, Ortszeit für 20006 Zeitpunkte in 598 Zonen, das Modell-Dokument gegen
  seine Quellen, die Vorschau mit Antippen. In QEMU auf einem Ersatz-Board: Smoketest und eine LVGL-App starten, laufen und
  beantworten `settime`; ohne PSRAM lässt die LVGL-Test-App rund 250 KB Speicher frei. Die Bilder des Smoketests sind die von P1V1R8, bis
  auf die Version. **An den Boards: offen** - der Smoketest nach dem Umzug seiner Treiber, LVGL mit Bild, Touch und Tempo.
- Zusatzteile und Akku, in den Tests: Auf keinem Board wird je eine belegte Adresse angesprochen; der Messchip direkt und
  hinter einem Adressumsetzer gefunden, ein fremdes Teil erkannt; die Tendenz an 6000 simulierten Kurven. In QEMU der
  echte Code und das echte `factory options` mit einem Ersatz für den Chip über vier Starts. **An den Boards: offen** -
  die Spannung der 2.8B gegen ein Multimeter, die Tendenz mit echtem Akku und echter Last, ein echter MAX17048.
- In den Tests: Das aufgelöste Smoketest-Layout ist auf allen vier Boards dasselbe, das die App vorher selbst
  berechnet hat; Zeilen weichen nach Rang, wenn der Farbblock unter seinen Anteil fällt; ein Board mit
  unpassendem Seitenverhältnis oder unter dem Raster wird abgelehnt; die Vorschau zeichnet mit dem
  Zeichencode der App ein Bild je Board.
- Erstes Ergebnis (Nenndiagonalen, vorläufig 400 mm): Großbuchstaben 15,1-15,3′ auf der 2.8B und beiden
  Freenove-Boards, 20,1′ auf der 4.3B. 400 mm und 16′ waren synthetische Werte; der Leseabstand ist jetzt mit
  300 mm entschieden (Hausstandard): dort 20,2-20,4′ und 26,8′ (4.3B). Als genehmigte Abweichungen
  entschieden: die Schrift unter der Empfehlung 22′ auf der 2.8B und den Freenove-Boards (Skalierung 3 und 2
  abgelehnt), die Eckmarken der Kalibrierung mit 3,5 mm statt 12 mm (68 und 69 px abgelehnt). Offen:
  Auf Seite 1 ist der Boardname auf 240 und 480 Pixel breiten Panels abgeschnitten (Seite 2 bricht ihn um); auf Seite 2 liegen einige Zeilen der
  2,8″-Boards unter der Empfehlung von 22′, keine unter dem Minimum von 16′.
- In den Tests: abgelehnte Vorschläge werden mit Kennung gemeldet; ein Element, das schlechter als der
  eingefrorene Wert wird, lässt die Freigabe erlöschen; ein anderer Governance-Ordner urteilt nach seinen
  Werten; ein Ordner ohne Policy wird abgelehnt.

- Im Emulator (QEMU): Das erste Flashen über fremden Flash schreibt das Image ganz; ein Update behält NVS und
  PHY-Daten byteidentisch und schreibt die App; `recal` ohne RECAL löscht nichts, mit RECAL genau die
  NVS-Partition; Analyzer und Smoketest haben dieselben Datenpartitionen. An den Boards: offen.
- `recal` im Emulator: abgelehnt bei einem unbenannten Board und bei einem ws43b (kapazitiv), ausgeführt bei
  einem fnk0114b. `-q`, normal und `-v` gegen den Emulator: 1, 4 und 35 Zeilen für denselben Flash.
  `factory.cmd` selbst ist hier nicht getestet (kein Windows); `factory.sh` und `build.sh` auf allen drei
  Stufen unter Linux.
- `build.sh` ohne ESP-IDF auf dem Rechner: hat ESP-IDF 5.5.6 nach `_local/` installiert und das ws28b-Image
  byteidentisch zum freigegebenen gebaut (Linux, 2026-12-26). Der Schritt für fehlendes cmake/ninja: deren
  Download getestet, kein Build auf einem Rechner ohne sie.

Gemessen heißt: an unseren Boards oder im Emulator gesehen, am genannten Tag; alles andere ist als offen markiert.

- In den Tests (jedes Release): alle vier Boards bestehen `tgxs.py check`; Katalog, App-Schema und
  Board-Dateien stimmen überein; Smoketest passt auf alle vier Boards, die RTC ist nur auf den Waveshare-Boards
  eingebaut, der Bewegungssensor nur auf der 2.8B; ein Testboard ohne Touch (nur in den Tests) wird mit
  „requires touch, board has none“ übersprungen und bekommt kein Image; eine Anforderungsdatei außerhalb dieses
  Repos (`--manifest`) wird gleich entschieden. Die Images bauen ohne Warnungen und reproduzierbar (frisch
  entpackt in einem anderen Ordner: dieselben Images Byte für Byte).
- In QEMU (emulierter ESP32): Sicherung Byte für Byte, Liste, Flashen ohne Sicherung und für den falschen Chip
  verweigert, Flashen mit den Teilen an ihren Adressen, Wiederherstellen bei falscher Bestätigung verweigert und
  bei richtiger Byte für Byte; der ESP32-Analyzer meldet ohne Panel „none“; die
  Boardprüfung stoppt die App, wenn kein Panel antwortet. Stack in QEMU: Smoketest nach der Boardprüfung 1952
  Bytes genutzt, der Analyzer 2080.
- An unseren Boards (25.12.2026), jeweils über `factory flash` (der Analyzer hat das Board erkannt, dann wurde
  sein Smoketest-Image geschrieben), gelesen mit `factory log`:
  - (P1V1R1, vor dem Uhrdienst) die Startmeldung entspricht der statischen Entscheidung, jedes eingebaute Teil `ok` oder `not readable`,
    keines `no answer`; beide Waveshare-RTCs wurden gestellt und zurückgelesen;
  - Stack im Betrieb: 2240 Bytes genutzt auf den Freenove-Boards, 2432 auf der 4.3B, 2456 auf der 2.8B; die
    Smoketest-App hat danach 4096 Bytes, der Analyzer behält 8192, bis seine eigene Zahl auf den S3-Boards vorliegt;
  - 4.3B: Bild, Touch (GT911), Hintergrundbeleuchtung, RTC; der Panel-Reset ist EXIO3 am CH422G;
  - 2.8B: Touch, Ton, Bewegungssensor und RTC antworten; MCS4-Twin läuft ebenfalls auf diesem Board;
  - Freenove 2,8″ FNK0114B: Boardprüfung (Panel-Kennung 81 81 B3), Bild, Ecken, Farben mit RGB, Kalibrierung,
    Touch, LED;
  - Freenove 4,0″ FNK0114S: Boardprüfung, Bild und Farben (BGR, gespiegelte Spalten), Touch nach Kalibrierung
    an den vier Ecken bis an alle Ränder; die Ecken brauchen beim Kalibrieren kräftigen Druck mit dem Stift.
- Flash lesen: am Windows-ARM64-Notebook scheitert das Lesen bei 460800 und 921600 Baud („Corrupt data“), über
  den CH340 wie über den eigenen USB des S3, an zwei Anschlüssen und auch unter WSL; Schreiben mit 921600
  funktioniert. Die Sicherung schaltet auf 230400 herunter, das liest dort sauber. Die Ursache ist offen.
- Die Uhr (P1V1R7), in den Tests: alle 598 Zonen, 27478 Umstellungen bis 2099, mit dem Code der Boards gegen Pythons
  zoneinfo, jeweils auf die Sekunde; beschädigte und unmögliche Zeilen abgelehnt; RTC-Register hin und zurück bis
  2099; das Batterie-Urteil in 12 Fällen. In QEMU der echte Uhrdienst und das echte `factory settime` mit
  nachgebildetem RTC-Chip über vier Starts: nie gestellt, zwei Stunden weitergelaufen, Zeit verloren, Ortszeit.
  Die Webseite gegen ein nachgebildetes Board in Chromium. An den Boards: offen, vor allem das Batterie-Urteil
  (echte Zellen, die 300 s, der Expander der 2.8B) und der Stack der Uhr-Task dort.
- Offen: der Stack des Analyzers auf den S3-Boards (`factory analyze` gibt `analyzer stack: ...` aus); der
  Smoketest-Stack bei einer neuen Touch-Kalibrierung auf den Freenove-Boards (Finger beim Start auf dem Bildschirm).

## Der Resolver: Design, Board und Ergonomie

Eine App gibt ihr **Grunddesign auf einem abstrakten Bildschirm** vor (`design:` in `requires.yaml`):
Proportionen (ein Raster), erlaubtes Seitenverhältnis, Skalierung, Schrift, die Zeilen oben und unten, den
**flexiblen Bereich**, der verhandelt wird (Mindestanteil der Höhe; gierig oder nicht), und welche Zeilen bei
Knappheit zuerst weichen. Die reale Größe des Panels kennt die App nicht.

`tools/resolve.py` bildet das Design auf jedes Board ab und beurteilt das Ergebnis: Höhe der Großbuchstaben
als Sehwinkel beim Leseabstand, Berührflächen in mm je nach Lage, und ob jede Zeile in die Breite passt.
Urteil je Element: ok, warn (unter der Empfehlung), fail (unter dem Minimum), jeweils mit einem Vorschlag mit
fester Kennung (`<board>/<element>/<vorschlag>`). Im Modus `report` wird wie entworfen gebaut und das Urteil
gemeldet; `enforce` würde den Vorschlag bauen. Das Ergebnis steht in `devapp.h`, die App zeichnet danach.

### Governance

Die Werte, nach denen der Resolver urteilt, und die Entscheidungen dazu stehen in `governance/`:
`policies/ergonomics-governance.md` (Zweck, Ebenen, Ablauf einer Sonderfreigabe),
`standards/ergonomics/internal-ergonomics-standard.md` (übernommene und selbst gesetzte Werte, handheld 300 mm),
`standards/ergonomics/deviations/` (je Norm, wo das Haus bewusst abweicht, mit Grund) und
`exceptions/approved-deviations/` (genehmigte Abweichungen: eine App, ein Element, eingefrorener Wert, Grund,
Name, Datum). Jede Datei ist Markdown mit YAML-Kopf. Normen werden zitiert, nicht kopiert.

Ein abgedecktes Element meldet der Resolver als `approved`; wird es schlechter als der eingefrorene Wert,
erlischt die Freigabe und der Befund ist wieder offen. Befunde ohne Entscheidung bleiben sichtbar: im
Bericht, in der Freigabeliste und in der Startzeile des Geräts.

**Die Governance in diesem Repository ist ein Musterbeispiel**: die Werte und Entscheidungen des Autors für
seine Boards. Jeder kann sie ändern oder einen eigenen Ordner gleicher Struktur angeben
(`python tools/resolve.py smoketest --governance <ordner>`, `TGXS_GOVERNANCE=<ordner> ./build.sh --all`).
Wer mit Target-XS ein Produkt baut, verantwortet die gewählten Werte selbst.

**Die Copyright-Zeile** steht in jeder App in Mikroschrift: eine Zeile, die kleinste Schrift mit Großbuchstaben ab 1,15 mm, also auf jedem Board gleich
groß. Sie liegt bewusst unter dem Lesbarkeitsminimum; die Abweichung ist für alle Apps und Boards dauerhaft freigegeben
(`governance/exceptions/approved-deviations/all-copyright-micro.md`). Eine Region namens `copyright` bekommt sie von selbst.

```
python tools/resolve.py smoketest              Bericht für alle Boards
python tools/preview.py smoketest              Bilder je Board, Bogen in echter Größe, Bericht (docs/preview/)
```

## Board-Analyzer

Welches Image auf ein Board passt, entscheidet das Board selbst: Der Analyzer (ein Image je Chip) prüft alle
ESP32-Boards von Target-XS für seinen Chip, mit demselben Code wie die Smoketest-App, und steuert dabei nichts an. Er
meldet das passende Board, keines oder mehrere. Dem gefundenen Board stellt er die Uhr. `factory flash` ohne Kennung analysiert zuerst und flasht dann
die passende Smoketest-App. Passt keines, bleibt der Analyzer drauf, und `restore` holt die Werks-Firmware zurück.

### Der Fingerabdruck eines Boards

Der Guard fragt, ob die erwarteten Teile da sind. Eine spätere Revision oder ein anderes Produkt mit denselben Teilen fällt ihm nicht auf. Deshalb schreibt
der Analyzer zusätzlich alles auf, was sich messen lässt, ohne etwas anzusteuern, ob eine App es nutzt oder nicht: jeden Pin (hochgezogen,
heruntergezogen, offen), jede I2C-Adresse (auch die fehlenden), ID-Register, Chip, Flash und PSRAM, den USB-Chip und aus der ältesten Sicherung die
Partitionstabelle und die mitgelieferte App. „Nicht da“ und „nicht angesehen“ sind zwei verschiedene Ergebnisse. Auch ein unbekanntes Board wird
aufgenommen.

Jedes `analyze` legt eine Datei in `backups/fingerprints/` ab; `factory.cmd marks` vergleicht alle. Die MAC steht nicht in der Datei, aber in ihrem Namen.

### Die Probe: dasselbe, ohne etwas zu schreiben

`factory.cmd probe` stellt ohne Sicherung und ohne Flashen fest, welches Board es ist. Der Analyzer läuft als Programm im RAM des Chips, geladen über dessen
Bootloader; er hat keinen Treiber für den Flash. Nach einem Reset läuft auf dem Board wieder seine eigene Firmware, unverändert.

Das geht in zwei Schritten. Zuerst wird nur geschaut: jeder Pin mit den schwachen Pull-Widerständen des Chips, dazu Chip, Flash und PSRAM. Nur wenn die Pins
zu einem bekannten Board passen, wird erneut geladen und nach dessen Teilen gefragt. Auf jedem anderen Board wird nichts angesprochen, denn manche Teile
verstehen schon eine Adresse auf dem Bus als Befehl, und es könnte etwas angeschlossen sein, das schaltet. Ist nichts angeschlossen, geht es weiter mit:

```
factory.cmd probe                       welches Board ist das? schreibt nichts, braucht keine Sicherung
factory.cmd probe --board ws28b         führt die Boardprüfung der ws28b aus, egal was die Pins sagen
factory.cmd probe --ask                 fragt auf den sichtbaren I2C-Bussen herum
```

Der Fingerabdruck liegt in derselben Datei wie bei `analyze`. Nur der Analyzer stellt die Uhr und sucht nach angesteckten Teilen.

### Bekannt, zum Arzt oder fremd

Der Fingerabdruck wird mit den freigegebenen Varianten des Boards verglichen (`governance/variants/`):

- **bekannt:** Apps werden geflasht;
- **zum Arzt:** Die Boardprüfung ist bestanden, aber etwas weicht von jeder freigegebenen Variante ab. Es wird keine App geflasht;
- **fremd:** keines unserer Boards. Es wird keine App geflasht, das Board braucht eine Gerätedatei.

```
factory.cmd doctor                      jedes gesehene Gerät: worin es abweicht und was als Nächstes zu tun ist
factory.cmd release CD24                gibt ein Gerät frei, benannt mit dem Ende seiner MAC; fragt nach Namen und Begründung
factory.cmd release CD24 --for-all      wenn der Smoketest dort gut läuft: eine Datei in governance/variants, für alle dieser Art
```

Unbekanntes wird nie von selbst akzeptiert. Andere Verdrahtung, anderes Panel oder anderer Speicher sprechen für ein eigenes Board, ein anderer
Flash-Hersteller oder Sensor für eine Variante; du entscheidest. Zweierlei wird notiert, aber nicht beurteilt: Adresse und Interrupt-Leitung eines
Touch-Controllers (sie hängen davon ab, was vorher lief) und analoge Pins. Am besten ohne angesteckte Teile analysieren. Die Regeln:
[governance/policies/board-variants.md](governance/policies/board-variants.md). `tgxs.py check` stellt sicher, dass kein Board und keine Variante mit
einer anderen verwechselt werden kann.

## Lizenz und Marken

Apache-2.0, siehe [LICENSE](LICENSE) und [NOTICE.md](NOTICE.md) (die Copyright-Zeile auf dem Bildschirm
bleibt, auch in geänderten Builds). Markenhinweise in NOTICE.md, Fremdsoftware in THIRD-PARTY-NOTICES.md.

(C) 2026 Thomas Walloschke, secon trust consult
