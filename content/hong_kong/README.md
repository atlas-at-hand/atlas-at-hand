# Hong Kong

Hong Kong from the villages, salt pans and pearl fishers of the Tang in 700 to today, in 31 stages: `uv run atlas derive hong_kong` (about 4 minutes), after fetching `openstreetmap-hong-kong-2026`, `openhistoricalmap-hong-kong-2026`, `overture-hong-kong-2026`, `copernicus-dem-glo-30`, `ghs-built-s-r2023a` and `ghs-built-h-r2023a`. The middle lies in the south of Kowloon, so that Victoria, the Peak, Aberdeen, Stanley, the Walled City, Kai Tak, Kwun Tong, Sha Tin and Tsuen Wan lie within the 13 km. Tuen Mun, where the Tang had their port, and the airport of 1998 lie outside.

## The sea

`sea` in `geography.yaml` and `derivations/hong_kong/harbour.py` make the shore of every age. OpenHistoricalMap has nearly every piece of filled sea as an outline of its own, traced from old plans, with the last year in which it was water. The shore of an age is today's sea with all pieces put back that were filled later. `ages` lists the 31 years for which there is a picture, and each piece goes with the nearest of them. `made` gives a year, by the id of the piece, where the map has none or a wrong one, `more` and `instead` draw what it lacks, `islands` are hills that were land before the ground around them was filled, and `lakes` are the reservoirs with the years of their dams. The derivation stops if a large piece has no year. Land thinner than 14 metres before 1960 is taken for a fault of the outlines. Houses, roads and trees on filled land wait until the land is there (`fabric.dry`, `trees.dry`). Won land ends in sea walls from 1865 on (`lisbon/quays.py`).

## The ground

Copernicus's model shows the roofs of the towers. `relief.py` takes the ground from slopes, woods and parks that have no houses, fills the gaps between them, and lays land won from the sea flat at about 4 metres. `heights` gives the height of the streets in the densest quarters. Morrison Hill and the Sacred Hill, which were dug away, are landmarks of the shape `knoll`.

## The houses

`fabric.py` makes the houses before ours. About 3,000 come from OpenHistoricalMap, most of them from plans of Victoria of about 1897, and every block of the Walled City. The others are laid out by rule in the quarters of `towns`, each with a `style`: `tong` for tong lau, the rows of narrow houses with shops below, `hong`, `works`, `garden`, `shanty` for huts and `blocks` for the first resettlement estates. `ruins` names the years of a quarter's fires. The house styles are those that Shanghai and Beijing use. `villages` and `boats` have a share for each year, as the quarters do. A village with `rows` stands inside its wall in rows. The hamlets before 1290 are examples, since nobody knows where people lived. `slack` says within how many years a quarter follows its shares, and is short for huts that burned. `airport` keeps trees and undated houses off Kai Tak until it had gone. `modern.py` takes today's buildings from Overture. The large estates take their years from `estates`, about 1,500 buildings have one in OpenStreetMap, and the others get one from their height and from `later`. `trees.py` plants woods on the island from the 1870s on, cuts most of them during the occupation and grows today's after it.

The years of Queen's Road, Hollywood Road, the first part of Nathan Road, Kennedy Road and Bonham Strand in `old_streets` come from their articles. The others are estimates.

## What is new

The landmark shapes `prisms` (the Bank of China Tower), `hangers` (the HSBC Building), `gull` (the Convention Centre), `knoll` (a hill), `junk` and `pans` (salt pans) are in `web/src/city/hongkong.ts`. There is no new house style.

## What was left out

The government's open data on data.gov.hk and portal.csdi.gov.hk has the outline, height and age of every building. Its terms let people download, distribute and reproduce the data for any purpose with a credit. They do not say that the data may be changed or that works made from it may be published, and they ask users to indemnify the government. The licence is therefore not clearly open, and nothing here comes from it.

Sources besides those above: English and Chinese Wikipedia for the years and sizes of the landmarks, the stages and the population, each named beside the entry that uses it.
