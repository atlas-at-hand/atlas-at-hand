"""The landmarks, walls, bridges and aqueducts of content/<city>, put on the ground, with the land each of them takes."""

from __future__ import annotations

import re

import numpy as np
import shapely
import shapely.ops
from shapely.geometry.base import BaseGeometry

from atlas.derivations.city import place
from atlas.derivations.city.buildings import Building
from atlas.derivations.city.lots import box_around
from atlas.importers.osm import Feature

WIKI = "https://en.wikipedia.org/wiki/"


def wiki(title: str) -> str:
    """The address of an article of the English Wikipedia, or of another one's where the title starts with its code, such as
    `ja:` for the Japanese, for places that the English one has no article on. A whole address is kept as it is."""
    if title.startswith("https://"):
        return title
    code, _, rest = title.partition(":")
    if rest and len(code) == 2 and code.islower():
        return f"https://{code}.wikipedia.org/wiki/{rest}"
    return WIKI + title


# The kinds that web/src/city/model.ts knows.
KINDS = {"temple", "tholos", "pantheon", "amphitheatre", "stadium", "theatre", "circus", "court", "hall", "church", "baths", "palace", "drum",
         "arch", "column", "obelisk", "pyramid", "tower", "block", "rotunda", "colonnade", "monument", "basilica", "statue", "steps", "outline",
         "mosque", "sophia", "crossed", "forum", "spire", "fort", "basin", "hanging", "gate", "cathedral", "lattice",
         "greek", "erechtheion", "propylaia", "stoa", "cavea", "stade", "portico", "octagon", "shrine", "sheds",
         "steeple", "stpauls", "keep", "longhall", "clock", "pinnacled", "playhouse", "crystal", "shed", "power", "tent",
         "skylon", "mast", "ship", "barrier", "mandir", "wheel", "bascule", "skyscraper",
         "cased", "mastabas", "sphinx", "pylon", "cairene", "bab", "lotus", "hindu",
         "dian", "gatehouse", "pagoda", "dagoba", "roundhall", "stele", "loop", "egg", "nest", "tvtower",
         "muqarnas", "shaheed", "swords", "shield", "pod",
         "teocalli", "ballcourt", "baroque", "kancha", "torreon", "rock",
         "minar", "mausoleum", "masjid", "pavilion", "darwaza", "petals",
         "onion", "tented", "kremlin", "belfry", "vysotka", "hyperboloid", "stepped", "telecom", "tai", "ta",
         "hondo", "gojunoto", "tenshu", "goten", "torii", "spindle", "kaizuka", "tanbo",
         "kondo", "tou", "otorii", "tenshukaku", "shinden", "kairo", "candle",
         "iwan", "talar", "dovecote", "menar", "bazaar", "umayyad",
         "facade", "domed", "bastions",
         "belem", "padrao", "cristo", "jamaa", "riad", "tannery",
         "windmill",
         "kofun",
         "ubosot", "chedi", "prang", "prasat", "swing", "wings", "pom",
         "observatory",
         "seoktap", "cheomseong",
         "qubba", "sepulchre", "hekhal",
         "mezquita", "campanario", "noria",
         "campanile",
         "pharos", "tilted",
         "khmer",
         "motherland", "rainbow",
         "degah", "stupa", "shikhara",
         "sahel",
         "niche", "tianshu",
         "wasi",
         "hittite",
         "setback", "liberty",
         "cantilever",
         "kata", "longhouse", "barn", "klockstapel",
         "millennium", "zvonnitsa", "logchurch",
         "riga", "tripod", "gaisma",
         "fiore", "battistero", "comune", "shopbridge", "giotto", "ottagono", "toscana",
         "halletoren", "stadspoort", "raadhuis", "kerk", "kraan", "staakmolen",
         "ark", "darvoza", "samanid", "kalon", "chorminor", "toqi",
         "arg", "manar",
         "bowstring", "urns",
         "pyatthat", "turrets", "stelae", "teak", "kaunghmu", "meru", "pahto", "chinthe",
         "babylonian",
         "apadana", "takht", "crag", "cruciform", "relief", "kaba", "tentcity",
         "megaron", "ramp", "trench", "horse",
         "rockcut", "nabtemple", "colonnades",
         "harappan", "khuhi", "thul",
         "talud", "compound", "balloons",
         "ghat", "mahal", "nagara", "dhamek", "chaukhandi", "lat", "trussed",
         "peten", "vaulted", "twins", "estelas", "platform", "triada",
         "domus",
         "earthwork", "henge", "thatched", "post", "catenary", "deckarch", "steamboat", "bottle",
         "ziggurat", "shaftgrave", "reedhall", "reedboat", "shelter",
         "daga", "stonecone", "monoliths", "boulders",
         "palmyrene",
         "bekhen", "papyrus", "naos", "djeser", "colossi", "sphinxes", "hypogeum", "vaults",
         "ciudadela", "huaca", "caballitos",
         "kukulkan", "guerreros", "hypostyle", "pelota", "dais", "caracol", "puuc",
         "aedicula", "necropolis", "crossdomes",
         "mansard", "casa", "basamento", "torre", "conduit", "corbel",
         "malwiya", "samarran", "amma", "sulaybiyya", "viewmound",
         "gu", "zedi",
         "assyrian", "hadba", "mawsili",
         "beehive", "liongate", "shaftgraves", "palatial", "postern", "rundbau",
         "minoan", "kouloura", "theatral", "horns", "lobed",
         "deco",
         "citadelgate", "storeyed",
         "koshk", "sanjar", "icehouse", "portals", "yurts",
         "tripartite", "conecourt", "anu", "karaindash", "gareus",
         "adivino", "range", "portal", "chultun",
         "assunta", "nuovo", "pubblico", "mangia", "conca", "portone", "fonte",
         "antiochene",
         "steppyramid", "bentpyramid", "heap", "suntemple", "niched", "lying", "qasr", "sedcourt",
         "gonbad", "hafezieh", "khoda", "emarat", "taq", "saadieh",
         "haram",
         "zapotec", "arrowhead", "sunkcourt", "arcaded", "velaria", "ahuehuete",
         "phum", "lankan", "wihan", "mondop", "prangs", "kilns", "pratu", "phra",
         "dom", "romanik", "torburg", "ratsturm", "schraegseil", "kranhaus",
         "treasury", "peripteros", "votive", "exvoto", "stadion", "castalia", "grotto",
         "tyrian",
         "ragusan",
         "duomo", "castello", "galleria", "velasca", "sansiro", "bosco", "lorenzo", "lombarda", "broletto", "pirellone", "caselli", "colonne",
         "lanterna", "sanlorenzo", "ligure", "soprana", "bigo", "bolla", "matitone", "morandi", "scafo", "flyover", "gantries", "ferraris",
         "supe",
         "aksumite",
         "gopura", "mandapa", "koil", "salu", "dibba", "aramane", "kamal", "gajashala", "snana", "kaval", "ratha", "murti", "kalyani",
         "kushite", "meroitic",
         "pergamene",
         "olympian",
         "ravennate", "vitale", "teodorico", "sacello", "cilindro", "liburna", "refrigerante",
         "pearl", "jinmao", "aperture", "helix", "dougong",
         "giralda", "torreoro", "hispalense", "hemiciclo", "setas",
         "canton", "zhongshan",
         "fleet", "ladies", "transamerica", "sutro", "saddles",
         "sagrada", "catalana", "gaudi", "calatrava", "collserola", "vela",
         "akhet",
         "nigra", "trierdom", "liebfrauen", "aula", "caldarium", "krahnen",
         "prisms", "hangers", "gull", "knoll", "junk", "pans",
         "ariha",
         "eboracan",
         "volubilitan",
         "tajin",
         "lakonian",
         "quad", "camera",
         "abydene",
         "marseillais"}
LOOKS = {"whole", "ruin", "early", "grass", "garden", "castle", "floor", "vaults"}
# These have a level floor, so the ground under them is made level.
LEVEL = {"amphitheatre", "stadium", "theatre", "circus", "court", "baths", "hall", "colonnade", "mosque", "sophia", "forum", "basin",
         "greek", "stoa", "stade", "portico", "cased", "dian", "roundhall", "masjid", "mausoleum", "pavilion", "hondo", "goten",
         "kondo", "shinden", "kairo", "iwan", "talar", "umayyad", "domed", "jamaa", "riad", "tannery",
         "ubosot", "prasat", "mezquita",
         "khmer",
         "sahel",
         "hittite",
         "pyatthat", "stelae", "kaunghmu", "meru", "pahto",
         "babylonian",
         "apadana", "tentcity",
         "megaron",
         "nabtemple", "colonnades",
         "harappan", "thul",
         "talud", "compound",
         "peten", "vaulted", "twins", "estelas", "platform", "triada",
         "domus",
         "earthwork",
         "ziggurat",
         "papyrus", "naos", "djeser", "vaults",
         "ciudadela", "huaca",
         "kukulkan", "guerreros", "hypostyle", "pelota", "dais", "caracol", "puuc",
         "aedicula", "crossdomes",
         "mansard", "casa", "basamento",
         "samarran",
         "gu", "zedi",
         "assyrian", "hadba", "mawsili",
         "liongate", "shaftgraves", "palatial", "rundbau",
         "minoan", "theatral",
         "koshk", "sanjar",
         "tripartite", "conecourt", "anu", "karaindash", "gareus",
         "adivino", "range", "portal", "chultun",
         "assunta", "nuovo", "fonte",
         "steppyramid", "bentpyramid", "heap", "suntemple", "niched", "lying", "qasr", "sedcourt",
         "gonbad", "hafezieh", "khoda", "emarat", "saadieh",
         "haram",
         "zapotec", "arrowhead", "sunkcourt", "arcaded",
         "phum", "lankan", "wihan", "mondop", "prangs", "kilns", "pratu", "phra",
         "dom", "romanik", "torburg", "kranhaus",
         "treasury", "peripteros", "stadion",
         "tyrian",
         "castello", "galleria", "sansiro", "lorenzo",
         "sanlorenzo", "ligure", "ferraris",
         "supe",
         "gopura", "mandapa", "koil", "salu", "dibba", "aramane", "kamal", "gajashala", "snana", "kaval", "ratha", "kalyani",
         "kushite", "meroitic",
         "pergamene",
         "olympian",
         "ravennate", "vitale", "teodorico",
         "hispalense", "hemiciclo",
         "sagrada", "catalana",
         "nigra", "trierdom", "liebfrauen", "aula", "caldarium",
         "ariha",
         "eboracan",
         "tajin",
         "lakonian"}
# The sizes of buildings that have a drawing of their own, with room for their porches.
OWN = {"erechtheion": (21, 25), "propylaia": (48, 38)}
# Streets and squares around them, in metres.
AROUND = {"amphitheatre": 24, "circus": 8, "theatre": 8, "baths": 8, "temple": 5, "arch": 8, "mosque": 12, "sophia": 14, "crossed": 4, "gate": 6,
          "greek": 6, "stoa": 5, "portico": 8, "octagon": 5, "cairene": 3, "bab": 5, "cased": 12, "pylon": 6,
          "dian": 4, "roundhall": 6, "gatehouse": 4,
          "teocalli": 6, "ballcourt": 4, "baroque": 3,
          "masjid": 8, "mausoleum": 6, "darwaza": 5, "minar": 6, "tai": 4, "ta": 4,
          "kondo": 4, "tou": 3, "kairo": 2,
          "iwan": 6, "talar": 4, "dovecote": 3, "menar": 4, "bazaar": 2, "kancha": 2,
          "domed": 6,
          "ubosot": 4, "chedi": 3, "prang": 4, "prasat": 4,
          "khmer": 6,
          "degah": 3, "stupa": 4, "shikhara": 3,
          "sahel": 4,
          "hittite": 3,
          "pyatthat": 3, "stelae": 3, "kaunghmu": 8, "meru": 5,
          "babylonian": 3,
          "apadana": 3,
          "megaron": 2,
          "nabtemple": 5, "colonnades": 2,
          "harappan": 1, "thul": 3,
          "talud": 3, "compound": 2,
          "peten": 5, "vaulted": 4, "twins": 4, "estelas": 1, "platform": 1, "triada": 4,
          "domus": 2,
          "earthwork": 4, "henge": 3, "thatched": 2,
          "ziggurat": 2, "shaftgrave": 1, "reedhall": 1,
          "palmyrene": 3,
          "bekhen": 5, "papyrus": 2, "naos": 2, "djeser": 6,
          "ciudadela": 6, "huaca": 6,
          "kukulkan": 4, "guerreros": 3, "hypostyle": 2, "pelota": 1, "dais": 1, "caracol": 3, "puuc": 2,
          "aedicula": 2, "crossdomes": 4,
          "mansard": 4, "casa": 3, "basamento": 3, "conduit": 1, "corbel": 1,
          "malwiya": 4, "samarran": 4, "amma": 3, "sulaybiyya": 8,
          "gu": 3, "zedi": 3,
          "assyrian": 3, "hadba": 2, "mawsili": 2,
          "liongate": 3, "shaftgraves": 3, "palatial": 2, "rundbau": 3,
          "minoan": 1, "kouloura": 1, "theatral": 1, "lobed": 3,
          "koshk": 4, "sanjar": 10, "icehouse": 4, "portals": 6,
          "tripartite": 4, "conecourt": 3, "anu": 6, "karaindash": 3, "gareus": 4,
          "adivino": 5, "range": 3, "portal": 2, "chultun": 1,
          "antiochene": 3,
          "steppyramid": 6, "bentpyramid": 12, "heap": 6, "suntemple": 4, "niched": 5, "lying": 3, "qasr": 5, "sedcourt": 1,
          "gonbad": 4, "hafezieh": 3, "khoda": 2, "emarat": 4, "saadieh": 4,
          "haram": 2,
          "zapotec": 2, "arrowhead": 3, "sunkcourt": 3, "arcaded": 4, "velaria": 6,
          "phum": 2, "lankan": 2, "wihan": 2, "mondop": 2, "prangs": 3, "kilns": 2, "pratu": 1, "phra": 2,
          "dom": 6, "romanik": 3, "torburg": 3,
          "treasury": 1, "peripteros": 2, "exvoto": 1, "castalia": 2, "grotto": 3,
          "tyrian": 3,
          "duomo": 5, "castello": 6, "galleria": 1, "sansiro": 8, "lorenzo": 3, "lombarda": 2,
          "supe": 3,
          "aksumite": 2,
          "gopura": 3, "mandapa": 2, "koil": 4, "salu": 1, "dibba": 5, "aramane": 3, "kamal": 3, "gajashala": 3, "snana": 3, "kaval": 1, "ratha": 2, "murti": 2,
          "kushite": 2, "meroitic": 1,
          "pergamene": 3,
          "olympian": 2,
          "ravennate": 2, "vitale": 4, "teodorico": 6,
          "sagrada": 6, "catalana": 2,
          "nigra": 5, "trierdom": 5, "liebfrauen": 3, "aula": 5, "caldarium": 4, "krahnen": 3,
          "ariha": 2,
          "eboracan": 1,
          "volubilitan": 1,
          "tajin": 2,
          "marseillais": 4}
# The top of a temple's platform as shares of its foot, and the length of its stair for each metre of height (web/src/city/mexico.ts).
TEOCALLI_TOP, TEOCALLI_RUN = (0.4, 0.46), 0.8
# How far the foot of the stair of a platform of Teotihuacan stands out before it (web/src/city/teotihuacan.ts).
TALUD_STAIR = 4.2
# The same for the pyramids of Tikal, whose top may be another share of their foot (web/src/city/tikal.ts).
PETEN_TOP, PETEN_RUN = 0.46, 0.8
# The share of its foot that the top of a great pyramid with several temples has. web/src/city/calakmul.ts has the same.
TRIADA_TOP = 0.66
# The same for the pyramids of Chichen Itza, whose stairs climb at 45 degrees (web/src/city/chichen.ts).
KUKULKAN_TOP = 0.36
# How far the stairs of Palenque run for each metre they rise (web/src/city/palenque.ts).
MANSARD_RUN = 0.75
# And those of Caral (web/src/city/caral.ts).
SUPE_RUN = 1.35
# How far each tier of a pyramid of El Tajín stands inside the one below, if its top has no size of its own. The stairs climb at 45 degrees
# (web/src/city/tajin.ts).
TAJIN_LEDGE = 2.4
# Banks of seats on a slope, with a level floor in front.
SEATED = {"cavea", "stade"}
# How far the ground is made level before a front cut into a cliff, in metres, if it has no terrace, and how far into the cliff.
FORECOURT, INTO = 14.0, 8.0
# A pitched roof over a facade or an outline (web/src/city/roofs.ts and `Pitched` in model.ts), and the names of its colours.
ROOF_KEYS = {"kind", "pitch", "rise", "colour", "gables", "dormers"}
ROOF_COLOURS = {"tiles", "slate", "lead", "copper", "iron", "green", "red"}
# These take hardly any land from the houses around them.
SLIGHT = {"column", "obelisk", "statue", "skylon", "torii", "otorii"}
# The farthest a part of a landmark, such as a castle's tower or a facade's spire, may stand from its place, in metres.
NEAR = 1_000.0


def footprint(shape: dict, look: str, x: float, y: float, turn: float, outline: BaseGeometry | None) -> BaseGeometry:
    """The land a landmark takes, in metres."""
    kind = shape["kind"]
    if kind == "outline" or (kind in ("facade", "gaudi") and outline is not None) or (kind == "quad" and "width" not in shape):
        return outline
    if kind == "bastions":
        return ramparts(shape, x, y)
    if kind == "eboracan":
        if shape["form"] in ("motte", "multangular"):
            return shapely.Point(x, y).buffer(shape["width"] / 2)
        if shape["form"] == "bar":
            # The barbican stands before the gate.
            out = shape.get("barbican", 0)
            return place.rectangle(*_ahead(x, y, turn, out / 2), shape["width"], shape["depth"] + out, turn)
        # A cross, with the chapter house beside the north transept, on the right of the front.
        nave, a = shape["width"] * 0.44, np.radians(turn)
        parts = [place.rectangle(x, y, shape["width"] + 2, shape["depth"], turn), place.rectangle(x, y, shape["transept"], nave * 1.75, turn)]
        if shape.get("chapter"):
            side, back = shape["transept"] / 2 + 9, -nave * 1.72
            parts.append(shapely.Point(x + side * np.cos(a) + back * np.sin(a), y - side * np.sin(a) + back * np.cos(a)).buffer(12))
        return shapely.union_all(parts)
    if kind == "djeser":
        return place.rectangle(x, y, shape["width"], sum(deep for deep, _ in shape["terraces"]) + shape["top"], turn)
    if kind == "colossi":
        return place.rectangle(x, y, (shape["count"] - 1) * shape["spacing"] + shape["height"] * 0.35, shape["height"] * 0.6, turn)
    if kind == "sphinxes":
        return shapely.LineString([(x + a, y + b) for a, b in shape["path"]]).buffer(shape["gap"] / 2 + 4, cap_style="flat")
    if kind == "hypogeum":
        # The yards before the doors, so that they take their height from there and not from the hill.
        court = shape.get("court", 8)
        return place.rectangle(*_ahead(x, y, turn, court / 2), (shape.get("count", 1) - 1) * shape.get("spacing", 12) + shape["width"] * 2.6, court, turn)
    if kind == "apadana":
        return shapely.union_all([place.rectangle(x, y, shape["width"], shape["depth"], turn), *_sides(shape, x, y, turn)])
    if kind == "takht":
        return shapely.Polygon([(x + a, y + b) for a, b in shape["trace"]])
    if kind == "crag":
        # The ground before its face, so that it takes its height from there.
        return shapely.LineString([(x + a, y + b) for a, b in shape["path"]]).buffer(-6, single_sided=True)
    if kind in ("cruciform", "relief"):
        return place.rectangle(*_ahead(x, y, turn, 2), shape["width"], 4, turn)
    if kind == "kaba":
        return place.rectangle(x, y, shape["side"] + 3, shape["side"] + 3, turn)
    if kind == "tentcity":
        great = shape.get("great")
        parts = [shapely.Point(x, y).buffer(shape["radius"] + 18)]
        if great:
            wide, deep = great["hall"]
            parts.append(place.rectangle(*_ahead(x, y, turn, great["ahead"] + great["honour"] / 2 + deep / 2), max(wide, great["honour"]), deep + great["honour"] * 2, turn))
        return shapely.union_all(parts)
    if kind in ("ark", "arg"):
        # The ring behind the walls' edge, on the high ground they hold, so that the landmark's place takes its height from there.
        trace = shapely.Polygon([(x + a, y + b) for a, b in shape["trace"]])
        return trace.buffer(-5).difference(trace.buffer(-9))
    if kind == "domed" and shape.get("curve"):
        # The curved colonnade stands in front, as wide as its radius twice.
        a, r = np.radians(turn), shape["curve"]
        return shapely.union_all([place.rectangle(x, y, shape["width"], shape["depth"], turn),
                                  place.rectangle(x + np.sin(a) * (shape["depth"] / 2 + r * 0.25), y + np.cos(a) * (shape["depth"] / 2 + r * 0.25), 2 * r, r * 0.5, turn)])
    if kind in ("tholos", "rotunda", "playhouse", "tent", "mast", "minar", "petals", "spindle", "dovecote", "menar", "torreon", "windmill", "observatory", "kalon", "manar", "khuhi", "dhamek", "lat", "henge", "post", "bottle", "daga", "stonecone", "shaftgraves", "rundbau", "kouloura", "lobed", "icehouse", "hafezieh", "teodorico", "cilindro", "refrigerante", "helix", "torreoro", "krahnen", "camera"):
        return shapely.Point(x, y).buffer(shape["diameter"] / 2 + shape.get("aisle", 0))
    if kind == "hemiciclo":
        # Half an oval behind its open side, with the two towers at the ends (web/src/city/seville.ts).
        half = [(shape["width"] / 2 * np.cos(t), -shape["reach"] * np.sin(t)) for t in np.linspace(0, np.pi, 33)]
        a = np.radians(turn)
        return shapely.Polygon([(x + u * np.cos(a) + v * np.sin(a), y - u * np.sin(a) + v * np.cos(a)) for u, v in half]).buffer(shape["depth"] / 2)
    if kind == "drum":
        return place.rectangle(x, y, shape["base"], shape["base"], turn) if shape.get("base") else shapely.Point(x, y).buffer(shape["diameter"] / 2 + 4)
    if kind == "theatre":
        r = shape["diameter"] / 2
        circle = shapely.Point(x, y).buffer(r)
        a = np.radians(turn)
        if look == "ruin":
            # Angles run anticlockwise from the building's right (web/src/city/landmarks.ts).
            arc = [np.radians(90 - (turn + 90)) + np.radians(t) for t in np.linspace(200, 300, 12)]
            ring = [(x + r * np.cos(t), y + r * np.sin(t)) for t in arc] + [(x + r * 0.6 * np.cos(t), y + r * 0.6 * np.sin(t)) for t in arc[::-1]]
            return shapely.Polygon(ring)
        # The stage closes the half circle a little in front of its middle.
        front = place.rectangle(x + np.sin(a) * (r + r * 0.28), y + np.cos(a) * (r + r * 0.28), 2 * r, 2 * r, turn)
        return circle.difference(front)
    if kind == "rockcut" and not shape.get("free"):
        # Its place is the foot of the front, with the cliff behind it and a terrace before it.
        ahead = shape["terrace"][0] if shape.get("terrace") else 0
        return place.rectangle(*_ahead(x, y, turn, (ahead - shape["depth"]) / 2), shape["width"], shape["depth"] + ahead, turn)
    if kind == "nabtemple" and shape.get("court"):
        wide, deep = shape["court"]
        return shapely.union_all([place.rectangle(x, y, shape["width"] + 4, shape["depth"] + 4, turn), place.rectangle(*_ahead(x, y, turn, (shape["depth"] + deep) / 2), wide, deep, turn)])
    if kind == "colonnades":
        return place.rectangle(x, y, shape["length"], shape["width"] + 10 + 2 * shape.get("shops", 0), turn)
    if kind == "necropolis":
        # The tombs on both sides, and not the way or the canal between them.
        wide = shape["height"] * 2 * shape.get("rows", 1)
        whole = place.rectangle(x, y, shape["length"], shape["gap"] + 2 * wide, turn)
        return whole.difference(place.rectangle(x, y, shape["length"] + 2, shape["gap"], turn))
    if kind == "caldarium":
        # The hot room lies before the middle of the baths, and the court behind it (web/src/city/trier.ts).
        ahead, (wide, deep) = shape.get("ahead", 0), shape.get("court", (shape["width"], 0))
        return shapely.union_all([place.rectangle(*_ahead(x, y, turn, ahead), shape["width"], shape["depth"], turn),
                                  *([place.rectangle(*_ahead(x, y, turn, ahead - (shape["depth"] + deep) / 2), wide, deep, turn)] if deep else [])])
    if kind == "pantheon":
        a = np.radians(turn)
        return shapely.union_all([shapely.Point(x, y).buffer(28), place.rectangle(x + np.sin(a) * 36, y + np.cos(a) * 36, 34, 24, turn)])
    if kind in ("amphitheatre", "stadium", "nest"):
        oval = shapely.affinity.scale(shapely.Point(0, 0).buffer(1, 16), shape["width"] / 2, shape["length"] / 2)
        return shapely.affinity.translate(shapely.affinity.rotate(oval, -turn, origin=(0, 0)), x, y)
    if kind in ("circus", "colonnade"):
        return place.rectangle(x, y, shape["width"], shape["length"], turn)
    if kind in ("pyramid", "tower", "lattice", "clock", "pinnacled", "cased", "kremlin", "belfry", "gojunoto", "campanario",
                "campanile", "giotto", "chaukhandi", "storeyed", "mangia", "bentpyramid", "heap", "ratsturm", "lanterna", "giralda"):
        # A gate of two towers stands across the way.
        return place.rectangle(x, y, shape["side"] + shape.get("pair", 0), shape["side"], turn)
    if kind == "kushite":
        # The chapel stands before the front (web/src/city/meroe.ts).
        chapel = shape.get("chapel", [0, shape["side"] * 0.42, 0])
        out = chapel[1] + 1 if chapel else 0
        return place.rectangle(*_ahead(x, y, turn, out / 2), shape["side"] + 1, shape["side"] + 1 + out, turn)
    if kind == "horns":
        return place.rectangle(x, y, shape["width"] + 1, shape["width"] * 0.22 + 1, turn)
    if kind == "teocalli":
        # The stair stands out of the front.
        out = max(0.0, shape["depth"] * (TEOCALLI_TOP[1] / 2 - 0.04) + max(shape["height"] * TEOCALLI_RUN, 4) - shape["depth"] / 2)
        if shape.get("round"):
            return shapely.union_all([shapely.Point(x, y).buffer(shape["width"] / 2), place.rectangle(*_ahead(x, y, turn, shape["width"] / 2), shape["width"] * 0.4, out * 2 + 4, turn)])
        return place.rectangle(*_ahead(x, y, turn, out / 2), shape["width"], shape["depth"] + out, turn)
    if kind == "talud":
        # The stair, and a platform built against the front with a stair of its own (web/src/city/teotihuacan.ts).
        out = (shape["front"][1] - 1 if shape.get("front") else 0) + TALUD_STAIR
        return place.rectangle(*_ahead(x, y, turn, out / 2), shape["width"], shape["depth"] + out, turn)
    if kind == "balloons":
        # They fly over the houses.
        return shapely.Point(x, y).buffer(2)
    if kind == "peten":
        # The stair stands out of the front, or of every side.
        out = max(1.5, shape["height"] * PETEN_RUN - shape["depth"] / 2 * (1 - shape.get("top", PETEN_TOP)))
        if shape.get("radial"):
            return place.rectangle(x, y, shape["width"] + out * 2, shape["depth"] + out * 2, turn)
        return place.rectangle(*_ahead(x, y, turn, out / 2), shape["width"], shape["depth"] + out, turn)
    if kind == "triada":
        # Its stairs stand out of the front.
        ledges = shape["depth"] / 2 * (1 - shape.get("top", TRIADA_TOP))
        over = ledges / (3 * shape.get("tiers", 5)) + 0.6
        out = max(over, shape["height"] * PETEN_RUN - ledges + over)
        return place.rectangle(*_ahead(x, y, turn, out / 2), shape["width"], shape["depth"] + out, turn)
    if kind == "kukulkan":
        out = max(1.0, shape["height"] - shape["width"] / 2 * (1 - shape.get("top", KUKULKAN_TOP)))
        if shape.get("single"):
            return place.rectangle(*_ahead(x, y, turn, out / 2), shape["width"], shape["width"] + out, turn)
        return place.rectangle(x, y, shape["width"] + out * 2, shape["width"] + out * 2, turn)
    if kind == "guerreros":
        # The hall of columns at its foot, or its stair, if it has one.
        if shape.get("stair") == 0:
            return place.rectangle(x, y, shape["width"], shape["depth"], turn)
        wide, deep = shape.get("porch") or (0, max(1.0, shape["height"] - shape["depth"] * 0.07))
        return shapely.union_all([place.rectangle(x, y, shape["width"], shape["depth"], turn), place.rectangle(*_ahead(x, y, turn, (shape["depth"] + deep) / 2), wide or shape["width"] * 0.4, deep, turn)])
    if kind == "hypostyle" and shape.get("patio"):
        wide, deep = shape["patio"]
        return shapely.union_all([place.rectangle(*_ahead(x, y, turn, deep / 2), shape["width"], shape["depth"], turn), place.rectangle(*_ahead(x, y, turn, -shape["depth"] / 2), wide, deep, turn)])
    if kind == "puuc":
        # The terrace, and the stair before it.
        wide, deep = shape.get("terrace") or (shape["width"] + 2, shape["depth"] + 2)
        out = shape.get("base", 0.6)
        return place.rectangle(*_ahead(x, y, turn, out / 2), wide, deep + out, turn)
    if kind == "mansard":
        deep = (shape.get("top") or [0, shape["temple"][1] + 2.4])[1]
        out = max(1.0, deep / 2 - shape.get("back", 0) + shape["height"] * MANSARD_RUN - shape["depth"] / 2)
        return place.rectangle(*_ahead(x, y, turn, out / 2), shape["width"], shape["depth"] + out, turn)
    if kind == "conduit":
        return place.rectangle(x, y, shape["width"], shape["length"], turn)
    if kind == "corbel":
        return place.rectangle(x, y, shape["length"], shape["width"], turn)
    if kind == "torre":
        return place.rectangle(x, y, shape["side"], shape["side"], turn)
    if kind == "adivino":
        # The stairs reach out before it and behind (web/src/city/uxmal.ts).
        front = shape["depth"] * 0.4 + shape["height"] * 0.363 if shape.get("mouth", True) else shape["depth"] / 2
        return place.rectangle(*_ahead(x, y, turn, (front - shape["depth"] * 0.54) / 2), shape["width"], front + shape["depth"] * 0.54, turn)
    if kind == "vaulted" and shape.get("terrace"):
        wide, deep = shape["terrace"]
        out = shape.get("base", 1) * 0.8
        return place.rectangle(*_ahead(x, y, turn, out / 2), wide, deep + out, turn)
    if kind == "range":
        wide, deep = shape.get("terrace") or (shape["width"] + 3, shape["depth"] + 3)
        out = shape.get("base", 1)
        return place.rectangle(*_ahead(x, y, turn, out / 2), wide, deep + out, turn)
    if kind == "portal":
        out = shape.get("base", 1.5) * 2 + 5
        return place.rectangle(x, y, shape["width"] + out, shape["depth"] + out, turn)
    if kind == "chultun":
        return shapely.Point(x, y).buffer(shape["diameter"] / 2, quad_segs=5)
    if kind in ("zapotec", "arrowhead", "sunkcourt"):
        out = 0.0 if shape.get("stair") == 0 else zapotec_stair(shape["height"], shape.get("tiers", 1))
        return place.rectangle(*_ahead(x, y, turn, out / 2), shape["width"], shape["depth"] + out, turn)
    if kind == "velaria":
        return shapely.Point(x, y).buffer(shape["diameter"] / 2)
    if kind == "ahuehuete":
        # Its crown hangs over the churchyard.
        return shapely.Point(x, y).buffer(shape["trunk"])
    if kind == "peripteros":
        return shapely.Point(x, y).buffer(shape["diameter"] / 2)
    if kind == "votive":
        return place.rectangle(x, y, *shape["foot"], turn)
    if kind == "exvoto" and shape.get("round"):
        return shapely.Point(x, y).buffer(shape["width"] / 2)
    if kind == "stadion":
        # The track with its round end, and the seats beside it, which step back 0.72 metres each (web/src/city/delphi.ts).
        (wide, long), (many, few) = shape["track"], shape["rows"]
        a, aside = np.radians(turn), shape.get("uphill", 1) * (many - few) * 0.36
        behind = wide / 2 + few * 0.72
        middle = _ahead(x + np.cos(a) * aside, y - np.sin(a) * aside, turn, -behind / 2)
        return place.rectangle(*middle, wide + (many + few) * 0.72 + 2, long + behind, turn)
    if kind in ("ballcourt", "pelota", "sansiro"):
        return place.rectangle(x, y, shape["width"], shape["length"], turn)
    if kind == "baroque" and shape.get("atrium"):
        return place.rectangle(*_ahead(x, y, turn, shape["atrium"] / 2), max(shape["width"] * 1.7, shape.get("transept", 0)), shape["depth"] + shape["atrium"], turn)
    if kind == "mausoleum":
        side = (shape.get("plinth") or [shape["side"] + (9 if shape.get("verandah") else 0)])[0]
        return place.rectangle(x, y, side, side, turn)
    if kind == "sphinx":
        return place.rectangle(x, y, shape["length"] * 0.3, shape["length"], turn)
    if kind in ("spire", "forum", "lotus", "pagoda", "tvtower", "tripod", "muqarnas", "shaheed", "pod", "hyperboloid", "telecom"):
        return shapely.Point(x, y).buffer(shape["diameter"] / 2)
    if kind == "roundhall":
        return shapely.Point(x, y).buffer(max(shape["diameter"], (shape.get("terrace") or [0])[0], (shape.get("ring") or [0])[0]) / 2)
    if kind == "tou":
        return place.rectangle(x, y, shape["side"] + 3, shape["side"] + 3, turn)
    if kind == "kondo" and shape.get("stage"):
        # The deck on its posts stands out before the front.
        a, (wide, deep, _) = np.radians(turn), shape["stage"]
        ahead = (shape["depth"] + deep) / 2 + 1
        return shapely.union_all([place.rectangle(x, y, shape["width"] + 2, shape["depth"] + 2, turn),
                                  place.rectangle(x + np.sin(a) * ahead, y + np.cos(a) * ahead, wide, deep, turn)])
    if kind == "dagoba":
        return place.rectangle(x, y, shape["base"], shape["base"], turn)
    if kind == "chedi":
        side = shape["mound"][0] if shape.get("mound") else shape["diameter"]
        return place.rectangle(x, y, side, side, turn)
    if kind == "prang":
        return place.rectangle(x, y, shape["side"] * (1.3 if shape.get("satellites") else 1), shape["side"] * (1.3 if shape.get("satellites") else 1), turn)
    if kind in ("phum", "lankan"):
        side = max(shape["side"], shape.get("gallery", 0))
        return place.rectangle(x, y, side, side, turn)
    if kind == "wihan":
        # The stair before the door (web/src/city/sukhothai.ts).
        return place.rectangle(*_ahead(x, y, turn, 1), shape["width"] + 1.6, shape["depth"] + 3.6, turn)
    if kind == "mondop":
        porch = shape.get("porch", 0)
        return place.rectangle(*_ahead(x, y, turn, porch / 2), shape["width"] + 2, shape["depth"] + 2 + porch, turn)
    if kind == "prangs":
        wide = (shape["count"] - 1) * shape["gap"] + shape["side"] * 1.5
        towers = place.rectangle(x, y, wide, shape["side"] * 1.5, turn)
        if not shape.get("hall"):
            return towers
        return shapely.union_all([towers, place.rectangle(*_ahead(x, y, turn, shape["side"] * 0.6 + shape["hall"][1] / 2), shape["hall"][0] + 2, shape["hall"][1] + 2, turn)])
    if kind == "kilns":
        return place.rectangle(x, y, shape["count"] * shape["spacing"], shape.get("length", 6) + 2, turn)
    if kind == "phra":
        wide = shape["height"] * (0.95 if shape.get("posture", "seated") == "seated" else 0.45)
        return place.rectangle(x, y, wide, wide * 0.75, turn)
    if kind == "swing":
        return place.rectangle(x, y, shape["width"] + 4, 4, turn)
    if kind == "wings":
        return shapely.Point(x, y).buffer(shape["diameter"] / 2 + 2)
    if kind == "pom":
        return place.rectangle(x, y, shape["side"] + 2, shape["side"] + 2, turn)
    if kind == "ubosot" and shape.get("porch"):
        return place.rectangle(x, y, shape["width"] + 2, shape["depth"] + shape["porch"] + 1, turn)
    if kind == "dian" and shape.get("terrace"):
        # The terraces stand out around the hall.
        _, tiers, *margin = shape["terrace"]
        out_ = 2 * tiers * (margin[0] if margin else 5)
        return place.rectangle(x, y, shape["width"] + out_, shape["depth"] + out_, turn)
    if kind == "gatehouse" and (shape.get("arrows") or shape.get("wings")):
        # The gate, the archers' tower before it with the yard between, and the wings of a gate shaped like a U.
        a, parts = np.radians(turn), [place.rectangle(x, y, shape["width"], shape["depth"], turn)]
        if shape.get("arrows"):
            ahead, wide, deep, _ = shape["arrows"]
            span = shape.get("barbican") or wide
            parts.append(place.rectangle(x + np.sin(a) * ahead / 2, y + np.cos(a) * ahead / 2, span + 10, ahead + deep / 2, turn))
        if shape.get("wings"):
            ahead, _ = shape["wings"]
            parts.append(place.rectangle(x + np.sin(a) * (shape["depth"] + ahead) / 2, y + np.cos(a) * (shape["depth"] + ahead) / 2, shape["width"], ahead, turn))
        return shapely.union_all(parts)
    if kind == "stele" and shape.get("terrace"):
        return place.rectangle(x, y, shape["terrace"][0], shape["terrace"][0], turn)
    if kind == "fort":
        ring = shapely.Polygon([(x + t[0], y + t[1]) for t in shape["towers"]])
        # One with a `town` in it takes no more than its walls.
        return shapely.union_all([ring.exterior.buffer(4) if shape.get("town") else ring, *(shapely.Point(x + t[0], y + t[1]).buffer(t[2] / 2) for t in shape["towers"])])
    if kind in ("hanging", "bascule", "barrier", "wheel", "noria", "cantilever", "shopbridge", "bowstring", "trussed", "deckarch", "schraegseil", "morandi", "scafo"):
        # The towers stand in the water or beside it, and the road runs high over the houses.
        return shapely.Point(x, y).buffer(2)
    if kind == "kerk" and shape.get("tower"):
        # The tower may stand beside the nave.
        a, (right, ahead) = np.radians(turn), shape["tower"]["at"]
        spot = x + np.cos(a) * right + np.sin(a) * ahead, y - np.sin(a) * right + np.cos(a) * ahead
        side = shape["tower"]["side"] * 1.12
        wide = max(shape["width"], shape.get("transept", 0) * 0.8)
        return shapely.union_all([place.rectangle(x, y, wide, shape["depth"], turn), place.rectangle(*spot, side, side, turn)])
    if kind == "lombarda" and shape.get("towers"):
        # The bell towers may stand beside the church.
        a, wide = np.radians(turn), max(shape["width"], shape.get("transept", 0))
        spots = [(x + np.cos(a) * t["x"] + np.sin(a) * t["y"], y - np.sin(a) * t["x"] + np.cos(a) * t["y"], t["side"]) for t in shape["towers"]]
        return shapely.union_all([place.rectangle(x, y, wide, shape["depth"], turn), *(place.rectangle(tx, ty, side, side, turn) for tx, ty, side in spots)])
    if kind == "liburna":
        return place.rectangle(x, y, shape["count"] * shape["spacing"], shape["length"], turn)
    if kind == "ravennate" and shape.get("tower"):
        # The bell tower stands beside the church.
        a, t = np.radians(turn), shape["tower"]
        spot = shapely.Point(x + np.cos(a) * t["x"] + np.sin(a) * t["y"], y - np.sin(a) * t["x"] + np.cos(a) * t["y"])
        return shapely.union_all([place.rectangle(x, y, shape["width"], shape["depth"], turn), spot.buffer(t.get("diameter", t.get("side", 5) * 1.2) / 2)])
    if kind == "turrets":
        # They stand on a wall, which takes the land.
        return shapely.Point(x, y).buffer(2)
    if kind == "flyover":
        # The road runs on posts over streets and quays, and takes a narrow strip from the houses.
        return shapely.LineString([(x + px, y + py) for px, py in shape["path"]]).buffer(shape["width"] / 2, cap_style="flat")
    if kind == "fleet":
        # The ships lie on the water and take no land, but a footprint needs one place.
        return shapely.Point(x, y).buffer(2)
    if kind in ("transamerica", "sutro", "saddles"):
        side = shape["side"] * (1.25 if kind == "saddles" else 1)
        return place.rectangle(x, y, side, side, turn)
    if kind == "bigo":
        return shapely.Point(x, y).buffer(shape["reach"] * 0.3)
    if kind == "junk":
        # Several ride at anchor on open water and take no land.
        return place.rectangle(x, y, shape["length"] * 0.24, shape["length"], turn)
    if kind == "knoll":
        # It covers the ground, which keeps its own height, as an oval.
        return shapely.affinity.rotate(shapely.affinity.scale(shapely.Point(x, y).buffer(0.5, 12), shape["width"], shape["depth"]), -turn)
    if kind == "pearl":
        # The hall around its foot; its three legs stand out farther.
        return shapely.Point(x, y).buffer(shape["diameter"] * 0.7)
    if kind in ("bolla", "matitone"):
        return shapely.Point(x, y).buffer(shape["diameter"] / 2 + 2)
    if kind == "gantries":
        return place.rectangle(*_ahead(x, y, turn, -shape["height"] * 0.21), (shape["count"] - 1) * shape["spacing"] + shape["height"] * 0.4, shape["height"] * 0.42, turn)
    if kind == "teak":
        return shapely.LineString([(x + px, y + py) for px, py in shape["path"]]).buffer(shape["width"], cap_style="flat")
    if kind in ("kaunghmu", "meru"):
        return shapely.Point(x, y).buffer(shape["diameter"] / 2)
    if kind == "pahto":
        return place.rectangle(x, y, shape["side"] * 1.42, shape["side"] * 1.42, turn)
    if kind == "gu":
        # The porches stand out on the front, or on every side (web/src/city/bagan.ts).
        out = shape.get("porch", min(shape["width"], shape["depth"]) * 0.3)
        if shape.get("porches") == 4:
            return shapely.union_all([place.rectangle(x, y, shape["width"] + 2 * out, shape["depth"] * 0.5, turn), place.rectangle(x, y, shape["width"] * 0.5, shape["depth"] + 2 * out, turn),
                                      place.rectangle(x, y, shape["width"], shape["depth"], turn)])
        return shapely.union_all([place.rectangle(x, y, shape["width"], shape["depth"], turn), place.rectangle(*_ahead(x, y, turn, (shape["depth"] + out) / 2), shape["width"] * 0.5, out, turn)])
    if kind == "tajin":
        base = place.rectangle(x, y, shape["width"], shape["depth"], turn)
        if not shape.get("stair") or look in ("floor", "grass"):
            return base
        tiers = shape.get("tiers", 1)
        top_ = shape.get("summit", [0, shape["depth"] - tiers * TAJIN_LEDGE * 2])[1]
        edge = shape["depth"] + (top_ - shape["depth"]) * (tiers - 1) / tiers
        out = max(1.0, ((edge + top_) / 2 if tiers > 1 else top_) / 2 + shape["height"] - shape["depth"] / 2)
        parts = [base]
        for ahead in (1, -1)[:shape.get("flights", 1)]:
            parts.append(place.rectangle(*_ahead(x, y, turn, ahead * (shape["depth"] + out) / 2), shape["stair"] + 3, out, turn))
        return shapely.union_all(parts)
    if kind == "supe":
        # Its platforms, stairs and courts, and the round plaza in front (web/src/city/caral.ts).
        a = np.radians(turn)

        def spot(right: float, ahead: float) -> tuple[float, float]:
            return x + np.cos(a) * right + np.sin(a) * ahead, y - np.sin(a) * right + np.cos(a) * ahead

        parts = [place.rectangle(*spot(*p[:2]), p[2], p[3], turn) for p in shape.get("parts", [(0, 0, shape["width"], shape["depth"])])]
        for right, ahead, wide, high, *run in shape.get("stairs", []):
            reach = run[0] if run else high * SUPE_RUN
            parts.append(place.rectangle(*spot(right, ahead + reach / 2), wide, reach, turn))
        parts += [place.rectangle(*spot(*w[:2]), w[2], w[3], turn) for w in shape.get("walls", [])]
        if plaza := shape.get("plaza"):
            parts.append(shapely.Point(spot(*plaza[:2])).buffer(plaza[2] / 2))
        return shapely.union_all(parts)
    if kind == "akhet":
        # A stela with the rock it is cut from and the ground before it, or a platform with its ramps (web/src/city/amarna.ts).
        if shape["form"] == "stela":
            wide = shape["width"] + 2 * (2.6 + shape.get("statues", 1) * 1.5) + 3.6
            return place.rectangle(*_ahead(x, y, turn, -2.6), wide, 11, turn)
        if shape["form"] == "tomb":
            return place.rectangle(*_ahead(x, y, turn, -2), shape["width"] * 3 + 6 + (shape.get("count", 1) - 1) * shape.get("gap", 14), 11, turn)
        ramps = shape.get("ramps", 4) if shape["form"] == "dais" else 0
        out = 5 * shape["height"]
        base = place.rectangle(x, y, shape["width"], shape["depth"], turn)
        if not ramps:
            return base
        return shapely.union_all([base, place.rectangle(x, y, shape["width"] * 0.4, shape["depth"] + 2 * out, turn),
                                  *([place.rectangle(x, y, shape["width"] + 2 * out, shape["depth"] * 0.4, turn)] if ramps > 2 else [])])
    if kind == "abydene":
        # The rows of small graves around a king's tomb or enclosure, and the mound over the sunken hall with its passage (web/src/city/abydos.ts).
        if shape["form"] == "osireion":
            reach, a = shape.get("reach", 110), np.radians(turn)
            back, left = shape["depth"] / 2 + 5, shape["width"] / 2 + reach / 2 - 10
            passage = place.rectangle(x - np.sin(a) * back - np.cos(a) * left, y - np.cos(a) * back + np.sin(a) * left, reach, 7, turn)
            return shapely.union_all([place.rectangle(x, y, shape["width"] + 8, shape["depth"] + 6, turn), passage])
        beside = 2 * grave_rows(shape)
        return place.rectangle(x, y, shape["width"] + beside, shape["depth"] + beside, turn)
    if kind == "lying":
        return place.rectangle(x, y, shape["length"] * 0.4, shape["length"], turn)
    if kind == "zedi":
        return place.rectangle(x, y, shape["base"], shape["base"], turn)
    if kind == "koshk":
        # The sloping foot stands out on every side (web/src/city/merv.ts).
        skirt = 2 * (shape["base"] * 1.1 + 1)
        return place.rectangle(x, y, shape["width"] + skirt, shape["depth"] + skirt, turn)
    if kind == "sanjar":
        return place.rectangle(x, y, shape["side"], shape["side"], turn)
    if kind == "yurts":
        return shapely.Point(x, y).buffer(shape["radius"])
    if kind == "chinthe":
        return place.rectangle(x, y, shape["gap"] + shape["height"] * 0.6, shape["height"] * 0.9, turn)
    if kind == "beehive":
        # The chamber stands at the landmark's place, and the passage runs out of its front (web/src/city/mycenae.ts).
        r, (wide, long) = shape["diameter"] / 2, shape["dromos"]
        return shapely.union_all([shapely.Point(x, y).buffer(r + 5), place.rectangle(*_ahead(x, y, turn, r + long / 2), wide + 5, long + 4, turn)])
    if kind == "taq":
        # The road runs through it (web/src/city/shiraz.ts).
        open_ = shape["arch"][0]
        a, away = np.radians(turn), (shape["width"] + open_) / 4
        return shapely.union_all([place.rectangle(x + np.cos(a) * s * away, y - np.sin(a) * s * away, (shape["width"] - open_) / 2, shape["depth"], turn) for s in (-1, 1)])
    if kind == "liongate":
        return place.rectangle(x, y, shape["width"] + 16, shape["depth"], turn)
    if kind == "palatial":
        wide, deep = shape["court"]
        return shapely.union_all([place.rectangle(x, y, shape["width"], shape["depth"], turn), place.rectangle(*_ahead(x, y, turn, (shape["depth"] + deep) / 2), wide + 2, deep + 1, turn)])
    if kind == "postern":
        return place.rectangle(x, y, shape["width"] + 4, shape["depth"], turn)
    if kind == "catenary":
        # Only its two feet stand on the ground.
        a, away = np.radians(turn), (shape["width"] - shape["foot"]) / 2
        return shapely.union_all([place.rectangle(x + np.cos(a) * s * away, y - np.sin(a) * s * away, shape["foot"], shape["foot"], turn) for s in (-1, 1)])
    if kind == "urns":
        return place.rectangle(x, y, shape["count"] * shape["spacing"], 8, turn)
    if kind == "monoliths":
        return place.rectangle(x, y, shape["count"] * shape["spacing"], 1, turn)
    if kind == "tripartite" and shape.get("podium"):
        return place.rectangle(x, y, shape["width"] + 5, shape["depth"] + 5, turn)
    if kind in ("babylonian", "ziggurat") and shape.get("stair"):
        # The stair stands out of the front of a temple tower.
        a, reach = np.radians(turn), shape["stair"][1]
        ahead = (shape["depth"] + reach) / 2
        return shapely.union_all([place.rectangle(x, y, shape["width"], shape["depth"], turn),
                                  place.rectangle(x + np.sin(a) * ahead, y + np.cos(a) * ahead, shape["stair"][0], reach, turn)])
    if kind == "palmyrene" and shape["form"] == "theatre":
        # The half ring of the seats, and the stage in front of them.
        a, (wide, deep, _) = np.radians(turn), shape.get("stage") or (46, 10, 9)
        ring = shapely.Point(x, y).buffer(shape["width"] / 2).difference(place.rectangle(*_ahead(x, y, turn, shape["width"]), 2.2 * shape["width"], 2 * shape["width"], turn))
        return shapely.union_all([ring, place.rectangle(x + np.sin(a) * (deep / 2 + 8), y + np.cos(a) * (deep / 2 + 8), wide, deep + 20, turn)])
    if kind == "conca":
        # The floor between its rays, from the foot of the first to the foot of the last.
        first, *middle, last = shape["rays"]
        ends = [first[0], *(ray[-1] for ray in shape["rays"]), last[0]]
        return shapely.convex_hull(shapely.MultiPoint([(x + p[0], y + p[1]) for p in ends]))
    if kind == "assunta":
        side = shape["tower"]["side"] if shape.get("tower") else 0
        return shapely.union_all([place.rectangle(x, y, shape["body"] + side, shape["depth"], turn), place.rectangle(*_ahead(x, y, turn, shape["along"] * shape["depth"]), shape["width"], shape["across"], turn)])
    if kind == "portone" and shape.get("fore"):
        return place.rectangle(*_ahead(x, y, turn, shape["fore"][0] / 2), shape["width"], shape["depth"] + shape["fore"][0], turn)
    if kind == "salu":
        return place.rectangle(x, y, shape["length"], shape["width"] + 2 * shape["deep"], turn)
    if kind == "dibba":
        # Its stairs stand out of the front and of the right side.
        wide, deep, high = shape["tiers"][0]
        return shapely.union_all([place.rectangle(*_ahead(x, y, turn, high * 0.4), wide, deep + high * 0.8, turn),
                                  place.rectangle(*_ahead(x, y, turn + 90, high * 0.4), deep, wide + high * 0.8, turn + 90)])
    if kind in ("kamal", "snana", "kaval"):
        return place.rectangle(x, y, shape["width"], shape["width"], turn)
    if kind == "murti":
        return shapely.Point(x, y).buffer(shape["height"] * 0.5)
    if kind == "kalyani":
        # Its paved rim, and the walk around it.
        rim = max(shape.get("rim", 9), shape.get("walk", 0) + 2.5)
        return place.rectangle(x, y, shape["width"] + 2 * rim, shape["depth"] + 2 * rim, turn)
    if kind == "malwiya":
        return place.rectangle(x, y, shape["base"], shape["base"], turn)
    if kind in ("sulaybiyya", "millennium"):
        return shapely.Point(x, y).buffer(shape["diameter"] / 2)
    if kind == "viewmound":
        return shapely.Point(x, y).buffer(shape["diameter"] / 2 + shape.get("moat", 0))
    if kind == "gate":
        return place.rectangle(x, y, shape["width"] + 2 * shape["tower"], shape["tower"] * 1.1, turn)
    if kind == "mosque" and shape.get("court"):
        a, (wide, deep) = np.radians(turn), shape["court"]
        away = (shape["depth"] + deep) / 2
        return shapely.union_all([place.rectangle(x, y, shape["width"], shape["depth"], turn), place.rectangle(x + np.sin(a) * away, y + np.cos(a) * away, wide, deep, turn)])
    if kind in OWN:
        return place.rectangle(x, y, *OWN[kind], turn)
    if kind == "bazaar":
        # Its path is in metres from its place once placed() has turned it from latitudes and longitudes.
        return shapely.LineString([(x + px, y + py) for px, py in shape["path"]]).buffer(shape["width"] / 2 + 2, cap_style="flat")
    if kind == "zhongshan":
        return place.rectangle(x, y, shape["width"], shape["width"], turn)
    if kind == "belem":
        return place.rectangle(x, y, shape["bastion"][0], shape["depth"], turn)
    if kind == "cristo":
        return place.rectangle(x, y, shape["foot"] * 0.32, shape["foot"] * 0.2, turn)
    if kind == "shrine":
        return place.rectangle(x, y, shape["side"], shape["side"], turn)
    if kind in ("onion", "tented") and (shape.get("refectory") or shape.get("belfry")):
        # The hall in front and the bell tower take land of their own.
        parts = [footprint({k: v for k, v in shape.items() if k not in ("refectory", "belfry")}, look, x, y, turn, outline)]
        a, front = np.radians(turn), shape.get("depth", shape["width"]) / 2
        ahead, right = np.array([np.sin(a), np.cos(a)]), np.array([np.cos(a), -np.sin(a)])
        if hall := shape.get("refectory"):
            parts.append(place.rectangle(*(np.array([x, y]) + ahead * (front + hall[1] / 2)), hall[0], hall[1], turn))
        if bell := shape.get("belfry"):
            parts.append(place.rectangle(*(np.array([x, y]) + right * bell["at"][0] + ahead * bell["at"][1]), bell["side"], bell["side"], turn))
        return shapely.union_all(parts)
    if kind == "tented":
        # The galleries around the foot are a third wider than the church, and the chapels stand around it.
        a = np.radians(turn)
        ahead, right = np.array([np.sin(a), np.cos(a)]), np.array([np.cos(a), -np.sin(a)])
        chapels = [shapely.Point(*(np.array([x, y]) + right * c["at"][0] + ahead * c["at"][1])).buffer(c["diameter"] / 2 + 1) for c in shape.get("chapels", [])]
        return shapely.union_all([place.rectangle(x, y, shape["width"] * 1.3, shape["width"] * 1.3, turn), *chapels])
    if kind == "vysotka" and shape.get("wings"):
        wide, deep, _ = shape["wings"]
        return place.rectangle(x, y, shape["width"] + 2 * wide, max(shape["depth"], deep), turn)
    if kind == "octagon":
        return shapely.Point(x, y).buffer(shape["diameter"] / 2)
    if kind == "cavea":
        # The half circle of the seats, and the stage in front of them.
        r, (wide, deep, _) = shape["diameter"] / 2, shape.get("stage") or (0, 0, 0)
        a, ahead = np.radians(turn), shape["orchestra"] / 2 + deep
        front = place.rectangle(x + np.sin(a) * (ahead + r), y + np.cos(a) * (ahead + r), 2.2 * r, 2 * r, turn)
        return shapely.Point(x, y).buffer(r).difference(front)
    if kind in ("stade", "stoa", "portico"):
        width, depth = shape["width"], shape.get("length") or shape["depth"]
        ahead = shape.get("wings", 0) if kind == "stoa" else shape["porch"][1] if kind == "portico" else 0
        width += 2 * shape["wings"][0] if kind == "portico" and shape.get("wings") else 0
        a = np.radians(turn)
        return place.rectangle(x + np.sin(a) * ahead / 2, y + np.cos(a) * ahead / 2, width, depth + ahead, turn)
    if kind in SLIGHT:
        return shapely.Point(x, y).buffer(shape["height"] * 0.12)
    if kind == "kofun":
        return keyhole(shape, x, y, turn)
    if kind == "seoktap":
        return place.rectangle(x, y, shape["base"], shape["base"], turn)
    if kind == "cheomseong":
        return place.rectangle(x, y, shape["base"], shape["base"], turn)
    if kind == "stupa":
        side = (shape.get("base") or [shape["diameter"]])[0]
        return shapely.Point(x, y).buffer(side / 2) if shape.get("round") else place.rectangle(x, y, side, side, turn)
    if kind == "liberty":
        return shapely.Point(x, y).buffer(shape["star"] / 2)
    if kind == "ariha" and shape["form"] == "tower":
        return shapely.Point(x, y).buffer(shape["width"] / 2)
    if kind == "olympian":
        # The camp stands among trees and lets the ground be. A stadium's banks lie on the ground around its track, which alone is level.
        if shape["form"] in ("ashaltar", "camp"):
            return shapely.Point(x, y).buffer(shape["width"] / 2 if shape["form"] == "ashaltar" else 3)
        return place.rectangle(x, y, shape["width"], shape["depth"], turn)
    if kind == "lakonian" and shape["form"] in ("altar", "round"):
        return shapely.Point(x, y).buffer(shape["width"] / 2 + 1)
    if kind == "sepulchre":
        # The rotunda stands at the landmark's place, and the church runs back from it.
        a, back = np.radians(turn), shape["depth"] / 2 - shape["rotunda"] / 2
        return place.rectangle(x - np.sin(a) * back, y - np.cos(a) * back, shape["width"], shape["depth"], turn)
    width, depth = shape.get("precinct") or (max(shape["width"], shape.get("transept", 0)), shape["depth"])
    if kind == "church" and shape.get("atrium"):
        a = np.radians(turn)
        return place.rectangle(x + np.sin(a) * shape["atrium"] / 2, y + np.cos(a) * shape["atrium"] / 2, width, depth + shape["atrium"], turn)
    return place.rectangle(x, y, width, depth, turn)


def grave_rows(shape: dict) -> float:
    """How many metres the rows of small graves around a tomb of Abydos reach beyond it, as web/src/city/abydos.ts lays them out."""
    count, beyond = shape.get("graves", 0), 2.0
    inside = 6 if shape["form"] == "fort" else 0
    for row in range(12):
        if count <= 0:
            break
        a, b = ((shape[key] + inside) / 2 + 3 + row * 3 for key in ("width", "depth"))
        count -= 2 * int((2 * a - 3) / 1.7) + 2 * int(2 * b / 1.7)
        beyond = inside / 2 + 3 + row * 3 + 1.3
    return beyond


def _sides(shape: dict, x: float, y: float, turn: float) -> list[BaseGeometry]:
    """The porches of a columned hall, with the towers at their ends, and the rooms along its other sides (web/src/city/persepolis.ts)."""
    out = []
    for part in [*shape.get("porches", []), *shape.get("rooms", [])]:
        ends = part["side"] in ("front", "back")
        length, half = (shape["width"], shape["depth"] / 2) if ends else (shape["depth"], shape["width"] / 2)
        length = part.get("wide", length) + (1.7 * part["deep"] if "towers" in shape and "rows" in part else 0)
        away = turn + {"front": 0, "right": 90, "back": 180, "left": 270}[part["side"]]
        out.append(place.rectangle(*_ahead(x, y, away, half + part["deep"] / 2), length, part["deep"], away))
    return out


def keyhole(shape: dict, x: float, y: float, turn: float) -> BaseGeometry:
    """The foot of a tomb of Japan's Kofun period, `length` long with its front towards `turn`: a round mound
    `diameter` across at the back, or one with square corners if it is `square`, and a front that widens to `width`.
    web/src/city/nara.ts draws the same."""
    length, diameter, width = shape["length"], shape["diameter"], shape.get("width", 0)
    back = -length / 2 + diameter / 2
    if shape.get("square"):
        rear = shapely.box(-diameter / 2, -length / 2, diameter / 2, -length / 2 + diameter)
    else:
        rear = shapely.Point(0, back).buffer(diameter / 2, 24)
    front = shapely.Polygon([(-diameter * 0.3, back), (diameter * 0.3, back), (width / 2, length / 2), (-width / 2, length / 2)]) if width else shapely.Polygon()
    local = shapely.union_all([rear, front])
    return shapely.affinity.translate(shapely.affinity.rotate(local, -turn, origin=(0, 0)), x, y)


def zapotec_stair(height: float, tiers: int) -> float:
    """How far the stair of a platform of Monte Albán reaches out before its foot (web/src/city/zapotec.ts)."""
    step = min(1.6, height / tiers * 0.28) + 1.3
    return max(step, height * 0.95 - step * (tiers - 1))


def _ahead(x: float, y: float, turn: float, by: float) -> tuple[float, float]:
    a = np.radians(turn)
    return x + np.sin(a) * by, y + np.cos(a) * by


def forecourt(shape: dict, x: float, y: float, turn: float) -> BaseGeometry:
    """The level ground before a front cut into a cliff, and a little into it, so that no slope covers the front."""
    ahead = max(shape["terrace"][0] if shape.get("terrace") else 0, FORECOURT)
    return place.rectangle(*_ahead(x, y, turn, (ahead - INTO) / 2), shape["facade"][0] + 4, ahead + INTO, turn)


def terraces(shape: dict, x: float, y: float, turn: float) -> list[tuple[BaseGeometry, float]]:
    """The slope under the seats of a theatre as rings with a level floor each, from the highest to the orchestra."""
    all_, inner, outer = footprint(shape, "whole", x, y, turn, None), shape["orchestra"] / 2, shape["diameter"] / 2
    edges = np.linspace(inner, outer, 7)
    rings = [(shapely.Point(x, y).buffer(b).difference(shapely.Point(x, y).buffer(a)).intersection(all_), shape["height"] * (a - inner) / (outer - inner) - 1.2)
             for a, b in zip(edges, edges[1:], strict=False)]
    return [*reversed(rings), (shapely.Point(x, y).buffer(inner), 0.0)]


def top(shape: dict) -> float:
    """Metres from the ground to the highest point, for the name."""
    highs = [shape.get("height", 0), shape.get("podium", 0) + shape.get("column", 0) * 1.4 + shape.get("width", 0) * 0.15 if shape["kind"] == "temple" else 0]
    dome = shape.get("dome")
    if shape["kind"] == "greek":
        highs.append(shape["step"] + shape["column"] * 1.3 + shape["width"] * 0.13)
    elif shape["kind"] in OWN:
        highs.append(14)
    if shape["kind"] == "apadana":
        highs.append(shape.get("plinth", 0) + shape["height"] + shape.get("towers", 0) + 2)
    if shape["kind"] == "papyrus" and shape.get("nave"):
        highs.append(shape["nave"][1])
    if shape["kind"] == "qasr":
        highs.append(shape["base"] + shape["height"])
    if shape["kind"] == "heap" and shape.get("core"):
        highs.append(shape["core"][1])
    if shape["kind"] == "tajin":
        # What stands on its top, and the figures on the pole.
        over = max(shape.get("temple", [0, 0, 0])[2], shape.get("hall", [0, 0, 0])[2], shape.get("battlements", 0), 2 if shape["form"] == "volador" else 0)
        highs.append(shape.get("lift", 0) + shape["height"] + over)
    if shape["kind"] == "supe":
        highs += [part[4] + 2.5 for part in shape.get("parts", [])]
    if shape["kind"] == "lying":
        highs.append(shape["length"] * 0.2)
    if shape["kind"] == "naos":
        highs.append(shape["height"] + shape.get("plinth", 0))
    if shape["kind"] == "bekhen" and shape.get("masts"):
        highs.append(shape["height"] * 1.22)
    if shape["kind"] == "akhet" and shape["form"] == "sunlit":
        # Its gates stand higher than its walls, and the poles before them higher still.
        highs.append(shape["height"] * (2.1 if shape.get("masts") else 1.6))
    if shape["kind"] == "akhet" and shape["form"] == "tomb":
        highs.append(shape["height"] + 2.8)
    if shape["kind"] == "akhet" and shape.get("kiosk"):
        highs.append(shape["height"] + 4.6)
    if shape["kind"] == "abydene" and shape["form"] in ("royal", "deir"):
        # The slabs before a tomb, and the cross on a monastery.
        highs.append(max(2.3, shape["height"]) if shape["form"] == "royal" else shape["height"] + 3.2)
    if shape["kind"] == "pirellone":
        highs.append(shape.get("spire", 0))
    if shape["kind"] == "djeser":
        highs.append(sum(high for _, high in shape["terraces"]) + max(7, (shape.get("tomb") or [0, 0])[1]))
    if shape["kind"] == "takht":
        highs += [step["height"] + 1 for step in shape.get("steps", [])]
    if shape["kind"] == "tentcity":
        highs.append(15 if "great" in shape else 8)
    if shape["kind"] in ("cruciform", "relief"):
        highs.append(shape.get("lift", 0) + shape["height"])
    if shape["kind"] == "facade":
        highs += [p["top"] for p in shape.get("spires", [])] + [d["top"] for d in shape.get("domes", [])]
    if shape["kind"] == "domed":
        highs += [shape["dome"]["top"], (shape.get("corners") or {}).get("top", 0), (shape.get("tower") or {}).get("top", 0)]
    if "top" in shape and shape["kind"] not in ("drum", "talud", "mansard", "viewmound", "anu"):
        highs.append(shape["top"])
    elif isinstance(dome, dict):
        highs.append(dome["top"])
    elif dome:
        highs.append(dome if shape["kind"] == "basilica" else shape["height"] + dome)
    if isinstance(shape.get("tower"), dict):
        highs.append(shape["tower"].get("height", shape["tower"].get("top", 0)))
    if shape["kind"] == "gonbad":
        highs += [shape["height"] + m["height"] for m in shape.get("minarets", [])]
    if shape["kind"] == "emarat":
        highs.append(shape["height"] + shape.get("crest", 0))
    if shape["kind"] == "dom":
        highs.append(shape["tower"] if shape.get("built", "whole") == "whole" else 74)
    if shape["kind"] == "romanik":
        highs += [shape[part][2] for part in ("crossing", "pair", "west", "decagon") if shape.get(part)]
    if shape["kind"] == "trierdom":
        highs.append({"twin": 22, "quadrat": 43, "west": 43, "choir": 44, "gothic": 76, "baroque": 60}.get(shape.get("built", "today"), 73.5))
    if shape["kind"] == "liebfrauen":
        highs.append(shape["tower"])
    if shape["kind"] == "nigra" and shape.get("form") == "church":
        highs.append(shape["height"] + 22)
    if shape["kind"] == "schraegseil":
        highs.append(shape["high"])
    if shape["kind"] == "samarran":
        return float(max([*highs, *(b[4] for b in shape.get("blocks", [])), *(d[3] for d in shape.get("domes", []))]))
    if shape["kind"] == "viewmound" and shape.get("pavilion"):
        highs.append(shape["height"] + 7)
    if isinstance(shape.get("domes"), list):
        highs += [d["top"] for d in shape["domes"]]
    highs += [m["height"] for m in shape.get("minarets", [])] if shape["kind"] in ("cairene", "bab", "iwan") else []
    # One minaret, or a pyramid of tiles over a tomb, as in Fez.
    highs += [shape[key].get("height", shape[key].get("top", 0)) for key in ("minaret", "pyramid") if isinstance(shape.get(key), dict)]
    # Minarets and towers given by their height only, as in Delhi.
    highs += [shape[key] for key in ("minarets", "towers", "corners") if isinstance(shape.get(key), (int, float))]
    # The towers of Morandi's viaduct are places along it.
    if isinstance(shape.get("towers"), list) and shape["kind"] != "morandi":
        highs += [t if shape["kind"] == "cathedral" else t[3] if shape["kind"] in ("fort", "khmer", "arg", "turrets") else t["height"] for t in shape["towers"]]
    if shape["kind"] == "cathedral":
        highs += [shape.get("spire", 0), shape.get("crossing", 0)]
    if shape["kind"] == "eboracan":
        highs += [shape.get("crossing", 0), shape.get("spire", 0), shape["height"] + shape.get("tall", 14) if shape.get("keep") else 0]
    if shape["kind"] == "earthwork" and shape.get("hall"):
        highs.append(shape["height"] + shape["hall"][2])
    if shape["kind"] == "teocalli":
        highs.append(shape["height"] + shape.get("shrine", shape["height"] * 0.25) * (1.3 if shape.get("round") else 1))
    if shape["kind"] == "talud":
        highs.append(shape["height"] + shape.get("shrine", 0))
    if shape["kind"] == "tripartite":
        highs.append(shape.get("podium", 0) + shape["height"])
    if shape["kind"] == "anu" and shape.get("temple"):
        highs.append(shape["height"] + shape["temple"][2] + 0.5)
    if shape["kind"] == "balloons":
        highs.append(max(z + 1.25 * wide for _, _, z, wide in shape["at"]))
    if shape["kind"] == "peten":
        highs.append(shape["height"] + shape.get("shrine", 0) + shape.get("comb", 0))
    if shape["kind"] == "triada":
        highs.append(shape["height"] + max(t["size"][2] + t.get("shrine", 0) + t.get("comb", 0) for t in shape["tops"]))
    if shape["kind"] == "citadelgate":
        highs.append(shape["block"][2] + 2)
    if shape["kind"] == "vaulted":
        highs.append(shape.get("base", 1) + shape["height"] + shape.get("comb", 0))
    if shape["kind"] == "kukulkan":
        highs.append(shape["height"] + shape.get("temple", 6))
    if shape["kind"] == "guerreros":
        highs.append(shape["height"] + shape["temple"][2])
    if shape["kind"] == "hypostyle":
        highs.append(shape.get("base", 1) + shape["height"])
    if shape["kind"] == "adivino":
        highs.append(shape["height"] + shape["temple"])
    if shape["kind"] == "range":
        highs.append(shape.get("base", 1) + shape["height"] + max((shape.get("stacks") or (0, 0))[1], (shape.get("gables") or (0, 0))[1]))
    if shape["kind"] == "portal":
        highs.append(shape.get("base", 1.5) + shape["height"])
    if shape["kind"] == "chultun":
        highs.append(0.5)
    if shape["kind"] in ("zapotec", "arrowhead"):
        highs.append(shape.get("lift", 0) + shape["height"] + (shape.get("temple") or (0, 0, 0))[2])
    if shape["kind"] == "sunkcourt":
        highs.append(shape["height"] + 6.6)
    if shape["kind"] == "arcaded":
        highs.append(shape["height"] * 1.25)
    if shape["kind"] == "velaria":
        highs.append(shape.get("sail", 0))
    if shape["kind"] == "kilns":
        highs.append(3.1)
    if shape["kind"] == "puuc":
        highs.append(shape.get("base", 0.6) + shape["height"] + max(shape.get("comb", 0), (shape.get("upper") or (0, 0, 0))[2]))
    if shape["kind"] == "mansard":
        highs.append(shape["height"] + shape["temple"][2] + shape.get("comb", 0))
    if shape["kind"] in ("casa", "torre"):
        highs.append(shape.get("lift", 0) + shape.get("base", 1 if shape["kind"] == "casa" else 0) + shape["height"] + shape.get("comb", 0))
    if shape["kind"] == "baroque":
        highs.append(shape.get("towers", 0))
    if shape["kind"] == "castello":
        highs += [shape.get("high", shape["height"] * 1.45), shape.get("tower", 0)]
    if shape["kind"] == "lombarda":
        highs += [(shape.get(part) or {}).get("top", 0) for part in ("lantern", "tribune")]
    if shape["kind"] == "vitale":
        highs.append(shape.get("belfry", 0))
    if shape["kind"] == "liburna":
        highs.append(shape["length"] * 0.42)
    if shape["kind"] == "sacello":
        highs.append(shape.get("tower", shape["height"] * 1.4))
    if shape["kind"] == "ravennate":
        highs.append((shape.get("tower") or {}).get("height", 0))
    if shape["kind"] == "sansiro":
        highs.append(shape.get("roof", 0))
    if shape["kind"] == "koil":
        highs += [g["height"] for g in shape.get("gates", [])] + [max(p["size"][2], p.get("top", 0)) for p in shape.get("parts", [])]
    if shape["kind"] == "dibba":
        highs.append(sum(high for _, _, high in shape["tiers"]) + shape.get("pavilion", 0))
    if shape["kind"] == "ratha":
        highs.append(shape.get("tower", 0))
    if shape["kind"] == "kalyani":
        highs.append(4)
    if shape["kind"] == "catalana":
        highs += [shape.get("spire", 0), *(bell["height"] for bell in shape.get("bells", []))]
    if shape["kind"] in ("stadium", "tent"):
        highs += [shape.get("arch", 0), shape["height"] * 1.9 if shape.get("masts") else 0]
    if shape["kind"] == "quad":
        highs += [t.get("top", t["height"] + t.get("pinnacles", 0)) for t in shape.get("towers", [])]
    if shape["kind"] == "fleet":
        highs.append(shape["depth"])
    if shape["kind"] == "lakonian":
        highs += [shape.get("statue", 0), shape["height"] + shape.get("shrine", 0)]
    return float(max(highs))


def check_roof(shape: dict, name: str) -> None:
    """A pitched roof is only for a facade or an outline, and says what the web app knows; anything else raises."""
    roof = shape.get("roof")
    if not isinstance(roof, dict):
        return
    wrong = []
    if shape["kind"] not in ("facade", "outline", "quad"):
        wrong.append(f"a {shape['kind']} has no pitched roof")
    if unknown := roof.keys() - ROOF_KEYS:
        wrong.append(f"unknown {', '.join(sorted(unknown))}")
    if roof.get("kind") not in ("hipped", "gable"):
        wrong.append("kind is hipped or gable")
    if not 10 <= roof.get("pitch", 45) <= 75:
        wrong.append("pitch is 10 to 75 degrees")
    if roof.get("rise", 1) <= 0:
        wrong.append("rise is more than nothing")
    colour = str(roof.get("colour", "tiles"))
    if colour not in ROOF_COLOURS and not re.fullmatch(r"#[0-9a-fA-F]{6}", colour):
        wrong.append(f"colour is one of {', '.join(sorted(ROOF_COLOURS))} or #rrggbb")
    if roof.get("gables", "stepped") != "stepped" or not isinstance(roof.get("dormers", False), bool):
        wrong.append("gables is stepped and dormers true or false")
    if wrong:
        raise ValueError(f"{name}: its roof is wrong: {'; '.join(wrong)}")


def roof_top(shape: dict, outline: BaseGeometry | None) -> float:
    """Metres from the ground to the ridge of a pitched roof, for the name. The widest wing is taken as the widest circle
    inside the outline, which can only make it higher."""
    roof = shape.get("roof")
    if not isinstance(roof, dict):
        return 0.0
    if outline is not None:
        half = max(shapely.distance(shapely.ops.polylabel(p, 0.5), p.exterior) for p in shapely.get_parts(outline))
    else:
        half = min(shape.get("width", 30), shape.get("depth", 20)) / 2
    rise = min(roof.get("rise", np.inf), half * np.tan(np.radians(roof.get("pitch", 45))))
    return shape["height"] + (0.7 if shape["kind"] == "facade" else 0) + float(rise)


def placed(shape: dict, x: float, y: float, outline: BaseGeometry | None = None, of: str = "a landmark", near: float = NEAR) -> dict:
    """The same recipe with the towers of a castle, the path of a bazaar, the spires, domes and porches of a facade, or the
    trace of a fort, in metres east and north of its place instead of latitudes and longitudes.

    A part more than `near` metres from the place raises: it was most likely written in metres, and would stand thousands of
    kilometres away.
    """
    if shape["kind"] in ("outline", "quad"):
        # The parts of an outline are written in metres already. Degrees would stand up to 180 metres off, unnoticed.
        city = place.here()
        if any(abs(p["at"][0] - city.lat) < 0.5 and abs(p["at"][1] - city.lon) < 0.5 for key in ("towers", "domes", "minarets") for p in shape.get(key, []) if "at" in p):
            raise ValueError(f"{of}: write the parts of an outline in metres east and north of its place, not as [latitude, longitude]")
    out = _placed(shape, x, y, outline)
    if (far := reach(out)) > (near * 5 if shape["kind"] in ("flyover", "fleet") else near):
        raise ValueError(f"{of}: a part of its {shape['kind']} lies {far:,.0f} m from its place; write each as [latitude, longitude]")
    return out


def reach(shape: dict) -> float:
    """How far the farthest part of a placed recipe lies from its place, in metres."""
    kind = shape["kind"]
    if kind in ("fort", "turrets"):
        points = [t[:2] for t in shape["towers"]]
    elif kind in ("bazaar", "teak", "flyover", "fleet"):
        points = shape["path"]
    elif kind == "facade":
        points = [p["at"] for key in ("spires", "domes") for p in shape.get(key, [])] + ([shape["portico"]["at"]] if "portico" in shape else [])
    elif kind in ("ark", "arg"):
        points = [*shape["trace"], *(t[:2] for t in shape.get("towers", []))]
    elif kind == "takht":
        points = shape["trace"]
    elif kind in ("crag", "sphinxes"):
        points = shape["path"]
    elif kind == "bastions":
        points = [*shape["trace"], *(f["at"] for f in shape["faces"])]
    else:
        return 0.0
    return max((float(np.hypot(*p)) for p in points), default=0.0)


def _placed(shape: dict, x: float, y: float, outline: BaseGeometry | None) -> dict:
    if shape["kind"] == "bastions":
        return _bastioned(shape, x, y, outline)
    if shape["kind"] in ("ark", "arg"):
        trace = shapely.geometry.polygon.orient(place.area(shape["trace"]))
        towers = [(*place.spot(t[:2]), *t[2:]) for t in shape.get("towers", [])]
        return {**shape, "trace": [[round(px - x, 1), round(py - y, 1)] for px, py in list(trace.exterior.coords)[:-1]],
                **({"towers": [[round(tx - x, 1), round(ty - y, 1), wide, high] for tx, ty, wide, high in towers]} if towers else {})}
    if shape["kind"] == "takht":
        def ring(points: list) -> list[list[float]]:
            return [[round(px - x, 1), round(py - y, 1)] for px, py in list(shapely.geometry.polygon.orient(place.area(points)).exterior.coords)[:-1]]

        stair = shape.get("stair")
        sx, sy = place.spot(stair["at"]) if stair else (x, y)
        return {**shape, "trace": ring(shape["trace"]), "steps": [{**s, "trace": ring(s["trace"])} for s in shape.get("steps", [])],
                **({"stair": {**stair, "at": [round(float(sx - x), 1), round(float(sy - y), 1)]}} if stair else {})}
    if shape["kind"] in ("bazaar", "teak", "crag", "sphinxes", "flyover", "fleet"):
        return {**shape, "path": [[round(px - x, 1), round(py - y, 1)] for px, py in (place.spot(p) for p in shape["path"])]}
    if shape["kind"] == "facade":
        def moved(part: dict) -> dict:
            px, py = place.spot(part["at"])
            return {**part, "at": [round(px - x, 1), round(py - y, 1)]}
        return {**shape, **{key: [moved(p) for p in shape[key]] for key in ("spires", "domes") if key in shape},
                **({"portico": moved(shape["portico"])} if "portico" in shape else {})}
    if shape["kind"] == "conca":
        # The heights of its points come from the ground (siena/__init__.py).
        def ray(ends: list) -> list[list[float]]:
            (ax, ay), (bx, by) = (place.spot(p) for p in ends)
            return [[round(ax + (bx - ax) * t - x, 1), round(ay + (by - ay) * t - y, 1), 0.0] for t in np.linspace(0, 1, 9).tolist()]

        return {**shape, "rays": [ray(ends) for ends in shape["rays"]]}
    if shape["kind"] not in ("fort", "turrets"):
        return shape
    towers = [(*place.spot(t[:2]), *t[2:]) for t in shape["towers"]]
    return {**shape, "towers": [[round(tx - x, 1), round(ty - y, 1), wide, high] for tx, ty, wide, high in towers]}


def _bastioned(shape: dict, x: float, y: float, outline: BaseGeometry | None) -> dict:
    """A fort's trace, from its points or else from its outline on the map, and its yards: what lies inside the trace once the
    bastions, narrower than twice the `gorge`, are cut off, and the ramparts' width taken away."""
    trace = place.area(shape["trace"]) if "trace" in shape else outline
    trace = shapely.Polygon(max(shapely.get_parts(trace), key=lambda p: p.area).exterior).simplify(0.5)
    yards = trace.buffer(-shape.get("gorge", 40)).buffer(shape.get("gorge", 40)).buffer(-shape["rampart"], join_style="mitre").simplify(1)

    def ring(part: shapely.Polygon) -> list[list[float]]:
        return [[round(px - x, 1), round(py - y, 1)] for px, py in list(shapely.geometry.polygon.orient(part).exterior.coords)[:-1]]

    faces = [{**f, "at": [round(px - x, 1), round(py - y, 1)]} for f in shape.get("faces", []) for px, py in [place.spot(f["at"])]]
    return {**shape, "trace": ring(trace), "core": [ring(p) for p in shapely.get_parts(yards) if p.area > 200], "faces": faces}


def ramparts(shape: dict, x: float, y: float) -> BaseGeometry:
    """The land of a fort's ramparts, once placed: inside its trace and outside its yards, less the slopes down into them."""
    trace = shapely.Polygon([(x + a, y + b) for a, b in shape["trace"]])
    yards = [shapely.Polygon([(x + a, y + b) for a, b in ring]).buffer(-shape["height"] * 1.3, join_style="mitre") for ring in shape["core"]]
    return trace.difference(shapely.union_all(yards or [shapely.Polygon()]))


def spot_of(entry: dict, outline: BaseGeometry | None) -> tuple[float, float]:
    """The middle of a landmark. A mosque's hall lies behind its court where the outline holds both."""
    if "at" in entry:
        return place.spot(entry["at"])
    if entry["shape"]["kind"] in ("outline", "facade", "bastions", "gaudi", "quad"):
        return outline.centroid.coords[0]
    corners = box_around(shapely.convex_hull(outline))
    x, y = corners.mean(axis=0)
    if court := entry["shape"].get("court"):
        a = np.radians(entry["turn"])
        reach = np.ptp(corners @ np.array([np.sin(a), np.cos(a)]))
        if reach > entry["shape"]["depth"] + court[1] * 0.6:
            x, y = x - np.sin(a) * court[1] / 2, y - np.cos(a) * court[1] / 2
    return float(x), float(y)


def described(entry: dict, x: float, y: float, outline: BaseGeometry | None) -> dict:
    """What the index says of a landmark besides its place: its shapes through time and its texts."""
    phases = []
    for start, end, look, *own in entry["phases"]:
        # A fifth entry says that it shows only in every so many years.
        own, every = own[:1], own[1:]
        shape = placed(own[0] if own else entry["shape"], x, y, outline, entry["id"])
        if shape["kind"] not in KINDS or look not in LOOKS:
            raise ValueError(f"{entry['id']}: unknown shape {shape['kind']} or look {look}")
        check_roof(shape, entry["id"])
        phases.append({"from": place.year(start), "to": place.year(end), "look": look, **({"shape": shape} if own else {}), **({"every": every[0]} if every else {})})
    if any(a["to"] > b["from"] for a, b in zip(phases, phases[1:])) or any(p["from"] >= p["to"] for p in phases):
        raise ValueError(f"{entry['id']}: its phases overlap or run backwards")
    whole = placed(entry["shape"], x, y, outline, entry["id"])
    told = {
        "turn": float(entry["turn"]), "rank": entry["rank"], "top": round(max(top(whole), roof_top(whole, outline)), 1),
        "shape": whole, "phases": phases, "built": entry["built"], "text": entry["text"],
        "sources": [wiki(title) for title in (entry["wiki"], *entry.get("also", []))], "evidence": entry["evidence"],
    }
    if "earlier" in entry:
        name, until = entry["earlier"]
        told["earlier"] = {"name": name, "until": place.year(until)}
    return told


def landmarks(entries: list[dict], features: list[Feature], ground) -> tuple[list[dict], list[tuple[BaseGeometry, int, int]], list[tuple[BaseGeometry, float]]]:
    """The landmarks for the map's index, and the land they take with the years they take it.

    Last come the floors to make level, those of the best known last.
    """
    wanted = {e["osm"] for e in entries if "osm" in e}
    outlines = {f.id: place.plane(f.shape) for f in features if f.id in wanted and f.shape.geom_type.endswith("Polygon")}
    if missing := wanted - outlines.keys():
        raise ValueError(f"OpenStreetMap has no area {', '.join(sorted(missing))}")
    out, land, floors = [], [], []
    for entry in entries:
        outline = outlines.get(entry.get("osm"))
        x, y = spot_of(entry, outline)
        turn = float(entry["turn"])
        told = described(entry, x, y, outline)
        whole = told["shape"]
        land += [(footprint(shape, p["look"], x, y, turn, outline).buffer(AROUND.get(shape["kind"], 0)), p["from"], p["to"])
                 for p in told["phases"] for shape in [p.get("shape", whole)]]
        under = land[-1][0]
        if entry["shape"]["kind"] in SEATED:
            # The slope goes up behind the seats, so only the floor in front of them counts.
            under = shapely.Point(x, y).buffer(entry["shape"].get("orchestra", 30) / 2)
        elif entry["shape"]["kind"] == "rockcut" and not entry["shape"].get("free"):
            under = forecourt(entry["shape"], x, y, turn)
        spots = np.array([p.coords[0] for p in (under.centroid, *shapely.points(shapely.get_coordinates(under.segmentize(12).exterior if under.geom_type == "Polygon" else under)))])
        heights = ground.at(spots[:, 0], spots[:, 1])
        z = float(np.min(heights) if entry.get("base") == "low" else np.median(heights))
        if whole["kind"] == "cavea":
            floors += [(entry["rank"], floor, z + over) for floor, over in terraces(whole, x, y, turn)]
        elif whole["kind"] == "rockcut" and not whole.get("free"):
            floors.append((entry["rank"], forecourt(whole, x, y, turn), z))
        elif (whole["kind"] in LEVEL or whole.get("level")) and entry.get("base") != "low":
            floors.append((entry["rank"], footprint(whole, "whole", x, y, turn, outline), z))
        lon, lat = place.to_globe(x, y)
        landmark = {
            "id": entry["id"], "name": entry["name"], "at": [round(float(x), 1), round(float(y), 1), round(z, 1)],
            "lat": round(float(lat), 6), "lon": round(float(lon), 6), **told,
        }
        if outline is not None and entry["shape"]["kind"] in ("outline", "facade", "gaudi", "quad"):
            landmark["outline"] = [
                [[[round(px - x, 1), round(py - y, 1)] for px, py in list(ring.coords)[:-1]] for ring in (part.exterior, *part.interiors)]
                for part in (shapely.geometry.polygon.orient(p) for p in shapely.get_parts(outline.simplify(0.4)))
            ]
        out.append(landmark)
    return out, land, [(shape, z) for _, shape, z in sorted(floors, key=lambda f: -f[0])]


def cleared(buildings: list[Building], land: list[tuple[BaseGeometry, int, int]], share: float = 0.22, shortest: int = 4) -> list[Building]:
    """Houses end where a landmark takes their ground, and start again only once it is gone. Those that would then stand
    for less than the `shortest` years are left out."""
    tree = shapely.STRtree([shape for shape, _, _ in land])
    shapes = [b.shape for b in buildings]
    pairs = tree.query(shapes, predicate="intersects")
    touched: dict[int, list[int]] = {}
    for building, area in pairs.T.tolist():
        touched.setdefault(building, []).append(area)
    out = []
    for i, building in enumerate(buildings):
        spans = []
        for area in touched.get(i, []):
            shape, start, end = land[area]
            if shape.intersection(building.shape).area > share * building.shape.area:
                spans.append((start, end))
        for start, end in sorted(spans):
            if building.start < start:
                building.end = min(building.end, start)
            elif building.start < end:
                building.start = end
        if building.end - building.start >= shortest:
            out.append(building)
    return out


def replaced(old: list[Building], new: list[Building], shortest: int = 4) -> list[Building]:
    """Houses of an earlier city end when the first later one needs their ground."""
    tree = shapely.STRtree([b.shape for b in new])
    starts = np.array([b.start for b in new])
    ends = np.full(len(old), place.NOW)
    building, other = tree.query([b.shape for b in old], predicate="intersects")
    np.minimum.at(ends, building, starts[other])
    out = []
    for b, end in zip(old, ends.tolist(), strict=True):
        b.end = min(b.end, end)
        if b.end - b.start >= shortest:
            out.append(b)
    return out


def _points(shape: BaseGeometry, step: float) -> np.ndarray:
    return np.array(shape.segmentize(step).coords)


def lines(geography: dict, features: list[Feature], ground, river: BaseGeometry) -> list[dict]:
    """Walls, bridges and aqueducts, each a strip with the heights of its foot and its top."""
    names: dict[str, list] = {}
    for f in features:
        if f.shape.geom_type != "LineString":
            continue
        if f.tags.get("barrier") == "city_wall" or f.tags.get("historic") in ("citywalls", "aqueduct"):
            names.setdefault(f.id, []).append(place.plane(f.shape))
            if name := f.tags.get("name"):
                names.setdefault(name, []).append(place.plane(f.shape))
    out = []

    def add(kind: str, entry: dict, points: np.ndarray, low: np.ndarray, high: np.ndarray, **more) -> None:
        out.append({"kind": kind, "name": entry["name"], "from": place.year(entry["from"]), "to": place.year(entry["to"]), "width": entry["width"],
                    "height": round(float(entry.get("height") or (high - low).max()), 1), "surface": entry.get("surface", "travertine"), **more,
                    "points": np.round(np.column_stack([points, low, high]), 1).tolist()})

    for entry in geography["walls"]:
        shapes = [shape for name in entry.get("osm", []) for shape in names[name] if not shape.is_closed or shape.length > 2000]
        if "points" in entry:
            shapes = [place.line(entry["points"])]
        # A city's own module may have the lines from a survey.
        shapes += entry.get("lines", [])
        shapes += [place.line(points) for points in entry.get("parts", [])]
        # Where the map draws every tower, the wall is the line through them.
        if smooth := entry.get("smooth"):
            shapes = [s.simplify(smooth) for s in shapes]
        # An outer wall runs along the inner one, at a distance from it.
        if aside := entry.get("aside"):
            shapes = [s.offset_curve(-aside * outside(s), join_style="mitre", mitre_limit=2) for s in shapes]
        if "beside" in entry:
            # What stands comes from the map, and this is only what is gone.
            standing = shapely.union_all(names[entry["beside"]]).buffer(75)
            shapes = [s for s in shapely.get_parts(shapes[0].difference(standing)) if s.length > 25]
        for shape in shapes:
            points = _points(shape.simplify(0.6), 20)
            base = ground.at(points[:, 0], points[:, 1])
            more = {"towers": entry["towers"], "towerSide": outside(shape, place.spot(entry["around"]) if "around" in entry else (0, 0))} if entry.get("towers") else {}
            if entry.get("joined"):
                more["joined"] = True
            if "tower" in entry:
                more["tower"] = entry["tower"]
            if "ditch" in entry:
                more["ditch"] = [outside(shape, (shape.centroid.x, shape.centroid.y)), entry["ditch"]]
            if "merlons" in entry:
                # Merlons this many metres apart along the outer edge of the top.
                more["merlons"] = entry["merlons"]
                more.setdefault("towerSide", outside(shape, place.spot(entry["around"]) if "around" in entry else (shape.centroid.x, shape.centroid.y)))
            add("wall", entry, points, base - 1.5, base + entry["height"], **more)
    for entry in geography["aqueducts"]:
        shapes = [shape for name in entry.get("osm", []) for shape in names[name] if not shape.is_closed]
        shapes = [place.line(entry["points"])] if "points" in entry else shapes
        for shape in shapes:
            points = _points(shape.simplify(0.6), 24)
            base = ground.at(points[:, 0], points[:, 1])
            # Water runs evenly, so the top lies on a line that clears the ground, as high over it as the entry says in the middle.
            reach = np.linspace(0, 1, len(points))
            slope = np.poly1d(np.polyfit(reach, base, 1 if len(points) > 1 else 0))(reach)
            add("aqueduct", entry, points, base - 1, np.maximum(slope + entry["height"] * 0.8, base + 2.5), span=entry["span"])
    channel = river.buffer(6).buffer(-6)
    for entry in [*geography["bridges"], *todays_bridges(features, geography["bridge_years"], river)]:
        if "shape" in entry:
            shape = entry["shape"]
        else:
            shape = over_water(place.spot(entry["at"]), entry["bearing"], entry["length"], channel)
        points = _points(shape, 6)
        if len(points) < 2:
            continue
        base = ground.at(points[:, 0], points[:, 1])
        water = float(base.min())
        reach = np.linspace(0, 1, len(points))
        # A little higher in the middle, and never below what boats need.
        # A bridge on floats lies low and level.
        deck = np.full(len(points), water + entry["clear"]) if "clear" in entry else np.maximum(base[0] + (base[-1] - base[0]) * reach, water + 6.5) + np.sin(reach * np.pi) * (1.2 if place.year(entry["from"]) < 1880 else 0.3)
        spans = max(1, round(shape.length / (entry.get("span") or (21 if place.year(entry["from"]) < 1880 else 32))))
        add("bridge", {**entry, "height": float(deck.max() - water + 2)}, points, np.full(len(points), water - 2), deck,
            span=round(shape.length / spans, 1))
    return out


def over_water(at: tuple[float, float], bearing: float, length: float, channel: BaseGeometry) -> BaseGeometry:
    """A bridge through a place. Where maps of a lost one put it beside today's river, it moves along its road to the water."""
    middle = shapely.Point(at)
    if channel.distance(middle) > 25:
        crossings = shapely.get_parts(place.along(*at, bearing, 800).intersection(channel))
        wide = [c for c in crossings if c.length > 30]
        if wide:
            middle = min(wide, key=middle.distance).centroid
    return place.along(middle.x, middle.y, bearing, length)


def outside(shape: BaseGeometry, around: tuple[float, float] = (0, 0)) -> int:
    """Which side of a wall looks away from the city's middle, or from another place: 1 for the right of its direction."""
    middle, ahead = shape.interpolate(0.5, normalized=True), shape.interpolate(shape.length / 2 + 1)
    right = (ahead.y - middle.y, -(ahead.x - middle.x))
    return 1 if right[0] * (middle.x - around[0]) + right[1] * (middle.y - around[1]) > 0 else -1


def todays_bridges(features: list[Feature], years: dict[str, int], river: BaseGeometry) -> list[dict]:
    found: dict[str, BaseGeometry] = {}
    for f in features:
        name = f.tags.get("name", "")
        if f.shape.geom_type == "LineString" and name in years and f.tags.get("highway") and f.tags.get("bridge"):
            found.setdefault(name, []).append(place.plane(f.shape))
    out = []
    for name, pieces in sorted(found.items()):
        whole = max(shapely.get_parts(shapely.line_merge(shapely.union_all(pieces))), key=lambda s: s.length)
        if whole.intersects(river):
            out.append({"name": name, "from": years[name], "to": place.NOW, "width": 20 if years[name] < 1945 else 24, "shape": whole, "surface": "travertine" if years[name] < 1945 else "concrete"})
    return out
