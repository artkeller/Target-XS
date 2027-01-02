# KI-Erklärung

<!-- Version: P1V1R20 | Magic: TGXS-P1V1R20-20270101 | ID: P=TGXS O=SECON-TC U=<login at runtime> | (C) 2027 Thomas Walloschke, secon trust consult -->

English: [AI-DECLARATION.md](AI-DECLARATION.md)

**Ich habe Target-XS mit KI-Assistenz gebaut. Dies ist eine bewusste Entscheidung für dieses Projekt. Die KI ist ein Werkzeug. Die Verantwortung für die Inhalte des Projekts und für seine Entscheidungen liegt bei mir.**

## Warum mit KI

Ich hätte dieses Projekt auch allein umsetzen können. Nebenbei gestartet hätte ich es nicht, dafür ist der Aufwand viel zu groß. Mit KI als Werkzeug wurde es möglich, und zwar mit mehr Tests und Dokumentation, als einer allein neben dem Beruf schafft.

## Keine Kulisse

Massenhaft tauchen Projekte auf, die wie eine Hollywood-Kulisse gebaut sind: vorn eine beeindruckende Fassade, dahinter nichts. Auch mich nerven sie sehr, und ich lehne sie ab. Ich schule selbst Menschen im Umgang mit KI. An diesem Maßstab soll sich auch Target-XS messen lassen: Geh hinter die Fassade und sieh nach.

## Wer was gemacht hat

| | ich | die KI |
|---|---|---|
| Idee, Ziele, was dazugehört und was nicht | entschieden | gefragt, vorgeschlagen |
| Recherche, vorab und zwischendurch | mehrere KIs befragt, Ergebnisse vorgefiltert, zur Beurteilung weitergegeben | recherchiert; Claude hat die gefilterten Ergebnisse geprüft und vorgeschlagen, was übernommen wird |
| Konzept und Architektur | Richtung vorgegeben; Vorschläge freigegeben, geändert oder verworfen | Entwürfe, Alternativen und Empfehlungen ausgearbeitet |
| Code | Anforderungen, Entscheidungen, Abnahme | das meiste geschrieben, nach meinen Vorgaben |
| Code-Prüfung | **fast alles gelesen** und nachgefragt, wo ich einen Fehler vermutet habe | die eigene Arbeit geprüft; meine Rückfragen untersucht und Fehler behoben |
| Tests am PC und im Emulator | verlangt und die Messlatte gesetzt | geschrieben und ausgeführt |
| Tests auf echten Boards | **von mir, von Hand, auf meinen eigenen Boards** | Testplan geschrieben, meine Ergebnisse ausgewertet |
| Dokumentation, Englisch und Deutsch | Anforderungen, Korrekturen, Abnahme | das meiste geschrieben |
| Releases | jedes von mir freigegeben | vorbereitet |

Die Werkzeuge:

| KI | wofür |
|---|---|
| Claude (Anthropic) | Konzept, Code, Tests, Dokumentation, Qualitätssicherung, Beurteilung der Recherchen |
| ChatGPT (OpenAI), Gemini (Google), DeepSeek, Qwen (Alibaba Cloud) | Recherchen vorab und zwischendurch |
| Grok Imagine (xAI) | das Hintergrundbild der Uhr, siehe [apps/clock](apps/clock/README.md) |

Ein mit Qwen erzeugtes Bild stand für die Uhr zur Wahl und wurde nicht verwendet.

**Der Weg eines Ergebnisses:** Mehrere KIs recherchieren, ich filtere vor, Claude beurteilt und schlägt vor, ich gebe frei. Ohne meine Freigabe kommt nichts hinein.

## Warum du das nicht einfach glauben musst

Code von einer KI kann richtig aussehen und falsch sein. Deshalb gilt hier nichts nur, weil die KI es sagt:

- **Ein Mensch hat den Code gelesen.** Ich habe fast alles gelesen. Wo ich einen Fehler vermutet habe, habe ich nachgefragt, und die meisten dieser Rückfragen führten zu einer Korrektur.
- **Die Tests liegen im Repository.** Du kannst sie alle selbst laufen lassen: [tests](tests/README.md).
- **Echte Boards haben das letzte Wort.** Was noch kein echtes Board bestätigt hat, ist im [Datenblatt](docs/DATASHEET.de.md) als offen markiert und steht im [Testplan](docs/TESTPLAN.de.md).
- **Woher die Daten eines Boards stammen, steht dabei:** gemessen, vom Hersteller oder abgeleitet.
- **Images lassen sich nachbauen,** Byte für Byte, und haben eine Stückliste.
- **Geplant: Board-Tests durch die Community,** damit mehr Boards und mehr Menschen bestätigen oder widerlegen, was hier steht.

## Was die KI nicht ist

- Sie ist nicht der Autor dieses Projekts, sie entscheidet nichts und gibt nichts frei.
- Sie steckt nicht im Produkt. Keine Firmware und kein Werkzeug von Target-XS enthält eine KI oder spricht mit einer. Eine eigene App mit einer KI zu schreiben ist ein Angebot, keine Voraussetzung.

## Warum diese Erklärung

Sie ist eine freiwillige Selbsterklärung, für volle Transparenz. Findest du einen Fehler, ist es an mir, ihn zu beheben: Bitte ein Issue aufmachen.

Thomas Walloschke, secon trust consult, 2027-01-01

Claude, Anthropic, ChatGPT, OpenAI, Gemini, Google, DeepSeek, Qwen, Alibaba Cloud, Grok und xAI sind Namen oder Marken ihrer Inhaber. Target-XS steht mit ihnen in keiner Verbindung.

(C) 2027 Thomas Walloschke, secon trust consult
