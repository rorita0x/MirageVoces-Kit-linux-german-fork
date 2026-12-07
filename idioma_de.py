"""Reglas en aleman: se usan con "idioma": "de" (config.local.json). Mismas claves internas que las espanolas
("aqui", "oigo", "saludo", "que_pasa"...): el mod las reconoce por ese nombre, no por el idioma.

Los patrones van sobre el texto normalizado (minusculas, sin dieresis, ß -> ss): "hörst" -> "horst".
"""

# ---------------------------------------------------------------- dialogo.py
ACTOS = [
    ("saludo", [r"\b(hallo+|hey|hi|servus|moin|huhu|was geht)\b", r"^\W*na\b"]),
    ("busca", [r"\bist (da|hier|dort) (\w+ )?(wer|jemand|einer|irgendwer|irgendjemand)\b",
               r"\b(jemand|wer|irgendwer|irgendjemand) (da|hier|dort)$", r"\b(bist|seid) (du|ihr) (noch )?(da|hier|dort)\b",
               r"\b(horst|hort) (du|ihr|man) mich\b", r"\bwer (ist|war) (da|das|dort)\b",
               r"\bwo (\w+ ){0,2}(bist|seid|steckst|steckt) (du|ihr)\b"]),
    ("aqui", [r"\b(ich bin|wir sind|bin) (hier|da|drin|drinnen|draussen|oben|unten|im|in der|beim|bei der)\b",
              r"^\W*(hier|da druben)\b", r"\bhier bin ich\b", r"\b(ich bin|bin) (noch|immer noch) (hier|da)\b"]),
    ("sitio", [r"\b(im|in der|in dem|beim|bei der|am) (raum|zimmer|gang|flur|schiff|eingang|ausgang|treppe|aufzug|lager|"
               r"halle|keller|tur)\b",
               r"\b(oben|unten|ganz hinten|links|rechts|hinten|vorne|um die ecke)\b"]),
    ("voy", [r"\b(ich )?(komme|komm)\b(?! (nicht|raus|her|mit))", r"\b(bin|ich bin) (unterwegs|gleich da|sofort da)\b",
             r"\bwarte(t)?( mal)?\b", r"\b(moment|sekunde|augenblick)\b"]),
    ("ven", [r"\b(komm|kommt) (her|mit|hierher|schnell|rein)\b", r"\b(folg|folgt) mir\b", r"\bhier (lang|entlang)\b"]),
    ("oigo", [r"\bich (hor|hore|versteh|verstehe) (dich|euch)\b", r"\blaut und deutlich\b"]),
    ("bien", [r"\b(mir gehts|mir geht s|mir geht es|uns geht es) gut\b", r"\balles (gut|okay|ok|klar)\b",
              r"\b(keine sorge|ich lebe noch|ich bin okay|ich bin ok)\b"]),
    ("si", []),   # se mira aparte (ver SI): solo frases cortas que empiezan asi
    ("no", [r"^\W*(nein|nee|ne)\b"]),
    ("ayuda", [r"\b(hilfe|hilf mir|helft mir|rettet mich|rette mich)\b", r"\b(lasst|lass) mich nicht\b",
               r"\bich komm(e)? nicht raus\b", r"\bich stecke fest\b"]),
    ("aviso", [r"\b(vorsicht|achtung|pass auf|passt auf|lauf|lauft|renn|rennt|weg da|zuruck)\b",
               r"\b(hinter dir|hinter euch|da kommt|es kommt|er kommt|die kommen|verfolgt mich|ist hier)\b"]),
    ("que_pasa", [r"\bwas (war|ist) (das|denn das|da los|passiert|los)\b", r"\b(hast du|habt ihr) das (gehort|gesehen)\b",
                  r"\bwas zum (teufel|henker)\b"]),
    ("miedo", [r"\b(angst|gruselig|unheimlich|creepy|nicht geheuer)\b", r"\bich (hore|hor) (schritte|was|etwas|gerausche)\b"]),
    ("risa", [r"\b(ha|he|hi){2,}", r"\bhaha"]),
    ("grito", [r"\ba{3,}h*\b", r"\bah{2,}\b", r"\bnein nein nein\b", r"\b(scheisse|verdammt|oh gott|ach du scheisse)\b"]),
    ("adios", [r"\b(tschuss|ciao|bis dann|bis spater|man sieht sich)\b"]),
]
DONDE = r"\bwo (\w+ ){0,2}(bist|seid|steckst|steckt|bleibst|bleibt) (du|ihr)\b"
OIR = r"\b(horst|hort) (du|ihr|man) mich\b|\b(kannst|konnt) (du|ihr) mich (\w+ )?(horen|verstehen)\b|\bhort mich (\w+ )?(wer|jemand|einer)\b"
ESTADO = (r"\b(bist|seid) (du|ihr) (\w+ )?(okay|ok|verletzt|in ordnung)\b|\b(gehts|geht s|geht es) (dir|euch) gut\b"
          r"|\b(lebst|lebt) (du|ihr) noch\b|\bist (dir|euch) (was|etwas) passiert\b|\balles (gut|okay|ok)\b")
VENIR = r"\b(kommst|kommt) (du|ihr)\b|\b(folgst|folgt) (du|ihr) mir\b|\b(bist|seid) (du|ihr) (unterwegs|gleich da)\b"
SI = r"(ja|jo|jap|jep|okay|ok|klar|genau|passt|na klar|jawohl|stimmt|richtig)\b"
RELLENO = {"eh", "hey", "ey", "du", "hallo", "und", "na", "oh", "also", "alter", "leute"}

# ---------------------------------------------------------------- respuestas.py
TIPOS = {
    "aqui": ["ich bin hier", "bin hier", "hier", "hier bin ich", "ich bin da", "bin da", "hier drin", "hier drinnen",
             "hier draussen", "hier oben", "hier unten", "ich bin hier drin", "ich bin hier oben", "ich bin hier unten",
             "ich bin noch hier", "bin noch da", "hier druben", "ich bin hier druben", "da druben"],
    "oigo": ["ich hor dich", "ich hore dich", "ich hor euch", "ich hore euch", "hor dich", "ja ich hor dich",
             "ich hor dich gut", "laut und deutlich", "ich versteh dich", "ich verstehe dich"],
    "hola": ["hallo", "hey", "hi", "servus", "moin", "na"],
    "bien": ["mir gehts gut", "mir geht s gut", "mir geht es gut", "alles gut", "alles okay", "alles ok", "alles klar",
             "gut", "ich bin okay", "ich lebe noch", "lebe noch", "keine sorge"],
    "voy": ["ich komme", "komme", "ich komm", "komm gleich", "komme gleich", "bin unterwegs", "ich bin unterwegs",
            "bin gleich da", "gleich da", "ich bin gleich da", "bin sofort da", "warte", "wartet", "warte mal", "moment",
            "sekunde", "einen moment", "eine sekunde"],
    "si": ["ja", "jo", "jap", "jep", "okay", "ok", "klar", "genau", "passt", "na klar", "jawohl", "stimmt", "richtig",
           "ja klar", "ja genau"],
}

# ---------------------------------------------------------------- mirage_voces.py
# Woerter, an die Whisper den folgenden Namen klebt ("lauf, Flo" -> "laufflo").
PEGADAS = {"lauf", "komm", "hey", "ey", "hallo", "los", "warte", "vorsicht", "hilfe", "und", "na", "du", "oh", "achtung",
           "schau", "guck", "tschuss", "renn"}
# Was verraet, dass ueber den Mod oder Technik geredet wird und nicht ueber die Runde.
META = (r"\b(mods?|whisper|stimmtest|stimmentest|funktioniert|funktionieren|bots?|discord|config|konfiguration|"
        r"thunderstore|installier\w*|server|computer|rechner|mikro|mikrofon|aufnahme|aufnehmen|audios?|programm|"
        r"skript|script|virus|antivirus|untertitel\w*|abonnier\w*|update\w*|download\w*|herunterlad\w*|kalibrier\w*|"
        r"mirage|einstellung\w*)\b")
MULETILLAS = {"eh", "hey", "ey", "hallo", "du", "na", "oh", "und", "ah", "also", "alter", "oi"}
RISA = r"(ha|he|hi){2,}h?"     # "jaja" ist im Deutschen kein Lachen
PROMPT = "Eine Runde Lethal Company. Es geht um: {palabras}. Die Spieler heißen: {nombres}."

# ---------------------------------------------------------------- resumen_noche.py
MONSTRUOS = {
    "Flowerman": "Bracken", "Crawler": "Thumper", "Hoarding bug": "Hoarding Bug", "Spring": "Coil-Head",
    "Jester": "Jester", "Blob": "Hygrodere", "Centipede": "Snare Flea", "Bunker Spider": "Spinne",
    "MouthDog": "Augenloser Hund", "ForestGiant": "Riese", "Masked": "Maskierter", "Nutcracker": "Nussknacker",
    "Butler": "Butler", "Girl": "Geistermädchen", "Puffer": "Spore Lizard", "Baboon hawk": "Baboon Hawk",
    "Earth Leviathan": "Riesenwurm", "RadMech": "Old Bird", "Clay Surgeon": "Barber", "Maneater": "Maneater",
}
CAUSAS = {
    "Unknown": "etwas Unbekanntes", "Bludgeoning": "erschlagen", "Gravity": "abgestürzt", "Blast": "eine Explosion",
    "Strangulation": "erwürgt", "Suffocation": "erstickt", "Mauling": "zerfleischt", "Gunshots": "erschossen",
    "Crushing": "zerquetscht", "Drowning": "ertrunken", "Abandoned": "auf dem Mond zurückgelassen",
    "Electrocution": "Stromschlag", "Kicking": "zu Tode getreten", "Burning": "verbrannt", "Stabbing": "erstochen",
    "Fan": "ein Ventilator", "Inertia": "ein Aufprall", "Snipped": "in zwei Hälften geschnitten",
}
SUSTOS = [
    ("imita", "Monster, die eine Stimme nachgemacht haben"), ("respuesta", "Fragen, auf die etwas Unmenschliches antwortete"),
    ("solo", "Flüstern für Leute, die allein waren"), ("ultimas", "Wiederholte letzte Worte"),
    ("cadaver", "Leichen, die geflüstert haben"), ("walkie", "Falsche Walkie-Funksprüche"), ("puerta", "Stimmen hinter Türen"),
    ("altavoz", "Tote im Schiffslautsprecher"), ("bracken", "Sätze des Bracken"),
    ("bracken_enfado", "Wie oft der Bracken wütend wurde"),
]
# Ein echter Schrei / Panik (auf dem Text in Kleinbuchstaben, mit Umlauten)
GRITO = r"\b(a{3,}h*|ah{2,}|nein nein|oh gott|oh mein gott|ach du schei(ss|ß)e|mama|mami|hilfe)\b"
GRITO_AYUDA = r"\b(hilfe|hilf mir|helft mir|lauf|lauft|läuft|renn|rennt|weg hier|vorsicht|rettet mich)\b"
GRITO_TACO = r"\b(schei(ss|ß)e|verdammt|alter|fuck|oh|uh|ah|nein)\b"
NO_SUSTO = r"\b(hallo|stimmtest|okay|ok|los|komm|tschüss|tschuss)\b"
TEXTOS = {
    "(grito)": "(Schrei)",
    "justo antes de morir": "kurz vor dem Tod",
    "al morir": "beim Sterben",
    "cuando murió {quien}": "als {quien} starb",
    "después de que le contestara algo con la voz de {quien}": "nachdem etwas mit der Stimme von {quien} geantwortet hat",
    "solo, oyendo una voz": "allein, während eine Stimme flüsterte",
    "con un {bicho} imitando a {quien} cerca": "während ein {bicho} in der Nähe {quien} nachmachte",
    "con una voz detrás de la puerta": "mit einer Stimme hinter der Tür",
    "con una voz por el walkie": "mit einer Stimme im Walkie",
    "con un cadáver susurrando": "neben einer flüsternden Leiche",
    "con el Bracken encima": "mit dem Bracken im Nacken",
    "con el Bracken persiguiéndole": "während der Bracken hinter ihm her war",
    "El más hablador": "Quasselstrippe",
    "{n} frase": "{n} Satz",
    "{n} frases": "{n} Sätze",
    "El más asustadizo": "Größter Angsthase",
    "{n} grito": "{n} Schrei",
    "{n} gritos": "{n} Schreie",
    "Primero en caer": "Als Erstes gestorben",
    "Más veces muerto": "Am häufigsten gestorben",
    "{n} veces": "{n}-mal",
    "Superviviente": "Überlebt",
    "no murió en toda la noche": "ist die ganze Nacht nicht gestorben",
    "Noche del {fecha}": "Nacht vom {fecha}",
    "{n} jugadores": "{n} Spieler",
    "{n} lunas": "{n} Monde",
    "🏆 Premios de la noche": "🏆 Preise der Nacht",
    "💀 Muertes": "💀 Tode",
    "Esta partida es de antes de que el mod apuntara las muertes: a partir de ahora saldrán aquí, con sus últimas palabras.":
        "Diese Runde ist älter als das Tagebuch des Mods: ab jetzt stehen die Tode hier, mit ihren letzten Worten.",
    "Nadie murió. Sospechoso.": "Niemand ist gestorben. Verdächtig.",
    "últimas palabras": "letzte Worte",
    "🎧 10 s antes · muere · 5 s después": "🎧 10 s davor · stirbt · 5 s danach",
    "👂 Le contestó algo que no era humano": "👂 Etwas Unmenschliches hat geantwortet",
    "{como}… pero no era {voz}": "{como}… aber es war nicht {voz}",
    "{quien} se quedó solo y oyó una voz: la de {otro}.": "{quien} war allein und hörte eine Stimme: die von {otro}.",
    "😱 Gritos de la noche": "😱 Schreie der Nacht",
    "🎃 Sustos que saltaron": "🎃 Schreckmomente",
    "🗣️ Quién habló más": "🗣️ Wer am meisten geredet hat",
    "💬 Frases de la noche": "💬 Sätze der Nacht",
    "MirageVoces · generado el {fecha}": "MirageVoces · erstellt am {fecha}",
}
# Wie das Mod eine Antwort abgespielt hat (eventos.jsonl, auf Spanisch) -> Deutsch
COMO = [
    ("sigue hablando desde el mismo sitio", "redet weiter vom selben Ort"),
    ("sigue hablando por el walkie", "redet weiter über das Walkie"),
    ("sigue hablando ", "redet weiter als "),
    ("tras una puerta", "hinter einer Tür"),
    ("por el walkie", "über das Walkie"),
    ("desde un rincon oculto", "aus einer dunklen Ecke"),
    ("contesta ", "Antwort von "),
]
