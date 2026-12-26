# Target-XS

<!-- Version: P1V1R1 | Magic: TGXS-P1V1R1-20261225 | ID: P=TGXS O=SECON-TC U=<login at runtime> -->

Board-Unterstützung nach Fähigkeiten. Eine App sagt, was sie braucht - Display, Touch, eine Uhr - in Worten
eines gemeinsamen Katalogs; Target-XS entscheidet, welche Boards passen, sagt bei den anderen warum nicht,
erzeugt für jedes passende Board die Konfiguration der App, prüft beim Start, dass es das richtige Board ist,
und flasht es (vorher mit Sicherung der Werks-Firmware). Programme tragen kein eigenes Boardwissen.

Drei Ebenen: `catalog/` und `schema/` (Namen der Fähigkeiten, Formate; plattformneutral), `apps/` oder das
eigene Repo der App (`requires.yaml`; plattformneutral) und `boards/esp32/` (Board-Dateien, Boardprüfung,
Analyzer, Treiber; dazu `tools/factory.py`). Eine Ebene für eine andere Plattform (RP2040, Raspberry Pi, ...)
käme daneben und nutzte denselben Katalog. Erste Apps: Smoketest in diesem Repo (ein Boardtest) und später
MCS4-Twin. Target-XS ist aus ESP32-DeviceDB (P1V2R4) hervorgegangen, siehe VERSION.md.

English (Standard): [README.md](README.md)

## Boards

Siehe [docs/BOARDS.md](docs/BOARDS.md) (erzeugt): Waveshare ESP32-S3-Touch-LCD-2.8B (`ws28b`) und -4.3B
(`ws43b`), Freenove ESP32 Display FNK0114B 2,8″ (`fnk0114b`) und FNK0114S 4,0″ (`fnk0114s`).

Von ESP32-DeviceDB kommend: den Ordner `backups/` (mit `boards.json`) in diesen Ordner kopieren, dann bleiben
die Werks-Sicherungen erhalten; die Python-Umgebung unter `_local/` wird beim ersten Lauf neu angelegt. Die
Befehle von `factory.cmd` / `factory.sh` sind dieselben.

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

Die Smoketest-App verlangt Display, Backlight und Touch; Ton, LED, Bewegungssensor und RTC sind optional.

## Vor jedem Flashen: Sicherung der Werks-Firmware

Ein Board mit Datenkabel anstecken, dann (Windows: `factory.cmd`, Linux/macOS: `./factory.sh`):

```
factory.cmd ports                       die seriellen Ports; das Board ist mit "board?" markiert
factory.cmd backup                      liest das eine gefundene Board (bei mehreren: --port COM5 dazu)
factory.cmd list                        die Sicherungen; "ok" = vollständig, SHA-256 stimmt
factory.cmd verify                      die neueste Sicherung: Inhalt geprüft, Bereich für Bereich mit dem Board verglichen
factory.cmd analyze                     flasht den Board-Analyzer: welches Board ist das? stellt seine RTC auf die lokale PC-Zeit (--utc: UTC)
factory.cmd flash                       Analyse, dann die Smoketest-App für das gefundene Board
factory.cmd flash ws43b                 schreibt firmware/smoketest_ws43b_P1V1R1.bin direkt, meldet dann die Boardprüfung der App
                                        (beides ohne Sicherung dieses Boards verweigert)
factory.cmd restore                     die neueste Sicherung des angesteckten Boards, nach Eingabe der letzten 4 MAC-Ziffern
factory.cmd log                         der serielle Log des Boards, ohne Reset (Strg+C beendet);
                                        mit --reset startet das Board neu und der Log beginnt beim Start
```

Der erste Start legt die Python-Umgebung in `_local/venv` an (etwa eine Minute; Python 3.10 oder neuer,
Windows x64 oder ARM64; kein C-Compiler nötig). Antwortet ein Board nicht: BOOT halten, RESET drücken, BOOT
loslassen, nochmal starten. Ist der Port belegt: seriellen Monitor oder Browser-Tab schließen, der ihn hält.

`verify` beantwortet „stimmt diese Sicherung?“ in drei Schritten: Die SHA-256 der Datei ist die vom
Sicherungszeitpunkt; der Inhalt ist, was ESP-IDF schreibt (Bootloader mit Prüfsumme und SHA-256,
Partitionstabelle mit MD5, jedes App-Image mit Prüfsumme und SHA-256, Name und Version der App); mit
angestecktem Board rechnet der Chip die MD5 jedes Bereichs seines Flashs, das Werkzeug vergleicht sie mit der
Datei. Dabei werden keine Flash-Daten übertragen: Sekunden, auch wo das Lesen langsam ist. Bereiche, die die
Firmware im Betrieb schreibt (NVS, PHY-Daten, Dateisysteme), dürfen nach einem Reset abweichen; sie werden
genannt, nicht als Fehler gewertet. Ein Unterschied in Bootloader, Partitionstabelle, App oder außerhalb der
Partitionen ist ein Fehler.

Das Lesen schreibt nichts aufs Board. Nichts liest, brennt oder ändert eFuses, nichts braucht Secure Boot.
Alles bleibt in diesem Ordner (`_local/venv`, `backups/`): kein Autostart, keine Dateien anderswo, kein
sudo; der serielle Port ist nur offen, solange ein Befehl läuft. `factory.cmd` fragt, bevor es Python mit
winget installiert.

## Aus einem anderen Projekt nutzen (MCS4-Twin und andere)

Die Ebenen bleiben getrennt: Die App (z. B. der ESP32-Teil von MCS4-Twin) legt in ihrem eigenen Repo fest, was
sie braucht; Katalog und Schema sind plattformneutral; `boards/esp32/` ist die ESP32-Ebene (Board-Dateien,
Boardprüfung, Treiber, Analyzer, factory) und entscheidet je Board, ob es passt:

```
python tools/tgxs.py release ../mcs4-twin/esp32/requires.yaml
python tools/tgxs.py gen ws28b out/gen --manifest ../mcs4-twin/esp32/requires.yaml
```

Board-seitige Einstellungen einer App (z. B. das MCS4-Layout) bleiben in der Board-Datei unter `apps:`; eine
Board-Datei setzt nie eine Anforderung. Die genutzte Version von Target-XS wird in der App festgehalten.
Eine Board-Ebene für eine andere Plattform (RP2040, Raspberry Pi, ...) kommt neben `boards/esp32/` und nutzt
Katalog und Schema: dann gilt eine Anforderungsdatei für alle Plattformen.

## Smoketest-App

Ein Programm für alle Boards: erst die Boardprüfung (schlägt sie fehl, wird nichts getrieben und der Grund
auf die serielle Konsole geschrieben), dann Farbbalken mit Namen, Boardname, Version und Teststatus, Marken
in den Ecken, ein Punkt, der dem Finger folgt (resistive Panels: einmal die vier Ecken antippen, in NVS
gespeichert), Backlight-Rampe, LED-Wechsel, Piep beim Start und bei Berührung, je eine Zeile für
Bewegungssensor und RTC (nur lesend) - alles nur, wo es eingebaut ist -, Copyright unten links. Auf der
seriellen Konsole: die eingebauten Teile mit Zustand und grade und der nie genutzte Teil des Stacks.

### Welche Zeit die RTC hält

`factory analyze` (und `factory flash` ohne Kennung) stellt die RTC auf die lokale Zeit des PCs, mit `--utc`
auf UTC. Die RTC merkt sich, was sie hält (in ihrem freien RAM-Byte); die Smoketest-App zeigt
`RTC 2026-12-25 18:31:05 +01:00`, `... UTC` oder `... zone?`, wenn jemand anderes die Uhr gestellt hat. Der
Versatz ist der beim Stellen gültige: die RTC folgt keiner Sommerzeit.

## Bauen

Fertige Images liegen in `firmware/` (Schreibadresse in der `.json`: 0x0 beim ESP32-S3, 0x1000 beim ESP32).
Selbst bauen mit ESP-IDF 5.5: `./build.sh <id>` oder `--all` (schreibt auch die Freigabeliste;
übersprungene Boards mit Grund). Ein selbst gebautes Image ist eine
eigene Version (Name und Version siehe NOTICE.md). Nutzung der Images auf eigenes Risiko.

## Was getestet ist (P1V1R1)

- P1V1R1 benennt die Boardtest-App Zappel in Smoketest um (`apps/smoketest/`, Images
  `smoketest_<id>_<version>.bin`); sonst ändert sich nichts. P1V1R0 hat ESP32-DeviceDB P1V2R4 umbenannt und neu
  geordnet; die Tests lieferten dieselben Entscheidungen, die Images unterschieden sich nur in Name und Version. Die Messungen unten stammen von ESP32-DeviceDB (Version
  jeweils genannt).

- gemessen auf allen vier Boards mit P1V2R3 (25.12.2026, `factory log`): jedes Board läuft mit seinem Image;
  die Startmeldung entspricht der statischen Entscheidung, jedes Teil `ok` oder `not readable`, keines
  `no answer`. Beide Waveshare-RTCs lesen „local UTC+01:00“ zurück: das Zonen-Byte funktioniert auf den
  Boards. Stack im Betrieb: 2240 von 8192 Bytes genutzt auf den Freenove-Boards, 2432 auf der 4.3B, 2456 auf
  der 2.8B. ESP32-DeviceDB P1V2R4 gab der Smoketest-App danach 4096 Bytes; der Analyzer behält 8192, bis seine eigene Zahl auf
  den S3-Boards vorliegt.
- gemessen (ESP32-DeviceDB P1V2R4): eine Anforderungsdatei außerhalb dieses Repos (`--manifest`) wird gegen dasselbe Schema
  und denselben Katalog geprüft, entscheidet gleich und erzeugt `devapp.h` unter ihrem eigenen App-Namen.

- gemessen (P1V2R3): Smoketest passt auf alle vier Boards; ws43b mit RTC, ohne Ton, LED, Bewegungssensor; die
  Freenove-Boards ohne RTC. Ein Testboard ohne Touch (nur in den Tests) wird mit „requires touch, board has
  none“ übersprungen, ohne `devapp.h` und ohne Image. In QEMU (ESP32) melden die Apps ihren Stack: Smoketest nach
  der Boardprüfung 1952 von 8192 Bytes genutzt, der Analyzer 2080. Noch nicht gemessen: die S3-Boards und die
  Smoketest-App nach der Boardprüfung (braucht ein echtes Board).

- gemessen: alle vier Boards bestehen `tgxs.py check`; die Smoketest-App baut für alle vier ohne Warnungen;
  der Build ist reproduzierbar (frisch entpackt in einem anderen Ordner: dieselben Images Byte für Byte).
- gemessen, in QEMU (emulierter ESP32): Sicherung Byte für Byte, Liste, Flashen ohne Sicherung und für den
  falschen Chip verweigert, Flashen mit den Teilen an ihren Adressen, Wiederherstellen bei falscher Bestätigung
  verweigert und bei richtiger Byte für Byte; die Boardprüfung stoppt die App, wenn kein Panel antwortet.
- gemessen an unseren Boards (25.12.2026):
  - 4.3B: Bild, Touch (GT911), Hintergrundbeleuchtung, RTC gelesen; der Panel-Reset ist EXIO3 am CH422G.
  - Freenove 2,8″ FNK0114B: Boardprüfung (Panel-Kennung 81 81 B3), Bild, Ecken, Farben mit RGB, Kalibrierung,
    Touch, LED.
  - Freenove 4,0″ FNK0114S: Boardprüfung, Bild und Farben (BGR, gespiegelte Spalten), Touch nach Kalibrierung
    an den vier Ecken bis an alle Ränder; die Ecken brauchen beim Kalibrieren kräftigen Druck mit dem Stift.
  - 2.8B: `tested`, weil MCS4-Twin darauf läuft.
  - Mit P1V2R2 sind alle vier Boards durch `factory flash` gegangen (der Analyzer hat jedes Board erkannt,
    dann wurde seine Smoketest-App geschrieben) und laufen. Die Einzelheiten der 2.8B sind noch nicht gemeldet.
- gemessen in QEMU: der Board-Analyzer für den ESP32 meldet ohne Panel „none“ und antwortet auf die Zeit.
- offen: der Stack des Analyzers auf den S3-Boards (`factory analyze` gibt `analyzer stack: ...` aus); der
  Smoketest-Stack bei einer neuen Touch-Kalibrierung auf den Freenove-Boards (Finger beim Start auf dem
  Bildschirm), gemessen mit den 4096 Bytes von ESP32-DeviceDB P1V2R4; das langsame Lesen am Windows-ARM64-Notebook.

## Board-Analyzer

Welches Image auf ein Board passt, entscheidet das Board selbst: Der Analyzer (ein Image je Chip) prüft alle
ESP32-Boards von Target-XS für seinen Chip, mit demselben Code wie die Smoketest-App, und steuert dabei nichts an. Er
meldet das passende Board, keines oder mehrere. Hat das Board eine RTC (die Waveshare-Boards), stellt er sie
auf die lokale Zeit des PCs (oder UTC) und liest sie zurück. `factory flash` ohne Kennung analysiert zuerst und flasht dann
die passende Smoketest-App. Passt keines, bleibt der Analyzer drauf, und `restore` holt die Werks-Firmware zurück.

## Lizenz und Marken

Apache-2.0, siehe [LICENSE](LICENSE) und [NOTICE.md](NOTICE.md) (die Copyright-Zeile auf dem Bildschirm
bleibt, auch in geänderten Builds). Markenhinweise in NOTICE.md, Fremdsoftware in THIRD-PARTY-NOTICES.md.

(C) 2026 Thomas Walloschke, secon trust consult
