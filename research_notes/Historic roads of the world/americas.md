# Historic roads of the Americas

The roads are in `americas-roads.yaml` and the datasets in `americas-datasets.yaml`. The first 136 roads were written by hand from opened sources, and each quote was compared by script with its source's text. The other 2,867 entries are stretches of the US interstates, made by script from the federal PR-511 file.

## Which open datasets hold the lines of old roads, and on what terms?

### Takeaway

No open dataset covers old roads across the Americas with dates. The two best finds are the federal PR-511 file, which gives the opening month of the US interstates by milepost, and Stangl's mail routes of Spanish America from 1745 to 1808, whose terms look non-commercial. For the United States before 1956, the public domain USGS topographic maps are the main evidence, but their roads must be traced.

### Cited Findings

- NBER hosts the PR-511 data on "the dates in which segments of the U.S. interstate highway opened, including whether the interstate replaced old routes", with no licence stated — [NBER highway data](https://www.nber.org/research/data/transportation-economics-21st-century-highway-data)
- The file has 15,948 segments with route, state, county, milepost and dates. Its key says a segment opened to traffic when its status changed from group 3 to 2 or from 3 to 1 — [openings.zip](https://data.nber.org/transportation/HighwayData/openings.zip)
- The same page has the 1922 Pershing Map as a scan and the 1947 interstate plan as a shapefile — [NBER highway data](https://www.nber.org/research/data/transportation-economics-21st-century-highway-data)
- NPS offers lines of the national historic trails "available for public download and use" — [NPS GIS data](https://www.nps.gov/orgs/1453/gis-data.htm)
- NPS warns that the designated trail "does not always coincide with historic trail trace" — [NPS record for the Santa Fe Trail](https://irma.nps.gov/DataStore/Reference/Profile/2238913)
- The Historical Topographic Map Collection holds USGS maps printed from 1884 to 2006 — [USGS](https://www.usgs.gov/programs/national-geospatial-program/historical-topographic-maps-preserving-past). It is labelled public domain — [USGS data catalogue](https://data.usgs.gov/datacatalog/data/USGS:bb7b145f-8d7f-405b-96ae-348d61172951)
- The Indias HGIS project offers its datasets "for non-commercial use" — [HGIS de las Indias](https://www.hgis-indias.net/). The mail routes are a 27 MB shapefile — [doi:10.7910/DVN/W4C9H7](https://doi.org/10.7910/DVN/W4C9H7) (record read through DataCite; the dataset's own page refused to open)
- Atack's widely used transport files hold canals, steamboat rivers and railroads, but no wagon roads or turnpikes — [Atack, data downloads](https://my.vanderbilt.edu/jeremyatack/data-downloads/)
- Klein and Matthews digitised a "network of roads, turnpikes, and exploration trails from the National Atlas of the United States (1970)" for 1820 to 1860 — [Klein and Matthews](https://kar.kent.ac.uk/113785/1/heag001.pdf)
- CHRONEX-US gives building periods for local roads in 693 metropolitan areas under CC BY 4.0, but they are model estimates — [figshare](https://doi.org/10.6084/m9.figshare.28644674) (record read through DataCite) and [the paper's page](https://arxiv.org/abs/2506.16625)
- OpenHistoricalMap volunteers trace the interstates with start dates and source tags — [project page](https://wiki.openstreetmap.org/wiki/OpenHistoricalMap/Projects/Interstate_Highway_System)
- Caltrans has a table of every California state route with its ends and date of construction — [Caltrans appendices](https://dot.ca.gov/-/media/dot-media/programs/environmental-analysis/documents/ser/historic-transportation-appendices-a11y.pdf)
- Peru's Ministry of Culture has registered 11,377.81 km of Inca road outside Cusco — [Proyecto Qhapaq Ñan](https://qhapaqnan.cultura.pe/trabajomultidisciplinario/reconocimiento-al-gran-camino-inca). Its public map viewer is [SIGDA](https://sigda.cultura.gob.pe/)
- Brazil's Caminho Novo has been laid over today's map from Rocha's map of 1778 — [Revista Brasileira de Cartografia](https://seer.ufu.br/index.php/revistabrasileiracartografia/article/download/44855/23866/185291)

### Inferences

- PR-511 has no lines. Joined by milepost to a road network, it would date most of the interstates.
- Its months agree within months, not exactly, with ceremonies in other sources. I-5 near Stockton is October 1979 in both. The first Kansas stretch is December 1956 in the file and 14 November 1956 in [FHWA By Day](https://web.archive.org/web/2016id_/https://www.fhwa.dot.gov/byday/fhbd0926.htm).
- The file's ready-made column `open` should not be used alone. For the Kansas Turnpike it gives July 1956, while the Kansas DOT says it "opened in October 1956" — [Kansas DOT](https://web.archive.org/web/2015id_/http://www.ksdot.gov/interstate50th/KsStory_I70.asp). Such stretches were left out.
- A road on a dated topographic sheet is attested at that date, and two editions bracket when it was built or went away.

### Gaps

- The terms of the Indias HGIS files must be read by a person, since Harvard Dataverse refused automated access.
- No open line file was found for the Inca road, the Maya sacbeob or the Chaco roads. UNESCO's map page for the Qhapaq Ñan refused access.
- No digitised US post road map was found. The Library of Congress item pages refused access.
- Canada, Mexico, Central America, the Caribbean and Brazil: no open dataset of old roads was found. State highway maps, "Railroads and the Making of Modern America" and the 1970 National Atlas were not opened.
- The Princeton "Major Roads of the United States, 1972-1999" was behind a bot check.

## Which individual roads are documented with dates?

### Takeaway

The hand-written list has 136 roads, of which 116 have a sourced year. Roads made by governments since about 1790 usually have a year or even a day. Older ones mostly have only a first journey or a century, and for those the year is null.

### Cited Findings

- Inca roads were in formal use "Desde mediados del siglo XV" — [Lumbreras](https://qhapaqnan.cultura.pe/sites/default/files/articulos/123503999-Luis-Lumbreras-Qhapaq-Nan-el-camino-de-la-diversidad.pdf). They reused roads of the Wari and the Chimú — [Ministry of Culture of Peru](https://cdn.www.gob.pe/uploads/document/file/8952/rcq.pdf)
- Cobá's roads, with the 100 km sacbe to Yaxuná, were built between 600 and 800 CE — [INAH](https://www.inah.gob.mx/zonas/515-zona-arqueologica-de-coba)
- Most Chaco roads were built after 1050 CE. The South Road is dated to the 900s in one study and to the late 1000s in another — [Kantner](https://www.archaeologysouthwest.org/wp-content/uploads/Chaco-Roads.pdf)
- The first post rider left New York for Boston on 22 January 1673 — [Connecticut History](https://connecticuthistory.org/?p=6518)
- The Philadelphia and Lancaster Turnpike was completed in 1795 — [Encyclopedia of Greater Philadelphia](https://philadelphiaencyclopedia.org/essays/turnpikes/)
- The National Road reached Wheeling in 1818 — [FHWA](https://web.archive.org/web/2020id_/https://www.fhwa.dot.gov/infrastructure/back0103.cfm) — and Zanesville in 1830 — [FHWA](https://web.archive.org/web/2020id_/https://www.fhwa.dot.gov/infrastructure/zanestrace.cfm)
- The Chemin du Roy is dated to 1734, when the first coach left Québec — [Parks Canada](https://www.pc.gc.ca/apps/dfhd/page_nhs_eng.aspx?id=1692) — or to its completion in 1737 — [LEARN Quebec](https://sandt.learnquebec.ca/societies/new-france-around-1745/the-chemin-du-roy/)
- Dundas Street was built in 1793-1794 — [Parks Canada](https://www.pc.gc.ca/apps/dfhd/page_nhs_eng.aspx?id=1590) — and the Cariboo Road in 1862-1865 — [Parks Canada](https://www.pc.gc.ca/apps/dfhd/page_nhs_eng.aspx?id=1580)
- Panama's road to Nombre de Dios was in use from 1519 — [The Panama Gateway](http://bdigital.binal.ac.pa/bdp/Panama%20gateway2.pdf)
- Brazil's Caminho Novo reached the Mantiqueira in 1704 — [Revista do CERU](https://revistas.usp.br/ceru/article/download/214905/197081/641533)
- The Estrada União e Indústria opened in three parts, on 18 March 1858, 28 April 1860 and 23 June 1861 — [Locus](https://periodicos.ufjf.br/index.php/locus/article/download/20823/22309/82945)
- The road from Nuevo Laredo to Mexico City opened on 1 July 1936 — [Redalyc](https://www.redalyc.org/journal/1807/180758568012/movil/)
- The Inter-American Highway was officially opened in April 1963 — [FHWA By Day](https://web.archive.org/web/2016id_/https://www.fhwa.dot.gov/byday/fhbd0416.htm). Its last construction was completed in 1967 — [FHWA](https://web.archive.org/web/2020id_/https://www.fhwa.dot.gov/infrastructure/blazer009.cfm)
- The first stretch of the Transamazônica, Estreito to Itaituba, opened on 27 September 1972 — [Portal Amazônia](https://portalamazonia.com/amazonia/relembre-a-historia-da-transamazonica-a-utopica-rodovia-na-amazonia)
- Early motorways: Merritt Parkway 1938-1940 — [HAER](https://tile.loc.gov/storage-services/master/pnp/habshaer/ct/ct0400/ct0484/data/ct0484data.pdf); Pennsylvania Turnpike, 1 October 1940 — [FHWA](https://web.archive.org/web/2020id_/https://www.fhwa.dot.gov/publications/publicroads/96summer/p96su18.cfm); Queen Elizabeth Way, first traffic in 1937 — [CSCE](https://legacy.csce.ca/en/historic-site/queen-elizabeth-way/)

### Inferences

- The Lincoln Highway (1913), the Dixie Highway (1915), Route 66 and the US numbered highways (1926) were names put on existing roads. Those years must not be used as building years.
- California's El Camino Real should not be drawn as one line, since its "exact route was not fixed" — [PBS SoCal](https://pbssocal.org/shows/lost-la/how-el-camino-real-californias-royal-road-was-invented).

### Gaps

- No opened source gave a year for the colonial Honda-Bogotá road, Ruta 40 or other national roads of Argentina, the Via Anchieta, the Carretera Central of Peru, or the Caracas-La Guaira motorway.
- The Forbes Road, Federal Road, Jackson's Military Road, Michigan Road and Columbia River Highway have no entry of their own. Encyclopedias with their dates refused access.
- Some entries rest on one news article or an enthusiast's site, which their confidence says: the Carretera Central of Cuba, the Via Dutra and Ontario's highways.
- The Overseas Highway is given as complete in 1944 in the opened National Register form. An opening in 1938 was seen only in a search summary.

## Which roads were abandoned or replaced, and when?

### Takeaway

Only 15 of the 136 roads have a sourced end year. Most sources speak of a slow decline once a railway or a better road opened, and those ends are null with the source's words.

### Cited Findings

- Santa Fe Trail: ended when the railroad reached Santa Fe in February 1880 — [NPS](https://www.nps.gov/safe/learn/historyculture/index.htm)
- El Camino Real de Tierra Adentro: long distance traffic ceased with the railroad, at Santa Fe in 1880 and El Paso in June 1881 — [NPS](https://www.nps.gov/elca/learn/historyculture/index.htm)
- California Trail: routes stayed active until the transcontinental railroad was completed in 1869 — [NPS](https://www.nps.gov/cali/learn/historyculture/index.htm)
- Butterfield Overland Mail: ran until 1861 — [NPS](https://www.nps.gov/buov/learn/historyculture/index.htm)
- Santiago-Valparaíso by Melipilla: in service from 1560 to 1797 — [Infraestructura Pública](https://www.infraestructurapublica.cl/historia-de-la-direccion-de-vialidad/)
- Calçada do Lorena, 1792: left step by step after the Estrada da Maioridade of 1840 — [Pós FAU USP](https://revistas.usp.br/posfau/article/download/137331/133053/265166)
- Route 66: its last section was replaced in October 1984 and it was decommissioned in 1985 — [NPS](https://www.nps.gov/articles/demise-and-resurgence-of-interest-in-route-66.htm)
- Pennsylvania Turnpike: 13 miles east of Breezewood were bypassed in 1968 and are closed — [FHWA](https://web.archive.org/web/2020id_/https://www.fhwa.dot.gov/infrastructure/back1007.cfm)
- Icefields Highway of 1940: replaced by the realigned parkway of 1961 — [Parks Canada](https://parks.canada.ca/pn-np/ab/jasper/activ/itineraires-itineraries/promenadedesglaciers-icefieldsparkway/PGhistoire-IPhistory)

### Inferences

- The end years of trails mark the end of long distance traffic. Local stretches often stayed in use, so a road should not vanish everywhere in that year.

### Gaps

- No opened source gives an end year for the Inca roads, the Oregon Trail, the Mormon Trail, the Natchez Trace or the Lancaster Turnpike.
- When toll collection ended on US turnpikes was not found.
