"""Where things are in the city: metres east and north of its middle, and the hand-written content."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import shapely
import yaml
from shapely.geometry.base import BaseGeometry

from atlas.chronology import parse_year
from atlas.derivations.common import EARTH_MEAN_RADIUS_M as RADIUS
from atlas.paths import REPO


@dataclass(frozen=True)
class City:
    """A city and the middle of its plane. web/src/city/cities.ts has the same places, and CITIES below lists them all."""

    id: str
    lat: float
    lon: float
    # The first year that shows.
    first: int = -999
    # Heights are stored from this many metres above the sea (ground.py), which a city high above it needs.
    low: float = -20.0
    # The height that its ground lies near, from which the map judges how far the eye is from the city.
    base: float = 0.0
    # Heights in the tiles of houses count from this many metres above the sea (buildings.py), since 16 bits of
    # decimetres reach only 3,276 m.
    datum: float = 0.0
    # Metres between two codes of the heights (ground.py). 16 bits of 2 cm span 1,310 m; a coarser step lets a city
    # among high mountains keep its peaks.
    step: float = 0.02
    # The middle of the finer ground, in metres east and north of the city's, where the place that needs it lies off the middle.
    fine: tuple[float, float] = (0.0, 0.0)

    @property
    def content(self) -> Path:
        return REPO / "content" / self.id


# The Forum, the middle of the old city between Hagia Sophia and the land walls, the square before Notre-Dame, the
# Acropolis, and the Thames between the City and Westminster.
ROME = City("rome", 41.8925, 12.4853)
CONSTANTINOPLE = City("constantinople", 41.0130, 28.9550)
PARIS = City("paris", 48.8530, 2.3490)
ATHENS = City("athens", 37.9715, 23.7260)
LONDON = City("london", 51.5085, -0.1050)
# Between the Citadel and the river, so that Giza's pyramids and Heliopolis both lie on its ground.
CAIRO = City("cairo", 30.0340, 31.2430, first=-2699)
# On the east bank by the Mustansiriya, so that the round city, al-Kadhimiya and today's suburbs lie on its ground.
BAGHDAD = City("baghdad", 33.3400, 44.3900, first=750)
# South-west of the Forbidden City, so that the Jin capital Zhongdu, the walls of the Yuan to the north and the Ming outer
# city all lie on its ground.
BEIJING = City("beijing", 39.9120, 116.3800, first=-1044)
# The Zócalo, beside the Templo Mayor, so that Tlatelolco, Chapultepec and Tepeyac lie on its ground. The valley is 2,240 m high.
MEXICO_CITY = City("mexico_city", 19.4330, -99.1330, first=-1199, low=2000.0, base=2230.0)
# Near India Gate, so that the Qutb and Tughlaqabad in the south and Shahjahanabad and the Ridge in the north lie on its ground.
DELHI = City("delhi", 28.6100, 77.2200)
# Cathedral Square in the Kremlin.
MOSCOW = City("moscow", 55.7505, 37.6175)
# North-west of the Ming walls, so that Han Chang'an and the Wei to the north-west, the Tang city with the Daming palace and
# Qujiang to the south-east, and Banpo by the Chan to the east all lie on its ground. The plain lies about 400 m up.
XIAN = City("xian", 34.2750, 108.9300, first=-4799, low=200.0, base=400.0)
# East of Jongmyo, so that Hanyang, Yeouido to the west, and the Baekje walls of Pungnap and Mongchon and the Neolithic
# village of Amsa to the east lie on its ground, Amsa 11 km out, before the ground fades into the map.
SEOUL = City("seoul", 37.5690, 127.0060, first=-3999)
# St Stephen's, so that the Roman camp, the Ring, Schönbrunn, the Danube and the Kahlenberg lie on its ground.
VIENNA = City("vienna", 48.2085, 16.3735)
# The Admiralty, from which the three avenues fan out, so that Nyenschantz on the Okhta, the land won from the Gulf west of
# Vasilievsky Island, Lakhta and the Kirov Works all lie on its ground. The town began in 1703, but Swedes and Novgorodians
# were in the delta before.
ST_PETERSBURG = City("st_petersburg", 59.9375, 30.3100, first=1000)
# Over Riddarfjärden west of Stadsholmen, so that the town between the bridges, the malmar, Djurgården, Hammarby Sjöstad,
# Drottningholm and Vällingby in the west and Farsta in the south lie on its ground. The land rises out of the sea, so the
# story begins with an archipelago in 1000 BCE.
STOCKHOLM = City("stockholm", 59.3265, 18.0550)
# Between the castle and Nihonbashi, so that Shinjuku, Asakusa and the new land in the bay all lie on its ground.
TOKYO = City("tokyo", 35.6850, 139.7600)
# West of the Kamo, a little south-east of the old palace's site, so that Heian-kyō, Fushimi, Nagaoka-kyō, the temples of
# the hills, Mount Hiei and the Byōdō-in at Uji all lie on its ground.
KYOTO = City("kyoto", 35.0000, 135.7500, first=603)
# South of the Naqsh-e Jahan, so that the old city, Jay at Shahrestan, New Julfa, the fire temple on its hill and Mount Soffeh lie on
# its ground. The plain is 1,570 m high.
ISFAHAN = City("isfahan", 32.6550, 51.6760, first=300, low=1400.0, base=1570.0)
# The Plaza de Armas, the Inca Haukaypata, so that Sacsayhuamán, Tambomachay and the valley down to San Jerónimo lie on
# its ground. The valley floor lies 3,300 to 3,400 m up and the hills reach 4,430 m.
CUSCO = City("cusco", -13.5167, -71.9787, low=3120.0, base=3400.0, datum=3400.0)
# Just west of the Umayyad Mosque, so that Qasioun and Salhiyeh in the north, Mezzeh in the west and the orchards of the Ghouta
# east and south lie on its ground. It lies about 690 m up, and the hills west of it rise to 1,500 m.
DAMASCUS = City("damascus", 33.5110, 36.3050, low=400.0, base=690.0)
# In the Baixa between the Rossio and the Chiado, so that the castle hill, Belém in the west, the Expo of 1998 in the north-east
# and Almada with Cristo Rei across the Tagus all lie on its ground.
LISBON = City("lisbon", 38.7120, -9.1400)
# The Dam, so that Zaandam, Schiphol, the Bijlmer, IJburg and the castle of Muiden all lie on its ground. Much of it lies
# below the sea, down to about 6 metres in the polders, which the default `low` holds.
AMSTERDAM = City("amsterdam", 52.3731, 4.8926, first=1000)

# Between Fes el-Bali and Fes el-Jdid, so that the Merinid tombs, the ville nouvelle, the olive groves of the hills and the
# Saïss to the south lie on its ground. The valley lies 200 to 450 m up, and Jbel Zalagh to the north-east rises to 900 m.
FEZ = City("fez", 34.0600, -4.9850, first=750, low=100.0, base=400.0)

# Between the old quarter and the citadel, so that Cổ Loa to the north, West Lake, the Red River with its dikes and the towers
# of today's west all lie on its ground.
HANOI = City("hanoi", 21.0350, 105.8470, first=-299)
# South-east of the palace of Heijō-kyō, between Suzaku avenue and the temples of the outer capital, so that the Saki tombs
# and Saidai-ji in the north-west, Kōriyama in the south-west, Tōdai-ji and Kasuga in the east, Hōryū-ji at Ikaruga 10 km
# to the south-west and Kuni-kyō by the Kizu 11 km to the north-east all lie on its ground.
NARA = City("nara", 34.6800, 135.8120, first=400)

# A kilometre east of the Grand Palace, so that the river's old loop through Thonburi, Rattanakosin, Sampheng, Dusit,
# Sukhumvit and Khlong Toei lie on its ground. The customs town of Bang Kok on the loop is older than its first record.
BANGKOK = City("bangkok", 13.7500, 100.5000, first=1350)

# Werderscher Markt between the palace and Gendarmenmarkt, so that Spandau's citadel in the west, Köpenick in the south-east,
# Tempelhof and the Grunewald all lie on its ground.
BERLIN = City("berlin", 52.5160, 13.3950)

# Between the Plaza Mayor and the Royal Palace, so that the Retiro, the Castellana's towers, El Pardo, the airport and the
# Cerro de los Ángeles lie on its ground. The city lies 550 to 770 m up.
MADRID = City("madrid", 40.4165, -3.7080, first=100, low=400.0, base=650.0)

# Between the Registan and Afrasiab, so that the old city on its plateau, Timur's city, the Russian town to the west, the
# Zarafshan in the north and the Dargom canal in the south lie on its ground. It starts with Marakanda. The city lies
# about 700 m up, and the hills south of it rise to 1,000 m.
SAMARKAND = City("samarkand", 39.6620, 66.9760, first=-699, low=400.0, base=700.0)

# The Old Town end of Charles Bridge, so that the castle, Vyšehrad, the hillforts of Šárka and Levý Hradec, White Mountain,
# Troja and Zbraslav lie on its ground. Its story begins with the Slavs' hamlets of the 6th century.
PRAGUE = City("prague", 50.0865, 14.4130, first=550)

# Between Wolseong and Hwangnyongsa, so that the tombs of Daereungwon, the grid of the Silla city, Namsan in the south,
# Bomun lake in the east, Bulguksa and Seokguram on Tohamsan 9 to 11 km to the south-east and the tombs of the kings west
# of the Hyeongsan all lie on its ground. Its story begins with the six villages of Saro.
GYEONGJU = City("gyeongju", 35.8310, 129.2330, first=-99)

# North of the Rialto in the lagoon, so that the city on its islands, Murano, the Lido and its inlet, Torcello and Burano,
# Mestre and Porto Marghera on the mainland, and the Roman town of Altinum 11 km to the north all lie on its ground. The
# story begins with Altinum, before anyone lived on the islands.
VENICE = City("venice", 45.4500, 12.3400, first=-99)

# On the Danube between the Chain Bridge and the Parliament, so that Castle Hill, Gellért Hill and inner Pest lie on the
# finer ground in the middle, and Aquincum in Óbuda 7 km to the north, the Buda hills and Csepel Island on the rest. The
# river lies about 100 m up and János Hill to the west rises to 527 m.
BUDAPEST = City("budapest", 47.5030, 19.0450, base=100.0)

# South of the Holy Sepulchre, between the Cardo and the Temple Mount, so that the City of David, the Mount of Olives,
# Mount Scopus, the Knesset, Ein Karem in the west, Nabi Samwil in the north and Bethlehem in the south lie on its ground.
# The town over the Gihon spring was walled by about 1800 BCE. The ridge lies 700 to 830 m up, and the land falls to
# 10 m towards the desert in the east, so the default `low` holds it.
JERUSALEM = City("jerusalem", 31.7760, 35.2330, first=-1799, base=760.0)

# On the south of the island, so that the walls, the palace and the temples on it, Wat Chaiwatthanaram to the west, the
# foreign quarters to the south, Wat Phu Khao Thong to the north-west and Wat Yai Chai Mongkhon to the east lie on its
# finer ground. The capital was founded in 1351, on ground where an older town stood.
AYUTTHAYA = City("ayutthaya", 14.3480, 100.5660, first=1300)

# West of the old town, 1.8 km from the Great Mosque, so that Madinat al-Zahra 5.9 km to the west,
# the Sierra Morena with its hermitages in the north, the suburbs of the caliphate, the campiña across the Guadalquivir and
# today's city in the east lie on its ground. The valley lies 90 to 130 m up, and the hills behind Madinat al-Zahra rise to 500 m.
CORDOBA = City("cordoba", 37.8840, -4.8000, first=-150, low=0.0, base=110.0)
# Between the Royal Palace and the old centre, so that Pizzofalcone, the Greek grid, Castel Sant'Elmo and Capodimonte lie on
# the finer ground in the middle, and Pozzuoli 11 km to the west, Posillipo, Nisida and Portici on the rest. Vesuvius rises
# just outside, 15 km to the east. The Vomero rises to about 250 m and the Camaldoli to 458 m.
NAPLES = City("naples", 40.8450, 14.2520)

# Between the Presidential Palace and the Confucius Temple, so that the Ming walls with Zhonghua Gate, the palace of the
# Ming, Xuanwu Lake, Purple Mountain with the Ming and Sun Yat-sen mausoleums, the Yangtze with its bridge and islands,
# and Yuhuatai to the south all lie on its ground. Its story begins with the village of Beiyinyangying.
NANJING = City("nanjing", 32.0320, 118.7900, first=-3999)

# On the line of the Canopic Way between the Eastern Harbour and the Serapeum, so that Pharos and Qaitbay, the western harbour,
# the necropolis of Gabbari, Lake Mariout to the south and Montaza in the east all lie on its ground.
ALEXANDRIA = City("alexandria", 31.1980, 29.8980)

# At the south moat of Angkor Wat, so that Angkor Thom and Preah Khan in the north, the West Baray in the west, the East
# Baray and Pre Rup in the east, Siem Reap in the south and the temples of Roluos, 11 km to the south-east, all lie on
# its ground. The plain lies 10 to 40 m up, and Phnom Bok rises to 221 m.
ANGKOR = City("angkor", 13.4050, 103.8650, first=800)
# Between the walled city and the Mall, so that the fort and the Badshahi Mosque, Shahdara with Jahangir's tomb across the
# Ravi, the Shalimar Gardens in the east, the cantonment and Model Town in the south all lie on its ground. The plain
# lies about 210 m up.
LAHORE = City("lahore", 31.5750, 74.3200, first=1000, base=210.0)

# Between Wawel and the Main Square, so that Tyniec in the west, Nowa Huta and its steelworks and the abbey of Mogiła in
# the east, and the salt mine of Wieliczka in the south-east lie on its ground. Its story begins with the first farmers of
# the loess above the Vistula at Nowa Huta. The valley lies about 200 m up, and the hills around it rise to 380 m.
KRAKOW = City("krakow", 50.0560, 19.9410, first=-5300, base=200.0)

# European Square, between the Upper Town, Podil and the Lavra, so that the hills of the right bank from Obolon to Kytaiv,
# Babyn Yar and Sviatoshyn in the west, and the islands and the estates of the left bank lie on its ground.
KYIV = City("kyiv", 50.4480, 30.5300)

# Over the harbour between Slotsholmen and Holmen, so that the medieval town, Christianshavn, Frederiksstaden, the Kastellet
# and the lakes lie on the finer ground in the middle, and the bridge quarters, Amager with the airport, Nordhavn and the
# Deer Park at Klampenborg on the rest. The land lies low: Valby Hill rises to about 30 m.
COPENHAGEN = City("copenhagen", 55.6800, 12.5850, first=1000)

# Between the cathedral and the Puerta de Bisagra, so that the rock in the Tagus loop, the Vega Baja with the Roman circus
# and the Visigothic basilicas, the Cigarrales across the gorge, the arms factory and the suburbs to Bargas and Olías lie on
# its ground. The Tagus runs about 450 m up below the rock, which rises to 548 m, and the hills to the south reach 700 m.
TOLEDO = City("toledo", 39.8590, -4.0260, first=-1500, low=300.0, base=480.0)

# Over the Lake of Tunis, halfway between the medina of Tunis and the Byrsa hill of Carthage, which lie 15 km apart, so
# that both lie 7.5 km from the middle, with the Bardo in the west, Sidi Bou Said and Gammarth in the north-east and
# Radès in the south on the same ground. The finer ground in the middle lies over the lake, which costs little, since the
# ground model has cells of 30 m. Carthage was founded, by tradition, in 814 BCE.
TUNIS = City("tunis", 36.8260, 10.2470, first=-850)

# Between Kathmandu's Durbar Square and Patan's, so that both royal cities, Swayambhu, Pashupati, Boudha, Kirtipur and
# the gorge at Chobhar lie on the finer ground or near it, and Bhaktapur 10 km to the east on the rest. The valley floor
# lies 1,250 to 1,400 m up; the ground is cut at 2,420 m, so the top of Shivapuri at the northern edge is flat.
KATHMANDU = City("kathmandu", 27.6950, 85.3300, first=-299, low=1110.0, base=1320.0)

# Between the Koutoubia and Jemaa el-Fnaa, so that the medina, the Kasbah, the Agdal and the Menara, Guéliz, the palm grove
# in the north and the Tensift 7 km out lie on its ground. The plain lies about 420 to 520 m up and slopes down to the north.
MARRAKESH = City("marrakesh", 31.6260, -7.9930, first=1000, low=300.0, base=460.0)
# On the Yamuna between Agra Fort and the Taj Mahal, so that the fort, the Taj, Itimad-ud-Daulah and the gardens of the east
# bank lie on the finer ground in the middle, and Akbar's tomb at Sikandra 8 km to the west, the cantonment in the south and
# Dayal Bagh in the north on the rest. Fatehpur Sikri lies 36 km to the west, beyond it. The plain lies about 170 m up.
AGRA = City("agra", 27.1840, 78.0300, base=170.0)

# West of the cathedral, 0.9 km from it, so that the Alhambra and the Albaicín lie on the finer ground in the middle, and
# Madinat Ilbira below the Sierra Elvira 9 km to the north-west, Santa Fe in the Vega 9.6 km to the west and the foot of
# the Sierra Nevada in the south-east on the rest. The Vega lies 550 to 600 m up, and the corner of the Sierra Nevada
# rises to 2,090 m, above the 1,310 m that heights can span, so its top is cut at 1,850 m.
GRANADA = City("granada", 37.1800, -3.6100, first=-650, low=540.0, base=690.0)
# In the north of the Qing walled city, between the Dragon Pavilion and Xiangguo Si, so that the walls of the Northern
# Song outer city, the Iron Pagoda, the Po Pagoda and the Yellow River on its dikes 10 to 13 km to the north lie on its
# ground. The plain lies about 70 m up and the river's bed a few metres above it.
KAIFENG = City("kaifeng", 34.8000, 114.3500, first=-749, base=72.0)

# At the top of Leith Walk, so that the Castle Rock, the Old Town down to Holyrood, Arthur's Seat, the New Town and Leith
# with its docks all lie on the finer ground in the middle, and Cramond, the Pentland Hills, Musselburgh and the Fife shore
# on the rest. The ground rises from the Firth of Forth to 251 m on Arthur's Seat and about 490 m in the Pentlands.
EDINBURGH = City("edinburgh", 55.9600, -3.1850, base=60.0)

# South of the old town, so that its mosques lie on the finer ground 1.5 to 3 km north of the middle, the port of Kabara
# on its channel 5.5 km to the south, and the Niger at Korioumé 10 km to the south. The town began as a camp of the
# Tuareg about 1100. The ground lies 250 to 290 m up, among dunes.
TIMBUKTU = City("timbuktu", 16.7550, -3.0030, first=1000, low=200.0, base=265.0)

# On the Liffey between Dublin Castle and O'Connell Bridge, so that the Norse and medieval town, the Georgian squares,
# the docks and the Bull Walls, Kilmainham and the Phoenix Park in the west, Glasnevin in the north, Dún Laoghaire's
# harbour in the south-east and North Bull Island in the bay lie on its ground.
DUBLIN = City("dublin", 53.3455, -6.2620)

# Between West Lake and the old city, so that the lake with its hills and Lingyin, the Southern Song palace on Phoenix
# Hill, the Grand Canal at Gongchen Bridge in the north, the Six Harmonies Pagoda on the Qiantang and the Neolithic
# village of Kuahuqiao 11 km to the south lie on its ground. Its story begins with Kuahuqiao.
HANGZHOU = City("hangzhou", 30.2480, 120.1600, first=-5999)

# Between the Royal Castle and the Palace of Culture, a little west of the Vistula, so that the Old Town, the New Town, the
# Citadel, Praga and the Łazienki lie on the finer ground in the middle, and Wilanów 9 km to the south-east, the airport and
# Bielany on the rest. The river lies about 78 m up and the escarpment above it rises 20 to 25 m.
WARSAW = City("warsaw", 52.2400, 21.0140, first=1000, base=100.0)

# Between the Cathedral and the Town Hall, so that the castle hill where the Vilnia meets the Neris, the Old Town, Antakalnis
# and Verkiai in the north, the airport in the south and the forest of Paneriai 10 km to the south-west lie on its ground.
# Its story begins with the herders and fishers of the river terraces. The valley lies about 90 to 110 m up, and the hills
# around it rise to 230 m.
VILNIUS = City("vilnius", 54.6840, 25.2840, first=-3000, base=100.0)

# On the Luo east of the Sui and Tang city, so that the Eastern Zhou royal city by the Jian in the west, the Sui and Tang
# city astride the Luo, the Ming town, the Han and Wei city with the White Horse Temple in the east, the tombs on Mount
# Mang in the north and the Longmen gorge in the south lie on its ground. Erlitou lies 15 km east, just beyond it. Its
# story begins with the Zhou town of Luoyi. The plain lies about 120 to 150 m up, and the hills by Longmen rise to 300 m.
LUOYANG = City("luoyang", 34.6520, 112.5200, first=-1035, low=0.0, base=140.0)

# Between the Plaza Mayor and Mateo Salado, so that the walled city, the Rímac, Cerro San Cristóbal, Huaca Pucllana and the
# cliffs of Miraflores and Barranco in the south, and Callao with the Real Felipe 11 km to the west lie on its ground. The
# plain slopes from about 250 m in the east to cliffs of 50 to 80 m over the sea, and the hills rise to 400 m and more.
LIMA = City("lima", -12.0520, -77.0450, first=-1799, base=100.0)

# Between the Plaza Grande and the Basílica, so that the colonial city, the Panecillo, the Itchimbía and the Alameda lie on
# the finer ground in the middle, and the slopes of Pichincha up to its summits in the west, the valley from Cotocollao in
# the north to Quitumbe in the south, and Cumbayá in the valley to the east on the rest. The old city lies 2,800 to 3,000 m
# up, but the ground spans 2,060 to 4,760 m, more than the 1,310 m that heights can span, so the eastern valleys below 2,600 m
# rise softly and the mountain above 3,450 m is pressed down softly (quito/__init__.py).
QUITO = City("quito", -0.2150, -78.5100, first=-1499, low=2450.0, base=2850.0, datum=2800.0)

# On the ridge between the main square and the Sacred Plaza, so that Huayna Picchu, Machu Picchu mountain, the Urubamba
# gorge and Aguas Calientes lie on the finer ground in the middle, and the Inca trail to Wiñay Wayna, Llactapata and the
# hydroelectric plant on the rest. The ridge lies about 2,430 m up, the river 1,250 to 2,100 m, and the peaks around reach
# 5,100 m, so heights are stored in steps of 6 cm to keep all of them.
MACHU_PICCHU = City("machu_picchu", -13.1632, -72.5452, first=1000, low=1200.0, base=2430.0, datum=1200.0, step=0.06)

# Between the Great Temple and Büyükkale, so that the Lower City, the Upper City with the Sphinx Gate, Büyükkaya, the rock
# sanctuary of Yazılıkaya and the village of Boğazkale lie on the finer ground in the middle. The Lower City lies about
# 1,000 m up and the Upper City climbs to 1,240 m; the hills around reach 1,600 m.
HATTUSA = City("hattusa", 40.0170, 34.6180, first=-5499, low=800.0, base=1100.0)

# Over Houston Street between SoHo and the Village, so that Lower Manhattan, the Battery, Brooklyn Heights and Midtown up
# to the Empire State Building lie on the finer ground in the middle, and Harlem and Washington Heights up to 175th Street,
# the Statue of Liberty, Ellis Island, Jersey City and western Brooklyn and Queens on the rest. The island rises to about
# 80 m in the north. Its story begins with the Lenape on Mannahatta.
NEW_YORK = City("new_york", 40.7250, -73.9990, first=1500, base=10.0)

# On the Mall between the Washington Monument and the Smithsonian Castle, so that the Capitol, the White House, the Lincoln
# Memorial and Georgetown lie on the finer ground in the middle, and the corners of the ten-mile square of 1791, Old Town
# Alexandria 9.6 km to the south, the Pentagon, Anacostia and the forts of the Civil War on the rest. The rivers lie at the
# sea's level, and the hills in the north-west rise to about 125 m. Its story begins with the villages of the Nacotchtank.
WASHINGTON = City("washington", 38.8915, -77.0300, first=1500, base=15.0)

# On Market Street near 11th Street, between City Hall and Independence Hall, so that both rivers, Old City, Center City and
# the campus of the University lie on the finer ground in the middle, and Fairmount Park with the Centennial, Germantown
# with Cliveden 11 km to the north, Frankford, Camden, the Navy Yard, Fort Mifflin and the airport on the rest. The rivers
# lie at the sea's level, and the hills in the north-west rise to about 130 m. Its story begins with the Lenape.
PHILADELPHIA = City("philadelphia", 39.9515, -75.1585, first=1500, base=10.0)

# Beside City Hall, between the Plaza and Bunker Hill, so that the Los Angeles River, Boyle Heights, Echo Park, Elysian Park
# with Dodger Stadium and the Arts District lie on the finer ground in the middle, and Hollywood, Griffith Park, Glendale,
# the Arroyo Seco up to Pasadena, Exposition Park and Watts on the rest. The plain lies 40 to 120 m up, and Mount Lee in
# the Santa Monica Mountains rises to 520 m.
LOS_ANGELES = City("los_angeles", 34.0500, -118.2400, first=1000, base=80.0)

# Jackson Square in the French Quarter, a little towards the river's bend, so that the Quarter, the Faubourg Marigny, the
# American sector above Canal Street and Bayou St. John lie on the finer ground in the middle, and the lakefront, the
# Garden District, Audubon Park, Metairie, Algiers across the river and the battlefield at Chalmette on the rest. The
# natural levee by the river lies 2 to 4 m above the sea, and the drained back swamp behind it down to 3 m below.
NEW_ORLEANS = City("new_orleans", 29.9600, -90.0600, first=1500)

# Halfway between the cathedral and the royal mounds of Gamla Uppsala, 4.4 km apart, so that both lie on the finer ground
# in the middle, with the castle hill, the Fyris through the town and the plain north to Storvreta and Ulva mill, and Ekoln,
# the northern bay of Mälaren, 8 km to the south, on the rest. The land rises out of the sea, so the story begins with a bay
# of the Baltic in 1000 BCE. The plain lies 5 to 20 m up, and the ridge of Uppsalaåsen about 30 to 45 m.
UPPSALA = City("uppsala", 59.8770, 17.6350)

# Between Frederiksborg Castle and the market town at its gate, so that the castle on its islands, the baroque garden and
# the old town lie on the finer ground in the middle, and Fredensborg Palace by Esrum Lake 8 km to the north-east,
# Gribskov, Store Dyrehave, the east end of Arresø and Allerød on the rest. The land lies 20 to 70 m up.
HILLEROD = City("hillerod", 55.9320, 12.3060, first=1000, base=40.0)

# On the Ume river 2 km south of the town's middle, so that the grid of 1888 lies on the finer ground, and Backen with
# its medieval church 5 km to the west, Stornorrfors 7 km to the west and the outport of Holmsund 12 km to the
# south on the rest. The land rises out of the sea by about 8 mm a year, so the story begins when the shore lay far
# inland, in 1000 BCE. The ground lies near the sea's level by the river and rises to about 100 m in the hills.
UMEA = City("umea", 63.8080, 20.2600, first=-999, base=10.0)

# In the Piazza della Signoria, so that the Roman town, the walls of Arnolfo, the Oltrarno, Boboli, San Miniato and the Viali lie
# on the finer ground in the middle, and Fiesole on its hill 5 km to the north-east, the villas of Castello, the Certosa
# at Galluzzo, the airport at Peretola and the plain to Sesto and Scandicci on the rest. The Arno runs about 45 m up and
# the hills around rise to 700 m.
FLORENCE = City("florence", 43.7700, 11.2540, base=50.0)

# In the polders 5.7 km north of the Burg, so that the outer harbour of Zeebrugge with its moles lies on its ground as well as
# the old town, Damme and the arms of the Zwin at Hoeke and Sluis, and the woods and castles in the south. The finer ground
# in the middle covers only the north of the old town, but there the land is flat: the polders lie about at the level of the
# sea and the sand in the south rises to 30 m.
BRUGES = City("bruges", 51.2600, 3.2300, first=200)

# Among the suburbs 1.5 km east of the walled city, so that the shrine of Bahauddin Naqshband 9 km to the east, the necropolis of Chor-Bakr
# 9 km to the west, the emir's summer palace in the north and the railway town of Kagan 11 km to the south-east all lie on its
# ground, and the Ark, the bazaars and the walls on the finer ground in the middle. The oasis lies about 220 m up.
BUKHARA = City("bukhara", 39.7700, 64.4340, first=-499, low=100.0, base=220.0)

# In the south of the walled city, so that the shrine of Gazurgah on the hills in the north-east, the garden of the Musalla and the
# Malan bridge over the Hari Rud lie on its ground. The valley lies about 920 m up and the hills in the north rise above 1,300.
HERAT = City("herat", 34.3350, 62.2000, first=-499, low=800.0, base=920.0)

# On the south bank of the Perfume River across from the citadel, so that the tombs of Gia Long and Minh Mạng in the hills to the south,
# the fort and the beach of Thuận An on the sea to the north, Hóa Châu and the lagoon lie on its ground, and the whole citadel on the
# finer ground in the middle.
HUE = City("hue", 16.4640, 107.5870, first=-299)
# Between the Ishtar Gate and Esagila, so that the whole inner city, the palaces and the summer palace at Babil lie on the
# finer ground in the middle, and the outer wall, Hillah to the south and the plain toward Kish on the rest.
BABYLON = City("babylon", 32.5400, 44.4240, first=-2299)
# On the great street by the theatre of Palmyra, so that the ruins, the spring, the valley of the tombs, the castle and the new
# town lie on the finer ground in the middle, and the oasis, the salt flat and the airfield on the rest. About 400 m above the sea.
PALMYRA = City("palmyra", 34.5510, 38.2680, first=-2499, low=340.0, base=400.0)

# In the fields between Mandalay and Amarapura, so that all four royal cities lie on its ground: Mandalay under its hill in the north-east,
# Amarapura by its lake, Ava in the south-west and Sagaing across the river, with Mingun 11 km up the river and Kaunghmudaw in the west.
# The plain lies about 70 m up, and the hills of Sagaing and Mandalay rise to some 250 m.
MANDALAY = City("mandalay", 21.9550, 96.0550, first=1167, base=70.0)

# West of the terrace of the palaces, which still lies on the finer ground in the middle, so that Marvdasht in the south-west, the
# cliff of Naqsh-e Rostam and Istakhr in the north and Tol-e Bakun in the south lie on its ground, and no tile of heights east of
# 53 degrees is needed.
PERSEPOLIS = City("persepolis", 29.9400, 52.8645, first=-4999, low=1400.0, base=1610.0)

# On the mound of Hisarlık, so that the citadel of every age and the lower city lie on the finer ground in the middle, and Beşik Bay, the
# tumuli, Kumtepe, Sigeion and Rhoiteion, Kumkale at the mouth of the Dardanelles and, across the strait, the tip of Gallipoli with Cape
# Helles on the rest. The Scamander's plain lies 2 to 15 m above the sea and the mound rises to about 35 m. The story begins with the
# village of Kumtepe.
TROY = City("troy", 39.9575, 26.2389, first=-4799)

# Between the Capitolio and the hill of the Príncipe, so that the walled town with its squares, the castles at the mouth of the
# harbour, Vedado, the Plaza de la Revolución and Regla lie on the finer ground in the middle, and Guanabacoa, Cojímar, the
# Almendares, Miramar and the villages of the sugar country to the south on the rest. The land lies 0 to 60 m up and the hills in
# the south-east rise to about 100 m. Its story begins with the villages of the Taíno and those before them.
HAVANA = City("havana", 23.1280, -82.3650, first=1000)

# The theatre of Petra, between the Treasury and the street of columns, so that Beidha and Little Petra in the north, Wadi Musa and Basta's
# plateau in the east and Jabal Harun in the south-west lie on its ground. The basin lies about 900 m up, between the Arabah near the sea's level
# and hills of 1,700 m, which takes a coarser step.
PETRA = City("petra", 30.3290, 35.4430, first=-6999, low=100.0, base=900.0, step=0.026)

# Half a kilometre east of the citadel mound, in the lower town, so that all the mounds lie on the finer ground in the middle. The airport,
# Dokri and the Indus lie within 6 km, and Larkana 26 km to the north is too far. The plain lies about 47 m up.
MOHENJO_DARO = City("mohenjo_daro", 27.3290, 68.1380, first=-2799, base=47.0)

# Between the Ciudadela and San Juan Teotihuacán, so that the whole ancient city lies on the finer ground, and Cerro Gordo in the north, Otumba in
# the east, the convent of Acolman and the old shore of Lake Texcoco in the south-west on the rest. The valley lies about 2,280 m up.
TEOTIHUACAN = City("teotihuacan", 19.6880, -98.8480, first=-599, low=2100.0, base=2280.0)

# West of the old city, so that the ghats lie on the finer ground in the middle, and Sarnath 7 km to the north, the mound of
# Rajghat, the university in the south and the fort of Ramnagar across the Ganges on the rest. The plain lies about 80 m up.
VARANASI = City("varanasi", 25.3150, 83.0100, first=-999, base=80.0)

# Between the Great Plaza and the Lost World, so that the whole centre with its causeways, reservoirs and twin-pyramid groups lies on the finer
# ground in the middle, and the earthworks in the north, the great swamps in the east and west and the farms of today in the south on the
# rest. Its story begins with the first farmers about 1000 BCE. The ridges lie 200 to 260 m up, with the swamps some 50 m below them.
TIKAL = City("tikal", 17.2220, -89.6230, first=-999, low=100.0, base=240.0)

# 1.6 km north of the ancient town, so that Pompeii, the villas around it, Oplontis and Boscoreale lie on the finer ground in the
# middle, and Herculaneum 11 km to the west, Vesuvius with its crater, Stabiae and Castellammare in the south and the mouth of the Sarno
# on the rest. Vesuvius rises to 1,281 m.
POMPEII = City("pompeii", 40.7650, 14.4800, first=-899, low=-30.0, step=0.025)

# Between Monks Mound and St. Louis, so that Monks Mound, the Grand Plaza and Mound 72 lie on the finer ground in the middle, and the
# mounds of East St. Louis and St. Louis, downtown with its Arch, the French village of Cahokia, Mitchell and Collinsville on the rest.
# The bottom land beside the Mississippi lies about 125 m up, and the bluffs rise to some 190 m.
CAHOKIA = City("cahokia", 38.6500, -90.0900, first=600, low=90.0, base=125.0)

# In the plain between the ziggurat and Nasiriyah, so that Ur with its harbours lies in the west, Tell al-Ubaid and the bed of the
# old Euphrates beyond it, the air base of Tallil in the south-west and Nasiriyah on today's river in the north-east. Eridu, 20 km
# to the south-west, does not fit. The plain lies 3 to 8 m above the sea and the mound of Ur rises to about 20 m. The story begins
# with the village of the Ubaid time. The finer ground in the middle holds none of the mound, whose cells are 20 m wide.
UR = City("ur", 30.9800, 46.1400, first=-4499)
# The citadel, on its hill between the covered markets and the plain of the Quwayq. The river's gardens, the villages around the city, and the
# springs of Hailan in the north, whose water an aqueduct brought to it, all lie on its ground. The city lies about 390 m up.
ALEPPO = City("aleppo", 36.1990, 37.1600, first=-2499, low=200.0, base=390.0)

# Two and a half kilometres north of the Great Enclosure, so that the hill, the valley and the Great Enclosure lie on the finer ground in the
# middle, and Lake Mutirikwe with its dam in the north-east, the road to Masvingo in the north-west and the hills around on the rest.
# The valley lies about 1,050 m up and the hills reach some 1,500 m.
GREAT_ZIMBABWE = City("great_zimbabwe", -20.2500, 30.9300, first=300, low=700.0, base=1050.0)

# In the fields of the west bank beside the river, so that Karnak, Luxor temple, the temples along the edge of the western desert and the Valley of
# the Kings all lie on the finer ground in the middle, and Armant's side of the plain, Tod's and the airport on the rest. This is the Thebes of
# Egypt, not the one in Greece. The plain lies about 75 m up, and the cliffs of the desert rise to some 450 m.
THEBES = City("thebes", 25.7180, 32.6290, first=-2599, base=75.0)

# South-east of the walled palaces of Chan Chan, so that they, the Huaca Esmeralda and the oval of old Trujillo lie on the finer ground in
# the middle, and Huanchaco, La Esperanza, the Huacas del Sol y de la Luna and, near the edge, the port of Salaverry on the rest. The plain
# rises from the sea to about 60 m, and Cerro Blanco, Cerro Cabras and Cerro Campana stand out of it. The story begins with the
# fishers of Huanchaco.
CHAN_CHAN = City("chan_chan", -8.1220, -79.0600, first=-1499)

# Between El Castillo and Old Chichen, so that every group of the ruins with its sacbes and cenotes lies on the finer ground in the middle, with
# Pisté beside it and the cave of Balankanche and the villages of the plain on the rest. Its story begins with the first farmers of the plain.
# The land lies some 25 m up.
CHICHEN_ITZA = City("chichen_itza", 20.6800, -88.5690, first=-499)

# A kilometre south of the great theatre, so that the Greek and Roman city, the harbour, the Artemision and the hill of Ayasuluk with Selçuk
# lie on the finer ground in the middle, and the delta of the Cayster and the beach of Pamucak in the west, Kuşadası in the south-west,
# Şirince in the east, the aqueduct bridges and the mausoleum of Belevi in the north-east on the rest. The plain lies 0 to 10 m above the
# sea and the hills around it rise to some 600 m. The story begins with the village of Çukuriçi Höyük.
EPHESUS = City("ephesus", 37.9340, 27.3380, first=-6699)

# East of the ruins, so that the whole Maya town on its shelf at the foot of the mountains lies on the finer ground in the middle, and
# Santo Domingo de Palenque, the airport and the station of the Tren Maya, the plain towards the Usumacinta and the first ranges of the Sierra
# on the rest. The plain lies about 40 m up, the plazas some 145 m, and the ridges behind them rise beyond 700 m.
PALENQUE = City("palenque", 17.4890, -92.0350, first=-225, base=180.0)

# North of the caliphs' palace, so that the Great Mosque with its spiral minaret, the shrine and today's town 6 to 7 km to the south and the
# mosque of Abu Dulaf 11 km to the north both lie on its ground, with the palace of al-'Ashiq across the Tigris and the racecourses in the
# east. The palace city of al-Ja'fari in the north and Balkuwara and the octagon of al-Qadisiyya in the south lie beyond it, since the ruins
# are 40 km long. The river runs about 60 m up and the plain lies 65 to 80 m up.
SAMARRA = City("samarra", 34.2640, 43.8550, first=-5499, base=65.0)

# South-east of the walls of Old Bagan, so that the walled city, Myinkaba, New Bagan, Pwasaw and Minnanthu lie on the finer ground or just
# beside it, and Nyaung-U, the Shwezigon and the caves of the Kyaukgu in the north-east, the hills of Tuyin and Tantkyi, Thiripyitsaya and
# the river's sandbanks on the rest. The river lies 50 m up, the plain 70 to 110 m and the hills up to 410 m.
BAGAN = City("bagan", 21.1650, 94.8700, first=650, base=60.0)

# Between Kuyunjik and the old city of Mosul, on the flats of the Tigris, so that the whole wall of Nineveh and most of the old city lie on the
# finer ground in the middle, and Tell Arpachiyah 6 km to the east, the university, the airport and all of today's Mosul on the rest. Its
# story begins with the first village on Kuyunjik about 6000 BCE. The river runs about 215 m up, and the hills around rise to some 400 m.
NINEVEH = City("nineveh", 36.3550, 43.1500, first=-5999, low=100.0, base=230.0)

# On the mainland between the theatre and the Grotticelle, so that Ortygia with the Castello Maniace, the theatre, Achradina and the Olympieion
# lie on the finer ground in the middle, and the castle of Euryalus and the walls of Dionysius on Epipolae, Plemmyrion, Thapsos 9 km to the
# north, Priolo with its refineries and Cassibile 13 km to the south on the rest. The plateau of Epipolae rises to about 150 m and the
# Climiti hills in the north-west to some 400 m. Its story begins with the villages of the first farmers.
SYRACUSE = City("syracuse", 37.0790, 15.2660, first=-5499)

# Between the ancient town and New Corinth, so that ancient Corinth, Acrocorinth, the harbour of Lechaion and most of today's town lie on the
# finer ground in the middle, and the Isthmus with its canal, Isthmia, Kenchreai, Loutraki and Cleonae on the rest. Its story begins with
# the first farmers. Acrocorinth rises to 575 m and the hills of Gerania to almost 1,070 m inside the square.
CORINTH = City("corinth", 37.9130, 22.8980, first=-6499)

# In the plain of Argos, so that Mycenae in the north and Nafplio with Palamidi 19 km south of it both lie on the ground, with Argos,
# Tiryns, Midea and Lerna. The finer ground lies in the north, under Mycenae and the Heraion of Argos.
MYCENAE = City("mycenae", 37.6500, 22.7600, first=-5999, fine=(300.0, 7200.0))

# Between the palace on the hill of Kephala and Candia's walls, so that the palace and its town lie on the finer ground in the middle, and
# Heraklion with its harbour, Poros-Katsambas and Amnisos on the coast, Mount Juktas (811 m), Archanes and Anemospilia on the rest. It all
# lies east of 25.0 E, where the stored tile of heights begins. The story begins with the farmers of about 7000 BCE.
KNOSSOS = City("knossos", 35.3100, 25.1550, first=-6999)

# At the mouth of the Miami River, so that the whole bay with Miami Beach and Key Biscayne to Cape Florida, Coral Gables, Hialeah's
# race track and the airport lie on its ground, and downtown, Overtown, Brickell and the islands of the causeways on the finer
# ground in the middle. Its story begins with the village of the Tequesta. No ground is higher than about 7 m.
MIAMI = City("miami", 25.7750, -80.1950, first=-499)

# Between Sultan Kala and Gyaur Kala, so that both, Erk Kala and most of Abdullah Khan Kala lie on the finer ground in the middle, and Bayramaly, the
# canals, the villages and the edge of the sands on the rest. The Bronze Age town of Gonur, further north, is beyond it. The plain lies about
# 230 m up. The story begins with Cyrus.
MERV = City("merv", 37.6600, 62.1800, first=-539, low=100.0, base=230.0)

# Between the two temple quarters, so that Eanna, the Anu district, the whole city wall and today's village of al-Warka lie on the finer ground
# in the middle, and the plain on every side, with the small tells, the old beds of the Euphrates and al-Khidhr on today's river in the south, on
# the rest. The plain lies about 5 to 10 m above the sea and the mounds of Uruk rise to some 25 m. The story begins with the villages of the
# Ubaid time.
URUK = City("uruk", 31.3150, 45.6380, first=-4999)

# South-east of the ruins, so that all of Uxmal with its wall lies on the finer ground in the middle, and the causeway of 18 km by Nohpat to
# Kabah and its arch, and Santa Elena beyond the hills, on the rest. Muna, 14 km to the north, lies beyond it. The plain at the foot of the
# Puuc hills lies some 40 m up and the hills reach about 180 m. Its story begins with the first villages.
UXMAL = City("uxmal", 20.3450, -89.7530, first=-499, base=50.0)

# By the Piazza del Campo, so that the whole walled city on its three ridges lies on the finer ground, and Monteriggioni 12 km to the
# north-west, the field of Montaperti in the east, the charterhouse of Pontignano, Belcaro and the clay hills of the Crete on the rest.
# The city lies about 320 m up, the Arbia in the south-east at 160 and the Montagnola in the west above 600.
SIENA = City("siena", 43.3180, 11.3310, first=-899, base=300.0)

# Over the city between the Orontes and Mount Silpius, so that the island of the palace, the great street, the whole ring of Justinian's
# wall with the citadel and today's middle lie on the finer ground, and Daphne 8 km to the south, the gorge of the Orontes, the bank of the
# drained Lake of Antioch in the north-east and the Amanus in the north-west on the rest. Its story begins with Antigonia, the town
# before it. The plain lies about 85 m up, Silpius rises to some 500 m and the Amanus to 1,650 m.
ANTIOCH = City("antioch", 36.2000, 36.1580, first=-306, low=0.0, base=90.0, step=0.026)

# In the fields south-west of Mit Rahina, so that the pyramids of Zawyet el-Aryan, Abu Gorab and Abusir in the north, Saqqara, Dahshur and Mazghuna
# in the south, and Helwan across the Nile all lie on the ground. The finer ground lies north of the middle, under the ruins of Memphis, North
# Saqqara and Abusir. Giza lies just north of it, on Cairo's ground. The fields lie some 20 m up, the desert plateau 40 to 60 m.
MEMPHIS = City("memphis", 29.8350, 31.2250, first=-3099, base=20.0, fine=(680.0, 3890.0))

# Between the Arg of Karim Khan and the tomb of Hafez, so that the old town, the Zand quarter, the Quran Gate, Eram and the tomb of Hafez lie on
# the finer ground in the middle, and the tomb of Saadi 4 km to the east, Qasr-e Abu Nasr 8 km to the east, the airport and the towers and suburbs
# of today on the rest. The Maharlu lake lies just beyond it. The plain lies about 1,500 m up and the hills around it rise beyond 2,000 m.
SHIRAZ = City("shiraz", 29.6150, 52.5430, first=-509, low=1400.0, base=1510.0)

# Between the mound of the Apadana and the Shaur, so that the four mounds of Susa, the palace of Artaxerxes II, the tomb of Daniel and most of
# today's Shush lie on the finer ground in the middle, and the Karkheh in the west and the plain towards the Dez on the rest. Its story begins
# with the founding of the town about 4200 BCE. The plain lies some 70 to 90 m up, and the Acropolis stands about 35 m over it.
SUSA = City("susa", 32.1890, 48.2500, first=-4199, base=75.0)

# Three kilometres east of the old town, because the stored tile of heights begins at 35.0 E. The finer ground lies in the west, under
# the old town, Tell er-Rumeideh and Mamre. Halhul in the north, Kiryat Arba, Bani Na'im on the edge of the desert in the east and Yatta
# in the south lie on the rest. The hills rise to 1,020 m and fall to some 500 m in the east. Its story begins in the Early Bronze Age.
HEBRON = City("hebron", 31.5250, 35.1400, first=-3299, low=200.0, base=920.0, fine=(-2700.0, 700.0))

# Between Monte Albán on its hill and the old middle of Oaxaca, so that both lie on the finer ground around `fine`, and Atzompa in the north-west,
# Cuilapan and Zaachila in the south, the airport and the great tree of El Tule in the east on the rest. San José Mogote, 15 km to the north, and
# Mitla, 40 km to the east, lie beyond it. The floor of the valley lies about 1,550 m up, the main plaza some 1,940 m, and the mountains in the
# north-east rise beyond 2,700 m. Its story begins with the farmers' villages.
MONTE_ALBAN = City("monte_alban", 17.0450, -96.7400, first=-1399, low=1400.0, base=1600.0, step=0.03, fine=(-900.0, 800.0))

# Between the old city and the new, so that the walled city, the temples of the hills and the dam of Saritphong in the west, and today's town on
# the Yom, 12 km to the east, all lie on its ground. The finer ground lies around the old city and its hills, 5.8 km west of the middle. The plain lies 45 to
# 80 m up. The story begins with the Khmer shrines.
SUKHOTHAI = City("sukhothai", 17.0150, 99.7550, first=1100, base=60.0, fine=(-5800.0, 300.0))

# On the Rhine beside the old Roman harbour, so that the whole medieval city inside its wall of 1180, the Neustadt, Deutz and the forts of the
# inner ring lie on the finer ground in the middle, and Mülheim, the outer forts, Leverkusen's works and the palaces of Brühl on the rest. The low terrace lies some 45 to 55 m up. The story begins with the first farmers of Lindenthal.
COLOGNE = City("cologne", 50.9370, 6.9570, first=-5299, base=50.0)

# West of Delphi over the gorge of the Pleistos, so that the sanctuary, Marmaria, Kastri and today's village lie on the finer ground
# around them, and the Corycian cave, Arachova, Krisa, the plain of olives, Amfissa, Itea, Kirrha on the gulf and Galaxidi on the
# rest. The sanctuary lies 500 to 650 m up, and Mount Parnassus rises above 2,000 m inside the square, so the heights take steps of
# 4 cm. The story begins with the people of the late Stone Age who used that cave.
DELPHI = City("delphi", 38.4600, 22.4700, first=-3999, base=500.0, step=0.04, fine=(2500.0, 2400.0))

# On the shore between the old island and Burj el-Shemali, so that the island, Alexander's mole, al-Bass with its tombs and hippodrome, Tell
# el-Mashuq and the camps of Rashidieh, El Buss and Burj el-Shemali lie on the finer ground in the middle, and the mouth of the Litani in the
# north, Ras al-Ain with its springs, Hiram's Tomb, Qana in the south-east and the cape of al-Bayada in the south on the rest. All the west is
# sea. The hills rise to some 400 m. Its story begins with the first town on the island, about 2750 BCE by the word of its priests.
TYRE = City("tyre", 33.2600, 35.2150, first=-2749)

# Between the castle and the Central Station, so that the Roman and medieval city, its canals and the Spanish walls lie on the
# finer ground in the middle, and Monza's cathedral 13 km to the north-east, the abbeys of Chiaravalle and Viboldone in the south, San Siro and
# the fair at Rho in the west on the rest. The plain falls from about 170 m in the north to 95 m in the south.
MILAN = City("milan", 45.4700, 9.1850, first=-589, low=60.0, base=120.0)

# On the hill of Castelletto above the old port, so that the harbour, the old town and the New Walls lie on the finer ground, and Sestri
# Ponente with the airport and the port of Pra' in the west, the valley of the Polcevera to Pontedecimo, the forts on the ridges up to 670 m,
# Staglieno in the valley of the Bisagno, Quarto and Nervi in the east on the rest. Half of the square is the sea.
GENOA = City("genoa", 44.4180, 8.9230, first=-799)

# On the plain half way between the royal city by the Nile and the pyramids on the edge of the hills, so that both lie on the finer ground in the
# middle, and Hamadab, Kabushiya and the mouth of the Wadi el-Hawad in the south and the villages on both banks on the rest. The plain lies some
# 355 m up, the hills behind the pyramids 400 to 500 m. The story begins with the first round huts, in the 10th century BCE.
MEROE = City("meroe", 16.9380, 33.7300, first=-949, low=200.0, base=355.0)

# Caral on its terrace above the Supe, with Chupacigarro, Miraya, Lurihuasi, Pueblo Nuevo, Cerro Colorado and Allpacoto on the finer ground,
# which lies north-west of the middle for them, and Era de Pando in the west and Peñico up the valley in the south-east on the rest. Áspero on
# the coast is outside. The hills around the valley rise to 1,720 m from a plain near the sea, so the heights take a coarser step.
CARAL = City("caral", -10.8930, -77.5200, first=-3099, base=350.0, step=0.03, fine=(-900.0, 600.0))
# At the western foot of the city hill, so that the acropolis, the Roman lower city, the Asklepieion and the burial mounds lie on the finer
# ground, and the plain of the Bakırçay, the ancient Kaikos, the hills of the Kozak plateau and the villages around on the rest.
PERGAMON = City("pergamon", 39.1250, 27.1790, first=-699)

# North of the great church, so that the stelae, the palaces of the west, Beta Giyorgis with its early settlement and today's town lie on the finer
# ground in the middle, and the quarries of Gobedra, the university, the reservoir of Mai Nigus in the west and the airport in the east on the rest.
# The town lies about 2,130 m up, the valleys in the north fall below 1,700 m and the hills rise above 2,400 m. The story begins with the
# farmers of Kidane Mehret in the 8th century BCE.
AKSUM = City("aksum", 14.1300, 38.7200, first=-720, low=1450.0, base=2130.0)

# South-west of Hampi, so that the Virupaksha and Vitthala temples, the Royal Centre, Kamalapura and Anegundi lie on the finer ground,
# around `fine`, and Hospet, the lake and dam of the Tungabhadra 12 km to the west, Krishnadevaraya's tank between the Sandur hills and
# the canals down the river on the rest. The river lies about 440 m up and the hills reach 1,000 m. Its story begins with the people who
# lived among the boulders in the late Stone Age.
VIJAYANAGARA = City("vijayanagara", 15.3100, 76.4400, first=-1499, low=300.0, base=460.0, fine=(3200.0, 1900.0))

# South of the bridge between the Detinets and the Trade Side, so that the town inside its rampart, Rurikovo Gorodishche, the monasteries of
# Yuriev and Antoniev and Peryn's hill lie on the finer ground in the middle, and the Volkhov down to Khutyn in the north and the mouth of
# the river in Lake Ilmen on the rest. The river runs about 18 m up and the hills around reach no more than 40 m.
NOVGOROD = City("novgorod", 58.5140, 31.2800, first=750, low=-10.0, base=20.0)

# On the old town, so that it and Theoderic's mausoleum lie on the finer ground, and Classe with its port and pinewood in the south, the ship
# canal, Marina di Ravenna and the sea in the east, the pinewood of San Vitale and the lagoons of the north-east on the rest. The ground lies
# a metre or two above the sea, and in the drained lagoons below it.
RAVENNA = City("ravenna", 44.4170, 12.2100, first=-479)
# On the Avenida de la Constitución, north of the cathedral, so that the old town, Triana, La Cartuja and the park of María Luisa lie on the
# finer ground in the middle, and Italica 8 km to the north-west, the Copper Age town of Valencina and El Carambolo on the edge of the
# Aljarafe, the old bends of the Guadalquivir, the airport and Dos Hermanas on the rest. The plain lies 3 to 15 m above the sea and the
# plateau of the Aljarafe rises to some 150 m. Its story begins with Valencina.
SEVILLE = City("seville", 37.3860, -5.9920, first=-2699)

# On the harbour's north shore in Kowloon, so that both sides of the harbour from the Peak to the Walled City and Shek Kip Mei lie on the finer ground,
# and Aberdeen, Stanley, Lei Yue Mun, Kwun Tong, Sai Kung's first hills, Sha Tin with the head of Tolo Harbour, Tsuen Wan, Kwai Chung's port and
# Tsing Yi on the rest. Chek Lap Kok, Tai Po and Tuen Mun are outside. The story begins under the Tang.
HONG_KONG = City("hong_kong", 22.3050, 114.1720, first=700)
# On the Huangpu before the Bund, so that the old county town inside its round wall, the foreign settlements, Zhabei, Hongkou and Lujiazui
# lie on the finer ground in the middle, and Longhua, Xujiahui, Zhenru, Jiangwan with the civic centre of 1933, Yangshupu, the ground of the
# Expo, Hongqiao's old airport and the villages of Pudong on the rest. The plain lies some 3 to 5 m up. The story begins with Longhua's pagoda.
SHANGHAI = City("shanghai", 31.2330, 121.4850, first=950)

# On Russian Hill's western foot, so that Yerba Buena Cove with the towers of today, Chinatown, Mission Dolores and the Presidio lie on the
# finer ground in the middle, and the Golden Gate with its bridge, Alcatraz, Angel Island, the Marin Headlands and Sausalito, Ocean
# Beach, Hunters Point, San Bruno Mountain, Treasure Island, the port of Oakland and the shellmound of Emeryville 12 km to the east on
# the rest. The hills of the city rise to 283 m, and San Bruno Mountain to 400. Its story begins with the shellmounds of the Ohlone and those before them.
SAN_FRANCISCO = City("san_francisco", 37.7900, -122.4200, first=-2999)

# By the Plaça de Catalunya, so that the old town, the Eixample, Montjuïc and the port lie on the finer ground, and the ridge of
# Collserola, the airport in the delta of the Llobregat, Sant Cugat and Badalona on the rest. A third of the square is the sea.
BARCELONA = City("barcelona", 41.3850, 2.1700, first=-299)

# In the fields by the Nile north of the central city, so that the whole bay of Akhetaten with the king's tomb in its wadi, Mallawi and
# Hermopolis, where the temples' stones went, all lie on the ground. The finer ground lies south-east of the middle, under the city itself from
# the North Palace to Kom el-Nana. The bay lies 45 to 90 m up and the desert plateau behind its cliffs about 200 m.
AMARNA = City("amarna", 27.6840, 30.8800, first=-1999, base=50.0, fine=(1900.0, -4000.0))

# On the market of Trier's old town, so that the whole Roman town inside its wall, Saint Matthias, the Petrisberg and the west bank lie on the
# finer ground in the middle, and Pfalzel, Ehrang and the harbour down the Mosel, Igel with its column, Konz on the mouth of the Saar, and the
# corner of Luxembourg on the rest. The river lies some 125 m up and the hills beside it reach 400 m. The story begins with the farms of the Treveri.
TRIER = City("trier", 49.7550, 6.6420, first=-99, base=130.0)

# The Altis, so that the sanctuary, the hippodrome, the hill of Kronos and today's village lie on the finer ground, and the valley of the
# Alpheios with Pisa, Miraka, Krestena and Skillous on the rest. The valley floor lies 25 to 40 m up and the hills reach 800 m.
OLYMPIA = City("olympia", 37.6400, 21.6280, first=-2999)

# Between the walled city and Kalamaria, so that the port, the old town up to the Heptapyrgion, Toumba and the cape of Karabournaki lie on the finer
# ground in the middle, and Oraiokastro, the hill forts, Pylaia, Panorama, the fields toward the Axios in the west and the airport at Mikra, 11 km to the
# south, on the rest. The story begins with the village on the mound of Toumba.
THESSALONIKI = City("thessaloniki", 40.6200, 22.9480, first=-1299)

# On the Ouse just below the Guildhall, so that the fortress, the colonia over the river, the walls, the castles, the Rowntree works in the
# north and Terry's in the south lie on the finer ground in the middle, and Fulford, Heslington, Marston Moor 12 km to the west and Stamford
# Bridge 11 km to the east on the rest. The rivers lie at about 5 m, the city on a low ridge of a moraine at 10 to 20 m, and the edge of
# the Wolds in the east rises to about 50 m.
YORK = City("york", 53.9590, -1.0830, base=12.0)

# Between Shitennō-ji and Dōtonbori, so that the castle, Naniwa's palaces and the merchants' city lie on the finer ground around `fine`, and
# the tombs of Mozu 10 to 12 km to the south, the harbour islands as far as Yumeshima in the west, the new channels of the Yodo and the Yamato and
# the plain of Kawachi, once a bay, on the rest. The exhibition ground of 1970 in Suita, 17 km north, does not fit with the tombs. Its story
# begins when the sea reached the foot of Mount Ikoma.
OSAKA = City("osaka", 34.6550, 135.5000, first=-3999, fine=(900.0, 2800.0))

# South-east of Fourvière on the Saône, so that the Roman hill, the sanctuary on the Croix-Rousse, the Presqu'île down to the confluence of
# today, Vaise and the Part-Dieu lie on the finer ground in the middle, and Villeurbanne, Vénissieux, the quarries of the Monts d'Or and the
# aqueducts at Chaponost and Beaunant on the rest. The rivers run about 162 m up and the hills reach 600 m. The story begins with the
# traders of Vaise in the 6th century BCE.
LYON = City("lyon", 45.7580, 4.8320, first=-549, low=100.0, base=170.0)

# On the ground just north of the Great Plaza, so that the acropolises, the great reservoir 2 km to the north and the swamp's edge lie on the finer
# ground, and the seasonal stream around the city, the swamp El Laberinto and the first kilometres of the causeways on the rest. The
# swamp lies some 210 m up and the plaza about 240 m. The story begins with the first houses of about 550 BCE.
CALAKMUL = City("calakmul", 18.1070, -89.8090, first=-549, low=100.0, base=240.0)

# A little north-west of Carfax, so that the whole old town, the castle, Osney, Jericho, North Oxford and the meadows of both rivers lie on the
# finer ground in the middle, and Cowley, Headington, Cutteslowe, Iffley, Wytham, Abingdon, Woodstock and Blenheim on the rest. The rivers'
# meadows lie 55 to 58 m up, the gravel under the town 60 to 65, and the hills around reach 165. The story begins with the ford.
OXFORD = City("oxford", 51.7560, -1.2680, first=700, base=60.0)

# On the water of the Vieux-Port, so that the Greek town, Saint-Victor, the hill of the Garde, the Canebière and La Joliette lie on the
# finer ground in the middle, and If, Frioul, L'Estaque, Mazargues, the Unité d'habitation and the first calanques on the rest. The
# airport at Marignane and Aubagne lie beyond. The story begins with the Greeks, about 600 BCE.
MARSEILLE = City("marseille", 43.2950, 5.3760, first=-599)

# Every city above, in the order they are written. derive.py, the importers and the tests take them from here, so a new
# city needs only its line above.
# In the old city between Beijing Road and the Six Banyan pagoda, so that the walls, the king's tomb, Yuexiu Hill, Shamian and
# the Thirteen Factories lie on the finer ground, and the Pearl River with Honam, Huangpu's pagoda at Pazhou, Tianhe's
# towers, Fangcun and Baiyun Hill on the rest. The story begins shortly before the Qin founded Panyu in 214 BCE.
GUANGZHOU = City("guangzhou", 23.1230, 113.2680, first=-249)

# Between the spring at the foot of Tell es-Sultan and the modern town, deep below the sea. The stored heights begin under the Dead Sea's
# shore and reach the hills of the desert of Judea, 820 metres up.
JERICHO = City("jericho", 31.8620, 35.4480, first=-9999, low=-450.0, base=-250.0)

# North-west of the old town, so that it, Lokrum's north, Gruž, Lapad and Srđ lie on the finer ground, and the Ombla up to its spring, Cavtat
# and the islets of the first quarantine on the rest. The story begins when Epidaurum was still the town of this coast.
DUBROVNIK = City("dubrovnik", 42.6460, 18.1000, first=300)
# Between the ruins of Volubilis and Moulay Idriss Zerhoun on its two hills 3 km to the south-east, nearer to the ruins, so that both lie on
# the finer ground, and the Zerhoun mountains with their villages in the north and east, and the plain with the sites of the Roman camps
# towards Meknes in the south on the rest. The town lies some 370 to 420 m up, the plain below at 250 to 350 and the mountain reaches 1,100 m.
# The story begins with the first town of the 3rd century BCE.
VOLUBILIS = City("volubilis", 34.0700, -5.5480, first=-299, low=0.0, base=390.0)

# North-west of the ruins, so that El Tajín with its two streams lies on the finer ground, and Papantla 7 km to the east and the oil town of
# Poza Rica 12 km to the north-west on the rest. The low hills between the rivers reach about 300 m.
EL_TAJIN = City("el_tajin", 20.4540, -97.3860, first=-99, base=120.0)

# In the fields south of the town, so that the acropolis, the sanctuaries by the Eurotas, the Menelaion, today's town and Amyclae's hill lie on the
# finer ground, and Mystras 5 kilometres to the west, the gorges and forests of Taygetos up to its summit of 2,405 m, the palace of Ayios Vasileios in
# the south and Sellasia in the north on the rest. The mountains need a step of 4 cm. The story begins with the lords of the Menelaion.
SPARTA = City("sparta", 37.0660, 22.4300, first=-1999, low=50.0, base=200.0, step=0.04, fine=(400.0, -400.0))

# In the new town north-east of the old one, so that the mouth of the Daugava with its forts, Mežaparks and Ķīšezers in the
# north, the airport in the west and Rumbula in the south-east lie on its ground. It begins with the villages of the
# Livs by the Ridzene.
RIGA = City("riga", 56.9550, 24.1100, first=900)

# In the fields between the ruins and the Nile, so that el-Balyana on the river, Bardis and the villages of the valley lie on the ground together with the
# whole of Abydos. The finer ground lies south-west of the middle, under the ruins from the town of Osiris to the cliffs behind the pyramid of Ahmose
# and the royal tombs of Umm el-Qa'ab. The fields lie 66 m up, the low desert 70 to 120 and the plateau about 350. The story begins with the first graves about 4000 BCE.
ABYDOS = City("abydos", 26.2050, 31.9450, first=-3999, base=70.0, fine=(-2500.0, -2450.0))

CITIES: tuple[City, ...] = tuple(value for value in list(globals().values()) if isinstance(value, City))

# Half the side of the ground, and of the finer ground in the middle, or around the city's `fine`, in metres.
HALF, INNER = 13_000.0, 3_200.0
# A year that never comes, for what still stands. It fits the 16 bits the map stores.
NOW = 9_999

_visited: list[City] = []


@contextmanager
def visit(city: City) -> Iterator[City]:
    """Everything in this package speaks of one city at a time: the one being visited."""
    _visited.append(city)
    try:
        yield city
    finally:
        _visited.pop()


def here() -> City:
    if not _visited:
        raise RuntimeError("no city: use `with place.visit(...)`")
    return _visited[-1]


def to_plane(lon, lat) -> tuple[np.ndarray, np.ndarray]:
    """Metres on the plane that touches the Earth at the city's middle, as the map's globe sees them."""
    phi, at = np.radians(lat), np.radians(here().lat)
    away = np.radians(np.subtract(lon, here().lon))
    return (RADIUS * np.cos(phi) * np.sin(away),
            RADIUS * (np.sin(phi) * np.cos(at) - np.cos(phi) * np.sin(at) * np.cos(away)))


def to_globe(x, y) -> tuple[np.ndarray, np.ndarray]:
    """Longitude and latitude of a place on the plane."""
    x, y = np.asarray(x, float) / RADIUS, np.asarray(y, float) / RADIUS
    up, at = np.sqrt(1 - x * x - y * y), np.radians(here().lat)
    return (here().lon + np.degrees(np.arctan2(x, up * np.cos(at) - y * np.sin(at))),
            np.degrees(np.arcsin(y * np.cos(at) + up * np.sin(at))))


def plane(shape: BaseGeometry) -> BaseGeometry:
    return shapely.transform(shape, lambda c: np.column_stack(to_plane(c[:, 0], c[:, 1])))


def spot(at: list[float]) -> tuple[float, float]:
    """A hand-written [latitude, longitude] in metres."""
    x, y = to_plane(at[1], at[0])
    return float(x), float(y)


def area(points: list[list[float]]) -> BaseGeometry:
    return shapely.make_valid(shapely.Polygon([spot(p) for p in points]))


def line(points: list[list[float]]) -> BaseGeometry:
    return shapely.LineString([spot(p) for p in points])


def along(x: float, y: float, bearing: float, length: float) -> BaseGeometry:
    """A straight line around a middle, in a compass direction."""
    a = np.radians(bearing)
    dx, dy = np.sin(a) * length / 2, np.cos(a) * length / 2
    return shapely.LineString([(x - dx, y - dy), (x + dx, y + dy)])


def year(value: int | str) -> int:
    """A hand-written year: 79, "509 BCE" or "now"."""
    if isinstance(value, int):
        return value
    return NOW if value == "now" else parse_year(value)


def content(name: str):
    return yaml.safe_load((here().content / f"{name}.yaml").read_text())


def polygons(shape: BaseGeometry) -> list[shapely.Polygon]:
    """The areas of any shape, without empty ones and lines."""
    return [p for p in shapely.get_parts(shapely.make_valid(shape), return_index=False).tolist()
            for p in (shapely.get_parts(p).tolist()) if p.geom_type == "Polygon" and not p.is_empty]


def rectangle(x: float, y: float, width: float, depth: float, turn: float) -> shapely.Polygon:
    """`width` across the front and `depth` behind it, where the front faces the compass direction `turn`."""
    a = np.radians(turn)
    front, right = np.array([np.sin(a), np.cos(a)]), np.array([np.cos(a), -np.sin(a)])
    return shapely.Polygon([np.array([x, y]) + sx * right * width / 2 + sy * front * depth / 2
                            for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
