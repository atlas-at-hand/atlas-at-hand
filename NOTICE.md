# Notice

Atlas at hand
Copyright (C) 2026 Mats Larsson and contributors

This repository holds three kinds of material, each under its own terms.

## Code: GPL-3.0 or later, with additional terms

The code is free software: you can redistribute it and/or modify it under the
terms of the GNU General Public License as published by the Free Software
Foundation, either version 3 of the License, or (at your option) any later
version, with the additional terms below. It is distributed in the hope that
it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty
of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See `LICENSE` for the
GNU General Public License.

### Additional terms (GPL version 3, section 7)

These terms apply to the code Mats Larsson and the project's contributors
added to this work. They do not apply to the material of others it includes,
which keeps its own licences.

1. **Attribution (section 7(b)).** Anyone who conveys this work, or a work
   based on it or on any part of it, including by publishing it as a website
   or an app, must keep this author attribution:

   > Based on Atlas at hand by Mats Larsson,
   > https://github.com/atlas-at-hand/atlas-at-hand

   It must be shown where the work's users see it without opening its source,
   such as a footer, a credits screen or an About page, as part of the
   Appropriate Legal Notices the work displays (section 0), and it must keep
   the link. A printed or exported map, image or video made from the work
   carries it in its caption or credits.

2. **Changed versions (section 7(c)).** A changed version must say, next to
   the attribution, that it has been changed, and must not present itself as
   the original Atlas at hand or as made or endorsed by Mats Larsson.

Under section 7, these terms go with every copy and every work based on this
one; they may not be removed.

## Content written for the atlas: CC BY-SA 4.0

Text, labels, notes, hand-made records and the derived data products made for
the atlas are licensed under the Creative Commons Attribution-ShareAlike 4.0
International licence, https://creativecommons.org/licenses/by-sa/4.0/, where
the sources they are made from allow it. Credit them as "Atlas at hand by Mats
Larsson", with a link to the repository, and say if you changed them.

## World at War: `world-at-war/`

That folder is the project World at War by Mats Larsson and contributors, with
its own `LICENSE` and `NOTICE.md`: GPL-3.0 or later, with the attribution "Based
on World at War by Mats Larsson, https://github.com/atlas-at-hand/world-at-war".
Those terms go with the folder and with everything built from it.

The content Mats Larsson wrote there is also available under CC BY-SA 4.0, where
its sources allow it. Its borders (`world-at-war/content/borders/`) are drafted
from historical-basemaps and stay under GPL-3.0.

## Other people's data

Data from other providers keeps its provider's terms, and a product derived
from it follows them. `sources/` holds one record per source with its licence,
its required citation and what may be redistributed. A source whose record
shows no permission is not published, and neither is anything derived from it.

The green Sahara of the landscape (`landscape/` in a release) is derived from
NAMPHORA 0.3 (Solano et al. 2026, doi:10.5281/zenodo.18977151, CC BY 4.0) and
BIOME 6000 (Harrison 2017, doi:10.17864/1947.99, CC BY 4.0), both changed.

The terrain, coasts, ice and ice thickness of the past (`ice-7g_na-vm7-1deg/`
in a release) are derived from ICE-7G_NA (VM7) by W. R. Peltier, University of
Toronto, published on Borealis (doi:10.5683/SP2/ZCDLY1) under CC0 1.0. As the
files ask, the atlas cites Roy and Peltier (2015, 2017, 2018); `sources/` has
the full references. The modern terrain under them comes from the GEBCO_2026
Grid (GEBCO Compilation Group 2026).

The edges of the ice sheets of the northern hemisphere in the same products,
from 25,000 to 500 years ago, are taken from three mapped reconstructions, all
changed: the atlas rasterized their polygons, moved the margins evenly between
their ages and kept ICE-7G_NA's surface and thickness. They are NADI-1: Dalton,
A. S. et al. (2023), "Deglacial history of the North American Ice Sheet
Complex: a summary of new and existing reconstructions", Quaternary Science
Reviews 321, 108345, with the
data at doi:10.5281/zenodo.8161764 under CC BY 4.0; DATED-1: Hughes, A. L. C. et
al. (2016), "The last Eurasian ice sheets - a chronological database and
time-slice reconstruction, DATED-1", Boreas 45, 1-45, with the data (Hughes,
A. L. C. et al. 2015) at doi:10.1594/PANGAEA.848117 under CC BY 3.0,
https://creativecommons.org/licenses/by/3.0/; and PaleoGrIS 1.0: Leger, T. P. M.
et al. (2024), "A Greenland-wide empirical reconstruction of paleo ice sheet
retreat informed by ice extent markers: PaleoGrIS version 1.0", Climate of the
Past 20, 701-755, with the data at doi:10.17632/nh57cz4gys.1 under CC BY 4.0,
https://creativecommons.org/licenses/by/4.0/.

The alternative ice sheets, coasts and terrain (`paleomist-1.0/` in a release)
are derived from PaleoMIST 1.0: Gowan, E. J. et al. (2021), "A new global ice
sheet reconstruction for the past 80 000 years", Nature Communications 12,
1199, with the data at doi:10.1594/PANGAEA.905800, licensed under CC BY 4.0,
https://creativecommons.org/licenses/by/4.0/. The atlas changed them: it
regridded them, added their change in height to GEBCO's terrain of today, and
counts ice too thin to rest on the sea floor as floating.

The sea-level records of GAPSLIP (`gapslip-2.1/` and
`observations/gapslip-2.1.rsl.json` in a release) are adapted from GAPSLIP V2.1,
the Global Archive of Paleo Sea Level Indicators and Proxies, by Evan J. Gowan,
doi:10.5281/zenodo.10121689. Its author asks that users cite Gowan, E. J.
(2023), GEUS Bulletin 53, 8355, doi:10.34194/geusb.v53.8355; Gowan, E. J. et
al. (2022), Nature Communications, doi:10.1038/s41467-022-33954-x; and Gowan,
E. J. et al. (2021), Nature Communications 12, 1199,
doi:10.1038/s41467-021-21469-w. They are available under CC BY-SA 4.0,
https://creativecommons.org/licenses/by-sa/4.0/. The atlas changed them: it
keeps only local records as old as the reconstructions reach, drops the global proxy
estimates and the records of Baranskaya et al. 2018 and Mann et al. 2019, which
were deposited under a non-commercial licence, assumes 1950 as present for ages
not from radiocarbon, and adds the sea level that each reconstruction gives at
each record, with the difference. No terms are added to the licence.

The roads of northern Europe (`viabundus-2.1/` in a release) are adapted from
Holterman, B., Dengg, M. C., Andersen, K. H. et al. (2026), "Viabundus map of
premodern European transport and mobility", version 2.1,
doi:10.5281/zenodo.25012263, https://www.viabundus.eu, licensed CC BY 4.0
(https://creativecommons.org/licenses/by/4.0/). The atlas simplifies the lines,
leaves out waterways and ferries, and estimates when roads without dates were in
use, from the first mention of the places they join and with today's roads of
GRIP4 as below.

The roads of today (`grip4-2018/` in a release), and the estimated old ways along
their lines (`old-ways/`), are the highways, primary and
secondary roads of GRIP4 (Meijer, J. R., Huijbregts, M. A. J., Schotten, C. G. J.
and Schipper, A. M. (2018), "Global patterns of current and future road
infrastructure", Environmental Research Letters 13, 064006,
doi:10.5281/zenodo.6420961), licensed CC BY 4.0
(https://creativecommons.org/licenses/by/4.0/). They contain data from
OpenStreetMap, © OpenStreetMap contributors, which stay under the ODbL 1.0
(https://opendatacommons.org/licenses/odbl/1-0/). The atlas leaves out the
smaller roads, joins and simplifies the lines and gives each a year in which it
was built. That year is an estimate for most of them. It comes from the dated
roads of OpenHistoricalMap (CC0, and ODbL for the many pieces copied from
OpenStreetMap, © OpenStreetMap contributors,
https://www.openhistoricalmap.org/copyright),
the older roads named here, the fields and towns of HYDE 3.3 and
`content/roads/built.yaml`.

The trade routes (`trade-routes/`) and the peoples before 3000 BCE
(`early-peoples/`) are the project's own, CC BY-SA 4.0, and name their sources
one by one. The ways of the routes are found on GEBCO_2026 and Natural Earth.
The battles, events and voyages (`happenings/`) are the project's own too, CC
BY-SA 4.0, and each names its sources.

The shores and river arms through time (`shores/`) are the project's own, CC BY-SA
4.0, measured by hand off the published maps that `content/shores/` names, for
the Nile delta mostly those of Stanley and Warne (1998). Those of the Po delta are
traced by script from the maps of Cibin and Stefani (2009) in the notes to sheet
187 Codigoro of the Geological Map of Italy, © ISPRA, whose site publishes under
CC BY 4.0, and from Vanio Preti's animation of the delta (Wikimedia Commons, CC
BY-SA 3.0), and are changed from both. Those of the Danube delta
are drawn through the dated places that Vespremeanu-Stroe and others (2017) list,
and after points read by eye off a map of 1867 and a chart of 1919, both in the
public domain. No line of them is traced from a map. Those of the Rhine delta
are adapted from the palaeogeographic maps of the Atlas of the Holocene
Netherlands, version 2.1, by P. Vos, M. van der Meulen, H. Weerts and J.
Bazelmans, © Rijksdienst voor het Cultureel Erfgoed, TNO and Deltares, CC BY 4.0
(https://creativecommons.org/licenses/by/4.0/), changed. The old courses of the
Yellow River down to that of 1194 are traced by a script from "Yellow River
watercourse changes en.svg" by Stevenliuyi and Esiymbro on Wikimedia Commons, CC
BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/), and changed: set on
the ground, simplified, smoothed, cut at the shores and joined to other lines.
Shores from 602 BCE to 1855 and two old lakes follow points read off the same map
by eye. The shores of 4000 and 2500 BCE there follow points read off a map of
Wang and others (2020), doi:10.5194/esurf-2020-21, CC BY 4.0
(https://creativecommons.org/licenses/by/4.0/), changed. For the Indus delta the
points of the old arms and of the shore of 325 BCE were read by eye off the maps
in M. R. Haig, The Indus Delta Country (1894), whose copyright has expired. Its
shores of 1758, 1896, 1953 and 2000 were traced by a script from the zero line
of the GEBCO_2026 Grid (GEBCO Compilation Group 2026), which is in the public
domain, and changed. Those at the mouth of the
Guadalquivir follow the maps in R. L. D. Villarías-Robles, A. Rodríguez-Ramírez and
others (2024), Frontiers in Marine Science 11, 1379920, CC BY 4.0, and the first
edition of the Mapa Topográfico Nacional 1:50,000 of the Instituto Geográfico
Nacional, CC BY 4.0 ign.es, both traced by hand, point by point, and changed.
The shores of the Mekong delta of 300 BCE, 600 and 1400 follow points read off
Figure 3 of T. Tamura, V. L. Nguyen, T. K. O. Ta and others (2020), Scientific
Reports 10, 8085, doi:10.1038/s41598-020-64630-z, and those of 2000 and 1000 BCE
points read off Figure 1 of C. Zoccarato, P. S. J. Minderhoud and P. Teatini
(2018), Scientific Reports 8, 11437, doi:10.1038/s41598-018-29734-7, both CC BY
4.0 (https://creativecommons.org/licenses/by/4.0/) and changed. The hills in its
old bay are outlines made by a script from the GEBCO_2026 Grid. The shores of the
Chao Phraya plain are the project's own lines, after points read by eye off maps
of T. Hutangkura (2014), of which no line is traced.
The lakes of the Basin of Mexico in 1803 are taken by a script from Figure 2 of the
paper doi:10.3389/fenvs.2023.1217343 in Frontiers in Environmental Science 11 (2023),
CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/), which redraws Humboldt's map,
and are changed: smoothed and joined to the shores of the atlas's Mexico City. Its other old
shores, and all of Lake Chad's, are contours of the GEBCO_2026 Grid, changed.
The shores of Ionia and the bay of Troy are the project's own lines. Single places
on the fronts of the Maeander's delta were read by eye off a map after Müllenhoff
(2005), of which no line is traced, and the foot of the hills beside the
plains was made by a script from Copernicus WorldDEM-30, with the same notice as at
Constantinople, changed. The shores of the Fens and of Romney Marsh are the
project's own lines too. Single places on them were read by eye off maps after M.
Waller (1994) and A. Long, M. Waller and A. Plater in M. Waller and J. Kirby (2021)
and off those of D. Smith and others (2010), of which no line is traced. The edge
of the low ground there was made by a script from OS Terrain 50, contains OS data ©
Crown copyright and database right 2026, licensed under the Open Government Licence
v3.0 (https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/),
changed. The shores of the Aral Sea, Lake Sarykamysh and the Caspian Sea are contour
lines of the GEBCO_2026 Grid, made by a script and changed. The levels of the
Caspian follow the lists in Naderi Beni and others (2013),
doi:10.5194/cp-9-1645-2013, CC BY 3.0
(https://creativecommons.org/licenses/by/3.0/), and in Gelfan and others (2024),
doi:10.5194/hess-28-241-2024, CC BY 4.0. The outline of the eastern Aral basin in
2004 follows points read by eye off NASA's Blue Marble. The rivers there are Natural
Earth's, in the public domain. Today's coast, lakes and rivers in all these regions
are from © OpenStreetMap contributors and stay under the ODbL 1.0
(https://opendatacommons.org/licenses/odbl/1-0/).

The shores of the Pearl River delta of 5000, 3000, 1000 and 250 BCE and of 1350
(`shores/pearl-river-delta/`) are traced by a script from figure 6 of Y. Tang and
others (2023), Holocene Evolution of the Pearl River Delta, Journal of Marine
Science and Engineering 11, 1986, CC BY 4.0
(https://creativecommons.org/licenses/by/4.0/), and changed: set on the ground,
simplified, smoothed, without narrow channels, and with other land at Zhuhai and
Macau. Those of 800 to 1949 begin from the same lines. The shores of the Thermaic
Gulf (`shores/thermaic-gulf/`) are drawn by hand after texts, and no map was
traced for them. Today's coast and rivers in both are from © OpenStreetMap
contributors and stay under the ODbL 1.0
(https://opendatacommons.org/licenses/odbl/1-0/).

The shores around Lake Mälaren (`shores/malaren/`), those of the High Coast, Umeå
and the Kvarken (`shores/kvarken/`) and those at Oulu (`shores/oulu/`) are made by a
script. In Sweden they come from the shore displacement model
(Strandförskjutningsmodell) 1.0 of the Geological Survey of Sweden (SGU), CC0, and in
Finland from the Elevation model 10 m of the National Land Survey of Finland as
delivered in 2019, CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). Both are
changed: turned into the height at which each place left the sea, set on the atlas's
grid and cut at the level of each year, without narrow channels and small islets. The
levels follow the formulas of T. Påsse and J. Daniels (2015), SGU Rapporter och
meddelanden 137. Today's coast, lakes and rivers there are from © OpenStreetMap
contributors and stay under the ODbL 1.0
(https://opendatacommons.org/licenses/odbl/1-0/).

The ground of the other battles (`battlegrounds/`) is the project's own, CC BY-SA
4.0, drawn after the works that `content/battlefields/` names. Its relief is made
from Copernicus WorldDEM-30, with the same notice as at Constantinople, changed.
Its streams, coasts and some other shapes are from © OpenStreetMap contributors
and stay under the ODbL 1.0 (https://opendatacommons.org/licenses/odbl/1-0/). The
burned ground, the shore and some rivers of Hiroshima in 1945 were traced by a
script from a map in "The Effects of Atomic Bombs on Hiroshima and Nagasaki" of
the United States Strategic Bombing Survey (1946), in the public domain, and
changed: set on today's ground and simplified. The town, quays, trams, railway and
burned ground of Nagasaki in 1945 were traced and changed in the same way from two
maps of the United States government in the public domain: "Nagasaki Area (Urban)"
of XX Bomber Command (1945) and the map of damage in "The Atomic Bombings of
Hiroshima and Nagasaki" of the Manhattan Engineer District (1946).

The ground of 15 battles (`battlefields/`) is adapted from the battle sites of
World at War by Mats Larsson, https://github.com/matsakelarsson/world-at-war, CC
BY-SA 4.0. Its relief is derived from Copernicus GLO-30 (© DLR e.V. 2010-2014
and © Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the
European Union and ESA; all rights reserved) and from

- RGE ALTI by IGN, Licence Ouverte 2.0 (Agincourt and Normandy);
- the LIDAR Composite DTM 2022, © Environment Agency copyright and/or database
  right 2022, all rights reserved, Open Government Licence v3.0 (Hastings);
- the lidar terrain model DTM-1 of Maa- ja Ruumiamet, Estonia (Narva);
- GEDTM30 v1.2 by Ho, Hengl et al. (2025), CC BY 4.0 (Narva and Poltava);
- Höhendaten © BEV, CC BY 4.0 (Vienna);
- 地理院タイル (標高タイル), 出典: 国土地理院ウェブサイト, processed (Sekigahara).

Its roads, waters and woods are partly from © OpenStreetMap contributors, ODbL
1.0 (https://opendatacommons.org/licenses/odbl/1-0/), with the ancient woodland
inventory, © Natural England, OGL v3.0 (Hastings), Stadt Wien –
data.wien.gv.at, CC BY 4.0 (Vienna), EMODnet Bathymetry Consortium (Trafalgar),
ETOPO 2022 by NOAA (Midway) and maps of the US National Park Service
(Gettysburg). The atlas changes them all.

The Roman roads (`itiner-e-2026/` in a release) are adapted from Brughmans, T.,
de Soto, P., Pažout, A. and Bjerregaard Vahlstrup, P. (2024), "Itiner-e: the
digital atlas of ancient roads", https://itiner-e.org, licensed CC BY 4.0
(https://creativecommons.org/licenses/by/4.0/). The atlas leaves out sea lanes
and rivers, simplifies the lines, lets roads without a start begin in the year in
which the borders of World at War first give their ground to Rome, and estimates
when roads without an end went out of use. For that it compares them with the
roads of GRIP4 (Meijer, J. R., Huijbregts, M. A. J., Schotten, C. G. J. and
Schipper, A. M. (2018), "Global patterns of current and future road
infrastructure", Environmental Research Letters 13, 064006,
doi:10.5281/zenodo.6420961, CC BY 4.0), which contain data from OpenStreetMap
(© OpenStreetMap contributors, ODbL,
https://www.openstreetmap.org/copyright), and with those of Viabundus 2.1
(CC BY 4.0, https://www.viabundus.eu). No terms are added to the licence.

The sea-level records of Hibbert et al. (`hibbert-2018/` and
`observations/hibbert-2018.rsl.json` in a release) are adapted from Hibbert, F.
D., Williams, F. H., Fallon, S. J. and Rohling, E. J. (2018), "A database of
biological and geomorphological sea-level markers from the Last Glacial Maximum
to present", Scientific Data 5, 180088, doi:10.1038/sdata.2018.88, data
doi:10.6084/m9.figshare.5367880 (CC BY 4.0). The atlas left out the markers the
authors rejected and those GAPSLIP already holds, kept those as old as the
reconstructions reach, and added each reconstruction's sea level. They are available under CC
BY-SA 4.0. The original reference of each marker is in the authors' workbook.

The houses, streets and trees of Rome (`rome/` in a release) are derived from
OpenStreetMap, © OpenStreetMap contributors, and are available under the Open
Database License 1.0, https://opendatacommons.org/licenses/odbl/1-0/. Their
heights above the sea come from TINITALY 1.1 (INGV, CC BY 4.0) and the ages of
many of today's houses from Istat's census of 2011 (CC BY 4.0), both changed.
The texts, landmarks and outlines in `content/rome/` are the atlas's own.

The houses, streets, shores and trees of Constantinople (`constantinople/` in a
release) are derived from OpenStreetMap too, under the same Open Database
License. The years of many of today's houses come from GHS-BUILT-S R2023A
(European Commission, Joint Research Centre, CC BY 4.0), changed. The heights of
the ground were produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and ©
Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European
Union and ESA; all rights reserved. The organisations in charge of the Copernicus
programme by law or by delegation do not incur any liability for any use of the
Copernicus WorldDEM-30. The texts, landmarks and outlines in
`content/constantinople/` are the atlas's own.

The houses, streets, old shores, walls and trees of Paris (`paris/` in a release)
are derived from three databases under the Open Database License, so the same
licence goes with them: the buildings of Apur, the city's planning agency;
OpenStreetMap; and the historical maps of the ALPAGE project, with layers by
A.-L. Bethe, C. Bourlet, B. Bove, Y. Brault, N. Faucherre, M. Fernandez,
D. Gherdevich, L. Hermenault, E. Lallau, H. Noizet and P. Rouet
(https://alpage.huma-num.fr/donnees-sig/). The heights of the ground come from
RGE ALTI (IGN, Licence Ouverte 2.0), averaged. The texts, landmarks and outlines
in `content/paris/` are the atlas's own.

The houses, streets, shores and trees of Athens (`athens/` in a release) are
derived from two databases under the Open Database License, so the same licence
goes with them: OpenStreetMap, and the buildings of Overture Maps Foundation,
https://overturemaps.org, of which the atlas uses the outlines by Microsoft ML
Buildings. The years of many of today's houses and the heights of the ground come
from GHS-BUILT-S and Copernicus WorldDEM-30, changed, with the same credits and
terms as for Constantinople above. The texts, landmarks and outlines in
`content/athens/` are the atlas's own.

The houses, streets, old shores, docks and trees of London (`london/` in a
release) are derived from two databases under the Open Database License, so the
same licence goes with them: OpenStreetMap, and the years and heights of
buildings from Colouring London (© Colouring London contributors). The ages of
other homes come from the Council Tax statistics of the Valuation Office Agency,
in areas of the Office for National Statistics, and the heights of the ground
from OS Terrain 50, all changed and licensed under the Open Government Licence
v3.0. Contains OS data and National Statistics data © Crown copyright and
database right 2026. The texts, landmarks and outlines in `content/london/` are
the atlas's own.

The houses, streets, canals and trees of Cairo (`cairo/` in a release) are derived
from OpenStreetMap and from the buildings of the Overture Maps Foundation, which
joins data of OpenStreetMap, Microsoft and Google. Both are under the Open
Database License, and so are these. The heights and years of many of today's
houses come from GHS-BUILT-H and GHS-BUILT-S R2023A (European Commission, Joint
Research Centre, CC BY 4.0), changed, and the heights of the ground from the same
Copernicus WorldDEM-30 as at Constantinople, with the same terms. The texts,
landmarks and outlines in `content/cairo/` are the atlas's own.

The houses, streets, canals and trees of Baghdad (`baghdad/` in a release) are
derived from OpenStreetMap and from the buildings of the Overture Maps
Foundation, which joins data of OpenStreetMap and Microsoft. Both are under the
Open Database License, and so are these. The heights and years of many of today's
houses come from GHS-BUILT-H and GHS-BUILT-S R2023A (European Commission, Joint
Research Centre, CC BY 4.0), changed, and the heights of the ground from the same
Copernicus WorldDEM-30 as at Constantinople, with the same terms. The texts,
landmarks and outlines in `content/baghdad/` are the atlas's own.

The houses, streets, canals and trees of Damascus (`damascus/` in a release) are
derived from OpenStreetMap and from the buildings of the Overture Maps
Foundation, which joins data of OpenStreetMap and Microsoft. Both are under the
Open Database License, and so are these. The heights and years of many of today's
houses come from GHS-BUILT-H and GHS-BUILT-S R2023A (European Commission, Joint
Research Centre, CC BY 4.0), changed, and the heights of the ground from the same
Copernicus WorldDEM-30 as at Constantinople, with the same terms. The texts,
landmarks and outlines in `content/damascus/` are the atlas's own.

The houses, streets, pools, walls and trees of Jerusalem (`jerusalem/` in a
release) are derived from OpenStreetMap and from the buildings of the Overture
Maps Foundation, which joins data of OpenStreetMap and Microsoft. Both are under
the Open Database License, and so are these. The heights and years of many of
today's houses come from GHS-BUILT-H and GHS-BUILT-S R2023A (European Commission,
Joint Research Centre, CC BY 4.0), changed, and the heights of the ground from the
same Copernicus WorldDEM-30 as at Constantinople, with the same terms. The texts,
landmarks and outlines in `content/jerusalem/` are the atlas's own.

The houses, streets, river and trees of Fez (`fez/` in a release) are derived
from OpenStreetMap and from the buildings of the Overture Maps Foundation, which
joins data of OpenStreetMap and Microsoft. Both are under the Open Database
License, and so are these. The heights and years of many of today's houses come
from GHS-BUILT-H and GHS-BUILT-S R2023A (European Commission, Joint Research
Centre, CC BY 4.0), changed, and the heights of the ground from the same
Copernicus WorldDEM-30 as at Constantinople, with the same terms. The texts,
landmarks and outlines in `content/fez/` are the atlas's own.

The houses, streets, canals and trees of Samarkand (`samarkand/` in a release) are
derived from OpenStreetMap and from the buildings of the Overture Maps
Foundation, which joins data of OpenStreetMap and Microsoft. Both are under the
Open Database License, and so are these. The heights and years of many of today's
houses come from GHS-BUILT-H and GHS-BUILT-S R2023A (European Commission, Joint
Research Centre, CC BY 4.0), changed, and the heights of the ground from the same
Copernicus WorldDEM-30 as at Constantinople, with the same terms. The texts,
landmarks and outlines in `content/samarkand/` are the atlas's own.

The houses, streets, moats and trees of Beijing (`beijing/` in a release) are
derived from OpenStreetMap and from the buildings of the Overture Maps
Foundation, which joins data of OpenStreetMap with the building outlines of Shi,
Q., Zhu, J., Liu, Z., Guo, H., Liu, M., Liu, Z. and Liu, X. (2023), "A first
high-quality vector data of buildings in East Asian countries",
doi:10.5281/zenodo.8174931 (CC BY 4.0). Overture offers them under the Open
Database License, and so are these. The heights and years of many of today's
houses come from GHS-BUILT-H and GHS-BUILT-S R2023A (European Commission, Joint
Research Centre, CC BY 4.0), changed, and the heights of the ground from the same
Copernicus WorldDEM-30 as at Constantinople, with the same terms. The texts,
landmarks and outlines in `content/beijing/` are the atlas's own.

The houses, streets, moats and trees of Xi'an (`xian/` in a release) are
derived from OpenStreetMap and from the buildings of the Overture Maps
Foundation, which joins data of OpenStreetMap with the building outlines of Shi,
Q., Zhu, J., Liu, Z., Guo, H., Liu, M., Liu, Z. and Liu, X. (2023), "A first
high-quality vector data of buildings in East Asian countries",
doi:10.5281/zenodo.8174931 (CC BY 4.0). Overture offers them under the Open
Database License, and so are these. The heights and years of many of today's
houses come from GHS-BUILT-H and GHS-BUILT-S R2023A (European Commission, Joint
Research Centre, CC BY 4.0), changed, and the heights of the ground from the same
Copernicus WorldDEM-30 as at Constantinople, with the same terms. The texts,
landmarks and outlines in `content/xian/` are the atlas's own.

The houses, streets, lake shores and trees of Mexico City (`mexico_city/` in a
release) are derived from OpenStreetMap and from the buildings of the Overture
Maps Foundation, which joins data of OpenStreetMap, Microsoft and Google. Both
are under the Open Database License, and so are these. The heights and years of
many of today's houses come from GHS-BUILT-H and GHS-BUILT-S R2023A (European
Commission, Joint Research Centre, CC BY 4.0), changed. The heights of the
ground: Fuente: INEGI, Modelo Digital de Terreno de alta resolución LiDAR y de
imágenes de satélite, escala 1:10 000, under INEGI's Términos de Libre Uso de la
Información (https://www.inegi.org.mx/inegi/terminos.html). The atlas has
changed them: it averages them to a coarser grid and draws the bed of the old
lake level, so they are not INEGI's heights there. INEGI does not endorse the
atlas. The texts, landmarks and outlines in `content/mexico_city/` are the
atlas's own.

The houses, streets, walls, old courses of the Yamuna and trees of Delhi
(`delhi/` in a release) are derived from OpenStreetMap and from the buildings of
the Overture Maps Foundation, which joins data of OpenStreetMap, Microsoft and
Google. Both are under the Open Database License, and so are these. The heights
and years of many of today's houses come from GHS-BUILT-H and GHS-BUILT-S R2023A
(European Commission, Joint Research Centre, CC BY 4.0), changed, and the
heights of the ground from the same Copernicus WorldDEM-30 as at
Constantinople, with the same terms. The texts, landmarks and outlines in
`content/delhi/` are the atlas's own.

The houses, streets, rivers and trees of Moscow (`moscow/` in a release) are
derived from OpenStreetMap, © OpenStreetMap contributors, under the Open Database
License, and so are these. The heights and years of many of today's houses come
from GHS-BUILT-H and GHS-BUILT-S R2023A (European Commission, Joint Research
Centre, CC BY 4.0), changed, and the heights of the ground from the same
Copernicus WorldDEM-30 as at Constantinople, with the same terms. The texts,
landmarks and outlines in `content/moscow/` are the atlas's own.

The houses, streets, waters, walls and trees of Vienna (`vienna/` in a release)
are derived from OpenStreetMap (Open Database License, and so are these) and
from the open data of the City of Vienna, CC BY 4.0, "Datenquelle: Stadt Wien –
data.wien.gv.at": the building periods and types, the building model with its
heights, the years of buildings, the Franciscan cadastre of 1829, the old
courses of the waters, the fortifications, the medieval walls and settlements,
the Roman settlement areas and roads, and the historic gardens. They are changed:
cut to the city's square, joined to OpenStreetMap's outlines, and turned into the
houses of earlier times. The heights of the ground come from the Digitales
Geländemodell Österreich, 10 m (geoland.at, CC BY 4.0), changed, and the years
of many houses outside the city's border from GHS-BUILT-S R2023A (European
Commission, Joint Research Centre, CC BY 4.0). The texts, landmarks and
outlines in `content/vienna/` are the atlas's own.

The houses, streets, waters, walls and trees of Prague (`prague/` in a release)
are derived from OpenStreetMap (Open Database License, and so are these) and
from the open data of IPR Praha, CC BY 4.0, "datový podklad © IPR Praha": the
age of buildings by the oldest map that shows them, the floors and roofs of
buildings, the development of built-up land from 1840 to 2010 and the historic
roads. They are changed: joined to OpenStreetMap's outlines, given years by rule
and turned into the houses of earlier times. The heights of the ground come from
the digital terrain model DMR 5G of ČÚZK (CC BY 4.0), changed, and the years of
houses outside the city's border from GHS-BUILT-S R2023A (European Commission,
Joint Research Centre, CC BY 4.0). The texts, landmarks and outlines in
`content/prague/` are the atlas's own.

The houses, streets, waters, walls and trees of Angkor (`angkor/` in a release)
are derived from OpenStreetMap and from the buildings of the Overture Maps
Foundation, which joins data of OpenStreetMap, Microsoft and Google. Many of its
outlines here come from Google Open Buildings (CC BY 4.0, Sirko, W. et al.
(2021), "Continental-scale building detection from high resolution satellite
imagery", arXiv:2107.12283). Overture offers them under the Open Database
License, and so are these. The heights and years of many of today's houses come
from GHS-BUILT-H and GHS-BUILT-S R2023A (European Commission, Joint Research
Centre, CC BY 4.0), changed, and the heights of the ground and of the forest from
the same Copernicus WorldDEM-30 as at Constantinople, with the same terms. The
medieval houses follow published descriptions of the lidar surveys of the Khmer
Archaeology Lidar Consortium and the Cambodian Archaeological Lidar Initiative;
none of their data are used. The texts, landmarks and outlines in
`content/angkor/` are the atlas's own.

The houses, streets, waters, walls and trees of Kraków (`krakow/` in a release)
are derived from OpenStreetMap (Open Database License, and so are these). They
are changed: given years by rule and turned into the houses of earlier times.
The heights of the ground come from the numerical terrain model NMT of Główny
Urząd Geodezji i Kartografii (CC BY 4.0), averaged to 5 metres and changed, and
at the edges of the city's square from the Copernicus DEM GLO-30. Opracowano na
podstawie materiałów państwowego zasobu geodezyjnego i kartograficznego (made
from materials of the state geodetic and cartographic resource of Poland). The
years of houses outside the city of 1939 come from GHS-BUILT-S R2023A (European
Commission, Joint Research Centre, CC BY 4.0). The texts, landmarks and
outlines in `content/krakow/` are the atlas's own.

The houses, streets, walls, the fuller Yamuna before 1874 and the trees of Agra
(`agra/` in a release) are derived from OpenStreetMap and from the buildings of
the Overture Maps Foundation, which joins data of OpenStreetMap, Microsoft and
Google. Both are under the Open Database License, and so are these. The heights
and years of many of today's houses come from GHS-BUILT-H and GHS-BUILT-S R2023A
(European Commission, Joint Research Centre, CC BY 4.0), changed, and the
heights of the ground from the same Copernicus WorldDEM-30 as at
Constantinople, with the same terms. The extent of the city in 1914 follows the
map of Agra in Baedeker's handbook "Indien" of 1914, which is in the public
domain. The texts, landmarks and outlines in `content/agra/` are the atlas's
own.

The houses, streets, rivers, walls and trees of Luoyang (`luoyang/` in a release)
are derived from OpenStreetMap and from the buildings of the Overture Maps
Foundation, which joins data of OpenStreetMap with the building outlines of Shi
et al. (2023), doi:10.5281/zenodo.8174931 (CC BY 4.0), as at Xi'an. Overture
offers them under the Open Database License, and so are these. The heights and
years of many of today's houses come from GHS-BUILT-H and GHS-BUILT-S R2023A
(European Commission, Joint Research Centre, CC BY 4.0), changed, and the heights
of the ground from the same Copernicus WorldDEM-30 as at Constantinople, with the
same terms. The texts, landmarks and outlines in `content/luoyang/` are the
atlas's own.

The houses, streets, canals and trees of Tokyo (`tokyo/` in a release) are derived
from OpenStreetMap, under the Open Database License, and so are these. The outlines
and heights of the buildings of the 23 wards come from PLATEAU, the 3D city models
of the Ministry of Land, Infrastructure, Transport and Tourism (出典：国土交通省
PLATEAU, https://www.mlit.go.jp/plateau/), whose copyright lies with the Tokyo
Metropolitan Government and its wards, as converted by Pacific Spatial Solutions,
inc. (Flateau, https://source.coop/pacificspatial/flateau, CC BY 4.0). The atlas
edited them: it joins low houses into blocks, gives every building a year by
rule, and leaves out sheds. They are not the ministry's own. The heights of other
houses and some years come from GHS-BUILT-H and GHS-BUILT-S R2023A (European
Commission, Joint Research Centre, CC BY 4.0), changed, and the heights of the
ground from the same Copernicus WorldDEM-30 as at Constantinople, with the same
terms. The texts, landmarks and outlines in `content/tokyo/` are the atlas's own.

The houses, streets, canals and trees of Osaka (`osaka/` in a release) are
derived from OpenStreetMap, under the Open Database License, and so are these.
The outlines and heights of the buildings of the cities of Osaka and Sakai come
from PLATEAU, the 3D city models of the Ministry of Land, Infrastructure,
Transport and Tourism (出典：国土交通省 PLATEAU, https://www.mlit.go.jp/plateau/),
with the copyright of the City of Osaka and the City of Sakai, as converted by
Pacific Spatial Solutions, inc. (Flateau,
https://source.coop/pacificspatial/flateau, CC BY 4.0). The atlas edited them:
it joins low houses into blocks, gives every building a year by rule, and leaves
out sheds. They are not the ministry's or the cities' own. The heights of other
houses and some years come from GHS-BUILT-H and GHS-BUILT-S R2023A (European
Commission, Joint Research Centre, CC BY 4.0), changed, and the heights of the
ground from the same Copernicus WorldDEM-30 as at Constantinople, with the same
terms. The texts, landmarks and outlines in `content/osaka/` are the atlas's own.

The houses, streets, ponds and trees of Kyoto (`kyoto/` in a release) are
derived from OpenStreetMap, under the Open Database License, and from the
buildings of the city of Kyoto in PROJECT PLATEAU, Ministry of Land,
Infrastructure, Transport and Tourism, https://www.mlit.go.jp/plateau/, with the
copyright of the City of Kyoto, under the Public Data License 1.0, as converted
by Pacific Spatial Solutions, inc. (2023), Japanese Building Footprint Data
(Flateau), https://source.coop/pacificspatial/flateau (CC BY 4.0). The atlas
edited them: it gave them years and roofs and left small ones out, so they are
not the ministry's or the city's own data. The years of many of today's houses
come from GHS-BUILT-S R2023A and the heights of those outside the city from
GHS-BUILT-H R2023A (European Commission, Joint Research Centre, CC BY 4.0),
changed, and the heights of the ground from the same Copernicus WorldDEM-30 as
at Constantinople, with the same terms. The texts, landmarks and outlines in
`content/kyoto/` are the atlas's own.

The houses, streets, walls, river bed and trees of Isfahan (`isfahan/` in a
release) are derived from OpenStreetMap, under the Open Database License, and
so are these. Where OpenStreetMap has no houses, the atlas lays them out by rule
between its streets, with their number, heights and years from GHS-BUILT-S and
GHS-BUILT-H R2023A (European Commission, Joint Research Centre, CC BY 4.0),
changed. The heights of the ground come from the same Copernicus WorldDEM-30 as
at Constantinople, with the same terms. The old city, its walls and gardens are
drawn after the plans of Pascal Coste (1840) and Seyyed Reza Khan (1924), both
in the public domain. The texts, landmarks and outlines in `content/isfahan/`
are the atlas's own.

The houses, streets, rivers and trees of Cusco (`cusco/` in a release) are
derived from OpenStreetMap and from the buildings of the Overture Maps
Foundation, which joins data of OpenStreetMap, Google and Microsoft. Both are
under the Open Database License, and so are these. The heights and years of many
of today's houses come from GHS-BUILT-H and GHS-BUILT-S R2023A (European
Commission, Joint Research Centre, CC BY 4.0), changed, and the heights of the
ground from the same Copernicus WorldDEM-30 as at Constantinople, with the same
terms. The texts, landmarks and outlines in `content/cusco/` are the atlas's
own.

The houses, streets, rivers and trees of Seoul (`seoul/` in a release) are
derived from OpenStreetMap and from the buildings of the Overture Maps
Foundation, which joins data of OpenStreetMap with the building outlines of Shi,
Q., Zhu, J., Liu, Z., Guo, H., Liu, M., Liu, Z. and Liu, X. (2023), "A first
high-quality vector data of buildings in East Asian countries",
doi:10.5281/zenodo.8174931 (CC BY 4.0). Overture offers them under the Open
Database License, and so are these. The heights and years of many of today's
houses come from GHS-BUILT-H and GHS-BUILT-S R2023A (European Commission, Joint
Research Centre, CC BY 4.0), changed, and the heights of the ground from the same
Copernicus WorldDEM-30 as at Constantinople, with the same terms. The texts,
landmarks and outlines in `content/seoul/` are the atlas's own.
The houses, streets, walls, docks and trees of Lisbon (`lisbon/` in a release)
are derived from OpenStreetMap and from Overture Maps Foundation, Buildings
release 2026-12-16.0, with outlines from Microsoft ML Buildings, both under the
Open Database License, and so are these. The
years of many of today's houses come from GHS-BUILT-S R2023A and the heights of
many from GHS-BUILT-H R2023A (European Commission, Joint Research Centre, CC BY
4.0), changed, and the heights of the ground from the same Copernicus
WorldDEM-30 as at Constantinople, with the same terms. The texts, landmarks and
outlines in `content/lisbon/` are the atlas's own.

The houses, streets, ponds and trees of Nara (`nara/` in a release) are derived
from OpenStreetMap, © OpenStreetMap contributors, under the Open Database
License, and so are these. The years of many of today's houses come from
GHS-BUILT-S R2023A and their heights from GHS-BUILT-H R2023A (European
Commission, Joint Research Centre, CC BY 4.0), changed, and the heights of the
ground from the same Copernicus WorldDEM-30 as at Constantinople, with the same
terms. The texts, landmarks and outlines in `content/nara/` are the atlas's
own.

The houses, streets, waters and trees of St Petersburg (`st_petersburg/` in a
release) are derived from OpenStreetMap, © OpenStreetMap contributors, under the
Open Database License, and so are these. The heights and years of many of today's
houses come from GHS-BUILT-H and GHS-BUILT-S R2023A (European Commission, Joint
Research Centre, CC BY 4.0), changed, and the heights of the ground from the same
Copernicus WorldDEM-30 as at Constantinople, with the same terms. The texts,
landmarks and outlines in `content/st_petersburg/` are the atlas's own.

The houses, streets, canals and trees of Amsterdam (`amsterdam/` in a release)
are derived from OpenStreetMap, under the Open Database License, whose buildings
in the Netherlands carry the years of the Basisregistratie Adressen en Gebouwen
(BAG, Kadaster, CC0). The heights and roofs of the buildings come from the 3D BAG,
© 3DBAG by tudelft3d and 3DGI (CC BY 4.0, https://3dbag.nl), changed: the atlas
takes one height and one kind of roof for each building. The heights of the
ground come from the Actueel Hoogtebestand Nederland, AHN5 (CC0), with its holes
filled. The texts, landmarks and outlines in `content/amsterdam/` are the
atlas's own.

The houses, streets, waters and trees of Stockholm (`stockholm/` in a release) are
derived from OpenStreetMap, © OpenStreetMap contributors, under the Open Database
License, and so are these. The heights and years of many of today's houses come
from GHS-BUILT-H and GHS-BUILT-S R2023A (European Commission, Joint Research
Centre, CC BY 4.0), changed, and the heights of the ground and the old shores
from the same Copernicus WorldDEM-30 as at Constantinople, with the same terms.
The texts, landmarks and outlines in `content/stockholm/` are the atlas's own.

The houses, streets, lakes and trees of Hanoi (`hanoi/` in a release) are
derived from OpenStreetMap and from the buildings of the Overture Maps
Foundation, which joins data of OpenStreetMap, Google Open Buildings and
Microsoft. Overture offers them under the Open Database License, and so are
these. The heights and years of many of today's houses come from GHS-BUILT-H and
GHS-BUILT-S R2023A (European Commission, Joint Research Centre, CC BY 4.0),
changed, and the heights of the ground from the same Copernicus WorldDEM-30 as at
Constantinople, with the same terms. The texts, landmarks and outlines in
`content/hanoi/` are the atlas's own.
The houses, streets, waters and trees of Bangkok (`bangkok/` in a release) are
derived from OpenStreetMap and from the buildings of the Overture Maps
Foundation, which joins data of OpenStreetMap, Microsoft and Google. Most of its
outlines here come from Google Open Buildings (CC BY 4.0, Sirko, W. et al.
(2021), "Continental-scale building detection from high resolution satellite
imagery", arXiv:2107.12283). Overture offers them under the Open Database
License, and so are these. The heights and years of many of today's houses come
from GHS-BUILT-H and GHS-BUILT-S R2023A (European Commission, Joint Research
Centre, CC BY 4.0), changed, and the heights of the ground from the same
Copernicus WorldDEM-30 as at Constantinople, with the same terms. The texts,
landmarks and outlines in `content/bangkok/` are the atlas's own.

The houses, streets, waters, walls and trees of Berlin (`berlin/` in a release)
are derived from OpenStreetMap (Open Database License, and so are these) and
from the open data of the State of Berlin, Geoportal Berlin, under the Data
licence Germany, zero, version 2.0 (dl-de/zero-2-0): Gebäudehöhen (the heights
and roofs of the 3D building model), Gebäudealter der Wohnbebauung (the age of
the houses of each block), Berliner Mauer (the Wall of 1989 and its strip),
Städtebauliche Entwicklung Berlins seit 1650 in Karten (the maps of the
historic middle from 1650 to 1945, read by their colours), and ATKIS DGM1 (the
bare ground). They are changed: cut to the city's square, joined to
OpenStreetMap's outlines, and turned into the houses, walls and water of
earlier times. The heights of the ground at the corners of the square, which lie
in Brandenburg, come from the same Copernicus WorldDEM-30 as at Constantinople,
with the same terms, and the years of houses outside the city from GHS-BUILT-S
R2023A (European Commission, Joint Research Centre, CC BY 4.0). The texts,
landmarks and outlines in `content/berlin/` are the atlas's own.

The houses, streets, rivers and trees of Madrid (`madrid/` in a release) are
derived from OpenStreetMap, under the Open Database License, and so are these.
The outlines, years and floors of today's buildings come from the Spanish
cadastre: "Dirección General del Catastro", CC BY 4.0, changed. The heights of
the ground come from the terrain model MDT05 of the Instituto Geográfico
Nacional: "MDT05 CC BY 4.0 scne.es", changed. The years and heights of the
houses beyond the cadastre's municipalities come from GHS-BUILT-S and
GHS-BUILT-H R2023A (European Commission, Joint Research Centre, CC BY 4.0),
changed. The texts, landmarks and outlines in `content/madrid/` are the atlas's
own.

The houses, streets, ponds and trees of Gyeongju (`gyeongju/` in a release) are
derived from OpenStreetMap and from the buildings of the Overture Maps
Foundation, release 2026-12-16.0, which joins data of OpenStreetMap with the
building outlines of Shi, Q., Zhu, J., Liu, Z., Guo, H., Liu, M., Liu, Z. and
Liu, X. (2023), "A first high-quality vector data of buildings in East Asian
countries", doi:10.5281/zenodo.8174931 (CC BY 4.0). Overture offers them under
the Open Database License, and so are these. The heights and years of many of
today's houses come from GHS-BUILT-H and GHS-BUILT-S R2023A (European
Commission, Joint Research Centre, CC BY 4.0), changed, and the heights of the
ground from the same Copernicus WorldDEM-30 as at Constantinople, with the same
terms. The texts, landmarks and outlines in `content/gyeongju/` are the atlas's
own.

The houses, streets, waters, marshes and trees of Venice (`venice/` in a release)
are derived from OpenStreetMap, under the Open Database License, and so are
these. Their heights above the sea come from TINITALY 1.1 (Tarquini, S., Isola,
I., Favalli, M., Battistini, A. and Dotta, G., INGV, doi:10.13127/tinitaly/1.1,
CC BY 4.0), changed: the atlas filled the cells it leaves empty over the
water and the salt marshes. The years of many of today's houses on the mainland
come from GHS-BUILT-S R2023A (European Commission, Joint Research Centre, CC BY
4.0), changed. The texts, landmarks and outlines in `content/venice/` are the
atlas's own.

The houses, streets, waters, walls and trees of Budapest (`budapest/` in a
release) are derived from OpenStreetMap, under the Open Database License, and
so are these. The heights of the ground come from the same Copernicus
WorldDEM-30 as at Constantinople, with the same terms, changed, and the years
and heights of houses built after 1975 from GHS-BUILT-S and GHS-BUILT-H R2023A
(European Commission, Joint Research Centre, CC BY 4.0), changed. The texts,
landmarks and outlines in `content/budapest/` are the atlas's own.

The houses, streets, waters and trees of Ayutthaya (`ayutthaya/` in a release)
are derived from OpenStreetMap and from the buildings of the Overture Maps
Foundation, which joins data of OpenStreetMap, Google and Microsoft. More than
half of its outlines here come from Google Open Buildings (CC BY 4.0, Sirko, W.
et al. (2021), "Continental-scale building detection from high resolution
satellite imagery", arXiv:2107.12283). Overture offers them under the Open
Database License, and so are these. The heights and years of many of today's
houses come from GHS-BUILT-H and GHS-BUILT-S R2023A (European Commission, Joint
Research Centre, CC BY 4.0), changed, and the heights of the ground from the same
Copernicus WorldDEM-30 as at Constantinople, with the same terms. The texts,
landmarks and outlines in `content/ayutthaya/` are the atlas's own.

The houses, streets, river and trees of Córdoba (`cordoba/` in a release) are
derived from OpenStreetMap, under the Open Database License, and so are these.
The outlines, years and floors of today's buildings in the municipality of
Córdoba come from the Spanish cadastre: "Dirección General del Catastro", CC BY
4.0, changed. The heights of the ground come from the terrain model MDT05 of the
Instituto Geográfico Nacional: "MDT05 CC BY 4.0 scne.es", changed. The years and
heights of the houses beyond the municipality come from GHS-BUILT-S and
GHS-BUILT-H R2023A (European Commission, Joint Research Centre, CC BY 4.0),
changed. The texts, landmarks and outlines in `content/cordoba/` are the
atlas's own.

The houses, streets, harbours, lakes, canals and trees of Alexandria
(`alexandria/` in a release) are derived from OpenStreetMap and from the
buildings of the Overture Maps Foundation, which joins data of OpenStreetMap,
Microsoft and Google. Both are under the Open Database License, and so are
these. The heights and years of many of today's houses come from GHS-BUILT-H and
GHS-BUILT-S R2023A (European Commission, Joint Research Centre, CC BY 4.0),
changed, and the heights of the ground from the same Copernicus WorldDEM-30 as at
Constantinople, with the same terms. The texts, landmarks and outlines in
`content/alexandria/` are the atlas's own.

The houses, streets, rivers and trees of Kyiv (`kyiv/` in a release) are
derived from OpenStreetMap, © OpenStreetMap contributors, under the Open Database
License, and so are these. The heights and years of many of today's houses come
from GHS-BUILT-H and GHS-BUILT-S R2023A (European Commission, Joint Research
Centre, CC BY 4.0), changed, and the heights of the ground from the same
Copernicus WorldDEM-30 as at Constantinople, with the same terms. The texts,
landmarks and outlines in `content/kyiv/` are the atlas's own.

The houses, streets, waters, walls and trees of Copenhagen (`copenhagen/` in a
release) are derived from OpenStreetMap, under the Open Database License, and
so are these. The heights of the ground come from the same Copernicus
WorldDEM-30 as at Constantinople, with the same terms, changed, and the years
and heights of houses built after 1975 from GHS-BUILT-S and GHS-BUILT-H R2023A
(European Commission, Joint Research Centre, CC BY 4.0), changed. The area of the
fire of 1728 was traced from Joachim Hassing's map of that year (Wikimedia
Commons, public domain) and changed: set on the ground and simplified. The texts,
landmarks and other outlines in `content/copenhagen/` are the atlas's own.

The houses, streets, waters, walls and trees of Toledo (`toledo/` in a release)
are derived from OpenStreetMap, under the Open Database License, and so are
these. The outlines, years and floors of today's buildings in Toledo and six
municipalities around it come from the Spanish cadastre: "Dirección General del
Catastro", CC BY 4.0, changed. The heights of the ground come from the terrain
model MDT05 of the Instituto Geográfico Nacional: "MDT05 CC BY 4.0 scne.es",
changed. The years and heights of the houses beyond the cadastre's
municipalities come from GHS-BUILT-S and GHS-BUILT-H R2023A (European
Commission, Joint Research Centre, CC BY 4.0), changed. The texts, landmarks and
outlines in `content/toledo/` are the atlas's own.

The houses, streets, shores, walls and trees of Naples (`naples/` in a release)
are derived from OpenStreetMap, under the Open Database License, and so are
these. The heights of the ground come from TINITALY 1.1 (INGV, CC BY 4.0), the
ages of many of today's houses from Istat's census of 2011 (CC BY 4.0), and the
heights of houses built after 1975 from GHS-BUILT-H R2023A (European Commission,
Joint Research Centre, CC BY 4.0), all changed. The texts, landmarks and
outlines in `content/naples/` are the atlas's own.

The houses, streets, canals and trees of Bukhara (`bukhara/` in a release) are
derived from OpenStreetMap, under the Open Database License, and so are these.
The heights of the ground come from the same Copernicus WorldDEM-30 as at
Constantinople, with the same terms, and the ages, heights and density of many of
today's houses from GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission,
Joint Research Centre, CC BY 4.0), all changed. The texts, landmarks and outlines
in `content/bukhara/` are the atlas's own.

The houses, streets, waters, fields and trees of Persepolis (`persepolis/` in a
release) are derived from OpenStreetMap, under the Open Database License, and so
are these. The heights of the ground come from the same Copernicus WorldDEM-30
as at Constantinople, with the same terms, and the density, heights and years of
many of today's houses from GHS-BUILT-S and GHS-BUILT-H R2023A (European
Commission, Joint Research Centre, CC BY 4.0), all changed. The texts, landmarks
and outlines in `content/persepolis/` are the atlas's own.

The houses, streets, waters, fields and trees of Shiraz (`shiraz/` in a release)
are derived from OpenStreetMap, under the Open Database License, and so are
these. Where OpenStreetMap has few houses, the atlas lays them out by rule
between its streets, with their number, heights and years from GHS-BUILT-S and
GHS-BUILT-H R2023A (European Commission, Joint Research Centre, CC BY 4.0),
changed. The heights of the ground come from the same Copernicus WorldDEM-30 as
at Constantinople, with the same terms. The round of the city's walls was
compared with the plan of Pascal Coste (1840), in the public domain. The texts,
landmarks and outlines in `content/shiraz/` are the atlas's own.

The houses, streets, waters, fields and trees of Huế (`hue/` in a release) are
derived from OpenStreetMap and from the buildings of the Overture Maps
Foundation, which joins data of OpenStreetMap, Google Open Buildings and
Microsoft. Overture offers them under the Open Database License, and so are
these. The heights and years of many of today's houses come from GHS-BUILT-H and
GHS-BUILT-S R2023A (European Commission, Joint Research Centre, CC BY 4.0),
changed, and the heights of the ground from the same Copernicus WorldDEM-30 as at
Constantinople, with the same terms. The texts, landmarks and outlines in
`content/hue/` are the atlas's own.

The houses, streets, waters, fields and trees of Mandalay (`mandalay/` in a
release) are derived from OpenStreetMap, and are offered under the Open Database
License as well. The heights and years of many of today's houses come from
GHS-BUILT-H and GHS-BUILT-S R2023A (European Commission, Joint Research Centre,
CC BY 4.0), changed, and the heights of the ground from the same Copernicus
WorldDEM-30 as at Constantinople, with the same terms. The texts, landmarks and
outlines in `content/mandalay/` are the atlas's own.

The houses, monuments, streets, waters and trees of Bagan (`bagan/` in a
release) are derived from OpenStreetMap and from Overture Maps, whose outlines
there are from OpenStreetMap and Microsoft ML Buildings, all under the Open
Database License, and so are these. The years and heights of many houses built
after 1975 come from GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission,
Joint Research Centre, CC BY 4.0), changed, and the heights of the ground from
the same Copernicus WorldDEM-30 as at Constantinople, with the same terms. The
texts, landmarks and outlines in `content/bagan/` are the atlas's own.

The houses, streets, waters, walls and trees of Babylon and Hillah (`babylon/`
in a release) are derived from OpenStreetMap and from the buildings of the
Overture Maps Foundation, which joins data of OpenStreetMap and Microsoft. Both
are under the Open Database License, and so are these. The lines of the city
walls, the moats, the old bed of the Euphrates and the Processional Way follow
plans on Wikimedia Commons, changed: "Map of Babylon with major areas" by
Projectstudy (CC BY-SA 4.0), "Babylone site fr.png" by Zunkir and "Babylon
map.png" by Jona Lendering of Livius (both CC BY-SA 3.0), and Robert Koldewey's
plan of 1919 (public domain). The heights of the ground come from the same
Copernicus WorldDEM-30 as at Constantinople, with the same terms, changed, and
the years and heights of houses built after 1975 from GHS-BUILT-S and
GHS-BUILT-H R2023A (European Commission, Joint Research Centre, CC BY 4.0),
changed. The texts, landmarks and outlines in `content/babylon/` are the
atlas's own, under CC BY-SA 4.0.

The houses, streets, streams, fields and trees of Troy (`troy/` in a release)
are derived from OpenStreetMap and from the buildings of the Overture Maps
Foundation, which joins data of OpenStreetMap and Microsoft. Overture offers
them under the Open Database License, and so are these. The walls and buildings
of the citadel follow the plan "Plan Troy-Hisarlik-en.svg" by Bibi Saint-Pol on
Wikimedia Commons, in the public domain. The years of many of today's houses
come from GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, Joint
Research Centre, CC BY 4.0), changed, and the heights of the ground from the
same Copernicus WorldDEM-30 as at Constantinople, with the same terms. The
texts, landmarks, shores and outlines in `content/troy/` are the atlas's own.

The houses, streets, streams, fields and trees of Ephesus (`ephesus/` in a
release) are derived from OpenStreetMap and from the buildings of the Overture
Maps Foundation, which joins data of OpenStreetMap and Microsoft. Overture
offers them under the Open Database License, and so are these. The city walls
and many monuments follow the plan "Ephesos overall plan.svg" by Marsyas on
Wikimedia Commons (CC BY 3.0, https://creativecommons.org/licenses/by/3.0/),
changed. The years of many of today's houses come from GHS-BUILT-S R2023A
(European Commission, Joint Research Centre, CC BY 4.0), changed, and the
heights of the ground from the same Copernicus WorldDEM-30 as at
Constantinople, with the same terms. The texts, landmarks, shores and
outlines in `content/ephesus/` are the atlas's own.

The houses, streets, waters, fields and trees of Havana (`havana/` in a release)
are derived from OpenStreetMap, under the Open Database License, and so are
these. Many of today's houses, above all in Regla, Guanabacoa, San Miguel del
Padrón and the south, follow outlines of Microsoft's GlobalMLBuildingFootprints
(release 2026-11-12, https://github.com/microsoft/GlobalMLBuildingFootprints),
changed. Microsoft shares them under the Community Data License Agreement –
Permissive – Version 2.0. Its text is in `LICENSES/CDLA-Permissive-2.0.txt` and
at https://cdla.dev/permissive-2-0/, and must stay available to whoever gets
these outlines. The heights and years of many of today's houses come from
GHS-BUILT-H and GHS-BUILT-S R2023A (European Commission, Joint Research Centre,
CC BY 4.0), changed, and the heights of the ground from the same Copernicus
WorldDEM-30 as at Constantinople, with the same terms. The texts, landmarks and
outlines in `content/havana/` are the atlas's own.

The houses, streets, cliffs and trees of Petra (`petra/` in a release) are
derived from OpenStreetMap and from the buildings of the Overture Maps
Foundation (release 2026-12-16.0), which joins those of OpenStreetMap and
Microsoft. Overture offers them under the Open Database License, and so are
these. The years of many of today's houses and their heights come from
GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, Joint Research Centre,
CC BY 4.0), changed, and the heights of the ground from the same Copernicus
WorldDEM-30 as at Constantinople, with the same terms, changed: cliffs are made
steeper and gorges cut. The texts, landmarks and outlines in `content/petra/`
are the atlas's own.

The houses, streets, waters, fields and trees of Mohenjo-daro (`mohenjo_daro/`
in a release) are derived from OpenStreetMap and from the buildings of the
Overture Maps Foundation, which joins data of OpenStreetMap, Google Open
Buildings and Microsoft. Overture offers them under the Open Database License,
and so are these. The years of many of today's houses come from GHS-BUILT-S
R2023A (European Commission, Joint Research Centre, CC BY 4.0), changed, and the
heights of the ground from the same Copernicus WorldDEM-30 as at Constantinople,
with the same terms. The texts, landmarks and outlines in
`content/mohenjo_daro/` are the atlas's own.

The houses, streets, waters, fields and trees of Teotihuacan (`teotihuacan/` in a
release) are derived from OpenStreetMap and from the buildings of the Overture
Maps Foundation, which joins data of OpenStreetMap, Google Open Buildings and
Microsoft. Overture offers them under the Open Database License, and so are
these. The heights and years of many of today's houses come from GHS-BUILT-H and
GHS-BUILT-S R2023A (European Commission, Joint Research Centre, CC BY 4.0),
changed, and the heights of the ground from the same Copernicus WorldDEM-30 as at
Constantinople, with the same terms. How far the ancient city reached is read by
eye from figure 1 of N. Sugiyama, S. Sugiyama, T. Catignani, A. Z. Chase and
J. C. Fernandez-Diaz, "Humans as geomorphic agents: Lidar detection of the past,
present and future of the Teotihuacan Valley, Mexico", PLOS ONE 16(9), 2021,
e0257550, CC BY 4.0, changed. The texts, landmarks and outlines in
`content/teotihuacan/` are the atlas's own.

The houses, streets, waters and trees of Varanasi (`varanasi/` in a release) are
derived from OpenStreetMap and from the buildings of the Overture Maps
Foundation, which joins data of OpenStreetMap, Google Open Buildings and
Microsoft. Overture offers them under the Open Database License, and so are
these. The heights and years of many of today's houses come from GHS-BUILT-H and
GHS-BUILT-S R2023A (European Commission, Joint Research Centre, CC BY 4.0),
changed, and the heights of the ground from the same Copernicus WorldDEM-30 as at
Constantinople, with the same terms. The texts, landmarks and outlines in
`content/varanasi/` are the atlas's own.

The ruins' places, paths, waters and forest of Tikal (`tikal/` in a release) are
derived from OpenStreetMap, and its houses of today from Overture Maps (with data
from OpenStreetMap, Google Open Buildings, CC BY 4.0, and Microsoft ML Buildings),
and are offered under the Open Database License as well. The years of today's
houses come from GHS-BUILT-S R2023A (European Commission, Joint Research Centre,
CC BY 4.0), changed, and the heights of the ground from the same Copernicus
WorldDEM-30 as at Constantinople, with the same terms. The texts, landmarks and
outlines in `content/tikal/` are the atlas's own.

The ruins' places, streets, rivers and forest of Palenque (`palenque/` in a
release) are derived from OpenStreetMap, and its houses of today from Overture
Maps (with data from OpenStreetMap, Google Open Buildings, CC BY 4.0, and
Microsoft ML Buildings), and are offered under the Open Database License as well.
The years and heights of today's houses come from GHS-BUILT-S and GHS-BUILT-H
R2023A (European Commission, Joint Research Centre, CC BY 4.0), changed, and the
heights of the ground from the same Copernicus WorldDEM-30 as at Constantinople,
with the same terms. The texts, landmarks and outlines in `content/palenque/` are
the atlas's own. The counts of buildings in each part of the city are those that
Edwin Barnhart published in 2001; his map was not copied.

The houses, streets, ruins, shores and trees of Pompeii and the towns under
Vesuvius (`pompeii/` in a release) are derived from OpenStreetMap, under the Open
Database License, and so are these. The heights of the ground come from TINITALY
1.1 (INGV, CC BY 4.0), the ages of many of today's houses from Istat's census of
2011 (CC BY 4.0), and the years and heights of houses built after 1975 from
GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, Joint Research Centre,
CC BY 4.0), all changed. The texts, landmarks and outlines in `content/pompeii/`
are the atlas's own.

The houses, streets, waters and trees of Cahokia and St. Louis (`cahokia/` in a
release) are derived from OpenStreetMap and from the buildings of the Overture
Maps Foundation, which joins data of OpenStreetMap, Microsoft and Esri Community
Maps. The first two are under the Open Database License, and so are these. The
outlines of Esri Community Maps contributors are under CC BY 4.0, changed. The
heights of the ground come from the 3D Elevation Program of the U.S. Geological
Survey, in the public domain, and the years and heights of many of today's
houses from GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, Joint
Research Centre, CC BY 4.0), changed. The texts, landmarks and outlines in
`content/cahokia/` are the atlas's own.

The houses, streets, waters, fields and trees of Ur (`ur/` in a release) are
derived from OpenStreetMap and from the buildings of the Overture Maps
Foundation, which joins data of OpenStreetMap and Microsoft. Overture offers
them under the Open Database License, and so are these. The city wall, the
harbours and the holy quarter follow the plan "Ur plan.png" by Zunkir on
Wikimedia Commons (CC BY-SA 3.0). The years of many of today's houses come from
GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, Joint Research Centre,
CC BY 4.0), changed, and the heights of the ground from the same Copernicus
WorldDEM-30 as at Constantinople, with the same terms. The texts, landmarks,
canals and outlines in `content/ur/` are the atlas's own.

The walls and the clay pits of Great Zimbabwe (`great_zimbabwe/` in a release)
are traced from figure 6 of I. Pikirayi, F. Sulas, B. Nxumalo, M. E. Sagiya, D.
Stott, S. M. Kristiansen, S. Chirikure and T. Musindo, "Climate-smart harvesting
and storing of water: The legacy of dhaka pits at Great Zimbabwe", Anthropocene
40 (2022) 100357, https://doi.org/10.1016/j.ancene.2022.100357, CC BY 4.0,
changed. The ground that people lived on in each period follows figure 2 of S.
Chirikure and others, "What was the population of Great Zimbabwe (CE1000 -
1800)?", PLoS ONE 12 (2017) e0178335,
https://doi.org/10.1371/journal.pone.0178335, CC BY 4.0, changed. Measurements
come from R. N. Hall, "Great Zimbabwe" (1905), in the public domain. Today's
houses, roads and waters are derived from OpenStreetMap and from the
buildings of the Overture Maps Foundation, which joins data of OpenStreetMap,
Google Open Buildings and Microsoft. Overture offers them under the Open
Database License, and so are these. The heights of the ground come from the same
Copernicus WorldDEM-30 as at Constantinople, with the same terms, changed. The
texts, landmarks and outlines in `content/great_zimbabwe/` are the atlas's own.

The houses, streets and trees of Palmyra (`palmyra/` in a release) are derived
from OpenStreetMap and from the buildings of Overture Maps (OpenStreetMap and
Microsoft ML Buildings), both under the Open Database License, and so are these. The late
Roman wall, the outer wall, the village around the Temple of Bel, the first new
town, the palm groves and the gardens follow the map "Palmyre", 1:10,000, by the
Bureau topographique des troupes du Levant of 1939 (Bibliothèque nationale de
France, public domain). The heights of the ground come from the same Copernicus
WorldDEM-30 as at Constantinople, with the same terms, changed, and the years and
heights of houses built after 1975 from GHS-BUILT-S and GHS-BUILT-H R2023A
(European Commission, Joint Research Centre, CC BY 4.0), changed. The texts,
landmarks and outlines in `content/palmyra/` are the atlas's own, under CC BY-SA
4.0.

The houses, streets, water and trees of Antioch (`antioch/` in a release) are
derived from OpenStreetMap and from the buildings of Overture Maps
(OpenStreetMap and Microsoft ML Buildings), both under the Open Database License,
and so are these. The walls, the island, the lost arm of the river and the places
of most ancient buildings follow the plan "Antioch on the Orontes" by
UndercoverClassicist, and the medieval gates and the wall by the river the plan
"Antiochia 1098" by محک, both on Wikimedia Commons under CC BY-SA 4.0, changed.
The heights of the ground come from the same Copernicus WorldDEM-30 as at
Constantinople, with the same terms, changed, and the years and heights of houses
built after 1975 from GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission,
Joint Research Centre, CC BY 4.0), changed. The texts, landmarks and outlines in
`content/antioch/` are the atlas's own, under CC BY-SA 4.0.

The houses, streets, water and trees of Tyre (`tyre/` in a release) are derived
from OpenStreetMap under the Open Database License, and so are these. The heights
of the ground come from the same Copernicus WorldDEM-30 as at Constantinople,
with the same terms, changed, and the years and heights of houses built after
1975 from GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, Joint Research
Centre, CC BY 4.0), changed. The texts, landmarks and outlines in `content/tyre/`
are the atlas's own, under CC BY-SA 4.0.

The houses, streets, waters, walls and trees of Thebes and Luxor (`thebes/` in a
release) are derived from OpenStreetMap and from the buildings of the Overture
Maps Foundation, which joins data of OpenStreetMap, Microsoft and Google. Both
are under the Open Database License, and so are these. The heights and years of
many of today's houses come from GHS-BUILT-H and GHS-BUILT-S R2023A (European
Commission, Joint Research Centre, CC BY 4.0), changed, and the heights of the
ground from the same Copernicus WorldDEM-30 as at Constantinople, with the same
terms. The texts, landmarks and outlines in `content/thebes/` are the atlas's
own.

The ruins' places, paths and waters of Chichen Itza (`chichen_itza/` in a release)
are derived from OpenStreetMap, and its houses of today from Overture Maps (with
data from OpenStreetMap, Google Open Buildings, CC BY 4.0, and Microsoft ML
Buildings), and are offered under the Open Database License as well. The years of
today's houses come from GHS-BUILT-S R2023A (European Commission, Joint Research
Centre, CC BY 4.0), changed, and the heights of the ground from the same
Copernicus WorldDEM-30 as at Constantinople, with the same terms. The texts,
landmarks and outlines in `content/chichen_itza/` are the atlas's own.

The ruins' places, paths and the streets of Santa Elena at Uxmal (`uxmal/` in a
release) are derived from OpenStreetMap, and its houses of today from Overture
Maps (with data from OpenStreetMap, Google Open Buildings, CC BY 4.0, and
Microsoft ML Buildings), and are offered under the Open Database License as
well. The years of today's houses come from GHS-BUILT-S R2023A (European
Commission, Joint Research Centre, CC BY 4.0), changed, and the heights of the
ground from the same Copernicus WorldDEM-30 as at Constantinople, with the same
terms. The texts, landmarks and outlines in `content/uxmal/` are the atlas's
own.

The streets, rivers, parks and railway of Monte Albán and Oaxaca (`monte_alban/`
in a release) are derived from OpenStreetMap, and the houses of today from
Overture Maps (with data from OpenStreetMap, Google Open Buildings, CC BY 4.0,
and Microsoft ML Buildings), and are offered under the Open Database License as
well. The years and heights of today's houses come from GHS-BUILT-S and
GHS-BUILT-H R2023A (European Commission, Joint Research Centre, CC BY 4.0),
changed, and the heights of the ground from the same Copernicus WorldDEM-30 as
at Constantinople, with the same terms. The texts, landmarks and outlines in
`content/monte_alban/` are the atlas's own.

The houses, streets, waters, walls, bridges and trees of Cologne (`cologne/` in
a release) are derived from OpenStreetMap, and are offered under the Open
Database License as well. The years of today's houses come from GHS-BUILT-S
R2023A and the heights of some of them from GHS-BUILT-H R2023A (European
Commission, Joint Research Centre, CC BY 4.0), changed, and the heights of the
ground from the same Copernicus WorldDEM-30 as at Constantinople, with the same
terms. The texts, landmarks and outlines in `content/cologne/` are the atlas's
own, written from the articles of the German Wikipedia (CC BY-SA 4.0) that each
landmark names.

The houses, streets, waters, walls and trees of Samarra (`samarra/` in a
release) are derived from OpenStreetMap and from the buildings of the Overture
Maps Foundation, which joins data of OpenStreetMap and Microsoft. Both are under
the Open Database License, and so are these. Places, sizes and dates of the ruins
follow A. Northedge and D. Kennet, *Archaeological Atlas of Samarra* (British
Institute for the Study of Iraq, 2015), which is cited for these facts; none of
its plans, maps or texts is copied. The heights of the ground come from the same
Copernicus WorldDEM-30 as at Constantinople, with the same terms, changed, and
the years and heights of houses built after 1975 from GHS-BUILT-S and
GHS-BUILT-H R2023A (European Commission, Joint Research Centre, CC BY 4.0),
changed. The texts, landmarks and outlines in `content/samarra/` are the atlas's
own, under CC BY-SA 4.0.

The houses, streets, waters and trees of Corinth (`corinth/` in a release) are
derived from OpenStreetMap and from the buildings of the Overture Maps
Foundation, which joins data of OpenStreetMap and Microsoft, under the Open
Database License, and so are these. The heights of the ground come from the same
Copernicus WorldDEM-30 as at Constantinople, with the same terms, and the years of
many of today's houses from GHS-BUILT-S R2023A (European Commission, Joint
Research Centre, CC BY 4.0), changed. In `content/corinth/`, the city walls,
Acrocorinth, the harbour basin, the direction and spacing of the Roman streets,
Hadrian's aqueduct and the places and plans of many buildings are adapted from
the geographic data of Corinth Excavations, American School of Classical Studies
at Athens, by James Herbst (CC BY-SA 4.0), and the streets of the Ottoman village
from its copy of the plan of 1829 by Peytier and others. The rest of that folder
is the atlas's own. All of it is under CC BY-SA 4.0.

The houses, streets, canals, walls and trees of Merv and Bayramaly (`merv/` in a
release) are derived from OpenStreetMap and from the buildings of the Overture
Maps Foundation, which joins data of OpenStreetMap and Microsoft. Both are under
the Open Database License, and so are these. The heights and years of many of
today's houses come from GHS-BUILT-H and GHS-BUILT-S R2023A (European
Commission, Joint Research Centre, CC BY 4.0), changed, and the heights of the
ground from the same Copernicus WorldDEM-30 as at Constantinople, with the same
terms, changed. The texts, landmarks and outlines in `content/merv/` are the
atlas's own.

The houses, streets, canals and trees of Herat (`herat/` in a release) are
derived from OpenStreetMap, under the Open Database License, and so are these.
The heights of the ground come from the same Copernicus WorldDEM-30 as at
Constantinople, with the same terms, and the heights of today's houses, and in
part their order in time, from GHS-BUILT-H and GHS-BUILT-S R2023A (European
Commission, Joint Research Centre, CC BY 4.0), all changed. The texts, landmarks
and outlines in `content/herat/` are the atlas's own.

The houses, streets, river and trees of Aleppo (`aleppo/` in a release) are
derived from OpenStreetMap, under the Open Database License, and so are these.
The heights of the ground come from the same Copernicus WorldDEM-30 as at
Constantinople, with the same terms, and the heights of today's houses, and in
part their order in time, from GHS-BUILT-H and GHS-BUILT-S R2023A (European
Commission, Joint Research Centre, CC BY 4.0), all changed. The texts, landmarks
and outlines in `content/aleppo/` are the atlas's own.

The houses, streets, canals and trees of Bruges (`bruges/` in a release) are
derived from OpenStreetMap, under the Open Database License, and so are these.
The heights of the ground and the roofs come from the Digitaal Hoogtemodel
Vlaanderen II (source: Digitaal Vlaanderen) and the years of listed buildings
from the Inventaris Onroerend Erfgoed (source: agentschap Onroerend Erfgoed),
both under the Flemish free open data licence, and the ages of the outer suburbs
from GHS-BUILT-S R2023A (European Commission, Joint Research Centre, CC BY 4.0),
all changed. The texts, landmarks and outlines in `content/bruges/` are the
atlas's own.

The houses, streets, river, walls and trees of Florence (`florence/` in a
release) are derived from OpenStreetMap, under the Open Database License, and so
are these. The heights of the ground come from TINITALY 1.1 (INGV, CC BY 4.0),
the ages of many of today's houses from Istat's census of 2011 (CC BY 4.0), and
the heights of houses built after 1935 from GHS-BUILT-H R2023A (European
Commission, Joint Research Centre, CC BY 4.0), all changed. The texts, landmarks
and outlines in `content/florence/` are the atlas's own.

The houses, streets, walls and trees of Siena (`siena/` in a release) are
derived from OpenStreetMap, under the Open Database License, and so are these.
The heights of the ground come from TINITALY 1.1 (INGV, CC BY 4.0), the ages of
many of today's houses from Istat's census of 2011 (CC BY 4.0), and the heights
of houses built after 1935 from GHS-BUILT-H R2023A (European Commission, Joint
Research Centre, CC BY 4.0), all changed. The texts, landmarks and outlines in
`content/siena/` are the atlas's own.

The houses, streets, shores, walls and trees of Genoa (`genoa/` in a release)
are derived from OpenStreetMap, under the Open Database License, and so are
these. The heights of the ground come from TINITALY 1.1 (INGV, CC BY 4.0), the
ages of many of today's houses from Istat's census of 2011 (CC BY 4.0), and the
heights and some years of houses built after 1935 from GHS-BUILT-H and
GHS-BUILT-S R2023A (European Commission, Joint Research Centre, CC BY 4.0), all
changed. The texts, landmarks and
outlines in `content/genoa/` are the atlas's own.

The houses, streets, coasts, rivers, walls and trees of Ravenna (`ravenna/` in a
release) are derived from OpenStreetMap, under the Open Database License, and so
are these. The heights of the ground come from TINITALY 1.1 (INGV, CC BY 4.0),
the ages of many of today's houses from Istat's census of 2011 (CC BY 4.0), and
the heights and some years of houses built after 1935 from GHS-BUILT-H and
GHS-BUILT-S R2023A (European Commission, Joint Research Centre, CC BY 4.0), all
changed. The texts, landmarks and outlines in `content/ravenna/` are the atlas's
own. Its old coasts, rivers and canals follow, by eye, the maps in Enrico
Cirelli, Roma sul mare e il porto augusteo di Classe, and in Michele Abballe,
Fiumi, valli e litorali tra Lamone e Savio.

The houses, streets, shores and trees of Tunis and Carthage (`tunis/` in a
release) are derived from OpenStreetMap and from the buildings of the Overture
Maps Foundation, which joins data of OpenStreetMap, Microsoft and Google. Both
are under the Open Database License, and so are these. The heights and years of
many of today's houses come from GHS-BUILT-H and GHS-BUILT-S R2023A (European
Commission, Joint Research Centre, CC BY 4.0), changed, and the heights of the
ground from the same Copernicus WorldDEM-30 as at Constantinople, with the same
terms. The texts, landmarks and outlines in `content/tunis/` are the atlas's

The houses, streets, waters, walls and trees of Nanjing (`nanjing/` in a
release) are derived from OpenStreetMap, whose map of Beijing's Forbidden City
gives the halls of the Ming palace, and from the buildings of the Overture
Maps Foundation, release 2026-12-16.0, which joins data of OpenStreetMap with
the building outlines of Shi, Q., Zhu, J., Liu, Z., Guo, H., Liu, M., Liu, Z.
and Liu, X. (2023), "A first high-quality vector data of buildings in East
Asian countries", doi:10.5281/zenodo.8174931 (CC BY 4.0). Overture offers them
under the Open Database License, and so are these. The heights and years of
many of today's houses come from GHS-BUILT-H and GHS-BUILT-S R2023A (European
Commission, Joint Research Centre, CC BY 4.0), changed, and the heights of the
ground from the same Copernicus WorldDEM-30 as at Constantinople, with the same
terms. The texts, landmarks and outlines in `content/nanjing/` are the atlas's
own.

The houses, streets, ponds and trees of the Kathmandu valley (`kathmandu/` in a
release) are derived from OpenStreetMap, under the Open Database License, and
so are these. The heights of the ground come from the same Copernicus
WorldDEM-30 as at Constantinople, with the same terms, changed, and the years
and heights of many of today's houses from GHS-BUILT-S and GHS-BUILT-H R2023A
(European Commission, Joint Research Centre, CC BY 4.0), changed. The texts,
landmarks and outlines in `content/kathmandu/` are the atlas's own.

The houses, streets, rivers, basins and trees of Marrakesh (`marrakesh/` in a
release) are derived from OpenStreetMap and from the buildings of the Overture
Maps Foundation, which joins data of OpenStreetMap and Microsoft. Both are under
the Open Database License, and so are these. The heights and years of many of
today's houses come from GHS-BUILT-H and GHS-BUILT-S R2023A (European Commission,
Joint Research Centre, CC BY 4.0), changed, and the heights of the ground from the
same Copernicus WorldDEM-30 as at Constantinople, with the same terms. The texts,
landmarks and outlines in `content/marrakesh/` are the atlas's own.

The houses, streets, river and trees of Granada (`granada/` in a release) are
derived from OpenStreetMap, under the Open Database License, and so are these.
The outlines, years and floors of today's buildings in the municipality of
Granada and the 22 around it come from the Spanish cadastre: "Dirección General
del Catastro", CC BY 4.0, changed. The heights of the ground come from the
terrain model MDT05 of the Instituto Geográfico Nacional: "MDT05 CC BY 4.0
scne.es", changed. The years and heights of the houses beyond those
municipalities come from GHS-BUILT-S and GHS-BUILT-H R2023A (European
Commission, Joint Research Centre, CC BY 4.0), changed. The texts, landmarks
and outlines in `content/granada/` are the atlas's own.

The houses, streets, walls, old courses of the Ravi and trees of Lahore
(`lahore/` in a release) are derived from OpenStreetMap and from the buildings
of the Overture Maps Foundation, which joins data of OpenStreetMap, Microsoft
and Google. Both are under the Open Database License, and so are these. The
heights and years of many of today's houses come from GHS-BUILT-H and
GHS-BUILT-S R2023A (European Commission, Joint Research Centre, CC BY 4.0),
changed, and the heights of the ground from the same Copernicus WorldDEM-30 as
at Constantinople, with the same terms. The texts, landmarks and outlines in
`content/lahore/` are the atlas's own.

The houses, streets, waters, walls and trees of Edinburgh (`edinburgh/` in a
release) are derived from OpenStreetMap, under the Open Database License, and
so are these. The heights of the ground come from the LiDAR for Scotland Phase 5
digital terrain model, Crown copyright Scottish Government and Fugro (2021), and
from OS Terrain 50, contains OS data © Crown copyright and database right 2026,
both changed and licensed under the Open Government Licence v3.0. The years and
heights of houses built after 1975 come from GHS-BUILT-S and GHS-BUILT-H R2023A
(European Commission, Joint Research Centre, CC BY 4.0), changed. The texts,
landmarks and outlines in `content/edinburgh/` are the atlas's own.

The houses, streets, water and trees of Timbuktu (`timbuktu/` in a release) are
derived from OpenStreetMap and from the outlines of buildings of Overture Maps
(release 2026-12-16.0, Overture Maps Foundation), which joins those of
OpenStreetMap and Microsoft. Both are under the Open Database License, and so
are these. The heights of the ground come from the same Copernicus WorldDEM-30
as at Constantinople, with the same terms, changed, and the years and heights of
many of today's houses from GHS-BUILT-S and GHS-BUILT-H R2023A (European
Commission, Joint Research Centre, CC BY 4.0), changed. The texts, landmarks and
outlines in `content/timbuktu/` are the atlas's own.

The houses, streets, waters, walls and trees of Dublin (`dublin/` in a release)
are derived from OpenStreetMap, under the Open Database License, and so are
these. The years of many of today's buildings come from the National Inventory
of Architectural Heritage: "Copyright Government of Ireland", licensed under CC
BY 4.0, changed. The heights of the ground come from the same Copernicus
WorldDEM-30 as at Constantinople, with the same terms, changed, and the years
and heights of houses built after 1975 from GHS-BUILT-S and GHS-BUILT-H R2023A
(European Commission, Joint Research Centre, CC BY 4.0), changed. The texts,
landmarks and outlines in `content/dublin/` are the atlas's own.

The houses, streets, waters, walls and trees of Hangzhou (`hangzhou/` in a
release) are derived from OpenStreetMap and from the buildings of the Overture
Maps Foundation, release 2026-12-16.0, which joins data of OpenStreetMap with the
building outlines of Shi, Q., Zhu, J., Liu, Z., Guo, H., Liu, M., Liu, Z. and
Liu, X. (2023), "A first high-quality vector data of buildings in East Asian
countries", doi:10.5281/zenodo.8174931 (CC BY 4.0). Overture offers them under
the Open Database License, and so are these. The heights and years of many of
today's houses come from GHS-BUILT-H and GHS-BUILT-S R2023A (European
Commission, Joint Research Centre, CC BY 4.0), changed, and the heights of the
ground from the same Copernicus WorldDEM-30 as at Constantinople, with the same
terms. The texts, landmarks and outlines in `content/hangzhou/` are the atlas's
own.

The houses, streets, waters, walls and trees of Shanghai (`shanghai/` in a
release) are derived from OpenStreetMap and from the buildings of the Overture
Maps Foundation, release 2026-12-16.0, with the same data of OpenStreetMap and of
Shi and others (2023) as at Hangzhou, under the Open Database License, and so are
these. The heights and years of many of today's houses come from GHS-BUILT-H and
GHS-BUILT-S R2023A (European Commission, Joint Research Centre, CC BY 4.0),
changed, and the heights of the ground from the same Copernicus WorldDEM-30 as at
Constantinople, with the same terms. The texts, landmarks and outlines in
`content/shanghai/` are the atlas's own.

The houses, streets, waters, walls and trees of Hong Kong (`hong_kong/` in a
release) are derived from OpenStreetMap and from the buildings of the Overture
Maps Foundation, release 2026-12-16.0, with the same data of OpenStreetMap and of
Shi and others (2023) as at Hangzhou, under the Open Database License, and so are
these. The shores of earlier years and some 3,000 houses that are gone come from
OpenHistoricalMap (CC0), changed. The heights and years of many of today's houses
come from GHS-BUILT-H and GHS-BUILT-S R2023A (European Commission, Joint Research
Centre, CC BY 4.0), changed, and the heights of the ground from the same
Copernicus WorldDEM-30 as at Constantinople, with the same terms, changed. The
texts, landmarks and outlines in `content/hong_kong/` are the atlas's own.

The houses, streets, waters, walls and trees of Warsaw (`warsaw/` in a release)
are derived from OpenStreetMap, under the Open Database License, and so are
these. The heights of the ground come from the terrain model NMT of Główny
Urząd Geodezji i Kartografii (CC BY 4.0), changed: "Opracowano na podstawie
materiałów państwowego zasobu geodezyjnego i kartograficznego". Where its
sheets end, they come from the same Copernicus WorldDEM-30 as at
Constantinople, with the same terms, changed. The years and heights of houses
built after 1975 come from GHS-BUILT-S and GHS-BUILT-H R2023A (European
Commission, Joint Research Centre, CC BY 4.0), changed. The texts, landmarks
and outlines in `content/warsaw/` are the atlas's own.

The houses, streets, walls and trees of Vilnius (`vilnius/` in a release) are
derived from OpenStreetMap (Open Database License, and so are these). They are
changed: given years by rule and turned into the houses of earlier times. The
heights and years of many of today's houses come from GHS-BUILT-H and GHS-BUILT-S
R2023A (European Commission, Joint Research Centre, CC BY 4.0), changed, and the
heights of the ground from the same Copernicus WorldDEM-30 as at Constantinople,
with the same terms. The texts, landmarks and outlines in `content/vilnius/` are
the atlas's own.

The houses, streets, canals and trees of Lima (`lima/` in a release) are derived
from OpenStreetMap and from the buildings of the Overture Maps Foundation, which
joins data of OpenStreetMap, Google and Microsoft. Both are under the Open
Database License, and so are these. The heights and years of many of today's
houses come from GHS-BUILT-H and GHS-BUILT-S R2023A (European Commission, Joint
Research Centre, CC BY 4.0), changed, and the heights of the ground from the same
Copernicus WorldDEM-30 as at Constantinople, with the same terms. The texts,
landmarks and outlines in `content/lima/` are the atlas's own.

The houses, streets, coast, river, canals and trees of Chan Chan and Trujillo
(`chan_chan/` in a release) are derived from OpenStreetMap and from the buildings
of the Overture Maps Foundation, which joins data of OpenStreetMap, Google and
Microsoft. Both are under the Open Database License, and so are these. The
heights and years of many of today's houses come from GHS-BUILT-H and
GHS-BUILT-S R2023A (European Commission, Joint Research Centre, CC BY 4.0),
changed, and the heights of the ground from the same Copernicus WorldDEM-30 as at
Constantinople, with the same terms, changed. The texts, landmarks and outlines
in `content/chan_chan/` are the atlas's own.

The houses, streets, waters, walls and trees of Amarna and the valley beside it
(`amarna/` in a release) are derived from OpenStreetMap and from the buildings
of the Overture Maps Foundation, which joins data of OpenStreetMap, Google and
Microsoft. Both are under the Open Database License, and so are these. The
heights and years of many of today's houses come from GHS-BUILT-H and
GHS-BUILT-S R2023A (European Commission, Joint Research Centre, CC BY 4.0),
changed, and the heights of the ground from the same Copernicus WorldDEM-30 as
at Constantinople, with the same terms, changed. The texts, landmarks and
outlines in `content/amarna/` are the atlas's own. They draw on the pages of the
Amarna Project, of which no plan or picture was copied.

The houses, streets, waters, walls and trees of Abydos in Upper Egypt and the
valley beside it (`abydos/` in a release) are derived from OpenStreetMap and from
the buildings of the Overture Maps Foundation, which joins data of OpenStreetMap,
Google and Microsoft. Both are under the Open Database License, and so are these.
The heights and years of many of today's houses come from GHS-BUILT-H and
GHS-BUILT-S R2023A (European Commission, Joint Research Centre, CC BY 4.0),
changed, and the heights of the ground from the same Copernicus WorldDEM-30 as
at Constantinople, with the same terms, changed. The texts, landmarks and
outlines in `content/abydos/` are the atlas's own. They draw on the pages of the
excavators and of the Penn Museum, of which no plan or picture was copied.

The houses, roads, river and trees of Caral and the Supe valley (`caral/` in a
release) are derived from OpenStreetMap and from the buildings of the Overture
Maps Foundation, which joins data of OpenStreetMap, Google and Microsoft. Both
are under the Open Database License, and so are these. The heights and years of
many of today's houses come from GHS-BUILT-H and GHS-BUILT-S R2023A (European
Commission, Joint Research Centre, CC BY 4.0), changed, and the heights of the
ground from the same Copernicus WorldDEM-30 as at Constantinople, with the same
terms, changed. The texts, landmarks and outlines in `content/caral/` are the
atlas's own.

The houses, streets, river and trees of Quito (`quito/` in a release) are
derived from OpenStreetMap and from the buildings of the Overture Maps
Foundation, which joins data of OpenStreetMap, Google and Microsoft. Both are
under the Open Database License, and so are these. The heights and years of many
of today's houses come from GHS-BUILT-H and GHS-BUILT-S R2023A (European
Commission, Joint Research Centre, CC BY 4.0), changed, and the heights of the
ground from the same Copernicus WorldDEM-30 as at Constantinople, with the same
terms, changed. The texts, landmarks and outlines in `content/quito/` are the
atlas's own.

The houses, walls, ways and trees of Machu Picchu (`machu_picchu/` in a release)
are derived from OpenStreetMap, under the Open Database License, and so are
these. The years and heights of today's houses come from GHS-BUILT-S and
GHS-BUILT-H R2023A (European Commission, Joint Research Centre, CC BY 4.0),
changed, and the heights of the ground from the same Copernicus WorldDEM-30 as
at Constantinople, with the same terms. The texts, landmarks and outlines in
`content/machu_picchu/` are the atlas's own.

The houses, streets, ponds, walls and trees of Hattusa (`hattusa/` in a
release) are derived from OpenStreetMap and from the buildings of the Overture
Maps Foundation, which joins data of OpenStreetMap and Microsoft. Both are under
the Open Database License, and so are these. The lines of the city walls and the
places of the buildings of Büyükkale follow plans by Klaus-Peter Simon on
Wikimedia Commons ("Hattusa Plan 01.jpg" to "Hattusa Plan 04.jpg" and
"Büyükkale Plan.jpg"), CC BY-SA 3.0, changed: traced and set on the ground. The
heights of the ground come from the same Copernicus WorldDEM-30 as at
Constantinople, with the same terms, and the years of today's houses from
GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, Joint Research Centre,
CC BY 4.0), changed. The texts, landmarks and outlines in `content/hattusa/`
are the atlas's own, under CC BY-SA 4.0.

The houses, streets, canals and trees of Kaifeng (`kaifeng/` in a release) are
derived from OpenStreetMap and from the buildings of the Overture Maps
Foundation, which joins data of OpenStreetMap with the building outlines of Shi
et al. (2023), the same as at Xi'an, with the same terms. Overture offers them
under the Open Database License, and so are these. The heights and years of
many of today's houses come from GHS-BUILT-H and GHS-BUILT-S R2023A (European
Commission, Joint Research Centre, CC BY 4.0), changed, and the heights of the
ground from the same Copernicus WorldDEM-30 as at Constantinople, with the same
terms. The texts, landmarks and outlines in `content/kaifeng/` are the atlas's
own.

The houses, streets, old shores, filled land and trees of New York
(`new_york/` in a release) are derived from OpenStreetMap, under the Open
Database License, and so are these. The outlines, years and heights of the
buildings of the five boroughs come from the Building Footprints of the City of
New York, Office of Technology and Innovation (NYC Open Data), whose terms put
no restrictions on their use. The atlas edited them: it spreads round years,
joins small houses far from the middle into rows, and leaves out sheds. The
years and heights of houses across the Hudson come from GHS-BUILT-S and
GHS-BUILT-H R2023A (European Commission, Joint Research Centre, CC BY 4.0),
changed, and the heights of the ground from the 3D Elevation Program of the
U.S. Geological Survey, in the public domain. The texts, landmarks and outlines
in `content/new_york/` are the atlas's own.

The houses, streets, rivers, canal, forts and trees of Washington (`washington/`
in a release) are derived from OpenStreetMap, under the Open Database License,
and so are these. The years and storeys of today's buildings in the District of
Columbia come from "Historic Data on DC Buildings" of the DC Office of Planning,
Historic Preservation Office, collected by Brian Kraft, from Open Data DC (CC BY
4.0), changed. The heights of the ground come from the 3D Elevation Program of
the U.S. Geological Survey, which is in the public domain. The years and heights
of the houses beyond the District come from GHS-BUILT-S and GHS-BUILT-H R2023A (European
Commission, Joint Research Centre, CC BY 4.0), changed. The texts, landmarks and
outlines in `content/washington/` are the atlas's own.

The houses, streets, waters and trees of Los Angeles (`los_angeles/` in a
release) are derived from OpenStreetMap, under the Open Database License, and
so are these. Many of its building outlines, heights and years were imported
into OpenStreetMap from Los Angeles County's LARIAC outlines and the county
assessor's roll. The heights of the ground come from the 3D Elevation Program of
the U.S. Geological Survey, in the public domain. The years and heights of houses
without a year come from GHS-BUILT-S and GHS-BUILT-H R2023A (European
Commission, Joint Research Centre, CC BY 4.0), changed. The texts, landmarks and
outlines in `content/los_angeles/` are the atlas's own.

The houses, streets, waters, walls and trees of New Orleans (`new_orleans/` in a
release) are derived from OpenStreetMap, under the Open Database License, and so
are these. The heights of the ground come from the 1/3 arc-second digital
elevation model of the U.S. Geological Survey's 3D Elevation Program, which is in
the public domain. The years and heights of houses built after 1975 come from
GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, Joint Research Centre,
CC BY 4.0), changed. The texts, landmarks and outlines in `content/new_orleans/`
are the atlas's own.

The houses, streets, waters and trees of Miami (`miami/` in a release) are
derived from OpenStreetMap, under the Open Database License, and from
Miami-Dade County's map of building outlines and its property appraiser's roll,
public records of the county that it publishes as open data without a licence and
without warranty. The older shores of Biscayne Bay come from the surveys of the
U.S. Coast and Geodetic Survey and of NOAA's National Geodetic Survey, changed, and
the heights of the ground from the 3D Elevation Program of the U.S. Geological
Survey. Both are in the public domain. The years and heights of houses without a
year come from GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, Joint
Research Centre, CC BY 4.0), changed. The houses, streets, waters and trees are
under the Open Database License. The texts, landmarks and outlines in
`content/miami/` are the atlas's own, but for the shores in `surveys.yaml`, which
are in the public domain.

The houses, streets, waters and trees of Uppsala (`uppsala/` in a release) are
derived from OpenStreetMap, © OpenStreetMap contributors, under the Open Database
License, and so are these. The heights and years of many of today's houses come
from GHS-BUILT-H and GHS-BUILT-S R2023A (European Commission, Joint Research
Centre, CC BY 4.0), changed, and the heights of the ground and the old shores
from the same Copernicus WorldDEM-30 as at Constantinople, with the same terms.
The texts, landmarks and outlines in `content/uppsala/` are the atlas's own.

The houses, streets, waters and trees of Hillerød (`hillerod/` in a release) are
derived from OpenStreetMap, under the Open Database License, and so are these.
The heights of the ground come from the same Copernicus WorldDEM-30 as at
Constantinople, with the same terms, changed, and the years and heights of houses
built after 1975 from GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission,
Joint Research Centre, CC BY 4.0), changed. The texts, landmarks and outlines in
`content/hillerod/` are the atlas's own.

The houses, streets, waters and trees of Umeå (`umea/` in a release) are derived
from OpenStreetMap, under the Open Database License, and so are these. The
heights of the ground and the old shores come from the same Copernicus
WorldDEM-30 as at Constantinople, with the same terms. The years and heights of
houses without a year come from GHS-BUILT-S and GHS-BUILT-H R2023A (European
Commission, Joint Research Centre, CC BY 4.0), changed. The levels of the sea
before today are fitted to the shore displacement model of the Geological Survey
of Sweden (SGU, CC0) and to the land uplift that SMHI gives for Holmsund. The
texts, landmarks and outlines in `content/umea/` are the atlas's own.

The houses, streets, waters, walls and trees of Nineveh and Mosul (`nineveh/` in
a release) are derived from OpenStreetMap and from the buildings of the Overture
Maps Foundation, which joins data of OpenStreetMap and Microsoft. Both are under
the Open Database License, and so are these. The gates of Nineveh, its royal
road and the old bed of the Tigris follow plans on Wikimedia Commons by Fredarch
and Zunkir (both CC BY-SA 3.0), changed, and the wall of Mosul was compared with
Carsten Niebuhr's plan of 1766 (public domain). The walls of Nineveh and the
heights of the ground come from the same Copernicus WorldDEM-30 as at
Constantinople, with the same terms, changed, and the years and heights of houses
built after 1975 from GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission,
Joint Research Centre, CC BY 4.0), changed. The texts, landmarks and outlines in
`content/nineveh/` are the atlas's own, under CC BY-SA 4.0.

The houses, streets, shores and trees of Syracuse (`syracuse/` in a release) are
derived from OpenStreetMap, under the Open Database License, and so are these.
The heights of the ground come from TINITALY 1.1 (INGV, CC BY 4.0), the ages of
many of today's houses from Istat's census of 2011 (CC BY 4.0), and the years and
heights of houses built after 1975 from GHS-BUILT-S and GHS-BUILT-H R2023A
(European Commission, Joint Research Centre, CC BY 4.0), all changed. The texts,
landmarks and outlines in `content/syracuse/` are the atlas's own.

The houses, streets, streams, walls and trees of Mycenae and the plain of Argos
(`mycenae/` in a release) are derived from OpenStreetMap and from the buildings
of the Overture Maps Foundation, which joins data of OpenStreetMap and
Microsoft. Overture offers them under the Open Database License, and so are
these. The walls of Mycenae follow the plans "Mycenae fortifications 1st
enceinte.svg", "2nd" and "3rd" by Martin Leveneur, and its tombs "Late Bronze
Age Tombs at Mycenae.svg" by UndercoverClassicist, both under CC BY-SA 4.0, and
the walls of Tiryns "BurchtTiryns2.JPG" by Napoleon Vier, under CC BY-SA 3.0, all
on Wikimedia Commons and changed. The years of many of today's houses come from
GHS-BUILT-S R2023A (European Commission, Joint Research Centre, CC BY 4.0),
changed, and the heights of the ground from the same Copernicus WorldDEM-30 as
at Constantinople, with the same terms. The texts, landmarks, shores and
outlines in `content/mycenae/` are the atlas's own, under CC BY-SA 4.0.

The houses, streets, walls, waters and trees of Knossos and Heraklion
(`knossos/` in a release) are derived from OpenStreetMap and from the buildings
of the Overture Maps Foundation (release 2026-12-16.0), which joins those of
OpenStreetMap and Microsoft. Overture offers them under the Open Database
License, and so are these. The rooms of the palace are set out from the plan
that OpenStreetMap's mappers drew over the excavation, and the bastions,
curtains, churches and arsenals of Candia are its outlines; no published plan of
the palace was traced. The years of many of today's houses and their heights
come from GHS-BUILT-S R2023A (European Commission, Joint Research Centre, CC BY
4.0), changed, and the heights of the ground from the same Copernicus
WorldDEM-30 as at Constantinople, with the same terms. The texts, landmarks,
shores and outlines in `content/knossos/` are the atlas's own.

The houses, streets, waters, fields and trees of Uruk (`uruk/` in a release) are
derived from OpenStreetMap and from the buildings of the Overture Maps
Foundation, which joins data of OpenStreetMap and Microsoft. Overture offers
them under the Open Database License, and so are these. The early buildings of
Eanna and of the district of Anu follow the plans "Eanna5", "Eanna4b",
"Eanna4a", "Eanna3", "Eanna neosumerian" and "Anu district" by Lamassu Design
Gurdjieff, and the temples and courts of the last thousand years the plan "Uruk
seleucide.svg" by Zunkir, all on Wikimedia Commons (CC BY-SA 3.0), changed. The
years of many of today's houses come from GHS-BUILT-S and GHS-BUILT-H R2023A
(European Commission, Joint Research Centre, CC BY 4.0), changed, and the
heights of the ground from the same Copernicus WorldDEM-30 as at Constantinople,
with the same terms, changed. The texts, landmarks, canals and outlines in
`content/uruk/` are the atlas's own, under CC BY-SA 4.0.

The houses, streets, waters, walls and trees of Memphis and its cemeteries
(`memphis/` in a release) are derived from OpenStreetMap and from the buildings
of the Overture Maps Foundation, which joins data of OpenStreetMap, Microsoft
and Google. Both are under the Open Database License, and so are these. The line
of the western arm of the Nile follows in broad lines Eman Ghoneim and others,
"The Egyptian pyramid chain was built along the now abandoned Ahramat Nile
Branch", Communications Earth & Environment 5 (2024), CC BY 4.0. The heights and
years of many of today's houses come from GHS-BUILT-H and GHS-BUILT-S R2023A
(European Commission, Joint Research Centre, CC BY 4.0), changed, and the heights
of the ground from the same Copernicus WorldDEM-30 as at Constantinople, with the
same terms. The texts, landmarks and outlines in `content/memphis/` are the
atlas's own, under CC BY-SA 4.0.

The houses, streets, waters, walls and trees of Susa (`susa/` in a release) are
derived from OpenStreetMap, under the Open Database License, and so are these.
The outlines of the mounds, the temples of the Acropolis, the digs and the edge
of the terrace of Darius follow plans by Zunkir on Wikimedia Commons (CC BY-SA
4.0), changed, and the eastern mound was compared with a map by Udimu (CC BY
3.0). The heights of the ground come from the same Copernicus WorldDEM-30 as at
Constantinople, with the same terms, changed, and the years and heights of houses
built after 1975 from GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission,
Joint Research Centre, CC BY 4.0), changed. The texts, landmarks and outlines in
`content/susa/` are the atlas's own, under CC BY-SA 4.0.

The houses, streets and trees of Hebron (`hebron/` in a release) are derived from
OpenStreetMap and from the buildings of the Overture Maps Foundation (release
2026-12-16.0), which joins those of OpenStreetMap and Microsoft. Overture offers
them under the Open Database License, and so are these. The quarters, pools and
cemeteries of the old town follow the map of Hebron of the Survey of Palestine of
the 1940s and Conrad Schick's plan of 1898, both in the public domain, and the
United Nations' map of the centre of 2011 (OCHA, public domain), all on Wikimedia
Commons. The years of many of today's houses and their heights come from
GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, Joint Research Centre, CC
BY 4.0), changed, and the heights of the ground from the same Copernicus
WorldDEM-30 as at Constantinople, with the same terms. The texts, landmarks and
outlines in `content/hebron/` are the atlas's own, under CC BY-SA 4.0.

The houses, temples, streets, waters and trees of Sukhothai (`sukhothai/` in a
release) are derived from OpenStreetMap and from the buildings of the Overture
Maps Foundation (release 2026-12-16.0), which joins data of OpenStreetMap, Google
Open Buildings (CC BY 4.0) and Microsoft. Overture offers them under the Open
Database License, and so are these. The years of many of today's houses and their
heights come from GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, Joint
Research Centre, CC BY 4.0), changed, and the heights of the ground from the same
Copernicus WorldDEM-30 as at Constantinople, with the same terms, changed. The
texts, landmarks and outlines in `content/sukhothai/` are the atlas's own, under
CC BY-SA 4.0.

The houses, streets, streams, walls and trees of Delphi and its valley (`delphi/`
in a release) are derived from OpenStreetMap and from the buildings of the
Overture Maps Foundation, which joins data of OpenStreetMap and Microsoft.
Overture offers them under the Open Database License, and so are these. The
places of the temples, treasuries, gifts and walls of the two sanctuaries and of
the gymnasium follow plans by Tomisti on Wikimedia Commons, under CC BY-SA 4.0,
changed. The years of many of today's houses come from GHS-BUILT-S R2023A
(European Commission, Joint Research Centre, CC BY 4.0), changed, and the heights
of the ground from the same Copernicus WorldDEM-30 as at Constantinople, with
the same terms, changed. The texts, landmarks, terraces and outlines in
`content/delphi/` are the atlas's own, under CC BY-SA 4.0.

The houses, streets, canals, rivers, walls and trees of Milan (`milan/` in a
release) are derived from OpenStreetMap, under the Open Database License, and so
are these. The heights of houses inside the commune come from the topographic
database (DBT 2020) of the Comune di Milano (CC BY 4.0), and outside it from
GHS-BUILT-H R2023A (European Commission, Joint Research Centre, CC BY 4.0). The
heights of the ground come from TINITALY 1.1 (INGV, CC BY 4.0), and the ages of
many of today's houses from Istat's census of 2011 (CC BY 4.0). All are changed.
The texts, landmarks, canals and outlines in `content/milan/` are the atlas's
own.

The houses, streets, waters and trees of San Francisco (`san_francisco/` in a
release) are derived from OpenStreetMap, © OpenStreetMap contributors, under the
Open Database License, and so are these. The outlines, heights and years of the
houses inside the city come from DataSF of the City and County of San Francisco
(Open Data Commons Public Domain Dedication and License), changed. The older
shores come from the surveys of the U.S. Coast Survey, its successors and NOAA's
National Geodetic Survey, changed, and the heights of the ground from the 3D
Elevation Program of the U.S. Geological Survey. Both are in the public domain.
The years and heights of many houses around the bay come from GHS-BUILT-S and
GHS-BUILT-H R2023A (European Commission, Joint Research Centre, CC BY 4.0),
changed. The texts, landmarks and outlines in `content/san_francisco/` are the
atlas's own, but for the shores in `surveys.yaml`, which are in the public domain.

The houses, streets, streams, reservoirs and trees of Aksum (`aksum/` in a
release) are derived from OpenStreetMap and from the buildings of the Overture
Maps Foundation, which joins data of OpenStreetMap and Google Open Buildings.
Overture offers them under the Open Database License, and so are these. The
heights of the ground come from the same Copernicus WorldDEM-30 as at
Constantinople, with the same terms, changed. The texts, landmarks, ways and
outlines in `content/aksum/` are the atlas's own, under CC BY-SA 4.0.

The houses, streets, canals, waters, boulders and trees of Vijayanagara at Hampi
(`vijayanagara/` in a release) are derived from OpenStreetMap and from the
buildings of the Overture Maps Foundation (release 2026-12-16.0), which joins
data of OpenStreetMap, Google Open Buildings (CC BY 4.0) and Microsoft. Overture
offers them under the Open Database License, and so are these. The heights of the
ground come from the same Copernicus WorldDEM-30 as at Constantinople, with the
same terms, changed. The texts, landmarks and outlines in `content/vijayanagara/`
are the atlas's own, under CC BY-SA 4.0.

The houses, streets, waters and trees of Veliky Novgorod (`novgorod/` in a
release) are derived from OpenStreetMap, under the Open Database License, and so
are these. The heights of the ground come from the same Copernicus WorldDEM-30 as
at Constantinople, with the same terms. The years and heights of houses without a
year come from GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, Joint
Research Centre, CC BY 4.0), changed. The streets before the regular plan and the
places of lost churches follow a plan of the town of 1756, which is in the public
domain. The texts, landmarks and outlines in `content/novgorod/` are the atlas's
own.

The houses, streets, river, walls and trees of Meroë (`meroe/` in a release) are
derived from OpenStreetMap and from the buildings of the Overture Maps
Foundation, which joins data of OpenStreetMap, Microsoft and Google. Both are
under the Open Database License, and so are these. The heights of the ground come
from the same Copernicus WorldDEM-30 as at Constantinople, with the same terms,
changed. Places of buildings were read from the plans in John Garstang's "Meroë,
the City of the Ethiopians" (1911, public domain) and in the nomination of the
site to UNESCO's World Heritage List, as facts, without copying the plans. The
texts, landmarks and outlines in `content/meroe/` are the atlas's own, under
CC BY-SA 4.0.

The houses, streets, streams, fields and trees of Pergamon (`pergamon/` in a
release) are derived from OpenStreetMap and from the buildings of the Overture
Maps Foundation, which joins data of OpenStreetMap and Microsoft. Overture
offers them under the Open Database License, and so are these. The ancient
buildings, walls, streets and terraces and the contour lines of the hill follow
the "Digital Map of Pergamon 2.0" by B. Ludwig, D. Stappmanns and F. Pirson,
German Archaeological Institute (https://doi.org/10.34780/fkop9jry, CC BY 4.0,
https://creativecommons.org/licenses/by/4.0/), changed. The years of many of
today's houses come from GHS-BUILT-S R2023A (European Commission, Joint Research
Centre, CC BY 4.0), changed, and the heights of the ground around the map from
the same Copernicus WorldDEM-30 as at Constantinople, with the same terms,
changed. The texts, landmarks and outlines in `content/pergamon/` are the
atlas's own, under CC BY-SA 4.0.

The houses, streets, rivers and trees of Seville (`seville/` in a release) are
derived from OpenStreetMap, under the Open Database License, and so are these.
The outlines and floors of buildings that OpenStreetMap lacks come from the
Overture Maps Foundation (Open Database License), which has them from the
Instituto Geográfico Nacional (España), CC BY 4.0, and Microsoft ML Buildings,
changed. The heights of the ground come from IGN's terrain model MDT05: "MDT05
CC BY 4.0 scne.es", changed. The river's courses until the 20th century were
drawn from the first edition of its Mapa Topográfico Nacional 1:50.000 ("CC BY
4.0 ign.es") and from its aerial photographs of 1956 and of 1973 to 1986 ("CC BY
4.0 scne.es"), and those before 1100 after the maps in Borja Barrera and others
(2018), Boletín Geológico y Minero 129, 371-420. The years of today's houses are
estimated with GHS-BUILT-S and their heights in part with GHS-BUILT-H R2023A
(European Commission, Joint Research Centre, CC BY 4.0), changed. The texts,
landmarks and outlines in `content/seville/` are the atlas's own.

The houses, streets, waters, walls and trees of Guangzhou (`guangzhou/` in a
release) are derived from OpenStreetMap and from the buildings of the Overture
Maps Foundation (release 2026-12-16.0), which joins those of OpenStreetMap with
the outlines of Shi and others (2023), A first high-quality vector data of
buildings in East Asian countries (CC BY 4.0). Overture offers them under the Open
Database License, and so are these. The years of many of today's houses and their
heights come from GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, Joint
Research Centre, CC BY 4.0), changed, and the heights of the ground from the same
Copernicus WorldDEM-30 as at Constantinople, with the same terms, changed. The
texts, landmarks, banks of the river and outlines in `content/guangzhou/` are the
atlas's own, under CC BY-SA 4.0.

The houses, streets, water and trees of Barcelona (`barcelona/` in a release) are
derived from OpenStreetMap, under the Open Database License, and so are these. The
years of most of today's houses in the municipality are drawn from the counts of
buildings by year of construction and the outlines of the census sections of the
Ajuntament de Barcelona, Open Data BCN (CC BY 4.0), changed. The city names the
Dirección General del Catastro as the source of the counts. The heights of the
ground come from the terrain model MDT05 of the Instituto Geográfico Nacional:
"MDT05 CC BY 4.0 scne.es", changed. The years of the houses beyond the
municipality, and heights where OpenStreetMap has no floors, come from
GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, Joint Research Centre,
CC BY 4.0), changed. The texts, landmarks and outlines in `content/barcelona/` are
the atlas's own.

The houses, streets, waters, walls, bridges and trees of Trier (`trier/` in a
release) are derived from OpenStreetMap, and are offered under the Open Database
License as well. The heights and roofs of today's houses come from the 3D
building model LoD2 of Rhineland-Palatinate and the heights of the ground from
its terrain model DGM1: ©GeoBasis-DE / LVermGeoRP2026, dl-de/by-2-0,
www.lvermgeo.rlp.de [data changed], under the data licence Germany, attribution,
version 2.0 (https://www.govdata.de/dl-de/by-2-0). The ground in Luxembourg comes
from the same Copernicus WorldDEM-30 as at Constantinople, with the same terms,
and the years of many of today's houses from GHS-BUILT-S R2023A (European
Commission, Joint Research Centre, CC BY 4.0), both changed. The Roman streets
follow the plan of Augusta Treverorum by Haselburg-müller on Wikimedia Commons
(CC BY-SA 2.0), drawn anew and changed. The years of the listed houses in
`content/trier/dated.yaml` come from the lists of cultural monuments of the
German Wikipedia (CC BY-SA 4.0), and that file is under the same licence. The
other texts, landmarks and outlines in `content/trier/` are the atlas's own.

The houses, streets, streams, fields and trees of Olympia (`olympia/` in a
release) are derived from OpenStreetMap and from the buildings of the Overture
Maps Foundation, which joins data of OpenStreetMap and Microsoft. Overture
offers them under the Open Database License, and so are these. The places of the
ancient buildings are those that OpenStreetMap's mappers drew. The years of many
of today's houses come from GHS-BUILT-S R2023A (European Commission, Joint
Research Centre, CC BY 4.0), changed, and the heights of the ground from the same
Copernicus WorldDEM-30 as at Constantinople, with the same terms, changed. The
texts, landmarks and outlines in `content/olympia/` are the atlas's own, under
CC BY-SA 4.0.

The houses, streets, streams, fields and trees of Sparta (`sparta/` in a
release) are derived from OpenStreetMap and from the buildings of the Overture
Maps Foundation, which joins data of OpenStreetMap and Microsoft. Overture
offers them under the Open Database License, and so are these. The walls and
lanes of Mystras are those that OpenStreetMap's mappers drew. The years of many
of today's houses come from GHS-BUILT-S R2023A (European Commission, Joint
Research Centre, CC BY 4.0), changed, and the heights of the ground from the same
Copernicus WorldDEM-30 as at Constantinople, with the same terms, changed. The
texts, landmarks and outlines in `content/sparta/` are the atlas's own, under
CC BY-SA 4.0.

The houses, streets, water, fields and trees of Jericho (`jericho/` in a
release) are derived from OpenStreetMap and from the buildings of the Overture
Maps Foundation, which joins data of OpenStreetMap and Microsoft. Overture
offers them under the Open Database License, and so are these. The outline of
Tell es-Sultan and the places of what stands today are those that OpenStreetMap's
mappers drew. The years and heights of many of today's houses come from
GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, Joint Research Centre,
CC BY 4.0), changed, and the heights of the ground from the same Copernicus
WorldDEM-30 as at Constantinople, with the same terms, changed. The texts,
landmarks and outlines in `content/jericho/` are the atlas's own, under
CC BY-SA 4.0.

The houses, streets, waters and trees of Thessaloniki (`thessaloniki/` in a
release) are derived from OpenStreetMap, under the Open Database License, and so
are these. The heights of the ground come from the same Copernicus WorldDEM-30 as
at Constantinople, with the same terms, and the years of many of today's houses
from GHS-BUILT-S R2023A (European Commission, Joint Research Centre, CC BY 4.0),
changed. In `content/thessaloniki/`, the streets and the shore before 1917 are
traced from plans in the public domain, by Antonio Vitali (1871) and Adolf Struck
(1905). The course of the walls and the harbour that are gone follows Struck and
the studies of Georgios Velenis, whose plans are not copied. The texts, landmarks
and outlines are the atlas's own, under CC BY-SA 4.0.

The ruins' places, paths, streams, road and two reservoirs of Calakmul (`calakmul/`
in a release) are derived from OpenStreetMap, and are offered under the Open
Database License as well. The heights of the ground come from the same Copernicus
WorldDEM-30 as at Constantinople, with the same terms, changed. No plan of the city
was traced, because none is under an open licence. The texts, landmarks and
outlines in `content/calakmul/` are the atlas's own, under CC BY-SA 4.0.

The houses, streets, water and trees of Dubrovnik (`dubrovnik/` in a release) are
derived from OpenStreetMap under the Open Database License, and so are these. The
heights of the ground come from the same Copernicus WorldDEM-30 as at
Constantinople, with the same terms, changed, and the years and heights of houses
built after 1975 from GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission,
Joint Research Centre, CC BY 4.0), changed. The texts, landmarks and outlines in
`content/dubrovnik/` are the atlas's own, under CC BY-SA 4.0.

The houses, streets, rivers, walls and trees of York (`york/` in a release) are
derived from OpenStreetMap, under the Open Database License, and so are these.
The heights of the ground come from OS Terrain 50, contains OS data © Crown
copyright and database right 2026, changed. The ages of today's homes follow the
Valuation Office Agency's counts in the areas of the Office for National
Statistics. All three are licensed under the Open Government Licence v3.0. The
years and heights of what was built after 1975 come from GHS-BUILT-S and
GHS-BUILT-H R2023A (European Commission, Joint Research Centre, CC BY 4.0),
changed. The texts, landmarks and outlines in `content/york/` are the atlas's
own, under CC BY-SA 4.0.

The houses, streets, streams, olive groves and trees of Volubilis and Moulay
Idriss Zerhoun (`volubilis/` in a release) are derived from Overture Maps'
buildings theme, which holds data from OpenStreetMap and Microsoft, and from
OpenStreetMap. They are offered under the Open Database License as well. The
heights of the ground come from the same Copernicus WorldDEM-30 as at
Constantinople, with the same terms, and the years and heights of many of today's
houses from GHS-BUILT-S and GHS-BUILT-H R2023A (European Commission, Joint
Research Centre, CC BY 4.0), all changed. Places of houses and walls were read by
eye from the plan on the site of the Volubilis project (sitedevolubilis.org) and
from plans on Wikimedia Commons, and drawn anew. The texts, landmarks and outlines
in `content/volubilis/` are the atlas's own, under CC BY-SA 4.0.

The houses, streets, water and forest of El Tajín, Papantla and Poza Rica
(`el_tajin/` in a release) are derived from OpenStreetMap, and today's houses from
Overture Maps (with data from OpenStreetMap, Google Open Buildings, CC BY 4.0, and
Microsoft ML Buildings), and are offered under the Open Database License as well.
The years and heights of today's houses come from GHS-BUILT-S and GHS-BUILT-H
R2023A (European Commission, Joint Research Centre, CC BY 4.0), changed. The
heights of the ground: Fuente: INEGI, Modelo Digital de Elevación de Alta
Resolución LiDAR, tipo terreno, escala 1:10 000, under INEGI's Términos de Libre
Uso de la Información (https://www.inegi.org.mx/inegi/terminos.html). The atlas has
changed them: it averages them to another grid and sets plazas and terraces level,
so they are not INEGI's heights there. INEGI does not endorse the atlas. Where
INEGI has no chart, the ground comes from the same Copernicus WorldDEM-30 as at
Constantinople, with the same terms. The texts, landmarks and outlines in
`content/el_tajin/` are the atlas's own.

The houses, streets, rivers, walls, bridges and trees of Lyon (`lyon/` in a
release) are derived from OpenStreetMap, and are offered under the Open Database
License as well. Today's houses with their heights and years come from BD TOPO,
and the heights of the ground from RGE ALTI, both by IGN, the French national
institute of geographic and forest information, as served in December 2026,
under the Licence Ouverte 2.0
(https://www.etalab.gouv.fr/licence-ouverte-open-licence/), changed. The years of
some houses come from GHS-BUILT-S R2023A (European Commission, Joint Research
Centre, CC BY 4.0), changed. The texts, landmarks and outlines in
`content/lyon/` are the atlas's own, written from the articles of the French
Wikipedia (CC BY-SA 4.0) that each landmark names.

The houses, streets, rivers, wharves, rail yards and trees of Philadelphia and
Camden (`philadelphia/` in a release) are derived from OpenStreetMap, under the
Open Database License, and so are these. The years of many of today's houses come
from the U.S. Census Bureau's American Community Survey of 2020 to 2024 (table
B25034, public domain) and from GHS-BUILT-S and GHS-BUILT-H R2023A (European
Commission, Joint Research Centre, CC BY 4.0). The heights of the ground come from
the U.S. Geological Survey's 3D Elevation Program (public domain). All are
changed. The texts, landmarks and outlines in `content/philadelphia/` are the
atlas's own.

The houses, streets, waters, walls, bridges and trees of Riga (`riga/` in a
release) are derived from OpenStreetMap, and are offered under the Open Database
License as well. The years, floors and walls of most of today's houses in the
city come from the cadastre of the State Land Service of Latvia (Valsts zemes
dienests, CC BY 4.0), and the heights of the ground from the digital terrain
model of the Latvian Geospatial Information Agency (Latvijas Ģeotelpiskās
informācijas aģentūra, CC BY 4.0), both changed, with the same Copernicus
WorldDEM-30 as at Constantinople where that model has gaps, with the same terms.
The heights and years of other houses come from GHS-BUILT-H and GHS-BUILT-S
R2023A (European Commission, Joint Research Centre, CC BY 4.0), changed. The
Daugava of 1939 in `content/riga/water.json` is traced from the plan "Rīgas plāns
par 1939. gadu" by Miksteips on Wikimedia Commons (CC BY-SA 4.0) and changed, and
that file is under the same licence. The texts, landmarks and other outlines in
`content/riga/` are the atlas's own.

The houses, streets, waters, bridges and trees of Oxford (`oxford/` in a release)
are derived from OpenStreetMap, under the Open Database License, and so are these.
The heights of the ground and of today's roofs come from the LIDAR Composite of
the Environment Agency: © Environment Agency copyright and/or database right 2022.
All rights reserved. It is used under the Open Government Licence v3.0
(https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/),
changed. The years of many of today's houses come from GHS-BUILT-S R2023A
(European Commission, Joint Research Centre, CC BY 4.0), changed. The texts,
landmarks and outlines in `content/oxford/` are the atlas's own, under CC BY-SA
4.0. They follow the descriptions of the Victoria County History of Oxfordshire,
whose maps are not copied.

The houses, streets, coast, walls and trees of Marseille (`marseille/` in a
release) are derived from OpenStreetMap, and are offered under the Open Database
License as well. Today's houses with their heights and years come from BD TOPO,
and the heights of the ground from RGE ALTI, both by IGN, the French national
institute of geographic and forest information, as served in December 2026,
under the Licence Ouverte 2.0
(https://www.etalab.gouv.fr/licence-ouverte-open-licence/), changed. The years of
some houses come from GHS-BUILT-S R2023A (European Commission, Joint Research
Centre, CC BY 4.0), changed. The texts, landmarks and outlines in
`content/marseille/` are the atlas's own, written from the articles of the French
and the English Wikipedia (CC BY-SA 4.0) that each landmark names.
