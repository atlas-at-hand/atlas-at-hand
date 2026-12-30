"""Heights around the cities and under battlefields, every second of arc (Copernicus DEM GLO-30).

It is a model of the surface, with roofs and treetops. Quirks are in the source-import skill.
"""

from __future__ import annotations

from atlas.fetch import Download

SOURCE_ID = "copernicus-dem-glo-30"
# Tiles of one degree, named after their south-west corner.
TILES = ("N40_00_E028", "N40_00_E029", "N41_00_E028", "N41_00_E029",  # Istanbul
         "N37_00_E023", "N38_00_E023",  # Athens
         "N29_00_E031", "N30_00_E031",  # Cairo
         "N39_00_E116", "N40_00_E116",  # Beijing
         "N33_00_E044",  # Baghdad
         "N55_00_E037",  # Moscow
         "N28_00_E077",  # Delhi
         "N19_00_W100", "N19_00_W099",  # Mexico City
         "N35_00_E139",  # Tokyo
         "N48_00_E016",  # Vienna
         "N34_00_E135", "N35_00_E135",  # Kyoto
         "N34_00_E108", "N34_00_E109",  # Xi'an
         "N32_00_E051",  # Isfahan
         "S14_00_W072", "S14_00_W073",  # Cusco
         "N59_00_E030", "N60_00_E030",  # St Petersburg
         "N52_00_E013",  # Berlin
         "N52_00_E004", "N52_00_E005",  # Amsterdam
         "N37_00_E126", "N37_00_E127",  # Seoul
         "N33_00_E036",  # Damascus
         "N40_00_W004",  # Madrid
         "N38_00_W009", "N38_00_W010",  # Lisbon
         "N49_00_E014", "N50_00_E014",  # Prague
         "N59_00_E017", "N59_00_E018",  # Stockholm
         "N20_00_E105", "N21_00_E105",  # Hanoi
         "N39_00_E066", "N39_00_E067",  # Samarkand
         "N33_00_W005", "N33_00_W006", "N34_00_W005", "N34_00_W006",  # Fez
         "N13_00_E100",  # Bangkok
         "N47_00_E018", "N47_00_E019",  # Budapest
         "N49_00_E019", "N49_00_E020", "N50_00_E019", "N50_00_E020",  # Kraków
         "N50_00_E030",  # Kyiv
         "N35_00_E129",  # Gyeongju
         "N14_00_E100",  # Ayutthaya
         "N13_00_E103",  # Angkor
         "N31_00_E035",  # Jerusalem, Hebron and Jericho
         "N31_00_E029",  # Alexandria
         "N45_00_E012",  # Venice
         "N37_00_W005",  # Córdoba
         "N36_00_E010",  # Tunis and Carthage
         "N39_00_W004", "N39_00_W005",  # Toledo
         "N40_00_E014",  # Naples
         "N55_00_W004", "N56_00_W004",  # Edinburgh
         "N55_00_E012",  # Copenhagen
         "N52_00_E020", "N52_00_E021",  # Warsaw
         "N31_00_E118", "N32_00_E118",  # Nanjing
         "N30_00_E120",  # Hangzhou
         "N27_00_E085",  # Kathmandu
         "N31_00_E074",  # Lahore
         "N31_00_E030",  # Alexandria, east of 30 degrees
         "N31_00_W008", "N31_00_W009",  # Marrakesh
         "N37_00_W004",  # Granada
         "N53_00_W007",  # Dublin
         "N54_00_E025",  # Vilnius
         "N27_00_E077", "N27_00_E078",  # Agra
         "N34_00_E112",  # Luoyang
         "N34_00_E114",  # Kaifeng
         "N16_00_W003", "N16_00_W004",  # Timbuktu
         "S12_00_W077", "S12_00_W078", "S13_00_W077", "S13_00_W078",  # Lima
         "S01_00_W079",  # Quito
         "N37_00_W006", "N37_00_W007",  # Seville
         "N43_00_E011",  # Florence and Siena
         "N51_00_E003",  # Bruges
         "N39_00_E064",  # Bukhara
         "N34_00_E062",  # Herat
         "N16_00_E107",  # Hue
         "N21_00_E095", "N21_00_E096", "N22_00_E095", "N22_00_E096",  # Mandalay
         "N25_00_E082", "N25_00_E083",  # Varanasi
         "N32_00_E044",  # Babylon
         "N23_00_W083",  # Havana
         "N38_00_W077", "N38_00_W078",  # Washington
         "N33_00_W119", "N34_00_W119",  # Los Angeles
         "N29_00_W090", "N29_00_W091", "N30_00_W090", "N30_00_W091",  # New Orleans
         "N40_00_W074", "N40_00_W075",  # New York
         "N25_00_W081",  # Miami
         "N39_00_E034", "N40_00_E034",  # Hattusa
         "N39_00_E026", "N40_00_E026",  # Troy
         "N29_00_E052", "N30_00_E052",  # Persepolis
         "N27_00_E068",  # Mohenjo-daro
         "N17_00_W090",  # Tikal
         "N30_00_E035",  # Petra
         "N34_00_E038",  # Palmyra
         "N30_00_E046", "N31_00_E046",  # Ur
         "S21_00_E030", "S21_00_E031",  # Great Zimbabwe
         "N38_00_W090", "N38_00_W091",  # Cahokia
         "S08_00_W079", "S08_00_W080", "S09_00_W079", "S09_00_W080",  # Chan Chan
         "N35_00_E025",  # Knossos
         "N25_00_E032",  # Thebes
         "N63_00_E019", "N63_00_E020",  # Umeå
         "N56_00_E012",  # Hillerød
         "N37_00_E027", "N38_00_E027",  # Ephesus
         "N21_00_E094",  # Bagan
         "N20_00_W089",  # Chichen Itza
         "N36_00_E043",  # Nineveh
         "N34_00_E043", "N34_00_E044",  # Samarra
         "N36_00_E015", "N37_00_E015",  # Syracuse
         "N17_00_W092", "N17_00_W093",  # Palenque
         "N37_00_E022", "N38_00_E022",  # Corinth
         "N36_00_E037",  # Aleppo
         "N33_00_E072",  # Taxila
         "N15_00_E076",  # Hampi
         "N14_00_E038",  # Axum
         "S08_00_E110",  # Borobudur
         "N36_00_E036",  # Antioch
         "N37_00_E062",  # Merv
         "N31_00_E045",  # Uruk
         "N32_00_E048",  # Susa
         "N20_00_W090",  # Uxmal
         "N45_00_E009",  # Milan
         "N44_00_E012",  # Ravenna
         "N16_00_W097", "N17_00_W097",  # Monte Alban
         "N16_00_E099", "N17_00_E099",  # Sukhothai
         "N50_00_E006", "N50_00_E007", "N51_00_E006", "N51_00_E007",  # Cologne
         "N33_00_E035",  # Tyre
         "N44_00_E008", "N44_00_E009",  # Genoa
         "N41_00_E001", "N41_00_E002",  # Barcelona
         "N58_00_E031",  # Novgorod
         "N22_00_E113", "N23_00_E113",  # Guangzhou
         "N31_00_E121",  # Shanghai
         "N37_00_W122", "N37_00_W123",  # San Francisco
         "N39_00_E027",  # Pergamon
         "S11_00_W078",  # Caral
         "N16_00_E033", "N17_00_E033",  # Meroe
         "N40_00_E022", "N40_00_E023",  # Thessaloniki
         "N39_00_W076", "N39_00_W075", "N40_00_W076",  # Philadelphia
         "N37_00_E021",  # Olympia
         "N27_00_E030", "N27_00_E031",  # Amarna
         "N49_00_E006",  # Trier
         "N53_00_W002", "N53_00_W001", "N54_00_W002", "N54_00_W001",  # York
         "N20_00_W098",  # El Tajin
         "N18_00_W090",  # Calakmul
         "N56_00_E023", "N56_00_E024", "N57_00_E023", "N57_00_E024",  # Riga
         "N42_00_E017", "N42_00_E018",  # Dubrovnik
         "N45_00_E004", "N45_00_E005",  # Lyon
         "N22_00_E114",  # Hong Kong
         "N36_00_E022",  # Sparta
         "N51_00_W002",  # Oxford
         "N43_00_E005",  # Marseille
         "N26_00_E031", "N26_00_E032",  # Abydos
         # Battlefields (derivations/battlegrounds.py)
         "N49_00_E016",  # Austerlitz
         "N55_00_E035",  # Borodino
         "N38_00_E020", "N38_00_E021",  # Lepanto
         "N36_00_E008",  # Zama
         "N52_00_E007", "N52_00_E008",  # Kalkriese
         "N32_00_E035",  # Hattin and Ain Jalut
         "N29_00_E113", "N29_00_E114", "N30_00_E113", "N30_00_E114",  # Red Cliffs
         "N34_00_E126",  # Myeongnyang
         "N49_00_E001",  # Rouen
         "N50_00_E003",  # Bouvines
         "N50_00_E001",  # Crécy
         "N53_00_E020",  # Grunwald
         "N47_00_E004",  # Alesia
         "N39_00_E022",  # Pharsalus
         "N39_00_E020",  # Actium, north of the strait
         "N43_00_E018",  # Sarajevo
         "N29_00_E076", "N29_00_E077",  # Panipat
         "N34_00_E137",  # Nagashino
         "N23_00_E088",  # Plassey
         "S06_00_E105", "S06_00_E106", "S07_00_E105", "S07_00_E106",  # Krakatoa
         "N42_00_W071", "N42_00_W072",  # Boston
         "N46_00_E000",  # Tours
         "N38_00_E042", "N39_00_E042",  # Manzikert
         "N38_00_W004",  # Las Navas de Tolosa
         "N48_00_E010",  # Blenheim
         "N51_00_E016",  # Leuthen
         "N42_00_W074", "N43_00_W074",  # Saratoga
         "N30_00_E028", "N30_00_E029",  # El Alamein
         "N48_00_E044",  # Stalingrad
         "N50_00_E036", "N51_00_E036",  # Prokhorovka
         "N39_00_W078",  # Antietam
         "N45_00_W108",  # Little Bighorn
         "N37_00_W077",  # Yorktown
         "N49_00_E002", "N50_00_E002",  # The Somme
         "N49_00_E005",  # Verdun
         "N51_00_E012",  # Breitenfeld
         "N49_00_E004",  # Rocroi
         "N54_00_E009", "N54_00_E010", "N54_00_E011", "N54_00_E012", "N55_00_E009", "N55_00_E010", "N55_00_E011",  # The march across the Belts
         "N55_00_E013",  # Lund
         "N52_00_W001", "N52_00_W002",  # Naseby
         "S29_00_E030",  # Isandlwana and Rorke's Drift
         "N14_00_E039",  # Adwa, east of 39 degrees
         "N19_00_W073",  # The Northern Plain of Saint-Domingue and Vertières
         "N40_00_E027",  # Granicus
         "N32_00_E073",  # Hydaspes
         "N42_00_E021",  # Kosovo
         "N43_00_E024",  # Nicopolis
         "N45_00_E018", "N46_00_E018",  # Mohács
         "N43_00_E012", "N43_00_E013",  # Lake Trasimene and the Metaurus
         "N34_00_E132",  # Hiroshima
         "N32_00_E129",  # Nagasaki
         "N33_00_E130", "N33_00_E131", "N34_00_E130", "N34_00_E131",  # Dan-no-ura and Hakata Bay
         "N35_00_E136", "N35_00_E137",  # Okehazama
         "N32_00_E034",  # Megiddo, the southern end of the Aruna pass
         "N34_00_E036",  # Kadesh
         "N31_00_E034",  # Lachish
         "N32_00_E116", "N32_00_E117",  # Fei River
         "N42_00_E071",  # Talas
         "N38_00_W005",  # Alarcos
         "N38_00_W007", "N38_00_W008",  # Sagrajas
         "N39_00_W001",  # Valencia
         "N51_00_E000",  # Maldon
         "N63_00_E011")  # Stiklestad
_NAMES = [f"Copernicus_DSM_COG_10_{t}_00_DEM" for t in TILES]
DOWNLOADS = [Download(f"{n}.tif", f"https://copernicus-dem-30m.s3.amazonaws.com/{n}/{n}.tif", None) for n in _NAMES]
CRS = "EPSG:4326"
