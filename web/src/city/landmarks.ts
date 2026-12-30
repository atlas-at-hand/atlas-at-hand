// The city's landmarks as solids, each made from the recipe in content/<city>/landmarks.yaml. Sizes are those of the
// recipe. What a recipe leaves out, such as the number of steps or the pitch of a roof, follows the usual one of its kind.

import earcut from 'earcut';
import { antiochene } from './antioch';
import { aksumite } from './aksum';
import { aula, caldarium, krahnen, liebfrauen, nigra, trierdom } from './trier';
import { tyrian } from './tyre';
import { olympian } from './olympia';
import { ragusan } from './dubrovnik';
import { lakonian } from './sparta';
import { pergamene } from './pergamon';
import { eboracan } from './york';
import { volubilitan } from './volubilis';
import { windmill } from './amsterdam';
import { campanile } from './venice';
import { halletoren, kerk, kraan, raadhuis, staakmolen, stadspoort } from './bruges';
import { ark, chorminor, darvoza, kalon, samanid, toqi } from './bukhara';
import { arg, manar } from './herat';
import { icehouse, koshk, portals, sanjar, yurts } from './merv';
import { babylonian } from './babylon';
import { bekhen, colossi, djeser, hypogeum, naos, papyrus, sphinxes, vaults } from './thebes';
import { apadana, crag, cruciform, kaba, relief, takht, tentcity } from './persepolis';
import { domus } from './pompeii';
import { palmyrene } from './palmyra';
import { bowstring, urns } from './hue';
import { gu, zedi } from './bagan';
import { chinthe, kaunghmu, meru, pahto, pyatthat, stelae, teak, turrets } from './mandalay';
import { horse, megaron, ramp, trench } from './troy';
import { colonnades, nabtemple, rockcut } from './petra';
import { chaukhandi, dhamek, ghat, lat, mahal, nagara, trussed } from './varanasi';
import { bottle, catenary, deckarch, earthwork, henge, post, steamboat, thatched } from './cahokia';
import { reedboat, reedhall, shaftgrave, shelter, ziggurat } from './ur';
import { anu, conecourt, gareus, karaindash, tripartite } from './uruk';
import { boulders, daga, monoliths, stonecone } from './zimbabwe';
import { abydene } from './abydos';
import { akhet } from './amarna';
import { tajin } from './tajin';
import { supe } from './caral';
import { caballitos, ciudadela, huaca } from './chimu';
import { beehive, liongate, palatial, postern, rundbau, shaftgraves } from './mycenae';
import { bigo, bolla, ferraris, flyover, gantries, lanterna, ligure, matitone, morandi, sanlorenzo, scafo, soprana } from './genoa';
import { aperture, dougong, helix, jinmao, pearl } from './shanghai';
import { calatrava, catalana, collserola, gaudi, sagrada, vela } from './barcelona';
import { gull, hangers, junk, knoll, pans, prisms } from './hongkong';
import { marseillais } from './marseille';
import { assunta, conca, fonte, mangia, nuovo, portone, pubblico } from './siena';
import { bentpyramid, heap, lying, niched, qasr, sedcourt, steppyramid, suntemple } from './memphis';
import { kushite, meroitic } from './meroe';
import { cilindro, liburna, ravennate, refrigerante, sacello, teodorico, vitale } from './ravenna';
import { bosco, broletto, caselli, castello, colonne, duomo, galleria, lombarda, lorenzo, pirellone, sansiro, velasca } from './milan';
import { battistero, comune, fiore, giotto, ottagono, PIETRAFORTE, shopbridge, toscana } from './florence';
import { khmer } from './angkor';
import { balloons, compound, talud } from './teotihuacan';
import { niche, tianshu } from './luoyang';
import { chedi, pom, prang, prasat, swing, ubosot, wings } from './bangkok';
import { dagoba, dian, egg, gatehouse, loop, nest, pagoda, roundhall, stele, tvtower } from './beijing';
import { muqarnas, pod, shaheed, shield, swords } from './baghdad';
import { bab, cairene, cased, hindu, lotus, mastabas, minaretOf, pylon, sphinx } from './cairo';
import { kancha, rock, torreon } from './cusco';
import { wasi } from './machu';
import { darwaza, masjid, mausoleum, minar, pavilion, petals } from './delhi';
import { triada } from './calakmul';
import { castalia, exvoto, grotto, peripteros, stadion, treasury, votive } from './delphi';
import { basin, crossed, domesOver, forum, fort, hanging, minaret, mosque, pylons, sophia, spire } from './domes';
import { cathedral, lattice } from './gothic';
import { candle, kairo, kondo, otorii, shinden, tenshukaku, tou } from './kyoto';
import * as london from './london';
import * as moscow from './moscow';
import * as petersburg from './petersburg';
import { across, bank, gojunoto, goten, hondo, kaizuka, rampart, spindle, tanbo, tenshu, torii } from './tokyo';
import { MATERIAL, patterned, type Surface, SURFACES as S } from './materials';
import type { Dome, Landmark, Line, Look, Phase, Shape } from './model';
import { pitchedRoof, roofSurface } from './roofs';
import { greekTemple, erechtheion, propylaia, stoa } from './greek';
import { bazaar, dovecote, iwan, menar, talar } from './isfahan';
import { belem, cristo, padrao } from './lisbon';
import { pharos, tilted } from './alexandria';
import { camera, quad } from './oxford';
import { kofun } from './nara';
import { cheomseong, mound, seoktap } from './gyeongju';
import { ballcourt, baroque, TEZONTLE, teocalli } from './mexico';
import { deco } from './miami';
import { fleet, ladies, saddles, sutro, transamerica } from './sanfrancisco';
import { ta, tai } from './xian';
import { umayyad } from './damascus';
import { campanario, mezquita, noria } from './cordoba';
import { giralda, hemiciclo, hispalense, setas, torreoro } from './seville';
import { jamaa, riad, tannery } from './fez';
import { observatory } from './samarkand';
import { ariha } from './jericho';
import { hekhal, qubba, sepulchre } from './jerusalem';
import { canton, zhongshan } from './guangzhou';
import { motherland, rainbow } from './kyiv';
import { cantilever } from './neworleans';
import { logchurch, millennium, zvonnitsa } from './novgorod';
import { gaisma, riga, tripod } from './riga';
import { barn, kata, klockstapel, longhouse } from './umea';
import { degah, shikhara, stupa } from './kathmandu';
import { sahel } from './timbuktu';
import { amma, malwiya, samarran, sulaybiyya, viewmound } from './samarra';
import { citadelgate, storeyed } from './aleppo';
import { estelas, peten, platform, twins, vaulted } from './tikal';
import { caracol, dais, guerreros, hypostyle, kukulkan, pelota, puuc } from './chichen';
import { aedicula, crossdomes, necropolis } from './ephesus';
import { assyrian, hadba, mawsili } from './nineveh';
import { adivino, chultun, portal, range } from './uxmal';
import { aramane, dibba, gajashala, gopura, kalyani, kamal, kaval, koil, mandapa, murti, ratha, salu, snana } from './vijayanagara';
import { ahuehuete, arcaded, arrowhead, sunkcourt, velaria, zapotec } from './zapotec';
import { kilns, lankan, mondop, phra, phum, prangs, pratu, wihan } from './sukhothai';
import { dom, kranhaus, ratsturm, romanik, schraegseil, torburg } from './cologne';
import { hittite } from './hattusa';
import { basamento, casa, conduit, corbel, mansard, torre } from './palenque';
import { harappan, khuhi, thul } from './mohenjo';
import { horns, kouloura, lobed, minoan, theatral } from './knossos';
import { haram } from './hebron';
import { octagon, portico, sheds, shrine } from './portico';
import { emarat, gonbad, hafezieh, khoda, saadieh, taq } from './shiraz';
import { breaks, ragged, Remains } from './ruins';
import { cavea, stade } from './seats';
import { liberty, setback } from './newyork';
import { circle, dice, oval, rectangle, Solids } from './solids';

type Of<K extends Shape['kind']> = Extract<Shape, { kind: K }>;

const MARBLE = S.marble;
/**
 * The rammed earth of early walls, in the courses of its frames, the grey brick of Beijing's and the red plaster of its palace walls, the weathered laterite of Angkor,
 * the red sandstone of the Mughals' walls in Delhi and the grey quartzite of the sultans', the pale earthen walls of Kyoto's
 * palaces and temples, and a rampart of earth grown over with grass.
 */
const WALLS: Record<string, Surface> = {
  earth: { material: MATERIAL.blocks, colour: [160, 128, 90] }, greybrick: { material: MATERIAL.plain, colour: [138, 136, 130] }, red: { material: MATERIAL.plain, colour: [150, 54, 42] },
  // The sides of a causeway or a dike in Lake Texcoco, of stone and stakes.
  causeway: { material: MATERIAL.blocks, colour: [118, 108, 94] },
  sandstone: { material: MATERIAL.blocks, colour: [176, 98, 72] }, quartzite: { material: MATERIAL.blocks, colour: [160, 150, 134] },
  plaster: { material: MATERIAL.plain, colour: [214, 200, 170] }, mound: { material: MATERIAL.grass, colour: [104, 116, 70] },
  // Dry grass over ground that was not dug yet, as over the tanks of Vijayanagara.
  turf: { material: MATERIAL.grass, colour: [134, 130, 92] },
  // The laterite of Angkor's walls, weathered dark red-brown and grey with lichen.
  laterite: { material: MATERIAL.blocks, colour: [112, 98, 88] },
  // The rammed earth and worn banks of Samarra, and its pale yellow brick.
  dust: { material: MATERIAL.plain, colour: [188, 164, 124] }, yellowbrick: { material: MATERIAL.blocks, colour: [190, 156, 110] },
};
/** The trodden earth on top of a causeway. */
const TRODDEN: Surface = { material: MATERIAL.plain, colour: [176, 158, 128] };
/** The deck of a bridge like the road that leads to it. */
const ROAD: Surface = { ...S.paving, colour: [112, 110, 106] };

/** Kinds whose towers, path or trace are in metres east and north of the place (placed() in landmarks.py), whatever its turn. */
const UNTURNED = new Set<Shape['kind']>(['conca', 'fort', 'bazaar', 'bastions', 'ark', 'arg', 'manar', 'turrets', 'teak', 'takht', 'crag', 'sphinxes', 'flyover', 'fleet']);

/** Add everything a landmark was, each phase with its years. */
export function addLandmark(out: Solids, landmark: Pick<Landmark, 'at' | 'turn' | 'shape' | 'phases' | 'outline'>): void {
  for (const phase of landmark.phases) {
    out.shown(phase.from, phase.to);
    const shape = phase.shape ?? landmark.shape;
    const { at: [x, y, z], turn } = landmark;
    out.at({ x, y, z, turn: UNTURNED.has(shape.kind) ? 0 : turn });
    if (breaks(landmark, phase)) draw(new Remains(out, phase.look === 'floor'), shape, { ...phase, look: 'whole' }, landmark);
    else draw(out, shape, phase, landmark);
  }
}

/** A number for the chances of a landmark's ruin, the same each time. */
const seedOf = ({ at }: Pick<Landmark, 'at'>): number => Math.round(Math.abs(at[0] * 7 + at[1] * 13));

function draw(out: Solids, shape: Shape, phase: Phase, landmark: Pick<Landmark, 'at' | 'turn' | 'outline'>): void {
  const { look } = phase;
  switch (shape.kind) {
    case 'temple': return temple(out, shape, look);
    case 'tholos': return tholos(out, shape, look);
    case 'pantheon': return pantheon(out, shape);
    case 'amphitheatre': return amphitheatre(out, shape, look, landmark.turn);
    case 'stadium': return stadium(out, shape);
    case 'theatre': return theatre(out, shape, look);
    case 'circus': return circus(out, shape, look);
    case 'court': return court(out, shape, look);
    case 'hall': return hall(out, shape, look);
    case 'church': return church(out, shape);
    case 'baths': return baths(out, shape, look);
    case 'palace': return palace(out, shape, look);
    case 'drum': return drum(out, shape, look);
    case 'arch': return arch(out, shape);
    case 'column': return column(out, shape);
    case 'obelisk': return obelisk(out, shape);
    case 'pyramid': return void pyramid(out, shape.side, 0, shape.height, shape.glass ? patterned(S.glass, MATERIAL.glass, 2, 2) : undefined);
    case 'tower': return tower(out, shape);
    case 'block': return block(out, shape);
    case 'rotunda': return rotunda(out, shape, look);
    case 'colonnade': return colonnade(out, shape);
    case 'monument': return monument(out, shape);
    case 'basilica': return saintPeter(out, shape);
    case 'statue': return statue(out, shape);
    case 'steps': return steps(out, shape);
    case 'mosque': return mosque(out, shape);
    case 'sophia': return sophia(out, shape);
    case 'crossed': return crossed(out, shape);
    case 'forum': return forum(out, shape);
    case 'spire': return spire(out, shape);
    case 'fort': return fort(out, shape);
    case 'basin': return basin(out, shape);
    case 'hanging': return hanging(out, shape);
    case 'gate':
      pylons(out, shape);
      return arch(out, { kind: 'arch', width: shape.width, depth: shape.depth, height: shape.height, openings: 3 });
    case 'cathedral': return cathedral(out, shape);
    case 'lattice': return lattice(out, shape);
    case 'greek': return greekTemple(out, shape, look);
    case 'erechtheion': return erechtheion(out, look);
    case 'propylaia': return propylaia(out, look);
    case 'stoa': return stoa(out, shape, look);
    case 'cavea': return cavea(out, shape, look);
    case 'stade': return stade(out, shape, look);
    case 'portico': return portico(out, shape);
    case 'octagon': return octagon(out, shape);
    case 'shrine': return shrine(out, shape);
    case 'sheds': return sheds(out, shape);
    case 'steeple': return london.steeple(out, shape);
    case 'stpauls': return london.stpauls(out, shape);
    case 'keep': return london.keep(out, shape);
    case 'longhall': return london.longhall(out, shape);
    case 'clock': return london.clock(out, shape);
    case 'pinnacled': return london.pinnacled(out, shape);
    case 'playhouse': return london.playhouse(out, shape);
    case 'crystal': return london.crystal(out, shape);
    case 'shed': return london.shed(out, shape);
    case 'power': return london.power(out, shape);
    case 'tent': return london.tent(out, shape);
    case 'skylon': return london.skylon(out, shape);
    case 'mast': return london.mast(out, shape);
    case 'ship': return london.ship(out, shape);
    case 'barrier': return london.barrier(out, shape);
    case 'mandir': return london.mandir(out, shape);
    case 'wheel': return london.wheel(out, shape);
    case 'bascule': return london.bascule(out, shape);
    case 'skyscraper': return london.skyscraper(out, shape);
    case 'cased': return cased(out, shape);
    case 'mastabas': return mastabas(out, shape, look);
    case 'sphinx': return sphinx(out, shape, look);
    case 'pylon': return pylon(out, shape, look);
    case 'cairene': return cairene(out, shape, look);
    case 'bab': return bab(out, shape);
    case 'lotus': return lotus(out, shape);
    case 'hindu': return hindu(out, shape);
    case 'dian': return dian(out, shape, look);
    case 'gatehouse': return gatehouse(out, shape, look);
    case 'pagoda': return pagoda(out, shape, look);
    case 'dagoba': return dagoba(out, shape);
    case 'roundhall': return roundhall(out, shape);
    case 'stele': return stele(out, shape);
    case 'kondo': return kondo(out, shape, look);
    case 'tou': return tou(out, shape, look);
    case 'otorii': return otorii(out, shape);
    case 'tenshukaku': return tenshukaku(out, shape, look);
    case 'shinden': return shinden(out, shape, look);
    case 'kairo': return kairo(out, shape, look);
    case 'candle': return candle(out, shape);
    case 'windmill': return windmill(out, shape);
    case 'loop': return loop(out, shape);
    case 'egg': return egg(out, shape);
    case 'nest': return nest(out, shape);
    case 'tvtower': return tvtower(out, shape);
    case 'muqarnas': return muqarnas(out, shape);
    case 'shaheed': return shaheed(out, shape);
    case 'swords': return swords(out, shape);
    case 'shield': return shield(out, shape);
    case 'pod': return pod(out, shape);
    case 'teocalli': return teocalli(out, shape, look);
    case 'ballcourt': return ballcourt(out, shape, look);
    case 'baroque': return baroque(out, shape, look);
    case 'kancha': return kancha(out, shape, look);
    case 'torreon': return torreon(out, shape, look);
    case 'rock': return rock(out, shape);
    case 'minar': return minar(out, shape, look);
    case 'mausoleum': return mausoleum(out, shape, look);
    case 'masjid': return masjid(out, shape, look);
    case 'pavilion': return pavilion(out, shape, look);
    case 'darwaza': return darwaza(out, shape, look);
    case 'petals': return petals(out, shape);
    case 'onion': return moscow.onionChurch(out, shape);
    case 'tented': return moscow.tented(out, shape);
    case 'kremlin': return moscow.kremlinTower(out, shape);
    case 'belfry': return moscow.belfry(out, shape);
    case 'vysotka': return moscow.vysotka(out, shape);
    case 'hyperboloid': return moscow.hyperboloid(out, shape);
    case 'stepped': return moscow.stepped(out, shape);
    case 'telecom': return moscow.telecom(out, shape);
    case 'tai': return tai(out, shape, look);
    case 'ta': return ta(out, shape, look);
    case 'hondo': return hondo(out, shape, look);
    case 'gojunoto': return gojunoto(out, shape);
    case 'tenshu': return tenshu(out, shape, look);
    case 'goten': return goten(out, shape, look);
    case 'torii': return torii(out, shape);
    case 'spindle': return spindle(out, shape);
    case 'kaizuka': return kaizuka(out, shape);
    case 'tanbo': return tanbo(out, shape, landmark.at[2]);
    case 'iwan': return iwan(out, shape, look);
    case 'talar': return talar(out, shape);
    case 'dovecote': return dovecote(out, shape);
    case 'menar': return menar(out, shape, look);
    case 'bazaar': return bazaar(out, shape, look);
    case 'observatory': return observatory(out, shape, look);
    case 'pharos': return pharos(out, shape, look);
    case 'tilted': return tilted(out, shape);
    case 'motherland': return motherland(out, shape);
    case 'rainbow': return rainbow(out, shape);
    case 'cantilever': return cantilever(out, shape);
    case 'kata': return kata(out, shape);
    case 'longhouse': return longhouse(out, shape);
    case 'barn': return barn(out, shape);
    case 'klockstapel': return klockstapel(out, shape);
    case 'millennium': return millennium(out, shape);
    case 'zvonnitsa': return zvonnitsa(out, shape);
    case 'logchurch': return logchurch(out, shape);
    case 'riga': return riga(out, shape);
    case 'tripod': return tripod(out, shape);
    case 'gaisma': return gaisma(out, shape);
    case 'umayyad':
      umayyad(out, shape, look);
      for (const spire of look === 'ruin' ? [] : shape.minarets ?? []) minaretOf(out, spire);
      return;
    case 'jamaa': return jamaa(out, shape, look);
    case 'riad': return riad(out, shape, look);
    case 'tannery': return tannery(out, shape);
    case 'facade': return petersburg.facade(out, shape, look, landmark);
    case 'domed': return petersburg.domed(out, shape, look, landmark);
    case 'bastions': return petersburg.bastions(out, shape, phase);
    case 'belem': return belem(out, shape);
    case 'padrao': return padrao(out, shape);
    case 'cristo': return cristo(out, shape);
    case 'kofun': return shape.dome ? mound(out, shape, look) : kofun(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'ubosot': return ubosot(out, shape, look);
    case 'chedi': return chedi(out, shape, look);
    case 'prang': return prang(out, shape, look);
    case 'prasat': return prasat(out, shape, look);
    case 'swing': return swing(out, shape);
    case 'pom': return pom(out, shape, look);
    case 'wings': return wings(out, shape);
    case 'seoktap': return seoktap(out, shape, look);
    case 'cheomseong': return cheomseong(out, shape);
    case 'qubba': return qubba(out, shape, look);
    case 'sepulchre': return sepulchre(out, shape, look);
    case 'hekhal': return hekhal(out, shape, look);
    case 'mezquita': return mezquita(out, shape, look);
    case 'campanario': return campanario(out, shape);
    case 'noria': return noria(out, shape);
    case 'campanile': return campanile(out, shape);
    case 'khmer': return khmer(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'degah': return degah(out, shape, look);
    case 'stupa': return stupa(out, shape, look);
    case 'shikhara': return shikhara(out, shape, look);
    case 'sahel': return sahel(out, shape, look);
    case 'niche': return niche(out, shape, look);
    case 'tianshu': return tianshu(out, shape);
    case 'wasi': return wasi(out, shape, look);
    case 'hittite': return hittite(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'setback': return setback(out, shape);
    case 'liberty': return liberty(out, shape);
    case 'fiore': return fiore(out, shape);
    case 'battistero': return battistero(out, shape);
    case 'comune': return comune(out, shape);
    case 'shopbridge': return shopbridge(out, shape);
    case 'giotto': return giotto(out, shape);
    case 'ottagono': return ottagono(out, shape);
    case 'toscana': return toscana(out, shape);
    case 'assunta': return assunta(out, shape);
    case 'nuovo': return nuovo(out, shape);
    case 'pubblico': return pubblico(out, shape);
    case 'mangia': return mangia(out, shape);
    case 'conca': return conca(out, shape);
    case 'portone': return portone(out, shape);
    case 'fonte': return fonte(out, shape);
    case 'treasury': return treasury(out, shape, look);
    case 'peripteros': return peripteros(out, shape, look);
    case 'votive': return votive(out, shape, look);
    case 'exvoto': return exvoto(out, shape, look);
    case 'stadion': return stadion(out, shape, look);
    case 'castalia': return castalia(out, shape, look);
    case 'grotto': return grotto(out, shape);
    case 'lanterna': return lanterna(out, shape);
    case 'sanlorenzo': return sanlorenzo(out, shape);
    case 'ligure': return ligure(out, shape, look);
    case 'soprana': return soprana(out, shape, look);
    case 'bigo': return bigo(out, shape);
    case 'bolla': return bolla(out, shape);
    case 'matitone': return matitone(out, shape);
    case 'morandi': return morandi(out, shape, look);
    case 'scafo': return scafo(out, shape);
    case 'flyover': return flyover(out, shape);
    case 'gantries': return gantries(out, shape);
    case 'ferraris': return ferraris(out, shape);
    case 'fleet': return fleet(out, shape);
    case 'ladies': return ladies(out, shape);
    case 'transamerica': return transamerica(out, shape);
    case 'sutro': return sutro(out, shape);
    case 'saddles': return saddles(out, shape);
    case 'aramane': return aramane(out, shape, look, seedOf(landmark));
    case 'dibba': return dibba(out, shape, look, seedOf(landmark));
    case 'gajashala': return gajashala(out, shape, look);
    case 'gopura': return gopura(out, shape, look, seedOf(landmark));
    case 'kalyani': return kalyani(out, shape, look, seedOf(landmark));
    case 'kamal': return kamal(out, shape, look);
    case 'kaval': return kaval(out, shape, look, seedOf(landmark));
    case 'koil': return koil(out, shape, look, seedOf(landmark));
    case 'mandapa': return mandapa(out, shape, look, seedOf(landmark));
    case 'murti': return murti(out, shape, look);
    case 'ratha': return ratha(out, shape, look);
    case 'salu': return salu(out, shape, look, seedOf(landmark));
    case 'snana': return snana(out, shape, look);
    case 'kushite': return kushite(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'meroitic': return meroitic(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'pearl': return pearl(out, shape);
    case 'jinmao': return jinmao(out, shape);
    case 'aperture': return aperture(out, shape);
    case 'helix': return helix(out, shape);
    case 'dougong': return dougong(out, shape);
    case 'giralda': return giralda(out, shape);
    case 'torreoro': return torreoro(out, shape);
    case 'hispalense': return hispalense(out, shape);
    case 'hemiciclo': return hemiciclo(out, shape);
    case 'setas': return setas(out, shape);
    case 'prisms': return prisms(out, shape);
    case 'hangers': return hangers(out, shape);
    case 'gull': return gull(out, shape);
    case 'knoll': return knoll(out, shape, seedOf(landmark));
    case 'junk': return junk(out, shape, seedOf(landmark));
    case 'pans': return pans(out, shape, seedOf(landmark));
    case 'halletoren': return halletoren(out, shape);
    case 'stadspoort': return stadspoort(out, shape);
    case 'raadhuis': return raadhuis(out, shape);
    case 'kerk': return kerk(out, shape);
    case 'kraan': return kraan(out, shape);
    case 'staakmolen': return staakmolen(out, shape);
    case 'ark': return ark(out, shape, look);
    case 'darvoza': return darvoza(out, shape, look);
    case 'samanid': return samanid(out, shape);
    case 'kalon': return kalon(out, shape);
    case 'chorminor': return chorminor(out, shape);
    case 'toqi': return toqi(out, shape, look);
    case 'arg': return arg(out, shape, look);
    case 'manar': return manar(out, shape, look);
    case 'bowstring': return bowstring(out, shape);
    case 'urns': return urns(out, shape);
    case 'pyatthat': return pyatthat(out, shape, look);
    case 'turrets': return turrets(out, shape);
    case 'stelae': return stelae(out, shape);
    case 'teak': return teak(out, shape);
    case 'kaunghmu': return kaunghmu(out, shape);
    case 'meru': return meru(out, shape, look);
    case 'pahto': return pahto(out, shape, look);
    case 'chinthe': return chinthe(out, shape, look);
    case 'babylonian': return babylonian(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'apadana': return apadana(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'takht': return takht(out, shape, look);
    case 'crag': return crag(out, shape);
    case 'cruciform': return cruciform(out, shape, look);
    case 'relief': return relief(out, shape);
    case 'kaba': return kaba(out, shape, look);
    case 'tentcity': return tentcity(out, shape, look);
    case 'megaron': return megaron(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'ramp': return ramp(out, shape);
    case 'trench': return trench(out, shape);
    case 'horse': return horse(out, shape);
    case 'rockcut': return rockcut(out, shape, look);
    case 'nabtemple': return nabtemple(out, shape, look);
    case 'colonnades': return colonnades(out, shape, look);
    case 'harappan': return harappan(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'khuhi': return khuhi(out, shape);
    case 'thul': return thul(out, shape, look);
    case 'talud': return talud(out, shape, look);
    case 'compound': return compound(out, shape, look);
    case 'balloons': return balloons(out, shape);
    case 'ghat': return ghat(out, shape);
    case 'mahal': return mahal(out, shape, look);
    case 'nagara': return nagara(out, shape, look);
    case 'dhamek': return dhamek(out, shape, look);
    case 'chaukhandi': return chaukhandi(out, shape, look);
    case 'lat': return lat(out, shape, look);
    case 'trussed': return trussed(out, shape);
    case 'peten': return peten(out, shape, look);
    case 'vaulted': return vaulted(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'twins': return twins(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'estelas': return estelas(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'platform': return platform(out, shape, look);
    case 'triada': return triada(out, shape, look);
    case 'domus': return domus(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'earthwork': return earthwork(out, shape, look);
    case 'henge': return henge(out, shape);
    case 'thatched': return thatched(out, shape);
    case 'post': return post(out, shape);
    case 'catenary': return catenary(out, shape);
    case 'deckarch': return deckarch(out, shape);
    case 'steamboat': return steamboat(out, shape);
    case 'bottle': return bottle(out, shape);
    case 'ziggurat': return ziggurat(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'shaftgrave': return shaftgrave(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'reedhall': return reedhall(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'reedboat': return reedboat(out, shape);
    case 'shelter': return shelter(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'daga': return daga(out, shape, look);
    case 'stonecone': return stonecone(out, shape);
    case 'monoliths': return monoliths(out, shape);
    case 'boulders': return boulders(out, shape);
    case 'palmyrene': return palmyrene(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'bekhen': return bekhen(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'papyrus': return papyrus(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'naos': return naos(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'djeser': return djeser(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'colossi': return colossi(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'sphinxes': return sphinxes(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'hypogeum': return hypogeum(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'vaults': return vaults(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'ciudadela': return ciudadela(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'huaca': return huaca(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'abydene': return abydene(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'akhet': return akhet(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'tajin': return tajin(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'supe': return supe(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'caballitos': return caballitos(out, shape, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'kukulkan': return kukulkan(out, shape, look);
    case 'guerreros': return guerreros(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'hypostyle': return hypostyle(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'pelota': return pelota(out, shape, look);
    case 'dais': return dais(out, shape, look);
    case 'caracol': return caracol(out, shape, look);
    case 'puuc': return puuc(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'aedicula': return aedicula(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'necropolis': return necropolis(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'crossdomes': return crossdomes(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'mansard': return mansard(out, shape, look);
    case 'casa': return casa(out, shape, look);
    case 'basamento': return basamento(out, shape, look);
    case 'torre': return torre(out, shape, look);
    case 'conduit': return conduit(out, shape, look);
    case 'corbel': return corbel(out, shape, look);
    case 'malwiya': return malwiya(out, shape);
    case 'samarran': return samarran(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'amma': return amma(out, shape);
    case 'sulaybiyya': return sulaybiyya(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'viewmound': return viewmound(out, shape, look);
    case 'gu': return gu(out, shape, look);
    case 'zedi': return zedi(out, shape, look);
    case 'assyrian': return assyrian(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'hadba': return hadba(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'mawsili': return mawsili(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'beehive': return beehive(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'liongate': return liongate(out, shape, look);
    case 'shaftgraves': return shaftgraves(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'palatial': return palatial(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'postern': return postern(out, shape);
    case 'rundbau': return rundbau(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'minoan': return minoan(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'kouloura': return kouloura(out, shape, look);
    case 'theatral': return theatral(out, shape, look);
    case 'horns': return horns(out, shape);
    case 'lobed': return lobed(out, shape);
    case 'deco': return deco(out, shape);
    case 'citadelgate': return citadelgate(out, shape, look);
    case 'storeyed': return storeyed(out, shape, look);
    case 'koshk': return koshk(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'sanjar': return sanjar(out, shape, look);
    case 'icehouse': return icehouse(out, shape, look);
    case 'portals': return portals(out, shape, look);
    case 'yurts': return yurts(out, shape, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'tripartite': return tripartite(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'conecourt': return conecourt(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'anu': return anu(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'karaindash': return karaindash(out, shape);
    case 'gareus': return gareus(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'adivino': return adivino(out, shape, look);
    case 'range': return range(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'portal': return portal(out, shape, look);
    case 'chultun': return chultun(out, shape, look);
    case 'antiochene': return antiochene(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'steppyramid': return steppyramid(out, shape, look);
    case 'bentpyramid': return bentpyramid(out, shape, look);
    case 'heap': return heap(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'suntemple': return suntemple(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'niched': return niched(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'lying': return lying(out, shape, look);
    case 'qasr': return qasr(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'sedcourt': return sedcourt(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'gonbad': return gonbad(out, shape);
    case 'hafezieh': return hafezieh(out, shape);
    case 'khoda': return khoda(out, shape);
    case 'emarat': return emarat(out, shape);
    case 'taq': return taq(out, shape);
    case 'saadieh': return saadieh(out, shape);
    case 'haram': return haram(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'zapotec': return zapotec(out, shape, look);
    case 'arrowhead': return arrowhead(out, shape, look);
    case 'sunkcourt': return sunkcourt(out, shape, look);
    case 'arcaded': return arcaded(out, shape, look);
    case 'velaria': return velaria(out, shape, look);
    case 'ahuehuete': return ahuehuete(out, shape, look);
    case 'phum': return phum(out, shape, look);
    case 'lankan': return lankan(out, shape, look);
    case 'wihan': return wihan(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'mondop': return mondop(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'prangs': return prangs(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'kilns': return kilns(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'pratu': return pratu(out, shape, look);
    case 'phra': return phra(out, shape, look);
    case 'dom': return dom(out, shape);
    case 'romanik': return romanik(out, shape);
    case 'torburg': return torburg(out, shape);
    case 'ratsturm': return ratsturm(out, shape);
    case 'schraegseil': return schraegseil(out, shape);
    case 'kranhaus': return kranhaus(out, shape);
    case 'volubilitan': return volubilitan(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'pergamene': return pergamene(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'olympian': return olympian(out, shape, look, seedOf(landmark));
    case 'ariha': return ariha(out, shape, look, seedOf(landmark));
    case 'eboracan': return eboracan(out, shape, look, seedOf(landmark));
    case 'lakonian': return lakonian(out, shape, look, seedOf(landmark));
    case 'tyrian': return tyrian(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'ragusan': return ragusan(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'aksumite': return aksumite(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'duomo': return duomo(out, shape);
    case 'castello': return castello(out, shape);
    case 'galleria': return galleria(out, shape);
    case 'velasca': return velasca(out, shape);
    case 'sansiro': return sansiro(out, shape);
    case 'bosco': return bosco(out, shape);
    case 'lorenzo': return lorenzo(out, shape);
    case 'lombarda': return lombarda(out, shape);
    case 'broletto': return broletto(out, shape);
    case 'pirellone': return pirellone(out, shape);
    case 'caselli': return caselli(out, shape);
    case 'colonne': return colonne(out, shape);
    case 'ravennate': return ravennate(out, shape);
    case 'vitale': return vitale(out, shape);
    case 'teodorico': return teodorico(out, shape);
    case 'sacello': return sacello(out, shape);
    case 'cilindro': return cilindro(out, shape);
    case 'liburna': return liburna(out, shape);
    case 'refrigerante': return refrigerante(out, shape);
    case 'canton': return canton(out, shape);
    case 'zhongshan': return zhongshan(out, shape);
    case 'sagrada': return sagrada(out, shape);
    case 'catalana': return catalana(out, shape, look);
    case 'gaudi': return gaudi(out, shape, landmark);
    case 'calatrava': return calatrava(out, shape);
    case 'collserola': return collserola(out, shape);
    case 'vela': return vela(out, shape);
    case 'nigra': return nigra(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'trierdom': return trierdom(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'liebfrauen': return liebfrauen(out, shape, look);
    case 'aula': return aula(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'caldarium': return caldarium(out, shape, look, Math.round(Math.abs(landmark.at[0] * 7 + landmark.at[1] * 13)));
    case 'krahnen': return krahnen(out, shape);
    case 'quad': return quad(out, shape, landmark);
    case 'camera': return camera(out, shape);
    case 'marseillais': return marseillais(out, shape, look);
    case 'outline': return outline(out, shape, look, landmark);
  }
}

function steps3(out: Solids, width: number, y: number, depth: number, high: number, surface: Surface): void {
  const count = Math.max(2, Math.min(8, Math.round(high / 0.7)));
  for (let i = 0; i < count; i++) out.box(0, y + (depth * (i + 0.5)) / count, width, depth / count, -2, high * (1 - i / count), surface);
}

function temple(out: Solids, { width, depth, podium, column: high, front, around, standing }: Of<'temple'>, look: Look): void {
  const stone = MARBLE;
  const stair = podium * 1.5;
  // The middle of the building with its steps is the middle of the recipe.
  out.box(0, 0, width, depth, -4, podium, S.travertine);
  steps3(out, width * 0.8, depth / 2, stair, podium, S.travertine);
  const [w, d] = [width - high / 6, depth - high / 6];
  const gap = w / (front - 1);
  const radius = Math.min(high / 17, gap / 3.2);
  const along = Math.round(d / gap);
  const spots: [number, number][] = [];
  for (let i = 0; i < front; i++) spots.push([-w / 2 + i * gap, d / 2]);
  const rows = around ? along : 2;
  for (let j = 1; j <= rows; j++) for (const side of [-1, 1]) spots.push([(side * w) / 2, d / 2 - (j * d) / along]);
  if (around) for (let i = 1; i < front - 1; i++) spots.push([-w / 2 + i * gap, -d / 2]);
  const beam = high * 0.22;
  if (look === 'ruin') {
    const left = spots.slice(0, standing ?? 3);
    for (const [x, y] of left) out.column(x, y, podium, high, stone, radius);
    if (left.length > 1) {
      const [from, to] = [left[0]!, left[Math.min(left.length, front) - 1]!];
      out.box((from[0] + to[0]) / 2, from[1], to[0] - from[0] + radius * 3, radius * 2.4, podium + high, podium + high + beam, stone);
    }
    return;
  }
  for (const [x, y] of spots) out.column(x, y, podium, high, stone, radius);
  const porch = around ? gap * 1.6 : gap * 2.3;
  const room = around ? w - gap * 2 : w;
  const back = around ? -d / 2 + gap * 1.2 : -d / 2;
  const front0 = d / 2 - porch;
  out.box(0, (front0 + back) / 2, room, front0 - back, podium, podium + high, S.plaster);
  out.box(0, front0 + 0.1, Math.min(5, room * 0.3), 0.5, podium, podium + high * 0.6, S.bronze);
  out.box(0, 0, w + radius * 3, d + radius * 3, podium + high, podium + high + beam, stone);
  out.gable(0, 0, w + radius * 3, d + radius * 3, podium + high + beam, (w / 2) * 0.36, S.tiles, stone);
}

function tholos(out: Solids, { diameter, height, columns }: Of<'tholos'>, look: Look): void {
  const r = diameter / 2;
  out.round(0, 0, -2, 1.4, r + 1.2, r + 1.2, S.travertine, 24).disc(0, 0, 1.4, r + 1.2, S.travertine);
  const high = height * 0.62;
  const standing = look === 'ruin' ? 3 : columns;
  for (let i = 0; i < standing; i++) {
    const angle = (i / columns) * 2 * Math.PI;
    out.column(r * Math.cos(angle), r * Math.sin(angle), 1.4, high, MARBLE, high / 20);
  }
  if (look === 'ruin') return;
  out.round(0, 0, 1.4, 1.4 + high, r * 0.68, r * 0.68, MARBLE, 20);
  out.round(0, 0, 1.4 + high, 2.6 + high, r + 0.5, r + 0.5, MARBLE, 24).round(0, 0, 2.6 + high, height, r + 0.9, 0.4, S.tiles, 24);
}

function pantheon(out: Solids, { height }: Of<'pantheon'>): void {
  const wall = patterned(S.brick, MATERIAL.plain, 0, 0);
  out.round(0, 0, -2, height * 0.7, 27.5, 27.5, wall, 40);
  // The dome is steps of concrete outside, and flat towards the opening.
  const rings: [number, number][] = [[27.5, 0.7], [25.5, 0.74], [24, 0.79], [22.4, 0.84], [20, 0.885]];
  for (const [i, [r, low]] of rings.entries()) {
    const [inner, top] = rings[i + 1] ?? [18.5, 0.91];
    out.round(0, 0, height * low, height * low, r, inner + 0.4, S.lead, 40);
    out.round(0, 0, height * low, height * top, inner + 0.4, inner, S.lead, 40);
  }
  out.dome(0, 0, height * 0.91, 18.5, height * 0.1, S.lead, { sides: 40, open: 4.4 });
  out.disc(0, 0, height * 0.985, 4.4, S.dark, 20);
  out.box(0, 29, 34, 8, -2, height * 0.68, wall, S.tiles);
  for (let row = 0; row < 3; row++) {
    for (let i = 0; i < 8; i++) if (row === 0 || [0, 2, 5, 7].includes(i)) out.column(-14.7 + i * 4.2, 45.5 - row * 4.3, 1, 14, S.granite, 0.75);
  }
  out.box(0, 39.5, 34, 14.5, -2, 1, S.travertine).box(0, 39.5, 33.5, 14, 15, 18.5, MARBLE);
  out.gable(0, 38.5, 33.5, 16, 18.5, 6.4, S.tiles, MARBLE);
}

/** Whether a compass direction lies within [from, to), going clockwise. */
const within = (bearing: number, [from, to]: readonly [number, number]) => ((bearing - from + 720) % 360) < ((to - from + 360) % 360);

function amphitheatre(out: Solids, { length, width, height, arena, storeys, gap }: Of<'amphitheatre'>, look: Look, turn: number): void {
  const sides = 80;
  if (look === 'grass') {
    // Its banks sank in and grew over.
    const [edge, crest, floor] = [[length, width], [(length + arena[0]) / 2, (width + arena[1]) / 2], arena].map(([l, w]) => oval(l!, w!, 40)) as [[number, number][], [number, number][], [number, number][]];
    out.lid(floor, 0.4, S.grass);
    edge.forEach((from, i) => {
      const j = (i + 1) % edge.length;
      out.quad([...from, -1], [...edge[j]!, -1], [...crest[j]!, height * 0.3], [...crest[i]!, height * 0.3], S.grass);
      out.quad([...crest[i]!, height * 0.3], [...crest[j]!, height * 0.3], [...floor[j]!, 0.4], [...floor[i]!, 0.4], S.grass);
    });
    return;
  }
  const ring = (share: number) => oval(arena[0] + (length - arena[0]) * share, arena[1] + (width - arena[1]) * share, sides);
  const [outer, second, inner] = [ring(1), ring(0.86), ring(0)];
  const storey = height / (storeys + 0.12);
  const round = (Math.PI * (length + width)) / 2 / sides;
  const face = { ...S.travertine, material: MATERIAL.arcade, a: round, b: storey } as Surface;
  const broken = look === 'ruin';
  const random = dice(length);
  const floor = 0.4;
  out.lid(inner, floor, broken ? S.brick : S.sand);
  if (broken) {
    // The floor is gone, and the passages below it lie open.
    for (let i = -4; i <= 4; i++) out.box(i * (arena[1] / 11), 0, 1.2, arena[0] * 0.8 * Math.sqrt(1 - (i / 5.5) ** 2), floor, floor + 1.6, S.brick);
  }
  for (let i = 0; i < sides; i++) {
    const j = (i + 1) % sides;
    const angle = ((i + 0.5) / sides) * 360;
    // The oval's angle runs anticlockwise from the building's right.
    const bearing = (turn + 90 - angle + 720) % 360;
    const gone = broken && gap !== undefined && within(bearing, gap);
    const at = (points: typeof outer, k: number, z: number) => [points[k]![0], points[k]![1], z] as const;
    const wall = (points: typeof outer, high: number, surface: Surface) => out.wall(points[i]!, points[j]!, -2, high, surface, i * round);
    const top = broken ? height * (0.56 + random() * 0.07) : height * 0.8;
    if (!gone) {
      wall(outer, height, face);
      out.wall(second[j]!, second[i]!, top - 3, height, S.travertine);
      out.quad(at(outer, i, height), at(outer, j, height), at(second, j, height), at(second, i, height), S.travertine);
    } else {
      wall(second, top, face);
    }
    const low = at(inner, i, 4);
    const [p, q] = [broken ? ring(0.8) : second, broken ? top : height * 0.8];
    out.quad(at(p, i, q), low, at(inner, j, 4), at(p, j, q), broken ? S.brick : patterned(MARBLE, MATERIAL.seats, 1, 1));
    if (broken) out.quad(at(second, i, top), at(p, i, q), at(p, j, q), at(second, j, top), S.travertine);
    out.wall(inner[j]!, inner[i]!, floor, 4, MARBLE);
  }
}

/** A sports ground of today: banks of seats around grass, with a roof over the seats if it has one. */
function stadium(out: Solids, { length, width, height, field, roof, arch: over, arches }: Of<'stadium'>): void {
  const sides = 48;
  const shape = (l: number, w: number) => oval(l, w, sides);
  const [outer, inner, cover] = [shape(length, width), shape(field[0], field[1]), shape(field[0] * 0.5 + length * 0.5, field[1] * 0.5 + width * 0.5)];
  if (over) london.over(out, -width * 0.3, length * 1.05, over);
  out.lid(inner, 0.6, { ...S.grass });
  out.lid(rectangle(0, 0, field[1] * 0.62, field[0] * 0.66), 0.9, { ...S.grass, colour: [98, 140, 72] });
  for (let i = 0; i < sides; i++) {
    const j = (i + 1) % sides;
    out.wall(outer[i]!, outer[j]!, -2, height, patterned(S.concrete, MATERIAL.flats, 5, 5));
    out.quad([...outer[i]!, height], [...inner[i]!, 1.5], [...inner[j]!, 1.5], [...outer[j]!, height], S.concrete);
    if (roof) {
      const white = { ...MARBLE };
      out.quad([...outer[i]!, height + 8], [...outer[j]!, height + 8], [...cover[j]!, height + 11], [...cover[i]!, height + 11], white);
      out.quad([...outer[j]!, height + 8], [...outer[i]!, height + 8], [...cover[i]!, height + 11], [...cover[j]!, height + 11], white);
    }
  }
  // Two bows of steel carry the roof, one over each long side.
  for (const side of arches ? [-1, 1] : []) {
    const spot = (i: number): [number, number] => [(i / 20 - 0.5) * length * 1.12, 4 + (arches! - 4) * Math.sin((i / 20) * Math.PI)];
    for (let i = 0; i < 20; i++) {
      const [[y0, z0], [y1, z1]] = [spot(i), spot(i + 1)];
      const [x, r] = [side * width * 0.34, 1.7];
      out.quad([x - r, y0, z0 + r], [x + r, y0, z0 + r], [x + r, y1, z1 + r], [x - r, y1, z1 + r], MARBLE).quad([x + r, y0, z0 - r], [x - r, y0, z0 - r], [x - r, y1, z1 - r], [x + r, y1, z1 - r], MARBLE);
      out.quad([x + r, y0, z0 - r], [x + r, y1, z1 - r], [x + r, y1, z1 + r], [x + r, y0, z0 + r], MARBLE).quad([x - r, y1, z1 - r], [x - r, y0, z0 - r], [x - r, y0, z0 + r], [x - r, y1, z1 + r], MARBLE);
    }
  }
}

function theatre(out: Solids, { diameter, height, storeys, palace: above }: Of<'theatre'>, look: Look): void {
  const r = diameter / 2;
  const storey = height / storeys;
  const broken = look === 'ruin';
  // The seats are the half circle behind the stage, which stands at the front.
  const range = broken ? ([200, 300] as const) : ([180, 360] as const);
  const sides = broken ? 18 : 32;
  const span = ((range[1] - range[0]) * Math.PI) / 180;
  const top = broken ? storey * 2 : height;
  out.round(0, 0, -2, top, r, r, { ...S.travertine, material: MATERIAL.arcade, a: (span * r) / sides, b: storey }, sides, range);
  out.round(0, 0, top, top, r, r * 0.86, S.travertine, sides, range);
  if (above) {
    out.round(0, 0, top, top + above, r * 0.98, r * 0.98, patterned(S.plaster, MATERIAL.windows, 4, 5), sides, range);
    out.round(0, 0, top + above, top + above + 3, r * 1.01, r * 0.72, S.tiles, sides, range);
    out.round(0, 0, top + above + 3, 3, r * 0.72, r * 0.7, S.plaster, sides, range);
    return;
  }
  out.round(0, 0, top, broken ? top * 0.7 : 2, r * 0.86, broken ? r * 0.6 : r * 0.3, broken ? S.brick : patterned(MARBLE, MATERIAL.seats, 1, 1), sides, range);
  if (broken) return;
  out.disc(0, 0, 1, r * 0.3, MARBLE, 24);
  // The stage, as wide as the seats and as high.
  out.box(0, r * 0.16, diameter * 0.98, r * 0.24, -2, height * 0.82, patterned(MARBLE, MATERIAL.colonnade, 4, storey), null);
  out.gableAcross(0, r * 0.16, diameter * 0.98, r * 0.24, height * 0.82, 3, S.tiles, MARBLE);
}

/** Seats along a track, round at the front and straight at the back, where the races start. */
function circus(out: Solids, { length, width, height, obelisks }: Of<'circus'>, look: Look): void {
  const r = width / 2;
  const bank = Math.min(r * 0.42, height * 1.35);
  const end = length / 2 - r;
  const line = (inset: number): [number, number][] => {
    const points: [number, number][] = [[r - inset, -length / 2]];
    for (let i = 0; i <= 16; i++) {
      const angle = (i / 16) * Math.PI;
      points.push([(r - inset) * Math.cos(angle), end + (r - inset) * Math.sin(angle)]);
    }
    return [...points, [-r + inset, -length / 2]];
  };
  const [outer, inner] = [line(0), line(bank)];
  if (look === 'ruin') {
    out.lid(inner, 0.3, S.grass);
    return ragged(out, outer, 0, height * 0.6, S.brick, 2.5, length, false);
  }
  if (look === 'grass') {
    // Its shape in the ground: banks around a long hollow.
    out.lid(inner, 0.3, S.grass);
    for (let i = 0; i + 1 < outer.length; i++) out.quad([...outer[i]!, 3], [...inner[i]!, 0.3], [...inner[i + 1]!, 0.3], [...outer[i + 1]!, 3], S.grass);
    return;
  }
  const timber = look === 'early';
  const face = timber ? patterned({ ...S.plaster, colour: [150, 118, 84] }, MATERIAL.plain, 0, 0) : patterned(S.travertine, MATERIAL.arcade, 5, height / 3);
  out.lid(inner, 0.4, S.sand);
  let along = 0;
  for (let i = 0; i + 1 < outer.length; i++) {
    const [a, b, c, d] = [outer[i]!, outer[i + 1]!, inner[i + 1]!, inner[i]!];
    out.wall(a, b, -2, height, face, along);
    along += Math.hypot(b[0] - a[0], b[1] - a[1]);
    out.quad([...a, height], [...d, 2], [...c, 2], [...b, height], timber ? face : patterned(MARBLE, MATERIAL.seats, 1, 1));
    out.wall(c, d, 0.4, 2, S.travertine);
  }
  // Seen from outside the ends of the two banks are closed, with the starting gates between them.
  for (const side of [-1, 1]) {
    const [x0, x1] = [side * r, side * (r - bank)];
    const [a, b, c] = [[x0, -length / 2, -2], [x1, -length / 2, 2], [x0, -length / 2, height]] as const;
    if (side < 0) out.triangle(a, b, c, S.travertine);
    else out.triangle(b, a, c, S.travertine);
  }
  if (timber) return;
  out.box(0, -length / 2 + 4, (r - bank) * 2, 8, -2, height * 0.45, patterned(MARBLE, MATERIAL.arcade, 5, height * 0.45));
  const spine = length * 0.55;
  out.box(0, 0, 6, spine, 0.4, 1.8, MARBLE);
  for (let i = 0; i < obelisks; i++) {
    out.box(0, obelisks === 1 ? 0 : -spine / 4 + (i * spine) / 2, 4, 4, 1.8, 4, MARBLE);
    needle(out, 0, obelisks === 1 ? 0 : -spine / 4 + (i * spine) / 2, 4, 24 + i * 6);
  }
  for (const y of [-spine / 2, spine / 2]) for (const x of [-1.5, 0, 1.5]) out.round(x, y, 1.8, 7, 0.9, 0.1, S.bronze, 8);
}

/** A square or a garden with halls of columns around it. */
function court(out: Solids, { width, depth, height, porch, ground, open, stone }: Of<'court'>, look: Look): void {
  const floor = { paving: S.paving, marble: MARBLE, grass: S.grass, water: S.water }[ground ?? 'paving'];
  const [w, d] = [width - 2 * porch, depth - 2 * porch];
  out.lid(rectangle(0, 0, w + 0.2, d + 0.2), 0.35, floor);
  if (look === 'ruin') {
    ragged(out, rectangle(0, 0, width, depth), 0, height * 0.5, S.brick, 1, width * 7 + depth);
    const random = dice(width);
    for (let i = 0; i < 10; i++) out.column((random() - 0.5) * w, (random() < 0.5 ? -0.5 : 0.5) * d, 0.3, 2 + random() * height * 0.6, MARBLE, 0.6);
    return;
  }
  const row = patterned(MARBLE, MATERIAL.colonnade, Math.max(2.5, height / 2.6), height * 0.82);
  // Each side is a long hall that opens inwards. The front can be left out.
  const halls: [number, number, number, number, 0 | 1 | 2 | 3][] = [
    [0, -depth / 2 + porch / 2, width, porch, 2], [width / 2 - porch / 2, 0, porch, d, 3], [-width / 2 + porch / 2, 0, porch, d, 1],
    ...(open ? [] : [[0, depth / 2 - porch / 2, width, porch, 0] as [number, number, number, number, 0]]),
  ];
  for (const [x, y, across, deep, inside] of halls) {
    const ring = rectangle(x, y, across, deep);
    ring.forEach((from, i) => out.wall(from, ring[(i + 1) % 4]!, -2, height, i === inside ? row : stone ? S.travertine : S.plaster));
    // Courts of stone have flat roofs.
    if (stone) out.lid(ring, height, S.travertine);
    else if (across > deep) out.gableAcross(x, y, across, deep, height, deep * 0.2, S.tiles, S.plaster);
    else out.gable(x, y, across, deep, height, across * 0.2, S.tiles, S.plaster);
  }
}

/** A hall with a high nave and lower aisles: a Roman basilica, or a building like one. */
function hall(out: Solids, { width, depth, height, apse, face }: Of<'hall'>, look: Look): void {
  const wall = { arches: patterned(MARBLE, MATERIAL.arcade, 6, height * 0.32), columns: patterned(MARBLE, MATERIAL.colonnade, 4.5, height * 0.6), brick: patterned(S.brick, MATERIAL.windows, 6, height * 0.4) }[face ?? 'arches'];
  if (look === 'ruin') return ragged(out, rectangle(0, 0, width, depth), 0, height * 0.45, S.brick, 2, width * 3 + depth);
  if (look === 'vaults') {
    // The three vaults of the north aisle still stand.
    out.box(-width / 2 + width * 0.13, 0, width * 0.26, depth, -2, height * 0.72, patterned(S.brick, MATERIAL.arcade, depth / 3.2, height * 0.68), S.brick);
    return void out.box(0, 0, width, depth, -2, 0.8, S.paving);
  }
  if (look === 'floor') {
    out.box(0, 0, width, depth, -2, 1, S.paving);
    for (let i = 0; i < 7; i++) out.column(width * 0.3, -depth * 0.4 + i * depth * 0.13, 1, 1.5 + (i % 3) * 1.2, S.travertine, 0.7);
    return;
  }
  const [low, nave] = [height * 0.58, width * 0.5];
  out.box(0, 0, width, depth, -2, low, wall, null);
  out.hip(0, 0, width, depth, low, (width - nave) * 0.14, S.tiles);
  out.box(0, 0, nave, depth * 0.9, low, height * 0.86, patterned(S.plaster, MATERIAL.windows, 5, height * 0.3), null);
  out.gable(0, 0, nave, depth * 0.9, height * 0.86, height * 0.14, S.tiles, S.plaster);
  if (apse) {
    out.round(0, -depth / 2, -2, height * 0.7, nave * 0.42, nave * 0.42, S.brick, 14, [180, 360]);
    out.round(0, -depth / 2, height * 0.7, height * 0.8, nave * 0.45, 0.2, S.tiles, 14, [180, 360]);
  }
}

function church(out: Solids, shape: Of<'church'>): void {
  const { width, depth, height, dome, tower: bells, towers, facade, atrium, brick } = shape;
  const wall = patterned(brick ? S.brick : S.plaster, MATERIAL.windows, 6, height * 0.45);
  const roof = shape.roof === 'lead' ? S.slate : S.tiles;
  const nave = width * 0.48;
  out.box(0, 0, width, depth, -3, height * 0.55, wall, null).hip(0, 0, width, depth, height * 0.55, height * 0.12, roof);
  out.box(0, 0, nave, depth, height * 0.5, height * 0.84, wall, null).gable(0, 0, nave, depth, height * 0.84, height * 0.16, roof, S.plaster);
  if (shape.transept) {
    const y = -depth * 0.27;
    out.box(0, y, shape.transept, nave, -3, height * 0.84, wall, null).gableAcross(0, y, shape.transept, nave, height * 0.84, height * 0.16, roof, S.plaster);
  }
  out.round(0, -depth / 2, -3, height * 0.7, nave * 0.4, nave * 0.4, wall, 12, [180, 360]);
  out.round(0, -depth / 2, height * 0.7, height * 0.8, nave * 0.43, 0.2, roof, 12, [180, 360]);
  if (facade) {
    const front = patterned(S.travertine, MATERIAL.colonnade, width / 8, height * 0.5);
    out.box(0, depth / 2 + 1, width * 1.04, 3, -3, height * 0.62, front, S.travertine);
    out.box(0, depth / 2 + 1, nave * 1.15, 3, height * 0.6, height * 1.08, front, S.travertine);
    out.gable(0, depth / 2 + 1, nave * 1.15, 3, height * 1.08, height * 0.13, S.travertine, S.travertine, 0.2);
  }
  if (dome) domed(out, 0, dome.along * depth, height * 0.8, dome);
  for (const side of towers ? [-1, 1] : []) bellTower(out, side * width * 0.42, depth / 2 - 1, width * 0.17, towers!, S.travertine, roof);
  if (bells) bellTower(out, bells.x, bells.y, bells.side, bells.height, shape.roof === 'lead' ? S.travertine : S.brick, roof);
  if (atrium) {
    const y = depth / 2 + atrium / 2;
    out.lid(rectangle(0, y, width * 0.8, atrium), 0.3, S.paving);
    for (const side of [-1, 1]) out.box(side * width * 0.4, y, 5, atrium, -3, 7, patterned(S.plaster, MATERIAL.colonnade, 3, 5), roof);
    out.box(0, depth / 2 + atrium, width * 0.8 + 5, 6, -3, 8, patterned(S.plaster, MATERIAL.colonnade, 3, 5), roof);
  }
}

function bellTower(out: Solids, x: number, y: number, side: number, height: number, surface: Surface, roof: Surface = S.tiles): void {
  out.box(x, y, side, side, -3, height * 0.93, patterned(surface, MATERIAL.windows, side / 2.4, 4.6), null);
  out.hip(x, y, side, side, height * 0.93, height * 0.07, roof, 0.3);
}

/** A drum with windows, a dome and a lantern, up to a height. */
function domed(out: Solids, x: number, y: number, low: number, { diameter, top, lantern = diameter * 0.21, rise = Math.min(diameter * 0.575, (top - low - lantern) * 0.7), surface: skin = 'lead' }: Dome): void {
  const r = diameter / 2;
  const surface = { lead: S.lead, stone: MARBLE, gold: S.gold }[skin];
  const drumTop = top - lantern - rise;
  out.round(x, y, low - 3, drumTop, r * 1.05, r * 1.05, patterned(S.plaster, MATERIAL.windows, r * 0.5, drumTop - low + 3), 24);
  out.round(x, y, drumTop, drumTop, r * 1.12, r, S.travertine, 24);
  out.dome(x, y, drumTop, r, rise, surface, { open: r * 0.16 });
  out.round(x, y, drumTop + rise * 0.96, top - lantern * 0.25, r * 0.16, r * 0.14, S.travertine, 10);
  out.round(x, y, top - lantern * 0.25, top, r * 0.17, 0.05, surface, 10);
}

/** The great baths: a vaulted cold hall in the middle, a round hot hall at the front, a court for exercise on each side. */
function baths(out: Solids, { width, depth, height, precinct }: Of<'baths'>, look: Look): void {
  const [side, middle] = [width * 0.24, width * 0.52];
  const brick = patterned(S.brick, MATERIAL.arcade, 9, height * 0.5);
  const hot = Math.min(middle * 0.17, depth * 0.17);
  if (precinct) {
    const [w, d] = precinct;
    out.lid(rectangle(0, 0, w, d), 0.15, look === 'ruin' ? S.grass : { ...S.grass, colour: [121, 141, 84] });
    if (look !== 'ruin') {
      const row = patterned(S.plaster, MATERIAL.colonnade, 4, 6);
      for (const [x, y, across, deep] of [[0, -d / 2, w, 9], [0, d / 2, w, 9], [-w / 2, 0, 9, d], [w / 2, 0, 9, d]] as const) {
        out.box(x, y, across, deep, -3, 7, row, null);
        if (across > deep) out.gableAcross(x, y, across, deep, 7, 2, S.tiles, S.plaster);
        else out.gable(x, y, across, deep, 7, 2, S.tiles, S.plaster);
      }
    } else ragged(out, rectangle(0, 0, w, d), 0, 7, S.brick, 1.5, w);
  }
  if (look === 'ruin') {
    for (const [x, y, across, deep, high] of [
      [0, 0, middle, depth * 0.42, 1], [-middle / 2 - side / 2, 0, side, depth * 0.9, 0.6], [middle / 2 + side / 2, 0, side, depth * 0.9, 0.6],
      [0, -depth * 0.34, middle * 0.8, depth * 0.24, 0.75], [0, depth * 0.3, middle * 0.5, depth * 0.2, 0.7],
    ] as const) ragged(out, rectangle(x, y, across, deep), 0, height * high, S.brick, 3, width + x * 3 + y);
    ragged(out, circle(0, depth / 2, hot, 14), 0, height * 0.95, S.brick, 3, width + 5);
    return;
  }
  // The cold hall under three vaults, higher than everything around it.
  out.box(0, 0, middle * 0.62, depth * 0.24, -3, height * 0.86, brick, null);
  for (const x of [-1, 0, 1]) out.gable((x * middle * 0.62) / 3, 0, (middle * 0.62) / 3, depth * 0.24, height * 0.86, height * 0.14, S.tiles, S.plaster, 0);
  out.box(0, 0, middle, depth * 0.5, -3, height * 0.5, brick, S.paving);
  out.box(0, depth * 0.31, middle * 0.8, depth * 0.16, -3, height * 0.55, brick, S.paving);
  // The open pool behind it.
  out.lid(rectangle(0, -depth * 0.32, middle * 0.5, depth * 0.12), 0.6, S.water);
  out.box(0, -depth * 0.46, middle, depth * 0.06, -3, height * 0.6, brick, S.tiles);
  for (const x of [-1, 1]) out.box(x * middle * 0.39, -depth * 0.34, middle * 0.22, depth * 0.2, -3, height * 0.45, brick, S.paving);
  out.round(0, depth * 0.42, -3, height * 0.8, hot, hot, brick, 24).dome(0, depth * 0.42, height * 0.8, hot, height * 0.22, S.tiles);
  for (const x of [-1, 1]) {
    const middleOf = x * (middle / 2 + side / 2);
    out.lid(rectangle(middleOf, 0, side * 0.6, depth * 0.5), 0.5, S.paving);
    const ring = rectangle(middleOf, 0, side, depth * 0.92);
    ring.forEach((from, i) => out.wall(from, ring[(i + 1) % 4]!, -3, height * 0.45, brick));
    for (const [cx, cy, across, deep] of [
      [middleOf - side * 0.4, 0, side * 0.2, depth * 0.92], [middleOf + side * 0.4, 0, side * 0.2, depth * 0.92],
      [middleOf, -depth * 0.36, side * 0.6, depth * 0.2], [middleOf, depth * 0.36, side * 0.6, depth * 0.2],
    ] as const) out.box(cx, cy, across, deep, 0, height * 0.45, patterned(S.plaster, MATERIAL.colonnade, 4, height * 0.36), S.paving);
  }
}

/** Wings around one or more courts. */
function palace(out: Solids, { width, depth, height, courts, wing, storey, colour, roof }: Of<'palace'>, look: Look): void {
  const face = { brick: S.brick, plaster: S.plaster, travertine: S.travertine, marble: MARBLE, tezontle: TEZONTLE }[colour ?? 'plaster'];
  const wall = patterned(face, MATERIAL.windows, 4.2, storey ?? 6);
  if (look === 'ruin') {
    for (let i = 0; i < courts; i++) {
      const w = width / courts;
      ragged(out, rectangle(-width / 2 + w * (i + 0.5), 0, w * 0.96, depth), 0, height * 0.6, S.brick, 2, width + i);
      ragged(out, rectangle(-width / 2 + w * (i + 0.5), 0, w * 0.5, depth * 0.5), 0, height * 0.45, S.brick, 1.5, depth + i);
    }
    return;
  }
  const ring = rectangle(0, 0, width, depth);
  ring.forEach((from, i) => out.wall(from, ring[(i + 1) % 4]!, -4, height, wall));
  const cover = { flat: S.paving, lead: S.slate, tiles: S.tiles }[roof ?? 'tiles'];
  const beam = (x: number, y: number, across: number, deep: number) => {
    if (roof === 'flat') return void out.lid(rectangle(x, y, across, deep), height, cover);
    if (across > deep) out.gableAcross(x, y, across, deep, height, deep * 0.17, cover, face, 0.5);
    else out.gable(x, y, across, deep, height, across * 0.17, cover, face, 0.5);
  };
  // Without a court one hipped roof covers it all.
  if (!courts) return void (roof === 'flat' ? out.lid(ring, height, cover) : out.hip(0, 0, width, depth, height, Math.min(width, depth) * 0.17, cover, 0.5));
  for (const side of [-1, 1]) beam(0, side * (depth / 2 - wing / 2), width, wing);
  const step = (width - wing) / courts;
  for (let i = 0; i <= courts; i++) beam(-width / 2 + wing / 2 + i * step, 0, wing, depth);
  for (let i = 0; i < courts; i++) {
    const [x, w, d] = [-width / 2 + wing / 2 + (i + 0.5) * step, step - wing, depth - 2 * wing];
    if (w < 2 || d < 2) continue;
    const inner = rectangle(x, 0, w, d);
    inner.forEach((from, k) => out.wall(inner[(k + 1) % 4]!, from, 0, height, patterned(face, MATERIAL.arcade, 4.2, storey ?? 6)));
    out.lid(inner, 0.4, S.paving);
  }
}

/** A great round tomb, and the castle one of them became. */
function drum(out: Solids, { base, diameter, height, top }: Of<'drum'>, look: Look): void {
  const r = diameter / 2;
  const stone = look === 'castle' ? patterned({ ...S.brick, colour: [196, 160, 116] }, MATERIAL.blocks, 0, 0) : patterned(S.travertine, MATERIAL.blocks, 0, 0);
  if (look === 'ruin' || look === 'garden') {
    out.round(0, 0, -2, height * 0.34, r, r, S.brick, 40).round(0, 0, height * 0.34, height * 0.3, r, r * 0.72, look === 'garden' ? S.foliage : S.grass, 40);
    out.round(0, 0, height * 0.3, 3, r * 0.72, r * 0.6, S.brick, 40).disc(0, 0, 3, r * 0.6, look === 'garden' ? S.foliage : S.sand, 40);
    return;
  }
  const foot = base ? height * 0.2 : 0;
  if (base) out.box(0, 0, base, base, -2, foot, stone, S.paving);
  const wall = height * (top === 'trees' ? 0.3 : 0.55);
  out.round(0, 0, foot - 2, wall, r, r, stone, 48);
  if (look === 'castle') {
    out.round(0, 0, wall, wall + 3, r + 1.2, r + 1.2, patterned(stone, MATERIAL.arcade, 1.6, 3), 48).disc(0, 0, wall + 3, r + 1.2, S.paving, 48);
    out.box(0, 0, r * 0.95, r * 0.7, wall + 3, height * 0.86, patterned(S.plaster, MATERIAL.windows, 4, 5), null).hip(0, 0, r * 0.95, r * 0.7, height * 0.86, 3, S.tiles);
    out.box(0, 0, 2.4, 2.4, height * 0.86, height * 0.92, S.travertine).round(0, 0, height * 0.92, height, 1, 0.3, S.bronze, 6);
    for (const [x, y] of rectangle(0, 0, base! * 0.94, base! * 0.94)) {
      out.round(x, y, -2, height * 0.34, 8, 8, stone, 12).disc(x, y, height * 0.34, 8, S.paving, 12);
    }
    return;
  }
  if (top === 'trees') {
    out.round(0, 0, wall, height * 0.62, r, r * 0.45, S.foliage, 40);
    out.round(0, 0, height * 0.62, height * 0.8, r * 0.36, r * 0.36, S.travertine, 24).round(0, 0, height * 0.8, height * 0.92, r * 0.36, 2, S.foliage, 24);
  } else {
    out.round(0, 0, wall, wall + height * 0.14, r, r * 0.5, S.foliage, 40);
    out.box(0, 0, r * 0.55, r * 0.55, wall, height * 0.84, MARBLE);
  }
  out.box(0, 0, 3, 3, height * 0.8, height * 0.92, MARBLE).round(0, 0, height * 0.9, height, 1.3, 0.5, S.bronze, 7);
}

function arch(out: Solids, { width, depth, height, openings, four }: Of<'arch'>): void {
  // The middle opening is twice as wide as those beside it.
  const main = openings === 3 ? width * 0.26 : width * 0.4;
  const beside = openings === 3 ? width * 0.135 : 0;
  const attic = height * 0.72;
  const gaps: [number, number, number][] = [[0, main, height * 0.56]];
  if (beside) for (const side of [-1, 1]) gaps.push([side * width * 0.315, beside, height * 0.37]);
  gaps.sort((a, b) => a[0] - b[0]);
  let x = -width / 2;
  for (const [middle, wide, high] of [...gaps, [width / 2, 0, 0] as [number, number, number]]) {
    const edge = middle - wide / 2;
    out.box((x + edge) / 2, 0, edge - x, depth, -2, attic, MARBLE);
    x = middle + wide / 2;
    if (!wide) continue;
    // The round head of the opening, as steps of stone that close in on it.
    const spring = high - wide / 2;
    for (let i = 0; i < 6; i++) {
      const [a, b] = [(i / 6) * wide - wide / 2, ((i + 1) / 6) * wide - wide / 2];
      const rise = Math.sqrt(Math.max(0, (wide / 2) ** 2 - Math.min(Math.abs(a), Math.abs(b)) ** 2));
      out.box(middle + (a + b) / 2, 0, b - a, depth, spring + rise, attic, MARBLE);
      out.quad([middle + a, depth / 2, spring + rise], [middle + b, depth / 2, spring + rise], [middle + b, -depth / 2, spring + rise], [middle + a, -depth / 2, spring + rise], MARBLE);
    }
  }
  out.box(0, 0, width * 1.03, depth * 1.08, attic, attic + height * 0.05, S.travertine).box(0, 0, width * 0.97, depth * 0.95, attic, height, MARBLE);
  if (!four && openings) for (const side of [-1, 1]) for (const at of openings === 3 ? [-0.47, -0.19, 0.19, 0.47] : [-0.42, 0.42]) out.column(at * width, side * (depth / 2 + 0.5), height * 0.12, height * 0.58, S.granite, height / 45);
}

function column(out: Solids, { height, diameter }: Of<'column'>): void {
  const r = diameter / 2;
  const foot = height * 0.15;
  out.box(0, 0, diameter * 1.6, diameter * 1.6, -1, foot, MARBLE);
  out.round(0, 0, foot, height * 0.86, r, r * 0.9, patterned(MARBLE, MATERIAL.blocks, 0, 0), 16);
  out.box(0, 0, diameter * 1.25, diameter * 1.25, height * 0.86, height * 0.89, MARBLE);
  out.round(0, 0, height * 0.89, height * 0.92, r * 0.5, r * 0.5, MARBLE, 8).round(0, 0, height * 0.92, height, 0.7, 0.3, S.bronze, 6);
}

function needle(out: Solids, x: number, y: number, low: number, high: number, stone: Surface = S.granite): void {
  const [a, b] = [high * 0.05, high * 0.034];
  const [foot, head] = [rectangle(x, y, 2 * a, 2 * a), rectangle(x, y, 2 * b, 2 * b)];
  foot.forEach((from, i) => {
    const j = (i + 1) % 4;
    out.quad([...from, low], [...foot[j]!, low], [...head[j]!, low + high * 0.92], [...head[i]!, low + high * 0.92], stone);
    out.triangle([...head[i]!, low + high * 0.92], [...head[j]!, low + high * 0.92], [x, y, low + high], stone);
  });
}

function obelisk(out: Solids, { height, base = true }: Of<'obelisk'>): void {
  if (!base) return needle(out, 0, 0, -1, height + 1, MARBLE);
  out.box(0, 0, height * 0.2, height * 0.2, -1, height * 0.16, S.travertine);
  needle(out, 0, 0, height * 0.16, height * 0.84);
}

function pyramid(out: Solids, side: number, low: number, high: number, surface: Surface = { ...MARBLE, material: MATERIAL.blocks }): void {
  const ring = rectangle(0, 0, side, side);
  ring.forEach((from, i) => out.triangle([...from, low - 1], [...ring[(i + 1) % 4]!, low - 1], [0, 0, high], surface));
}

function tower(out: Solids, { side, height, steps: levels, stone }: Of<'tower'>): void {
  const wall = stone ? patterned(S.tuff, MATERIAL.blocks, 0, 0) : null;
  let low = -3;
  for (let i = 0; i < (levels ?? 1); i++) {
    const [wide, high] = [side * (1 - i * 0.22), (height * (i + 1)) / (levels ?? 1)];
    out.box(0, 0, wide, wide, low, high, wall ?? patterned(S.brick, MATERIAL.windows, wide / 2.2, 7), S.paving);
    for (const [x, y] of [...rectangle(0, 0, wide - 1, wide - 1), [0, wide / 2 - 0.5], [0, -wide / 2 + 0.5], [wide / 2 - 0.5, 0], [-wide / 2 + 0.5, 0]] as [number, number][]) out.box(x, y, 1, 1, high, high + 1.3, wall ?? S.brick);
    low = high;
  }
}

function block(out: Solids, { width, depth, height, style, roof }: Of<'block'>): void {
  const wall = {
    brick: patterned(S.brick, MATERIAL.windows, 4, 5), plaster: patterned(S.plaster, MATERIAL.windows, 4, 5.5), marble: patterned(MARBLE, MATERIAL.windows, 5, 7),
    columns: patterned(MARBLE, MATERIAL.colonnade, 5, height * 0.8), arches: patterned({ ...MARBLE, colour: [232, 226, 210] }, MATERIAL.arcade, width / 9, height / 6.6),
    glass: patterned(S.glass, MATERIAL.glass, 3, 3.6), flats: patterned({ ...S.concrete, colour: [222, 214, 198] }, MATERIAL.flats, 4, 3.2), concrete: patterned(S.concrete, MATERIAL.terrace, 0, 0),
  }[style];
  out.box(0, 0, width, depth, -3, height, wall, roof ? null : S.concrete);
  if (roof) out.hip(0, 0, width, depth, height, Math.min(width, depth) * (roof === 'slate' ? 0.4 : 0.17), roof === 'slate' ? S.slate : S.tiles);
}

function rotunda(out: Solids, { diameter, height, dome: rise, surface, aisle, roof }: Of<'rotunda'>, look: Look): void {
  const r = diameter / 2;
  const wall = surface === 'glass' ? patterned(S.glass, MATERIAL.glass, 3, 4) : patterned(surface === 'concrete' ? S.concrete : S.brick, surface === 'concrete' ? MATERIAL.flats : MATERIAL.windows, r * 0.45, height * 0.5);
  if (look === 'ruin') return ragged(out, circle(0, 0, r, 10), 0, height, S.brick, 1.8, diameter);
  if (aisle) out.round(0, 0, -2, height * 0.45, r + aisle, r + aisle, wall, 32).round(0, 0, height * 0.45, height * 0.62, r + aisle + 0.6, r, surface === 'glass' ? wall : S.tiles, 32);
  out.round(0, 0, -2, height, r, r, wall, 32);
  const cover = surface === 'glass' ? { ...S.glass, colour: [150, 178, 168] as const } : roof === 'lead' ? S.lead : surface === 'concrete' ? S.concrete : S.tiles;
  if (rise) out.dome(0, 0, height, r * 1.02, rise, cover, { sides: 32 });
  else out.round(0, 0, height, height + r * 0.35, r * 1.04, 0.2, cover, 32);
}

/** The two arms around the square in front of Saint Peter's. */
function colonnade(out: Solids, { length, width, height, deep }: Of<'colonnade'>): void {
  const face = patterned(S.travertine, MATERIAL.colonnade, 4.4, height * 0.78);
  for (const side of [0, 180]) {
    const [from, to] = [side - 62, side + 62];
    const spot = (i: number, inset: number): [number, number] => {
      const angle = ((from + ((to - from) * i) / 28) * Math.PI) / 180;
      return [(width / 2 - inset) * Math.cos(angle), (length / 2 - inset) * Math.sin(angle)];
    };
    for (let i = 0; i < 28; i++) {
      const [a, b, c, d] = [spot(i, 0), spot(i + 1, 0), spot(i + 1, deep), spot(i, deep)];
      out.wall(a, b, -2, height, face, i * 5).wall(c, d, -2, height, face, i * 5);
      out.quad([...a, height], [...b, height], [...c, height], [...d, height], S.travertine);
      if (i % 2 === 0) out.box(d[0], d[1], 1.2, 1.2, height, height + 4, S.travertine);
    }
    for (const [i, flip] of [[0, false], [28, true]] as const) {
      const [p, q] = [spot(i, 0), spot(i, deep)];
      if (flip) out.wall(p, q, -2, height, S.travertine);
      else out.wall(q, p, -2, height, S.travertine);
    }
  }
  out.lid(oval(length - 2 * deep, width - 2 * deep, 48), 0.3, S.paving);
}

/** The monument to Victor Emmanuel II. */
function monument(out: Solids, { width, depth, height }: Of<'monument'>): void {
  const white = { ...MARBLE, colour: [244, 242, 236] as const };
  const level = height * 0.42;
  steps3(out, width * 0.3, depth * 0.1, depth * 0.4, level * 0.75, white);
  for (const side of [-1, 1]) out.box(side * width * 0.32, depth * 0.06, width * 0.34, depth * 0.5, -5, level * 0.6, white);
  out.box(0, -depth * 0.18, width, depth * 0.6, -5, level, patterned(white, MATERIAL.windows, 7, 9), white);
  out.box(0, -depth * 0.28, width * 0.8, depth * 0.2, level, height * 0.8, patterned(white, MATERIAL.colonnade, width / 21, height * 0.34), white);
  for (const side of [-1, 1]) {
    out.box(side * width * 0.42, -depth * 0.24, width * 0.12, depth * 0.3, level, height * 0.84, patterned(white, MATERIAL.colonnade, width / 34, height * 0.34), white);
    out.box(side * width * 0.42, -depth * 0.24, width * 0.05, depth * 0.1, height * 0.84, height, S.bronze);
  }
  out.box(0, depth * 0.03, 8, 14, level * 0.75, level + 4, white).box(0, depth * 0.03, 3.5, 9, level + 4, level + 13, S.bronze);
}

/** Saint Peter's: a long nave, two arms, the great dome with two small ones, and the wide front. */
function saintPeter(out: Solids, { width, depth, height, dome }: Of<'basilica'>): void {
  const wall = patterned(S.travertine, MATERIAL.colonnade, 9, height * 0.8);
  const cross = -depth * 0.19;
  out.box(0, depth * 0.02, width * 0.44, depth * 0.92, -4, height, wall, S.paving);
  out.box(0, cross, width, width * 0.3, -4, height, wall, S.paving);
  out.box(0, cross, width * 0.72, width * 0.72, -4, height, wall, S.paving);
  for (const [x, y, range] of [[0, -depth * 0.44, [180, 360]], [width * 0.5, cross, [-90, 90]], [-width * 0.5, cross, [90, 270]]] as const) {
    out.round(x, y, -4, height, width * 0.13, width * 0.13, wall, 14, range).round(x, y, height, height + 4, width * 0.135, 0.2, S.lead, 14, range);
  }
  out.gable(0, depth * 0.06, width * 0.2, depth * 0.7, height, 7, S.lead, S.travertine);
  const front = depth / 2 - 4;
  out.box(0, front, 114, 12, -4, 45, patterned(S.travertine, MATERIAL.colonnade, 9.5, 36), S.travertine);
  for (let i = -6; i <= 6; i++) out.box(i * 8.4, front + 4, 1.6, 1.6, 45, 51, S.travertine);
  if (!dome) return;
  for (const side of [-1, 1]) domed(out, side * width * 0.23, cross + width * 0.23, height, { diameter: 12, top: height + 24 });
  domed(out, 0, cross, height, { diameter: 47, top: dome });
  const r = 23.5;
  for (let i = 0; i < 16; i++) {
    const angle = ((i + 0.5) / 16) * 2 * Math.PI;
    out.column((r + 3) * Math.cos(angle), cross + (r + 3) * Math.sin(angle), height + 2, 15, S.travertine, 1.2);
  }
}

function statue(out: Solids, { height }: Of<'statue'>): void {
  const foot = height * 0.2;
  out.box(0, 0, height * 0.35, height * 0.35, -1, foot, MARBLE);
  out.round(0, 0, foot, height * 0.6, height * 0.05, height * 0.07, S.bronze, 8).round(0, 0, height * 0.6, height * 0.88, height * 0.075, height * 0.05, S.bronze, 8);
  out.round(0, 0, height * 0.88, height, height * 0.035, height * 0.03, S.bronze, 8);
}

/** A wide flight of steps down a slope. */
function steps(out: Solids, { width, depth, height }: Of<'steps'>): void {
  for (let i = 0; i < 12; i++) out.box(0, depth / 2 - ((i + 0.5) * depth) / 12, width * (i === 5 || i === 6 ? 1.25 : 1), depth / 12, -3, (height * (i + 1)) / 12, S.travertine);
}

/** A building drawn from its outline today. */
function outline(out: Solids, shape: Of<'outline'>, look: Look, { at, outline: rings }: Pick<Landmark, 'at' | 'outline'>): void {
  if (!rings) return;
  out.at({ x: at[0], y: at[1], z: at[2], turn: 0 });
  const face = {
    brick: patterned(S.brick, MATERIAL.windows, 4, 5), plaster: patterned(S.plaster, MATERIAL.windows, 4.2, shape.storey ?? 5.5), travertine: patterned(S.travertine, MATERIAL.windows, 4.5, shape.storey ?? 6),
    marble: patterned(MARBLE, MATERIAL.windows, 5, 7), glass: patterned(S.glass, MATERIAL.glass, 3, 3.6), concrete: patterned(S.concrete, MATERIAL.flats, 4, 3.4),
    tezontle: patterned(TEZONTLE, MATERIAL.windows, 4.2, shape.storey ?? 5.5), pietraforte: patterned(PIETRAFORTE, MATERIAL.windows, 4.6, shape.storey ?? 6.5), rose: { material: MATERIAL.blocks, colour: [198, 158, 124] } satisfies Surface, ruin: S.brick, lead: S.lead,
  }[look === 'ruin' ? 'ruin' : shape.wall ?? 'plaster'];
  const height = look === 'ruin' ? shape.height * 0.4 : shape.height;
  const pitched = typeof shape.roof === 'object' ? shape.roof : undefined;
  const roof = look === 'ruin' ? S.brick : pitched ? roofSurface(pitched, S.tiles) : { tiles: S.tiles, flat: S.concrete, lead: S.lead, paving: S.paving, grass: S.grass, earth: TRODDEN }[typeof shape.roof === 'object' ? 'tiles' : shape.roof ?? 'tiles'];
  for (const [outer, ...holes] of rings) {
    if (!outer) continue;
    if (look === 'ruin') {
      // Walls of cut stone, as those of the General Post Office in Dublin, leave ruins of stone.
      ragged(out, outer, 0, shape.height, shape.wall === 'travertine' ? S.travertine : S.brick, 1.5, Math.round(outer[0]![0] * 10));
      continue;
    }
    for (const ring of [outer, ...holes]) {
      let along = 0;
      ring.forEach((from, i) => {
        const to = ring[(i + 1) % ring.length]!;
        if (shape.arcades) {
          // Arcades along the foot, as on the Doge's Palace and the Procuratie.
          out.wall(from, to, -4, shape.arcades, { ...face, material: MATERIAL.arcade, a: 4.2, b: shape.arcades / 2 }, along);
          out.wall(from, to, shape.arcades, height, face, along);
        } else out.wall(from, to, -4, height, face, along);
        along += Math.hypot(to[0] - from[0], to[1] - from[1]);
      });
    }
    const flat = [outer, ...holes].flat();
    const starts = holes.map((_, i) => [outer, ...holes].slice(0, i + 1).reduce((sum, ring) => sum + ring.length, 0));
    const corners = earcut(flat.flat(), starts);
    for (let i = 0; i < corners.length; i += 3) {
      const [a, b, c] = [flat[corners[i]!]!, flat[corners[i + 1]!]!, flat[corners[i + 2]!]!];
      const up = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) > 0;
      out.triangle([...a, height], [...(up ? b : c), height], [...(up ? c : b), height], roof);
    }
    if (pitched) pitchedRoof(out, [outer, ...holes], height, pitched, roof, face, { ...face, material: MATERIAL.plain });
  }
  if (shape.vaults && look !== 'ruin') for (const [outer] of rings) if (outer) domesOver(out, outer, height, shape.vaults);
  for (const { at: [x, y], height: tall, galleries } of look === 'ruin' ? [] : shape.minarets ?? []) minaret(out, x, y, tall, galleries ?? 1);
  for (const { at: [x, y], ...dome } of look === 'ruin' ? [] : shape.domes ?? []) domed(out, x, y, height, dome);
  for (const { at: [x, y], side, height: high, flat } of look === 'ruin' ? [] : shape.towers ?? []) {
    if (flat) out.box(x, y, side, side, -3, high, face, S.concrete);
    else bellTower(out, x, y, side, high, shape.wall === 'brick' ? S.brick : S.travertine, shape.roof === 'lead' ? S.slate : S.tiles);
  }
}

/** A wall around the city, a bridge or an aqueduct: a strip with a height and a width along a line. */
export function addLine(out: Solids, line: Line): void {
  const { width, joined } = line;
  const points = joined ? line.points.filter((p, i, all) => !i || Math.hypot(p[0] - all[i - 1]![0], p[1] - all[i - 1]![1]) >= 0.5) : line.points;
  out.at({ x: 0, y: 0, z: 0, turn: 0 }).shown(line.from, line.to);
  if (line.surface === 'bank' || line.surface === 'loess') return bank(out, line);
  if (line.surface === 'rampart') return rampart(out, line);
  const stone = line.surface === 'brick' ? S.brick : line.surface === 'tuff' ? S.tuff : line.surface === 'concrete' ? S.concrete : line.surface === 'banded' ? S.banded : line.surface === 'wood' ? S.wood : (WALLS[line.surface] ?? S.travertine);
  const sides = line.kind === 'wall' ? { ...stone, material: line.surface === 'banded' ? MATERIAL.bands : line.surface === 'red' || line.surface === 'plaster' ? MATERIAL.plain : line.surface === 'mound' || line.surface === 'turf' ? MATERIAL.grass : MATERIAL.blocks } : patterned(stone, MATERIAL.openArcade, line.span ?? 6, line.height);
  let along = 0;
  let next = 0;
  for (let i = 0; i + 1 < points.length; i++) {
    const [a, b] = [points[i]!, points[i + 1]!];
    const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
    if (length < 0.5) continue;
    const [nx, ny] = [((b[1] - a[1]) / length) * (width / 2), (-(b[0] - a[0]) / length) * (width / 2)];
    const [na, nb] = joined ? [across(points, i), across(points, i + 1)].map(([x, y]) => [(x * width) / 2, (y * width) / 2] as const) as [readonly [number, number], readonly [number, number]] : [[nx, ny] as const, [nx, ny] as const];
    const corner = (p: typeof a, side: number, z: number) => {
      const [mx, my] = p === a ? na : nb;
      return [p[0] + mx * side, p[1] + my * side, z] as const;
    };
    // Points of a wall and of a bridge carry the ground or the water under them, and the top above it.
    const [la, lb, ha, hb] = [a[2], b[2], a[3], b[3]];
    if (joined && i === 0) out.quad(corner(a, -1, la), corner(a, 1, la), corner(a, 1, ha), corner(a, -1, ha), sides);
    if (joined && i + 2 === points.length) out.quad(corner(b, 1, lb), corner(b, -1, lb), corner(b, -1, hb), corner(b, 1, hb), sides);
    for (const side of [1, -1]) {
      const [p, q] = side === 1 ? [a, b] : [b, a];
      const [lp, lq, hp, hq] = side === 1 ? [la, lb, ha, hb] : [lb, la, hb, ha];
      const [s, e] = side === 1 ? [along, along + length] : [along + length, along];
      out.quad(corner(p, side, lp), corner(q, side, lq), corner(q, side, hq), corner(p, side, hp), sides,
        [[s, line.height - (hp - lp)], [e, line.height - (hq - lq)], [e, line.height], [s, line.height]]);
    }
    out.quad(corner(a, 1, ha), corner(b, 1, hb), corner(b, -1, hb), corner(a, -1, ha), line.deck ? ROAD : line.kind === 'bridge' ? S.paving : line.surface === 'causeway' ? TRODDEN : stone);
    if (line.merlons && line.kind === 'wall') {
      const side = line.towerSide ?? 1;
      const turn = (Math.atan2(b[0] - a[0], b[1] - a[1]) * 180) / Math.PI;
      const off = Math.max(width / 2 - 0.35, 0);
      for (let m = Math.ceil(along / line.merlons) * line.merlons; m < along + length; m += line.merlons) {
        const t = (m - along) / length;
        const top = ha + (hb - ha) * t;
        out.at({ x: a[0] + (b[0] - a[0]) * t + (nx / width) * 2 * side * off, y: a[1] + (b[1] - a[1]) * t + (ny / width) * 2 * side * off, z: 0, turn });
        out.box(0, 0, 0.7, 1.1, top, top + 1.1, stone);
      }
      out.at({ x: 0, y: 0, z: 0, turn: 0 });
    }
    if (line.towers) {
      for (; next < along + length; next += line.towers) {
        const t = (next - along) / length;
        const z = [la + (lb - la) * t, ha + (hb - ha) * t];
        const [x, y] = [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
        const turn = (Math.atan2(b[0] - a[0], b[1] - a[1]) * 180) / Math.PI;
        const side = line.towerSide ?? 1;
        const [deep, wide, rise] = line.tower ?? [width + 3.6, 7.5, 4];
        const off = line.tower ? deep / 2 - width / 2 + 1 : 2;
        out.at({ x: x + (nx / width) * 2 * side * off, y: y + (ny / width) * 2 * side * off, z: 0, turn });
        out.box(0, 0, deep, wide, z[0]!, z[1]! + rise, stone);
        for (const [cx, cy] of rectangle(0, 0, deep - 1, wide - 1)) out.box(cx, cy, 1, 1, z[1]! + rise, z[1]! + rise + 1.2, stone);
        out.at({ x: 0, y: 0, z: 0, turn: 0 });
      }
    }
    along += length;
  }
}
