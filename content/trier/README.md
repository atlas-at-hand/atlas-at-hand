# Trier

The city of Trier, Augusta Treverorum in Roman times: `uv run atlas derive trier` (4 to 6 minutes on a machine busy with other builds), after fetching `openstreetmap-rheinland-pfalz-luxembourg-2026`, `dgm1-rheinland-pfalz-2025`, `lod2-rheinland-pfalz-2026`, `copernicus-dem-glo-30` and `ghs-built-s-r2023a`. OpenStreetMap gives today's houses, streets, parks and the Mosel. The state's 3D model gives the heights and roofs of the houses, and its terrain model of 1 metre the ground. Copernicus fills in the ground in Luxembourg, and GHSL gives the years of ground built up since 1975.

| File | What it holds |
|---|---|
| `landmarks.yaml` | 119 landmarks with their shapes, years, phases and articles |
| `geography.yaml` | the medieval town (`old_town`), the `zones` with the share of today's houses that is older than the war, the farms, the Roman town and the hamlets after it (`early`), the `districts` with the share of their lots built on in each year, what raids, armies and bombs `destroyed`, the villages, the arm and the old banks of the Mosel (`rivers`), the harbours `dug` later, squares, gardens, orchards, woods, walls, bridges, the Roman streets and the names |
| `stages.yaml` | 36 stages |
| `population.yaml` | counts and estimates of the population, with their sources |
| `dated.yaml` | the years of 642 listed houses, from the lists of monuments of the German Wikipedia (CC BY-SA 4.0) |

In `derivations/trier/`, `fabric.py` lays out the houses before today's, `modern.py` joins the heights of the state's model to today's outlines and gives each house a year, and `trees.py` plants parks, woods, gardens and vineyards. The river, the districts and the villages use the code of Cologne, the ruins that of Warsaw and the bridges that of Budapest. `web/src/city/trier.ts` draws six shapes made for this city: the Porta Nigra, the cathedral, the Church of Our Lady, Constantine's hall, the Imperial Baths and the round cranes.

## Estimates

- **The forum.** Only pieces of wall and cellars are known. Its size and the hall at its end follow the article on Augusta Treverorum. Its look above the ground is made up from other Roman towns.
- **The circus.** Nobody has dug for it. Its line follows Egbertstraße and Helenenstraße, as the article describes. Its length, seats and years are guesses.
- **The Roman streets** follow a published plan, which joins the finds into straight lines. When each was given up is not known.
- **The palace, the temples of the Altbach valley, the gates but the Porta Nigra, and the southern church** have known or guessed places, and forms like others of their kind.
- **The old arm of the Mosel** north of the town, whose outline is guessed from the graves dug where it had been, and how far the river's bank reached before the Romans filled it up.
- **Shares.** How much of each quarter was built on in each period, and how much the raid of about 275, the Vikings in 882, the French in 1674 and the bombs of December 1944 destroyed. The articles name the places, rarely an amount.
- **The Jewish quarter.** Its street and gate stand. The place and size of the synagogue are guesses.
- **Years of today's houses** come from the lists of monuments for 642 of them. The others have a year by rule.
- **Bridges** outside the city without a known year stand from 1960, 1975 or 1987.
- **The ground** is today's at all times, with the embankments of railways and motorways taken out. The old town lies up to several metres higher than in Roman times.
