# Target-XS P1V1R20 - Datenblatt

<!-- Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime> | (C) 2026 Thomas Walloschke, secon trust consult -->

English: [DATASHEET.md](DATASHEET.md)

◐ = vorhanden und am PC getestet, auf einem echten Board oder im echten Gebrauch noch nicht oder nicht vollständig bestätigt; Buchstabe und Zahl nennen den Test im [Testplan](TESTPLAN.de.md). Ohne Zeichen: in einem Release bis P1V1R20 in Funktion gesehen.

| Merkmal | P1V1R20 |
|---|---|
| **PRODUKT** | |
| Produkt | **Target-XS P1V1R20**<br>Eine Beschreibung einer App, viele ESP32-Boards mit Display |
| Release, Projekt, Hersteller | **02.01.2027, TGXS, SECON-TC**<br>Phase P1: Machbarkeitsnachweis |
| Lizenz | **Apache-2.0**<br>Stücklisten: CC0 1.0. Namen und Marken anderer: [NOTICE.md](../NOTICE.md) |
| Mitgelieferte Apps | **2: Clock, Smoketest**<br>Clock: 26 Zeilen, 21 Gestaltung und 5 C. Auf `cyd2usb` gesehen. Smoketest: zeigt, dass jedes Teil eines Boards arbeitet ◐ [B1](TESTPLAN.de.md) |
| Nicht enthalten | **Board, Kabel, Akku, Funk**<br>Du brauchst eines der Boards unten und ein USB-Datenkabel |
| **HARDWARE** | |
| Unterstützte Boards | **5**<br>Cheap Yellow Display 2,8" mit zwei USB-Buchsen (`cyd2usb`), Freenove ESP32 Display 2,8" (`fnk0114b`) und 4,0" (`fnk0114s`), Waveshare ESP32-S3-Touch-LCD-2.8B (`ws28b`) und -4.3B (`ws43b`). Mehr: [BOARDS.md](BOARDS.md), [HARDWARE.md](HARDWARE.md) |
| Prozessor | **ESP32, ESP32-S3**<br>Yellow Board und Freenove: ESP32. Waveshare: ESP32-S3 |
| Speicher | **4 MB oder 16 MB Flash**<br>Yellow Board und Freenove 4 MB, kein PSRAM. Waveshare 16 MB und 8 MB PSRAM |
| Platz für eine App | **3 MB oder 6 MB**<br>Yellow Board und Freenove 3 MB, Waveshare 6 MB |
| Größe der Clock | **769.680 / 773.328 / 975.392 / 1.401.424 / 1.518.672**<br>In Bytes: `cyd2usb`, `fnk0114b`, `fnk0114s`, `ws28b`, `ws43b`. Beim `ws43b` ist die Hälfte davon das Hintergrundbild |
| Größe des Smoketest | **630.176 / 615.248 / 629.712 / 738.128 / 720.512**<br>In Bytes, gleiche Reihenfolge |
| Vorgemerkte Boards | **5**<br>Yellow Board 2,8" mit einer USB-Buchse, M5Stack CoreP4X und CoreS3-Lite, Waveshare 1,43" AMOLED (rund), ESP32-C6 1,47" |
| **BILDSCHIRM** | |
| Bildschirmgröße | **2,8" bis 4,3"**<br>`cyd2usb` 2,8", `fnk0114b` 2,8", `fnk0114s` 4,0", `ws28b` 2,8", `ws43b` 4,3" |
| Auflösung | **240 × 320 bis 800 × 480**<br>320 × 240, 240 × 320, 320 × 480, 480 × 640, 800 × 480 Pixel, in gleicher Reihenfolge |
| Schärfe | **143 bis 286 ppi**<br>143, 143, 144, 286, 217 Pixel je Zoll |
| Farben | **65.536**<br>16 Bit je Pixel |
| Ausrichtung | **Hochkant und quer**<br>Die Board-Datei sagt, wie ein Board gehalten wird; eine App hat für beides ein Layout. Neu: `cyd2usb` liegt quer, weil sein Bild hochkant beim Kippen milchig wird ◐ [J1](TESTPLAN.de.md). Nicht im laufenden Betrieb |
| Helligkeit | **0 bis 100 %**<br>`ws43b`: nur an und aus |
| Grafikbibliothek | **LVGL 9.4.0**<br>Tasten, Listen, Diagramme, QR-Codes, Animationen |
| Schriften | **9 bis 160 px**<br>Text 9 bis 48, Ziffern 56 bis 160, gleich breit. Westeuropäische Zeichen. Genommen wird die größte, die passt; eigene Schriften möglich |
| Hintergrundbild | **PNG bis 2048 × 2048**<br>Wird je Board von selbst zugeschnitten, skaliert und hinter Texten abgedunkelt ◐ [B1](TESTPLAN.de.md) |
| **BEDIENUNG** | |
| Touch | **Resistiv oder kapazitiv**<br>Yellow Board und Freenove: resistiv, einmal kalibriert. Waveshare: kapazitiv |
| Finger gleichzeitig | **1 oder 5**<br>Yellow Board und Freenove 1, Waveshare bis 5 ◐ [E3](TESTPLAN.de.md) |
| Größe der Tippflächen | **7, 9, 12 mm**<br>Mitte, Rand, Ecke. Für jede App und jedes Board geprüft |
| Lesbarkeit | **Mindestens 16′, empfohlen 22′**<br>Höhe der Großbuchstaben als Sehwinkel bei 300 mm. Ausnahmen stehen mit Grund in den Unterlagen |
| Tastenfelder | **Eine Zeile in der Gestaltungsdatei**<br>Jede Taste wird einzeln geprüft ◐ [D1](TESTPLAN.de.md) |
| Lauftext | **Rollt, Größe per Taste**<br>Nie kleiner als lesbar ◐ [D2](TESTPLAN.de.md) |
| **ZEIT** | |
| Zeitzonen | **598 IANA-Zonen, Stand 2026f**<br>Von `Europe/Berlin` bis `Asia/Kathmandu`. 27478 Wechsel bis 2099 am PC auf die Sekunde geprüft ◐ [F1](TESTPLAN.de.md) |
| Sommerzeit | **Automatisch, weltweit**<br>Der Uhrenchip hält UTC; die Ortszeit wird beim Anzeigen berechnet ◐ [F6](TESTPLAN.de.md) |
| Eigene Zone des Boards | **Ja**<br>`--zone Asia/Tokyo` bleibt, egal welcher PC stellt; `--zone auto` folgt dem PC ◐ [F1](TESTPLAN.de.md), [F6](TESTPLAN.de.md) |
| Neue Zonenregeln | **Wöchentliche Suche**<br>Ein Workflow auf GitHub öffnet einen Pull Request; ein älteres Board bekommt die neue Regel vom PC ◐ [G7](TESTPLAN.de.md) |
| Uhr stellen | **Per USB, ein Befehl**<br>`factory settime`; bei `flash`, `analyze`, `log` von selbst. Sagt, wie falsch die Uhr ging |
| Stellen im Browser | **Chrome, Edge**<br>[settime.html](settime.html), ohne Installation ◐ [F3](TESTPLAN.de.md) |
| Uhrenchip | **PCF85063 (Waveshare)**<br>Yellow Board und Freenove: keiner, die Zeit geht mit dem Strom verloren |
| Batterie der Uhr | **Beurteilt: ok, fehlt, unbekannt**<br>Danach, ob die Uhr ohne Strom weiterlief ◐ [F4](TESTPLAN.de.md) |
| Formate | **Frei, Deutsch und Englisch**<br>`{time:HH:MM:SS}`, `{date:DD.MM.YYYY}`, `{weekday:de}`. Ohne Zeit: Striche, nie eine falsche ◐ [B2](TESTPLAN.de.md), [B3](TESTPLAN.de.md) |
| **STROM** | |
| Dimmen | **Nach beliebiger Zeit, auf beliebige Helligkeit**<br>Clock: 20 % nach 2 Minuten. `ws43b` bleibt hell ◐ [A1](TESTPLAN.de.md), [B5](TESTPLAN.de.md) |
| Schlaf | **Light Sleep**<br>**Noch kein Board hat geschlafen: der wichtigste offene Test.** Waveshare-Boards am PC werden nur dunkel ◐ [A2](TESTPLAN.de.md), [A4](TESTPLAN.de.md) |
| Aufwachen | **Berührung, Bewegung, BOOT-Taste, Zeit, PC**<br>Bewegung: `ws28b`. PC: Yellow Board und Freenove. Neu: Beim `cyd2usb` weckt die Berührung selbst den Chip ◐ [J2](TESTPLAN.de.md). Die weckende Berührung löst nichts aus ◐ [A3](TESTPLAN.de.md), [A5](TESTPLAN.de.md), [A6](TESTPLAN.de.md), [A9](TESTPLAN.de.md) |
| Lithium-Akku | **Spannung und Tendenz (`ws28b`)**<br>Die Freenove-Boards und `ws43b` haben einen Anschluss dafür, dieses Release kann ihn dort aber nicht messen ◐ [C4](TESTPLAN.de.md) |
| Akku-Messer zum Nachrüsten | **MAX17048**<br>Adafruit 5580. Noch keinem echten begegnet ◐ [I1](TESTPLAN.de.md) |
| **TON, LICHT, SENSOREN, ANSCHLÜSSE** | |
| Ton | **Töne und Muster**<br>`ws28b` Summer; Yellow Board und Freenove mit eigenem Lautsprecher; `ws43b` keiner ◐ [E4](TESTPLAN.de.md) |
| RGB-LED | **Yellow Board, Freenove**<br>Gleichmäßige Stufen fürs Auge, mit Obergrenze ◐ [C1](TESTPLAN.de.md), [C2](TESTPLAN.de.md) |
| Bewegungssensor | **QMI8658 (`ws28b`)**<br>Beschleunigung in drei Achsen |
| USB | **Daten und Strom**<br>Flashen, Log, Uhr stellen |
| WLAN, Bluetooth | **Nein**<br>Geplant, zusammen mit der Sicherheit. Bis dahin ist das Wetter der Clock erfunden und sagt es auch |
| Speicherkarte, CAN, RS485, digitale Ein-/Ausgänge | **Nein**<br>Manche Boards haben sie; noch keine App kann sie nutzen |
| Video, GIF, Musik, Kamera, LED-Matrix | **Nein**<br>Nicht in diesem Release |
| **APPS BAUEN** | |
| Gestaltungsdatei | **`requires.yaml`, in Prozent**<br>Pixel und Schriften werden je Board berechnet. Texte, Zeit und Bild brauchen keinen Code |
| Programmiersprachen | **C17, C++23**<br>C++ lief bisher nur im Emulator ◐ [E1](TESTPLAN.de.md) |
| Zweiter Prozessorkern | **Ein Arbeiter neben dem Bildschirm**<br>Mit Warteschlangen dazwischen ◐ [E1](TESTPLAN.de.md) |
| Einstellungen einer App | **Bleiben erhalten**<br>Über Neustart und Update ◐ [F5](TESTPLAN.de.md) |
| Studio | **Im Browser, 4 Boards zugleich**<br>Datei ändern, speichern, Sekunden später zeigt es jedes Board. Braucht kein Board |
| App als Webseite | **Eine Datei, offline**<br>[live-clock.html](live-clock.html), [live.html](live.html) |
| Hilfe durch KI | **Prompt und Modelldatei**<br>[target-xs-model.md](target-xs-model.md) beschreibt alles, was eine KI wissen muss |
| Image bauen | **Linux, WSL**<br>`build.sh` holt ESP-IDF 5.5.6 selbst; kein sudo. Ein Ordner für Windows und WSL ◐ [G1](TESTPLAN.de.md), [G2](TESTPLAN.de.md), [G3](TESTPLAN.de.md) |
| Bauen unter Windows ohne WSL, Knopf „Auf das Board“ | **Nein**<br>Geplant |
| **WERKZEUGE FÜR DAS BOARD** | |
| Betriebssysteme | **Windows, Linux**<br>Windows auf ARM64 gesehen, x64 nur unter Wine. Kein Autostart, keine Administratorrechte |
| Sicherung der Werks-Firmware | **Vollständig, Pflicht**<br>Ohne sie wird nichts geflasht |
| Zurückspielen | **Ja**<br>Im Emulator Byte für Byte ◐ [H1](TESTPLAN.de.md) |
| Board erkennen | **Automatisch**<br>`probe` schreibt nichts. Ein Image für ein anderes Board hält an, bevor es einen Pin ansteuert |
| Erste Schritte im Browser | **Display-Test, Sicherung, App, Uhr**<br>[onboard.html](onboard.html), eine Vorschau: Yellow Board getestet, Freenove noch nicht ◐ [J4](TESTPLAN.de.md). Ein Mensch sagt, was das Display zeigt; messen lässt es sich nicht |
| Ein Bild auf deinem Board, ohne es zu ändern | **Nur im Arbeitsspeicher**<br>Yellow Board und Freenove, aus dem Browser. Der Flash wird weder ausgelesen noch beschrieben; mit dem Beweis rechnet der Chip seine Prüfsumme aus, vorher und nachher ◐ [J3](TESTPLAN.de.md) |
| Website | **Drei Sprachen, ohne Installation**<br>Die Uhr läuft auf allen fünf Boards, jede ihrer Zeilen sagt, was sie tut. Englisch, Deutsch, Japanisch ◐ [J5](TESTPLAN.de.md), [J6](TESTPLAN.de.md) |
| Abweichende Boards | **Brauchen Freigabe durch einen Menschen**<br>Auch jedes Yellow Board: Unter seinem Namen werden zwei Displays verkauft. `doctor`, `release` ◐ [H3](TESTPLAN.de.md) |
| Neu kalibrieren | **Ja (Yellow Board, Freenove)**<br>`recal` ◐ [H2](TESTPLAN.de.md) |
| **SICHERHEIT** | |
| Stückliste (SBOM) | **CycloneDX 1.6**<br>Mit den Eigenschaften der BSI TR-03183-2, für jedes Image; auch als Seite zum Ansehen |
| Board-BOM, Integration BOM | **Ja**<br>Was auf dem Board ist und welche Teile davon ein Image benutzt: [BOMS.md](BOMS.md) |
| Reproduzierbare Images | **Ja, Byte für Byte**<br>SHA-256 neben jedem Image, vor dem Flashen geprüft |
| Datenschutz | **Keine Telemetrie**<br>Keine MAC-Adresse in veröffentlichten Dateien; Internet nur, um Werkzeuge zu holen |
| Unumkehrbare Schritte | **Keine**<br>Keine eFuse wird verändert |
| Signierte Firmware, Secure Boot, Update per Funk | **Nein**<br>Mit dem Funk geplant |

*Stand 02.01.2027. Nach bestem Wissen und Gewissen ermittelt, ohne Gewähr.*

(C) 2026 Thomas Walloschke, secon trust consult
