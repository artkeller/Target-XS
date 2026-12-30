#!/usr/bin/env python3
# Target-XS - the messages of resolver, cleaner and preview in German, for the pages that speak both languages
# Version: P1V1R19 | Magic: TGXS-P1V1R19-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
"""The tools speak English; a message is written once, where it arises. The studio's page can be read in German as well: de()
gives a message in German, line by line, and what it does not know - the compiler's own words - as it is."""
import re

SIDE = {"portrait": "portrait (hochkant)", "landscape": "landscape (quer)", "shorter": "kürzere", "longer": "längere",
        "a field of keys": "Tastenfeld", "running text": "Lauftext"}
TOUCH = "; it says where on the screen a finger has to hit, not how the text is aligned"
TABLE = [(re.compile("^" + a + "$"), b) for a, b in (
    # resolve.py, tgxs.py: the design
    (r"(?:resolve: )?(portrait|landscape) layout: region (\S+) reaches beyond the screen: (.) \+ (.) = (.*), at most 100", r"\1: Das Feld \2 ragt über den Bildschirm hinaus: \3 + \4 = \5, höchstens 100 geht"),
    (r"(?:resolve: )?(portrait|landscape) layout: regions (\S+) and (\S+) overlap: \S+ ends at y (\S+), \S+ begins at (\S+)", r"\1: Die Felder \2 und \3 überlappen sich: \2 endet bei y \4, \3 beginnt bei \5"),
    (r"(?:resolve: )?(portrait|landscape): region (\S+) is there twice", r"\1: Das Feld \2 gibt es doppelt"),
    (r"(?:resolve: )?min_px: short \((\d+)\) is larger than long \((\d+)\); .*", r"min_px: short (\1) ist größer als long (\2); short ist die kürzere Seite des Bildschirms, egal wie das Board liegt"),
    (r"(?:resolve: )?(portrait|landscape): h: rest stands in (\S+) and (.*); only one.*", r"\1: h: rest steht bei \2 und \3; den Rest kann auf einer Seite nur ein Feld bekommen"),
    (r"(?:resolve: )?(portrait|landscape): region (\S+) has a y of its own below (\S+), .*", r"\1: Das Feld \2 hat ein eigenes y, steht aber unter \3, das den Rest bekommt; lass das y weg"),
    (r"(?:resolve: )?(portrait|landscape): region (\S+) is the first of its page, .*", r"\1: Das Feld \2 ist das erste seiner Seite, daneben (y: same) steht noch nichts"),
    (r"(?:resolve: )?(portrait|landscape): region (\S+) has both y and gap; .*", r"\1: Das Feld \2 hat y und gap; gap gilt nur für ein Feld ohne y"),
    (r"(?:resolve: )?(portrait|landscape): nothing is left for region (\S+) \(h: rest\); the others of its page take (\S+) % of the height", r"\1: Für das Feld \2 (h: rest) bleibt nichts übrig; die anderen Felder der Seite brauchen \3 % der Höhe"),
    (r"the screen is too small: its (shorter|longer) side has (\d+) px, the design asks for (\d+) \(min_px, (\w+)\)", r"der Bildschirm ist zu klein: Die \1 Seite hat \2 Pixel, die App verlangt \3 (min_px, \4)"),
    (r"the design has no (portrait|landscape) layout, and this board stands that way", r"es fehlt die Aufteilung für \1, und so steht dieses Board"),
    (r"the text \"(.*)\" does not fit (a key of|region) (\S+) \((\d+) x (\d+) px\) in the smallest font", r"der Text „\1“ passt auch in der kleinsten Schrift nicht in das Feld \3 (\4 x \5 Pixel)"),
    (r"the copyright line does not fit region copyright \((\d+) x (\d+) px\) in one line of the smallest font", r"die Copyright-Zeile passt auch in der kleinsten Schrift nicht in das Feld copyright (\1 x \2 Pixel)"),
    (r"the keys of region (\S+) do not fit into (\d+) x (\d+) px", r"die Tasten des Feldes \1 passen nicht in \2 x \3 Pixel"),
    (r"requires (.*), board has none(?: of them)?", r"die App braucht \1, das Board hat es nicht"),
    (r"region (\S+): ([\d.]+) times the size \(or a shorter longest text\) reaches (\d+)'", r"Feld \1: Mit \2-facher Größe (oder kürzerem längsten Text) wäre es gut lesbar (\3')"),
    (r"region (\S+): a line holds (\d+) characters in the smallest legible font, (\d+) are asked for", r"Feld \1: In der kleinsten gut lesbaren Schrift passen \2 Zeichen in eine Zeile, verlangt sind \3"),
    (r"touch target (\S+): (\d+) px instead of (\d+) reach (\d+) mm", r"Feld \1 ist klein für einen Finger: \2 statt \3 Pixel wären die verlangten \4 mm (touch)"),
    (r"aspect (\S+) outside (\S+)\.\.(\S+)", r"das Seitenverhältnis \1 liegt außerhalb von \2 bis \3"),
    (r"(?:resolve: )?group (\S+) has fonts of different families", r"Die Gruppe \1 hat Schriften aus verschiedenen Familien"),
    (r"(?:resolve: )?region (\S+): no font has (.*)", r"Feld \1: Keine Schrift hat diese Zeichen: \2"),
    (r"(?:resolve: )?\{(\S+)\} is not known; possible are (.*?)(?:; is it (\S+)\?)?", r"{\1} gibt es nicht; möglich sind \2"),
    (r"(?:resolve: )?(portrait|landscape): region (\S+) has away; .*", r"\1: Das Feld \2 hat away; wegrutschen kann nur die Zeile copyright"),
    (r"(?:resolve: )?the logo of away is (\d+) px high, above the strip there are (\d+); .*", r"Das Logo (away) ist \1 Pixel hoch, über dem Streifen sind \2 frei; lass h weg, dann nimmt es, was da ist"),
    (r"(?:resolve: )?the logo (\S+) is not in the folder of the app", r"Das Logo \1 liegt nicht im Ordner der App"),
    (r"(?:resolve: )?the logo (\S+) (?:has to have|is not a PNG|is damaged).*", r"Das Logo \1 lässt sich nicht lesen; speichere es als gewöhnliches PNG (8 Bit je Farbe, nicht interlaced)"),
    (r"(?:resolve: )?the logo (\S+) is (\d+) x (\d+) px; at most (\d+) x .*", r"Das Logo \1 hat \2 x \3 Pixel; höchstens \4 x \4 gehen"),
    # tgxs.py: the schema
    (r"  region (\S+) \((portrait|landscape)\), (.*): (.*) is not possible here, only: (.*)" + re.escape(TOUCH), r"  Feld \1 (\2), \3: \4 geht hier nicht, nur: \5; es sagt, wo auf dem Bildschirm der Finger treffen muss, nicht wie der Text ausgerichtet ist"),
    (r"  region (\S+) \((portrait|landscape)\), (.*): (.*) is not possible here, only: (.*)", r"  Feld \1 (\2), \3: \4 geht hier nicht, nur: \5"),
    (r"  region (\S+) \((portrait|landscape)\)(, .*)?: (.*) is not known here; is it (.*)\?", r"  Feld \1 (\2)\3: \4 gibt es hier nicht; meinst du \5?"),
    (r"  region (\S+) \((portrait|landscape)\)(, .*)?: (.*) is not known here", r"  Feld \1 (\2)\3: \4 gibt es hier nicht"),
    (r"  region (\S+) \((portrait|landscape)\)(, .*)?: (.*) is missing", r"  Feld \1 (\2)\3: \4 fehlt"),
    (r"(\S+\.yaml:\d+): cannot be read from here on \((.*)\); .*", r"\1: Ab hier nicht lesbar (\2); meist fehlt hier oder eine Zeile darüber eine Klammer, ein Anführungszeichen oder ein Komma, oder die Einrückung stimmt nicht"),
    # studio.py, preview.py, cleaner.py
    (r"fits no board", r"passt auf kein Board"),
    (r"preview: building (\S+) for the browser failed:", r"Der Compiler versteht den Code von \1 so nicht:"),
    (r"cleaner: the code draws a page by lines \((\S+), (.*)\), but requires.yaml has no design_rows; .*", r"Der Code zeichnet eine Seite zeilenweise (\1, \2), in der requires.yaml fehlt aber design_rows; ohne das lässt sich diese Seite nicht bauen"),
)]


def _line(t):
    for a, b in TABLE:
        m = a.match(t)
        if m:
            t = re.sub(r"\\(\d)", lambda x: SIDE.get(m.group(int(x.group(1))) or "", m.group(int(x.group(1))) or ""), b)
            return re.sub(r"\((portrait|landscape) \((\w+)\)\)", r"(\1, \2)", t)
    return t


def de(text):
    return "\n".join(_line(x) for x in text.split("\n"))
