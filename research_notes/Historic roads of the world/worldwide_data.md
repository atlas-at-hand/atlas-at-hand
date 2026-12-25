# Datasets of roads through time that span many countries

All queries and pages were run or read on 25 December 2026. "Not opened" means that the site refused automated reading, or that only a search extract was seen; such statements are leads, not evidence.

**The short answer**

- No dataset says when the roads of the world were built. GRIP4's own authors write that they found no such data.
- Three things can replace guesses at once, at the scale of a continent or more:
  1. **Europe 1955 to 2012, CC0:** the motorways, main and secondary roads of nearly all of Europe drawn from road maps of six dates (Harvard Dataverse INFPSE).
  2. **GRIP4's own year for each line:** its field `gp_rsy` is "Year the data source describes". Each road can therefore honestly be shown as "on a map of that year". The atlas already stores this field but does not read it.
  3. **OpenStreetMap and OpenHistoricalMap start dates:** real dates for a part of the motorways. OpenStreetMap has a date on 10.4% of its motorway pieces and 0.5% of its primary road pieces.
- For the rest of the world between about 1900 and 1995, the way forward is to compare today's roads with old maps. The American military maps are the freest base, and an open tool (HIRONEX) does this comparison.

## OpenStreetMap, Wikidata and OpenHistoricalMap: how many roads have a date, and how good are the dates?

### Takeaway
Motorways are the only class where volunteers' dates cover a useful share, and that share differs from 99% (Romania) to 0% (Slovenia). Wikidata is far too thin. OpenHistoricalMap is the richest open collection of dated roads, but nearly all of it lies in Europe and North America, and over a third of its motorway pieces carry OpenStreetMap's share-alike licence, not CC0.

### Cited Findings

**OpenStreetMap, whole world** (data until 2026-12-25)

| Class | Pieces (ways) | With `start_date` | Share |
|---|---|---|---|
| motorway | 1,396,475 | 145,803 | 10.4% |
| motorway_link | 928,014 | 40,808 | 4.4% |
| trunk | 2,032,468 | 24,778 | 1.2% |
| primary | 4,180,469 | 21,792 | 0.5% |
| secondary | 5,943,445 | 16,973 | 0.3% |
| tertiary | 9,272,330 | 13,974 | 0.2% |
| unclassified | 18,642,042 | 8,567 | 0.05% |
| residential | 70,308,802 | 22,889 | 0.03% |

- Source of the table: [taginfo, combinations of highway=motorway and the other classes](https://taginfo.openstreetmap.org/tags/highway=motorway#combinations), read through its API. The shares are worked out from the counts.
- `opening_date` is on 4,388 motorway pieces and 2,962 primary ones. It is meant for things that have not opened yet, so it gives no history — [taginfo](https://taginfo.openstreetmap.org/keys/opening_date), [OSM wiki](https://wiki.openstreetmap.org/wiki/Key:start_date)
- Only 4,957 objects of any kind name a source for their date (`start_date:source`), against 19,759,596 objects with a `start_date` — [taginfo](https://taginfo.openstreetmap.org/keys/start_date:source)
- The wiki defines the tag as "Date when feature opened or the construction of the feature finished". It says that a review in 2010 showed "severe heterogeneity" in the values, and it does not say what the date means for a road that was later rebuilt as a motorway — [OSM wiki, Key:start_date](https://wiki.openstreetmap.org/wiki/Key:start_date)
- The licence is the ODbL (credit and share alike) — [OpenStreetMap copyright](https://www.openstreetmap.org/copyright)

**OpenStreetMap motorways by country** (pieces with a `start_date` out of all; counted with the [Overpass API](https://overpass-api.de/))

| Country | Dated / all | Share | | Country | Dated / all | Share |
|---|---|---|---|---|---|---|
| Romania | 3,830 / 3,855 | 99% | | Portugal | 549 / 11,057 | 5% |
| Hungary | 2,080 / 4,162 | 50% | | Norway | 123 / 3,194 | 4% |
| Finland | 1,523 / 3,684 | 41% | | Ireland | 57 / 1,702 | 3% |
| Germany | 7,380 / 70,914 | 10% | | Sweden | 278 / 8,750 | 3% |
| Greece | 1,084 / 10,567 | 10% | | Italy | 552 / 25,829 | 2% |
| Belgium | 677 / 7,775 | 9% | | Netherlands | 195 / 13,737 | 1% |
| Czechia | 621 / 7,101 | 9% | | Great Britain and N. Ireland | 117 / 11,496 | 1% |
| France | 2,700 / 31,322 | 9% | | Switzerland | 89 / 8,882 | 1% |
| Denmark | 170 / 2,733 | 6% | | Spain | 232 / 46,825 | 0.5% |
| | | | | Croatia | 19 / 4,276 | 0.4% |
| | | | | Austria | 37 / 14,322 | 0.3% |
| | | | | Slovenia | 0 / 2,296 | 0% |

**Wikidata** ([query service](https://query.wikidata.org/), run 2026-12-25, 14:33 UTC)

| What | Count |
|---|---|
| Items that are a kind of motorway (Q46622) | 3,011 |
| ... with an official opening (P1619) | 131 |
| ... with an inception (P571) | 454 |
| ... with either | 548 |
| ... with an OpenStreetMap relation (P402) | 1,128 |
| ... with a date and an OpenStreetMap relation | 303 |
| ... with a date and a map shape of their own (P3896) | 10 |
| Items that are a kind of road (Q34442), streets included | 894,780 |
| ... with P1619 / with P571 | 682 / 34,196 |
| ... with a date and an OpenStreetMap relation | 5,509 |

- The dated motorways are spread thinly: China 86, United States 79, United Kingdom 71, Japan 59, Canada 33, Italy 30, France 22, Turkey 18, Pakistan 13, and Germany only 3 — [query service](https://query.wikidata.org/)
- Only 39 "significant event" statements with a date were found on motorway items — [query service](https://query.wikidata.org/)

**OpenHistoricalMap**

- It holds 168,129 dated motorway pieces, 59,635 trunk, 209,081 primary, 60,210 secondary and 105,518 tertiary (data until 2026-11-07) — [OpenHistoricalMap taginfo](https://taginfo.openhistoricalmap.org/tags/highway=motorway)
- 13,640 of the motorway pieces have a `start_date:source` tag — [OpenHistoricalMap taginfo](https://taginfo.openhistoricalmap.org/tags/highway=motorway)
- The atlas's stored copy of 2026-12-25 was measured by region. The regions are rough boxes, and the two carriageways of a motorway count separately (measured from the files of the [Overpass server](https://overpass-api.openhistoricalmap.org/)):

| Region | Motorway km | Trunk km | Primary km | Secondary km |
|---|---|---|---|---|
| United States and Canada | 88,067 | 73,104 | 66,170 | 23,575 |
| Europe west of 30° E | 80,878 | 24,222 | 149,254 | 20,923 |
| East Asia | 25,757 | 3,125 | 2,558 | 1,339 |
| South-East Asia and Oceania | 5,718 | 9,220 | 7,800 | 3,917 |
| South America | 4,115 | 1,071 | 3,293 | 1,021 |
| Central America and the Caribbean | 2,755 | 2,950 | 4,256 | 771 |
| Africa | 2,540 | 6,070 | 5,999 | 879 |
| Russia, Caucasus, Central Asia, Turkey | 1,873 | 4,236 | 4,244 | 2,347 |
| South Asia | 139 | 4,985 | 1,280 | 56 |

- In the same copy, 63% of the motorway pieces have a date to the day (106,593 of 168,787), and 82% of the primary ones only a year (174,479 of 211,940). Pieces with some kind of source tag: motorways 58%, primary 77%, trunk 61%, secondary 57% (same files)
- Licence: "Except where otherwise noted, OpenHistoricalMap data is dedicated to the public domain under a Creative Commons CC0 dedication." Single features may have another open licence — [OpenHistoricalMap copyright](https://www.openhistoricalmap.org/copyright)
- In the stored copy, **the ODbL is named by 60,342 of 168,787 motorway pieces (36%) and 79,042 of 211,940 primary ones (37%)**, 16% of the secondary and 16% of the trunk pieces (same files)
- The project's wiki says that the start date is "the date from which the feature and all its tags are accurate". A new number or name can therefore start a new object — [OpenHistoricalMap wiki](https://wiki.openstreetmap.org/wiki/OpenHistoricalMap/Tags/Key/start_date)

### Inferences
- An OpenHistoricalMap start date is safe to read as "there was a road by then", not as "it was built then", unless the object's source says so.
- `sources/openhistoricalmap-roads-2026.yaml` mentions the ODbL only for the secondary roads (16%). The share on motorways and primary roads is higher, so that record should be corrected before any line, or any set of years taken from those pieces, is published.
- For a motorway whose pieces are dated in neither map, a list by section from the road authority or from Wikipedia's tables is the way. That is work country by country.

### Gaps
- OpenStreetMap counts by country outside Europe, and for Poland and Turkey, could not be made: the Overpass server failed, and Geofabrik's regional taginfo refused with "too many requests". The European countries above hold about 22,300 of the 145,803 dated pieces, so most lie elsewhere.
- No study of how right the start dates are was found. The atlas could test them itself against Poland's official dates (HiRoN-PL, below).

## Datasets of roads through time over many countries

### Takeaway
One dataset stands out: the European road networks of 1955 to 2012, in CC0. For Africa, two sets were drawn from Michelin's maps, and neither has a licence that allows free reuse. GRIP4, gROADS and VMAP0 show roads at the date of their sources, never when they were built.

### Cited Findings

**Europe 1955 to 2012 (Joint Research Centre, Harvard Dataverse INFPSE)**
- "Historical road networks in Europe: Shapefiles including the correct geometry and speed of the European road networks from 1960 to 2012. Three classes of roads (1,2,3), class 1 being highways. Six time periods: 2012, 2000, 1990, 1980, 1970 and 1955. Field NCLASS_xxx is the class of the road in each year". Licence: Creative Commons Zero — [record in DataCite](https://api.datacite.org/dois/10.7910/DVN/INFPSE), dataset at [doi:10.7910/DVN/INFPSE](https://doi.org/10.7910/DVN/INFPSE)
- The files are those of an ESRI file geodatabase, uploaded one by one — [DataCite](https://api.datacite.org/dois/10.7910/DVN/INFPSE)
- A paper by Stelder describes a network with the same three classes and nearly the same years — [Stelder 2013, ERSA](https://www.econstor.eu/bitstream/10419/124048/1/ERSA2013_00800.pdf):
  - It covers "the whole of Europe excluding Belarus, Ukraine, Russia and Turkey".
  - Maps for 1970, 1980, 1993, 2000 and 2012: the Dutch ANWB road atlas "Het beste boek van de weg", 1:800,000.
  - Map for "1955": Kümmerly & Frey 1957, 1:2,500,000, with an Esso map of 1956 (1:4,000,000) for the far north. "During the project this year has become labeled 1955 although strictly speaking is a combination of 1956 and 1957 data sources."
  - The Baltic states in "1955" are a copy of 1970, so they are no evidence.
  - "The 1955 network therefore does not exactly match the network for later years while the networks of 1970 -2012 are almost exactly located 'on top of each other'."
  - Large cities are circles with the roads joined inside, so ring roads are simplified.
  - A road that a later map dropped keeps its old class code.

**GRIP4**
- The authors write that "information on the year of construction was not available in the data sources used to construct GRIP". Over 50% of the length comes from sources published in 2010 or later, 23% from 2006 to 2010 and 14% from 2000 to 2005. 8% still comes from VMAP0, which the paper dates to 1979 to 1997. 35% comes from OpenStreetMap — [Meijer and others 2018](https://iopscience.iop.org/article/10.1088/1748-9326/aabd42)
- The table "GRIP4_AttributeDescription.xlsx" inside each regional zip defines `gp_rsy`, "RoadYear", as "Year the data source describes", with 0 for unspecified, and `gp_rsi` as the source, with a list of names — [GRIP4 on Zenodo](https://zenodo.org/records/6420961)
- Counted in the atlas's stored files, for highways, primary and secondary roads together (2,749,071 pieces; [same record](https://zenodo.org/records/6420961)):
  - Highways: 46% are from a source of 2011, 43% of 2015, 7% of 2014 and 2% of 2004.
  - Primary roads: 34% of 2011, 33% of 2015, 16% of 2014 and 6% of 2004.
  - Secondary roads: 28% of 2011, 20% of 2004, 15% of 2015 and 8% of 2014.
  - No year: 45,059 pieces (1.6%).
  - The oldest are of 1995 (304 pieces, in Yemen's source) and 1997 (42,602 pieces, mostly VMAP0 and VMAP1).
  - Countries where more than half of these pieces come from sources of 2003 or earlier include Russia (25,055 of 41,972 pieces from 1997), Iraq (2002), Uzbekistan and Turkmenistan (1997), Kyrgyzstan (2002), Albania (2002), Thailand and the Philippines (2000), Somalia (2000), El Salvador (2003) and several states of West Africa (2000).
- Licence: CC0 on the [project's page](https://www.globio.info/download-grip-dataset), CC BY 4.0 on [Zenodo](https://zenodo.org/records/6420961)

**VMAP0 and the Digital Chart of the World**
- The main source is the Operational Navigation Chart, 1:1,000,000 — [mapAbility](https://mapability.com/info/vmap0_intro.php)
- "Many of these sources pre-date a nominal currency cut-off date. Specific source information may be found in the Data Quality Coverage." Places are accurate "to within 2040 meters on the ground" — [VMap0 readme](https://geo.lib.umn.edu/gisdata/vmap0/NOAMER/README1.TXT)
- Wikipedia says that level 0 is "entirely in the public domain" and that the agency "makes no copyright claim under Title 17", asks for a credit and forbids a hint of endorsement. It adds that the boundaries and reference library are marked as copyrighted by ESRI — [Wikipedia, Vector Map](https://en.wikipedia.org/wiki/Vector_Map). The readme read above did not confirm this.

**gROADS**
- It combines "the best available roads data by country" and names each country's source in its documentation — [data.gov](https://catalog.data.gov/dataset/global-roads-open-access-data-set-version-1-groadsv1). A search extract of that catalogue says that the dates range from the 1980s to 2010 and that most countries have no confirmed date (documentation not opened).

**Africa from Michelin maps**
- Müller-Crepon: roads drawn by a neural network "from a collection of Michelin maps that cover the African continent at 23 points in time since 1966". The repository names no licence and holds only results made from the roads (state reach, market access), not the lines. All years before 1966 use the roads of 1966 — [GitHub, state_reach_africa](https://github.com/carl-mc/state_reach_africa)
- The replication files of the first paper have the licence CC BY-NC 4.0 — [DataCite, sage.13061042](https://api.datacite.org/dois/10.25384/sage.13061042)
- Princeton: "significant roads in Africa during the 1970s", from Michelin maps at 1:4,000,000 of 1970, 1974, 1976 and 1977. The rights statement is "In Copyright", "on a non-commercial, open-access basis" — [Princeton, Africa road network, 1970s](https://maps.princeton.edu/catalog/princeton-qb98mq99s)
- Jedwab and Storeygard: CC0, but only the total length of paved and improved roads for each country and year, 1960 to 2015, with no lines — [DataCite, YMAE0J](https://api.datacite.org/dois/10.7910/DVN/YMAE0J)
- Kenya, 1950s to 1980s: 56,238 km drawn from 533 sheets, CC BY 4.0 — [data paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC12228767/), [licence in DataCite](https://api.datacite.org/dois/10.5880/TRR228DB.37). A follow-up estimates 105,000 km of new roads since the 1980s, roughly three times the old length — [ISPRS 2026](https://isprs-archives.copernicus.org/articles/XLIX-B4-2026/605/2026/isprs-archives-XLIX-B4-2026-605-2026.pdf)
- Horn of Africa, the roads that Italy built from 1936 to 1941: replication data at ICPSR, licence not seen — [DataCite, E120562](https://api.datacite.org/dois/10.3886/E120562V1)

**European motorways**
- **Poland, HiRoN-PL, 1936 to 2023:** the best model of what is wanted. Each section has the day, month and year of opening, mostly from the road authority, on OpenStreetMap's lines. CC BY 4.0, 11 MB — [Zenodo 19570041](https://zenodo.org/records/19570041). It names OpenStreetMap as the source of its lines, so the ODbL may apply too.
- Eurostat has only the total length of motorways by country and year. "Most series go back to 1970" and "Only aggregated annual data at national level are available" — [Eurostat metadata](https://ec.europa.eu/eurostat/cache/metadata/en/road_if_esms.htm)
- A settlement panel for 2010 to 2025 used dated motorways of 31 countries, but the deposit is restricted, and it covers 15 years — [Zenodo 22816830](https://zenodo.org/records/22816830)

**France and Great Britain, about 1910 and 1930 (Michelin)**
- All roads on Michelin's maps, by quality, surface and width, drawn by hand. The files are closed today: all three Zenodo records are "restricted" with no files listed. The licence differs between them: CC BY 4.0 in [19681266](https://zenodo.org/records/19681266) and [22202057](https://zenodo.org/records/22202057), "CCBY 4.0 NC" and "not to be circulated" in the text of [23155976](https://zenodo.org/records/23155976). The method is in [Cambridge working paper 44](https://ideas.repec.org/p/cmh/wpaper/44.html).

**Other sets found on the way, each of one country or region**
- France, Cassini's map, 18th century: CC0 — [DataCite, 28674](https://api.datacite.org/dois/10.7910/DVN/28674)
- Galicia and Austrian Silesia, middle of the 19th century: 15,460 km from 455 sheets, CC BY 4.0 — [DataCite, j9mvw2zwgf](https://api.datacite.org/dois/10.17632/j9mvw2zwgf)
- Russian Empire, main, provincial, district and seasonal post roads on an atlas of 1820 to 1827: four small shapefiles with terms of their own, not read — [main](https://api.datacite.org/dois/10.7910/DVN/C5XFMK), [provincial](https://api.datacite.org/dois/10.7910/DVN/LZ3ECA), [district](https://api.datacite.org/dois/10.7910/DVN/HECVFH), [seasonal](https://api.datacite.org/dois/10.7910/DVN/ARNONW)
- Italy, state and provincial roads in 1863, 1904 and 1910, from the ministry's statistics: licence not seen — [DataCite, E208163](https://api.datacite.org/dois/10.3886/E208163V3)
- Spanish America, mail routes by land 1745 to 1808: terms of its own, not read — [DataCite, W4C9H7](https://api.datacite.org/dois/10.7910/DVN/W4C9H7)
- Spain, Villuga's road book of 1543: 139 roads, CC BY 4.0 — [Zenodo 8239461](https://zenodo.org/records/8239461)
- United States cities, CHRONEX-US: its years are "model-based construction epoch estimates" for local streets, so **it breaks the atlas's rule** although the backlog proposes it — [DataCite, 28644674](https://api.datacite.org/dois/10.6084/m9.figshare.28644674.v1)

**Satellites**
- WSF Evolution gives the year when each cell of 30 m was first built up, 1985 to 2015, CC BY 4.0. It is about settlements, not roads, and its quality is lower where there were few Landsat pictures — [DLR](https://geoservice.dlr.de/web/datasets/wsf_evo)

### Inferences
- INFPSE is probably Stelder's network: the years, the three classes and the topic agree. No page read says so outright. The Dataverse record labels one year 1990 where the atlas used was of 1993.
- With INFPSE a road can be given an honest interval, such as "motorway between the maps of 1970 and 1980". It never gives a year of opening. The label "1955" should read "1956 or 1957".
- A road missing from a small-scale map was not necessarily missing on the ground. Only motorways are safe to read both ways.
- For GRIP4, "on a map of year X" is a latest possible date. It would leave most roads of the world blank before 2000, which is what the evidence supports. VMAP0's 1997 is the year of the edition, and the charts behind it are older.
- Satellite years of settlement cannot date a road between towns. Used for that, they would be a guess again.

### Gaps
- INFPSE's files were not downloaded: Dataverse refuses scripts, so a person must fetch them in a browser and check the lines, the size and the source.
- No free list or map of all European motorways by opening year was found, neither from TEN-T nor from ESPON. The data of García-López and others could not be read (the paper's link was dead).
- The licence of the road lines behind Müller-Crepon's work is not stated. He would have to be asked.
- No global dataset of roads dated from satellite pictures was found. "GRSI" was not identified, and the page of GHSL gave no readable terms.

## World map series that show roads at a date

### Takeaway
The maps of the U.S. Army Map Service and the American navigation charts are the safest base, since works of the U.S. government have no copyright in the United States. British military maps older than 50 years probably follow. Soviet, Michelin and Bartholomew maps need a decision about copyright first. Many hosts limit their scans to non-commercial use, even where the map itself is free.

### Cited Findings

| Series | Years and scale | Copyright | Scans and terms |
|---|---|---|---|
| U.S. Army Map Service | 1941 to 1945 for the war, then other countries at small and medium scales ([CSUN](https://library.csun.edu/map-collection/army-map-service-ams)) | No copyright in the U.S. for government works; section 105 "is not intended to have any effect on protection of these works abroad" ([17 USC 105, with notes](https://www.law.cornell.edu/uscode/text/17/105)) | University of Texas: "Most of the maps ... are in the public domain. No permissions are needed to copy them" ([FAQ](https://guides.lib.utexas.edu/maps/faq)) |
| Operational Navigation Charts | 1:1,000,000; dates of the sheets not checked | As above, but "The U.S. Government may claim copyright outside of the U.S. for maps such as nautical and aeronautical charts" ([Texas FAQ](https://guides.lib.utexas.edu/maps/faq)) | University of Texas |
| International Map of the World | 1:1,000,000; the numbering was adopted in 1913 ([British Library](https://www.bl.uk/stories/blogs/posts/soviet-military-mapping-of-the-cold-war-era)) | Differs by sheet, since each country made its own | University of Texas; a search extract says that sheets in copyright are left out (page not opened) |
| British GSGS and War Office | Mostly up to 1945 in the set of McMaster | Crown copyright lasts 50 years from the end of the year of publication ([Ordnance Survey](https://os.co.uk/governance/crown-copyright), written about its own maps) | McMaster: CC BY-NC according to a search extract (not opened) |
| Soviet General Staff | Nearly all land at 1:1,000,000 and 1:500,000, large parts at 1:200,000; one example sheet was compiled in 1969 and printed in 1975 ([British Library](https://www.bl.uk/stories/blogs/posts/soviet-military-mapping-of-the-cold-war-era)) | Not settled. No legal source was found | University of Georgia holds paper sheets ([page](https://www.libs.uga.edu/magil/collections/maps/soviet)); Berkeley has scans (terms not opened) |
| Bartholomew, Times Survey Atlas | 1920 to 1922 | Not checked | David Rumsey: "may be reproduced or transmitted, but not for commercial use" ([record](https://davidrumsey.com/maps5394.html)); Stanford says the same ([record](https://purl.stanford.edu/dv197zb0763)) |
| Michelin | Africa at 1:4,000,000, at least 1966 to 2014 | Princeton marks even lines drawn from them as "In Copyright" ([Princeton](https://maps.princeton.edu/catalog/princeton-qb98mq99s)) | None found that may be used freely |

- **David Rumsey** contradicts itself. The general page allows use "in any publication, either in print or digital media, by any for profit or non profit publisher", warns about maps published after 1929, and links to CC BY-NC-SA 3.0 — [copyright and permissions](https://www.davidrumsey.com/about/copyright-and-permissions). Pages of single maps say "not for commercial use" — [example](https://davidrumsey.com/maps5394.html).
- **National Library of Scotland:** volunteers report that many of its georeferenced layers are marked "Re-use: CC-BY (NLS)", shown layer by layer — [OpenStreetMap forum](https://community.openstreetmap.org/t/national-library-of-scotland-historical-maps/141181). Its fee page charges for commercial reuse of images — [fees](https://nls.uk/collections/maps/services/permission). Its own copyright page for maps refused to open.
- **USGS:** all its topographic maps are in the public domain, apart from some road data and pictures in the new series since 2009 — [USGS](https://www.usgs.gov/faqs/are-us-topo-maps-copyrighted)
- **Texas** adds that its web pages are CC BY-NC 4.0, that government seals may not be used, and that it wishes for a credit — [FAQ](https://guides.lib.utexas.edu/maps/faq)

### Inferences
- **Free to georeference and draw from:** Army Map Service, Operational Navigation Charts and USGS, from the University of Texas and the USGS. Outside the United States a small doubt remains, since the law leaves copyright abroad open.
- The date to give a road is that of the map's own field work or road information, printed in the margin of the sheet, not the year of printing. The five Soviet examples of the British Library show four to seven years between the two.
- Reading a fact off a map ("this road existed by 1955") is a smaller step than copying its lines. OpenHistoricalMap's rule is that "individual raw facts are ineligible for copyright protection", but it asks for care with maps in copyright — [OpenHistoricalMap wiki](https://wiki.openstreetmap.org/wiki/OpenHistoricalMap/Copyright). Using today's lines with only the date from an old map would follow it. Whether that holds in Swedish and EU law, where databases have a right of their own, is a question for the user.

### Gaps
- The University of Texas pages of the single series show a barrier against automated readers, and the Library of Congress, the National Library of Scotland and McMaster refused too. The number of sheets, their dates and the coverage must be read by a person.
- Copyright of Soviet maps, of Bartholomew's maps after 1922 and of the Times Atlas of 1955 to 1959: nothing reliable found.
- Whether the University of Texas's stand against scrapers allows fetching hundreds of sheets by script: ask first.

## Tools and projects that read roads from old maps

### Takeaway
The approach that fits the atlas is that of Uhl and others: take today's road and test whether the old map shows it. It needs no training data and reaches F1 scores of up to 0.95. Reading roads from nothing with a neural network gives 0.84 at best over a country, after months of handwork.

### Cited Findings

| Project | What it needs | How right it is | Licence |
|---|---|---|---|
| **HIRONEX** (Uhl, Leyk, Chiang, Knoblock 2022) | Lines of today's roads and a georeferenced scan. No training. "The HIRONEX output is not perfect" ([GitHub](https://github.com/johannesuhl/hironex)) | F1 up to 0.95 over 300,000 road segments on 53 American sheets of 1890 to 1950 ([arXiv](https://arxiv.org/abs/2202.04883)) | Code MIT ([GitHub](https://github.com/johannesuhl/hironex)) |
| **Kenya** (Kramm and others 2025) | 900 to 8,400 training tiles for each road symbol, ArcGIS Pro, and two months of correction by hand | Mean F1 0.84 (0.79 to 0.95 by sheet). Places right to 17.8 m on 1:50,000 sheets, 245 m on 1:100,000 ([paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC12228767/)) | Data CC BY 4.0 |
| **Ekim, Sertel, Kabadayı 2021**, German army map of Turkey, 1:200,000 | 7,076 labelled patches | F1 46.6%, IoU 42.0%, although the overall accuracy is 98.7% ([paper](https://www.mdpi.com/2220-9964/10/8/492)) | Data CC BY 4.0, 1.1 GB, 150,000 km² of north-western Turkey ([Zenodo 7072623](https://zenodo.org/records/7072623)) |
| **historical-networks-prestudy** (Hellervik, October 2026), western Sweden | The 1890s: AI models read the Häradsekonomiska kartan tile by tile, then a review and repairs. The 1960s: **today's roads were checked against the Ekonomiska kartan of 1963 to 1974** | Its report has the accuracy, which was not read. It calls itself a pilot | Code and own data MIT, parts ODbL ([Zenodo 23187826](https://zenodo.org/records/23187826)) |
| **Müller-Crepon and others**, Michelin Africa | Training on the scans | Over 98.8% right according to a search extract (not opened) | See above |

### Inferences
- Overall accuracy says little, because most of a map is not road. Compare only F1, precision and recall, and even these are not measured alike between projects.
- Both HIRONEX and the Swedish pilot's 1960s step answer the atlas's own question, "was this road on the map of year X?". What they cannot find are roads that no longer exist.
- HIRONEX uses colour, so it should work best on maps with coloured roads, such as Army Map Service sheets. That must be tested on one region with hand-checked roads before it is trusted.
- An F1 of 0.95 at best still means that some roads get a wrong answer. Under the atlas's rule, a road with an unsure result should be left undated.

### Gaps
- No finished open dataset of 20th-century roads from old maps was found for a whole continent other than Europe (INFPSE).

## Ancient and medieval roads over many countries

### Takeaway
Itiner-e (Roman) and Viabundus (northern Europe), which the atlas has, are the best open sets. The others are older, coarser, without dates for each road or not free enough.

### Cited Findings

| Dataset | Coverage and dates | Licence |
|---|---|---|
| **Itiner-e** | Roman Empire, about 300 BCE to 300 CE. The fixed version of 2024 is on Zenodo ([DataCite](https://api.datacite.org/dois/10.5281/zenodo.17122148)) | **CC BY 4.0, now also for the fixed version** ([DataCite](https://api.datacite.org/dois/10.5281/zenodo.17122148)) |
| **DARMC** | "the Roman roads identified in the Barrington Atlas", version 2008 ([DataCite](https://api.datacite.org/dois/10.7910/DVN/TI0KAU)). No dates for each road mentioned | "Custom terms", not readable by script |
| **AWMC geodata** | Data from the Barrington Atlas, for GIS ([GitHub](https://github.com/AWMC/geodata)) | ODbL ([GitHub](https://github.com/AWMC/geodata)) |
| **Pleiades** | A gazetteer of ancient places; roads are entries, not a network | CC BY 3.0 ([downloads](https://pleiades.stoa.org/downloads)) |
| **Old World Trade Routes (OWTRAD)** | "land, river and maritime trade routes of Eurasia and Africa during the period 4,000 BCE - circa 1820 CE". The gazetteer holds only its places: "Trade routes to be added in another dataset" ([World Historical Gazetteer](https://whgazetteer.org/datasets/12/places)) | CC BY-NC 2.5 ([same page](https://whgazetteer.org/datasets/12/places)) |
| **ORBIS** | A model of travel in the Roman world, for costs and times ([site](https://orbis.stanford.edu/)) | Not stated for the network on the page read; the CC BY-NC 3.0 there is that of the map tiles |
| **Viabundus** | See `sources/viabundus-2.1.yaml` | CC BY 4.0 ([Zenodo](https://doi.org/10.5281/zenodo.25012263)) |
| **World Historical Gazetteer** | A frame for others' data, each with its own licence; its own database is CC BY 4.0 ([licences](https://whgazetteer.org/licensing/)) | By dataset |
| **Tea Horse Road** | Yunnan, Sichuan, Tibet: main and lesser routes "based on historical records", no dates mentioned | CC0 ([DataCite](https://api.datacite.org/dois/10.7910/DVN/VJHPVK)) |
| **Beijing to Tibet, Yuan dynasty** | 82 courier stations and 9 stretches of road | CC BY-SA 4.0 ([DataCite](https://api.datacite.org/dois/10.57760/sciencedb.j00001.01789)) |

- **A fault in Itiner-e's lines in Britain:** a study of October 2026 finds that they lie about 100 m east of the roads known to follow them. Read as OSGB36 instead of WGS 84, the median gap on the Fosse Way falls from 106 m to 8 m. A corrected file is offered under CC BY 4.0 — [Zenodo 23673516](https://zenodo.org/records/23673516)

### Inferences
- `sources/itiner-e-2026.yaml` says that the fixed version on Zenodo names no licence. DataCite now gives CC BY 4.0 for version 1.3, so the record can be updated, and a version with a DOI could replace the nightly export.
- The shift in Britain should be tested on the atlas's own Roman roads, because it is visible close up.

### Gaps
- OWTRAD's own site did not answer, so the licence and the state of its route lines are unknown.
- DARMC's site and Dataverse terms refused automated reading.
