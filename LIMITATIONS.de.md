# Was Target-XS kann und wo es aufhört

<!-- Version: P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime> | (C) 2027 Thomas Walloschke, secon trust consult -->

English: [LIMITATIONS.md](LIMITATIONS.md)

**Target-XS ist ein Proof of Concept.** Dafür steht das P1 in P1V1R20. Nach alter Lesart ist es eine Beta: vollständig genug, um damit zu arbeiten, es läuft auf unseren eigenen Boards, und nicht fertig.

**Es ist mit Anspruch gemacht.** Was auf einem echten Board getestet ist, soll funktionieren, und zwar gut. Tut es das nicht, ist das ein Fehler und kein „ist ja nur ein Proof of Concept“, und wir wollen davon wissen.

## Worauf du dich verlassen kannst

- **Was als getestet gilt, hat ein Mensch auf einem echten Board gesehen.** Alles andere trägt ein Zeichen im [Datenblatt](docs/DATASHEET.de.md) und eine Nummer im [Testplan](docs/TESTPLAN.de.md). Am PC oder im Emulator bestanden zählt nicht als gesehen.
- **Dein Rückweg.** Bevor die erste App aufgespielt wird, wird die Software des Herstellers vollständig ausgelesen und geprüft. Ohne diese Sicherung wird nichts aufgespielt.
- **Das falsche Board.** Ein Image sieht sich das Board an, bevor es einen Pin ansteuert. Auf einem Board, für das es nicht gebaut ist, hält es an.
- **Nichts Unumkehrbares.** Keine eFuse wird verändert.

## Wo es heute aufhört

| | |
|---|---|
| **Wenige Boards** | Fünf Typen, und von jedem Typ ein einziges Board auf unserem Tisch. Hersteller ändern Boards, ohne den Namen zu ändern; deines kann abweichen. Ein abweichendes Board wird nicht von selbst angenommen, ein Mensch gibt es frei |
| **Das Yellow Board** | Wird unter demselben Namen mit einem von zwei Displays verkauft. Unseres hat einen ILI9341. Eines mit dem anderen Display hatten wir noch nicht |
| **Schlafen und Aufwachen** | Nur am PC getestet. Noch kein Board hat geschlafen |
| **Erste Schritte im Browser** | Eine Vorschau. Auf dem Yellow Board getestet, auf den Freenove-Boards noch nicht; für die Boards mit ESP32-S3 nicht gemacht |
| **Kein Funk** | Kein WLAN, kein Bluetooth, kein Update per Funk. Das kommt zusammen mit der Sicherheit, die es braucht, nicht vorher |
| **Nicht signiert** | Die Images haben eine SHA-256-Prüfsumme, keine Signatur. Secure Boot gibt es nicht |
| **Nicht benutzt** | Kartenschacht, CAN, RS485, digitale Ein- und Ausgänge: auf manchen Boards vorhanden, aber noch keine App kann sie nutzen |
| **Bauen** | Linux, oder WSL unter Windows. Zum Benutzen braucht man beides nicht |
| **Es kann sich ändern** | `requires.yaml` und die Funktionen für Apps können sich von Release zu Release noch ändern. Was sich geändert hat, steht in [VERSION.md](VERSION.md) |

**Keine Empfehlung.** Die Boards sind genannt, weil sie auf unserem Tisch lagen. Target-XS ist von ihren Herstellern unabhängig und wirbt für keinen von ihnen.

**Nicht gedacht für** etwas, wovon Gesundheit, Sicherheit oder größere Beträge abhängen. Die Lizenz, [Apache-2.0](LICENSE), gibt keine Gewährleistung.

## Wir freuen uns über Tester

Einer mit fünf Boards sieht nicht, was hundert Leute mit hundert Boards sehen. **Nichts installieren: USB-Kabel, Board, fertig.** Die [Website](https://artkeller.github.io/Target-XS/?lang=de) erkennt dein Board automatisch. Kennen wir es, siehst du unser Bild darauf und kannst eigene Apps dafür machen. Kennen wir es noch nicht, zeigt die Seite, was sie gemessen hat, und wir freuen uns, wenn du uns diese Daten freigibst. Wir versuchen, das Board so bald wie möglich aufzunehmen.

Am meisten hilft gerade:

1. **Ein Yellow Board**, vor allem eines, bei dem der Display-Test falsche Farben oder ein gespiegeltes Bild zeigt.
2. **Ein Freenove 2,8" oder 4,0"** mit der [Onboarding-Seite](docs/onboard.html), vom Display-Test bis zur laufenden Uhr.
3. **Jeder offene Punkt im [Testplan](docs/TESTPLAN.de.md)**, auf jedem Board.
4. **Das Japanisch und das Englisch der Website**: Korrekturen sind willkommen.

**So sagst du es uns:** ein [Issue](https://github.com/artkeller/Target-XS/issues) mit Board, Release, was du getan und was du gesehen hast. Ein Foto vom Display sagt oft mehr als ein Log. Auch „es funktioniert“ hilft: So verschwindet ein Zeichen aus dem Datenblatt.

**Bitte weglassen:** die Sicherung deines Boards, seine MAC-Adresse und seine USB-Seriennummer. Eine Sicherung enthält die Software des Herstellers und vielleicht dein WLAN-Passwort.

(C) 2027 Thomas Walloschke, secon trust consult
