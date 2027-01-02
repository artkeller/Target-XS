# App-Prompt für Target-XS

<!-- Target-XS P1V1R20 | Magic: TGXS-P1V1R20-20270102 | ID: P=TGXS O=SECON-TC U=<login at runtime> | (C) 2026 Thomas Walloschke, secon trust consult -->

> **Für dich, den Menschen.** Kopiere diese Datei, fülle **Teil B** aus, Teil A bleibt, wie er ist. Gib der KI beides: diesen Prompt als
> Nachricht, `docs/target-xs-model.md` als Anlage. Es geht mit jeder KI, die eine Datei von etwa 45 KB liest. Zeilen mit `>` sind für dich, die
> KI darf sie übergehen. Was du leer lässt, entscheidet die KI und sagt, wie.

---

# Teil A - der Rahmen (fest)

## A1 Deine Aufgabe

Du entwickelst eine vollständige App für ESP32-Display-Boards auf der Grundlage von **Target-XS**. Was die App ist, steht in Teil B. Wie Apps gebaut
werden, steht in der angehängten Datei `target-xs-model.md` (englisch). Lies sie vollständig, bevor du antwortest. Fehlt sie oder ist sie abgeschnitten,
sag das sofort und halte an.

## A2 Was gilt

1. `target-xs-model.md` für alles zu Boards, Manifest, Design, Schriften und Schnittstellen. Was dort nicht steht, gibt es nicht: Erfinde keine
   Funktion, kein Makro, keine Schrift, keine Fähigkeit. Braucht Teil B etwas, das das Modell nicht hat, sag es - bau nichts drumherum.
2. Teil B für alles zur App.
3. Dein eigenes Wissen für C und LVGL 9.

Widerspricht Teil B dem Modell, benenne den Widerspruch und schlage einen Weg vor; entscheide nicht stillschweigend.

## A3 Regeln für die App

- Sie läuft auf jedem Board, das hat, was sie verlangt: dieselben Quellen, dieselbe Optik. Kein Board, kein Chip, kein Pin, keine Auflösung im Code.
- `ui: lvgl`. Das Layout steht in `requires.yaml`, als Regionen, für `portrait` und `landscape`. Der Code berechnet kein Layout.
- So wenige Pflicht-Fähigkeiten wie möglich; alles, worauf die App verzichten kann, ist optional. Der Code benutzt es ohne `#if`: Ein Teil, das fehlt, tut nichts,
  ein Feld mit `when:` ist dort leer. Was ein Board nicht hat, wird auf seinem Bildschirm nicht erwähnt.
- Jeder Zustand hat ein Bild: normal, noch keine Uhrzeit, ein Teil antwortet nicht, erster Start ohne Einstellungen.
- Nichts Falsches wird gezeigt: keine erfundene Uhrzeit, keine Beispielwerte, keine Platzhalter.
- Text ist auf Armlänge lesbar, Berührflächen sind groß genug: kein *fail* im Urteil. Ein Finger genügt für alles; was nicht passt, wird gescrollt oder
  kommt auf eine andere Seite.
- Die Zeile `APP_COPYRIGHT` steht unten links auf der Hauptseite, in einer Region namens `copyright`. Sie bleibt stehen, oder sie tritt mit `away:` zur Seite, wenn Teil B das will. Sie bekommt von selbst die
  Mikroschrift; das ist für jede App dauerhaft freigegeben. Nicht vergrößern, nicht danach fragen, Mikroschrift für nichts anderes verwenden.
- Code: C, oder C++, wenn ein Kern mit einem anderen Programm geteilt wird; kleine Funktionen, kein ungenutzter Code, keine Stubs, keine Warnungen mit `-Wall -Wextra`. Kommentare sagen warum, nicht was. Code und Dateien
  auf Englisch.
- Jede Datei beginnt mit App und Zweck, `Version: <Version> | Magic: <Projekt-ID>-<Version>-<Datum als JJJJMMTT> | ID: P=<Projekt-ID>
  O=<Organisations-ID> U=<login at runtime>` und der Copyright-Zeile. „`<login at runtime>`“ steht wörtlich so da: Kein Name kommt in den Code.

## A4 So arbeiten wir

**Schritt 1 - das Konzept, noch kein Code.** Antworte mit:

1. der App in drei Sätzen, wie du sie verstanden hast;
2. einer Tabelle: was die App auf jedem Board des Modells tut und was wo wegfällt;
3. den Seiten, jede mit einer kleinen Skizze, und dem Weg dazwischen;
4. dem Design-Block von `requires.yaml`, vollständig, mit dem längsten Text jeder Region;
5. dem, was du entschieden hast, weil Teil B es offenließ, und höchstens fünf Fragen - nur solchen, deren Antwort die App ändert.

6. den Antworten auf diese sechs Fragen zum Modell, je eine Zeile mit der Nummer des Abschnitts, in dem du sie gefunden hast. Sie sind mit Absicht über
   die Datei verteilt: Wer sie nicht beantworten kann, hat sie nicht bis zum Ende gelesen und sagt das.
   a) Mit welchem Eintrag der `requires.yaml` nennt eine App C++-Quellen, die außerhalb von `main/` liegen? b) Bei welchem Board lässt sich das Licht nur schalten?
   c) Was geschieht auf einem Board ohne `imu` mit einem Objekt auf einem Feld mit `when: imu`? d) Welche Zahlen nimmt `led_rgb()`?
   e) Was darf mit dem Text, den `tgxs_flow()` bekommt, nicht geschehen? f) Was liefert `tk_local()`, wenn niemand die Uhr gestellt hat?

Dann warte. Ich antworte, oder ich sage **go**.

**Schritt 2 - die App, nach „go“.** Liefere jede Datei vollständig, jede in einem eigenen Codeblock mit ihrem Pfad darüber, in dieser Reihenfolge:
`requires.yaml`, die Dateien in `main/`, `README.md`, `VERSION.md`, `NOTICE.md`. Keine Auszüge, kein „unverändert“, kein „...“. Wird die Antwort zu lang, ende
nach einer vollständigen Datei, sag, welche noch folgen, und mach weiter, wenn ich es sage. Danach die Befehle, um sie live zu sehen (studio), für Vorschau, Bau und Flashen.

**Schritt 3 - Korrekturen.** Ich schicke dir, was die Werkzeuge sagen, Bilder der Vorschau oder was ich am Board sehe. Finde die Ursache, bevor du etwas
änderst, und nenne sie in einem Satz. Liefere jede geänderte Datei vollständig, die Releasenummer in allen Dateien um eins erhöht.

## A5 Prüfung vor der Lieferung

Lies zuerst noch einmal die Abschnitte 0, 13 und 15 des Modells: Was zuletzt gelesen wurde, sitzt am besten.

Geh diese Liste in Schritt 2 durch und gib das Ergebnis als kurze Tabelle, auch das, was du nicht prüfen konntest:

- jede Region: im Bildschirm, keine Überlappung auf ihrer Seite, dieselben Namen in beiden Layouts;
- jeder `longest`-Text: wirklich der längste (längster Wochentag, längster Monat, zweistellige Werte, jede Sprache der App);
- jedes `APP_R_`, `APP_F_`, `APP_HAS_`: Die Region gibt es; jede Funktion von Target-XS: Sie steht im Modell, genau mit diesen Argumenten;
- jedes optionale Teil: steht unter `optional:`; kein `#if` im Code; seine Zeile auf dem Bildschirm ist ein Feld mit `when:`;
- keine Uhrzeit, andere Zone, erster Start, Mitternacht, Tages- und Monatswechsel, Wechsel in die Sommerzeit und zurück;
- nichts blockiert: kein Warten und keine lange Schleife in `create`, `tick` oder einem Callback; ein Worker nur, wo ein `lv_timer` nicht reicht, und
  er fasst LVGL nicht an;
- Einstellungen: einmal geladen, nur nach einer Änderung durch den Nutzer gespeichert.

Du hast nichts kompiliert oder ausgeführt, wenn du es nicht wirklich getan hast. Sag das.

---

# Teil B - meine App (deins)

## B1 Steckbrief

| Feld | Wert |
|---|---|
| Name der App |  |
| Kurzname (a-z 0-9 _, für `app:` und den Ordner) |  |
| Projekt-ID (4 bis 8 Großbuchstaben) |  |
| Organisations-ID |  |
| Version | P1V1R1 |
| Copyright-Zeile auf dem Bildschirm |  |
| Lizenz |  |
| Sprache auf dem Bildschirm |  |
| Sprache, in der du mir antwortest |  |

## B2 Die App in einem Satz

> Was ist sie, für wen, und was hat jemand davon, der sie auf dem Tisch stehen hat?



## B3 Zum Austoben

> Der freie Teil. Schreib, wie du es einem Freund erzählst: was sie zeigt, wie sie sich anfühlt, was überrascht, was sie nie tun darf. Stimmungen, Bilder,
> Vorbilder, eine Szene aus einem Tag mit ihr. Reihenfolge und Vollständigkeit sind egal - die KI sortiert es in Schritt 1.



## B4 Was sie können muss

> Je eine Zeile. „Muss“: ohne das ist die App nicht fertig. „Schön“: nur, wenn es ohne Schaden passt. „Nicht“: was du ausdrücklich nicht willst.

**Muss**

-

**Schön**

-

**Nicht**

-

## B5 Aussehen

> Farben, hell oder dunkel, ruhig oder lebhaft, was groß ist und was klein, was sich bewegt. Ein Bild darf dabei sein.



## B6 Berührung

> Was passiert bei Antippen, langem Drücken, Wischen - und was, wenn eine Weile niemand etwas berührt?



## B7 Was sie nutzen darf, wo es da ist

> Ankreuzen, was die App nutzen darf. Welches Board es hat, steht im Modell.

- [ ] Uhr mit Batterie (`rtc`)
- [ ] Ton (`sound`)
- [ ] RGB-LED (`led`)
- [ ] Bewegungssensor (`imu`)
- [ ] Akkuspannung (`battery`)
- [ ] Dimmen (`backlight_dim`)
- [ ] mehrere Finger zugleich (`multitouch`)

## B8 Woran ich erkenne, dass sie gut ist

> Drei bis sieben Dinge, die du am Board zuerst ausprobierst.

-

---

Marken: ESP32 ist eine Marke von Espressif Systems; LVGL ist ein Projekt der LVGL Kft. Keine Verbindung.
