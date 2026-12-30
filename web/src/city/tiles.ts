// Houses and trees of one tile, from the pipeline's file (atlas/derivations/city/buildings.py) to what the GPU draws.

import earcut from 'earcut';
import { type Colour, colour, MATERIAL, type Material, PATTERN_STEPS } from './materials';

/** The version of tiles, and of tiles with stands of closed woods. */
const [VERSION, STANDS_VERSION] = [1, 2];
/** What a tree looks like, by the number a tile stores: buildings.TREES in the pipeline has the same names in the same order. */
export const TREE_KINDS = ['round', 'pine', 'cypress', 'olive', 'palm', 'spruce', 'scots', 'birch', 'boulder'] as const;
export const TREE = Object.fromEntries(TREE_KINDS.map((name, i) => [name, i])) as Record<(typeof TREE_KINDS)[number], number>;
const [HIP, RING, MANSARD] = [1, 2, 3];

/** The looks of a kind of house: what its walls are made of, how far its windows and floors are apart, and its colours. */
interface Style {
  wall: Material;
  a: number;
  b: number;
  walls: Colour[];
  /** For roofs that slope, and for flat ones. */
  roof: Material;
  roofs: Colour[];
  flats: Colour[];
  /** How many of a hundred houses with an outline too irregular for a drawn slope have tiles all the same. */
  tiled: number;
  /**
   * Whether a hipped roof over four corners is drawn as a gable: a ridge along the two longer sides, as high as the hip,
   * with the walls going up to it at both ends. GABLED in buildings.py lists these styles.
   */
  gable?: boolean;
  /** How many of a hundred houses with such a gable have it end in steps above the roof, as in Flanders. */
  stepped?: number;
}

const some = (...hex: string[]) => hex.map(colour);
const TILES = some('#b37055', '#a8684f', '#bd7f60', '#a5735d', '#b98a6b', '#9c6450', '#b08c74');
/** Older tiles were paler and browner, and flat roofs were of earth, boards and crushed brick. */
const OLD = { tiled: 60, roofs: some('#b07a58', '#a36e50', '#ba8860', '#9a694e', '#bd9270', '#a5735a', '#b58263'), flats: some('#b7a283', '#a99376', '#bd9c7c', '#b0a084') };
/** The grey roofs of Paris, of zinc and of slate. */
const ZINC = some('#9fa6aa', '#a8adaf', '#969da2', '#adb0b0', '#8e959a', '#7c8388');
/** Welsh slate and older tiles over brick, and the flat roofs behind the parapets. */
const SLATE = some('#74777c', '#7d7f82', '#6b6e74', '#85817d', '#8c6a5a', '#787370');
const LEADS = some('#a29d94', '#938f88', '#aca79c', '#8a8783');
const TERRACES = some('#c9bda6', '#bfb5a3', '#c6ab90', '#b9b4aa', '#cdc3b0');
/** The grey tiles of Beijing, some darker with age. */
const GREY_TILES = some('#6c6d6c', '#747574', '#646564', '#7c7b78', '#5e5f60', '#70716f');
/** The grey fired tiles of Japan. */
const KAWARA = some('#5f6266', '#6a6d70', '#55585c', '#646668', '#5a5c5e', '#707274');
const OCHRES = some('#dcae74', '#d99a62', '#e3c08c', '#cf8a5c', '#ead0a2', '#d8a27a', '#e5c9a0', '#c98058');
/** Turf, green and brown, and grey boards. */
const TURF = some('#6f7146', '#64693f', '#7b7a4f', '#5c6140', '#857a55', '#6e6a60', '#5f5b55');
/** Straw thatch, grey-brown with age. */
const STRAW = some('#8a7856', '#7c6c4f', '#978462', '#6f6550', '#a08b62', '#857a5c', '#736a52');
/** The red tiles of Denmark and Sweden. */
const RED_TILES = some('#a5523b', '#b05e44', '#9a4b36', '#8f4a39', '#b66a4e', '#a85a42');
/** Black and dark grey sheet iron. */
const IRON = some('#4b4948', '#575452', '#3f3f41', '#5e5a56');
/** Danish timber framing: whitewash and limewash in yellow ochre. */
const LIMEWASH = some('#f1ede3', '#ebe5d8', '#f3efe6', '#e6c46e', '#e2bb62', '#ecd396', '#e9dfc8', '#dcb35e');
const style = (wall: Material, a: number, b: number, walls: Colour[], more: Partial<Style> = {}): Style =>
  ({ wall, a, b, walls, roof: MATERIAL.tiles, roofs: TILES, flats: TERRACES, tiled: 0, ...more });

/** Slabs of the grey slate of Lavagna. */
const SLATES = some('#7d8083', '#73777b', '#888a8b', '#6b7075', '#8f8f8c');

/** In the order of KINDS in buildings.py. */
const STYLES: Style[] = [
  // hut, house, insula, brick, domus
  style(MATERIAL.plain, 0, 0, some('#a08560', '#94794f', '#ab8f68'), { roof: MATERIAL.thatch, roofs: some('#a58c5e', '#95804f', '#b0986a') }),
  style(MATERIAL.windows, 5, 4, some('#cdb48c', '#c0a27a', '#d8c4a0', '#b99a72'), OLD),
  style(MATERIAL.windows, 3.4, 3.4, some('#d9bd92', '#cfa57a', '#e0cba6', '#c48f66', '#d5b08a'), OLD),
  style(MATERIAL.windows, 3.2, 3.6, some('#bb7f5a', '#b27450', '#c48c66', '#c9a076'), OLD),
  style(MATERIAL.windows, 6, 5.5, some('#e6d8bb', '#dcc6a0', '#d6a986', '#efe6d2'), OLD),
  // medieval, tower, palazzo, umbertine, flats, villa
  style(MATERIAL.windows, 3.6, 3.3, some('#b7946c', '#a98560', '#c3a680', '#b08a66', '#9f8163'), { ...OLD, tiled: 92 }),
  style(MATERIAL.windows, 3.6, 6.5, some('#a9785a', '#b1866a', '#9f7a60')),
  style(MATERIAL.windows, 3.5, 4.2, OCHRES, { tiled: 78 }),
  style(MATERIAL.windows, 3.3, 4.4, some('#e2cfa8', '#d9bb8c', '#e8d9ba', '#d2a67c', '#dcc39b', '#cf9c74'), { tiled: 55 }),
  style(MATERIAL.flats, 3.6, 3.2, some('#e6dccb', '#ddcdb4', '#e9e1d4', '#d8bb98', '#cfae8c', '#e0d2bf', '#c99d7c')),
  style(MATERIAL.flats, 4, 3.1, some('#ece2cf', '#e3d0b0', '#e6c9a2', '#f0e9dc', '#d9b48c')),
  // hall, church, ruin, farm, glass
  style(MATERIAL.terrace, 0, 0, some('#cfcac0', '#c2bcb0', '#d8d2c6', '#b8b4ac'), { flats: some('#d2cec6', '#c4c0b8', '#bdb7ac', '#dcd8d0') }),
  style(MATERIAL.windows, 7, 8, some('#e2cfaa', '#dcc298', '#c99a74', '#ead9b8'), { tiled: 90 }),
  style(MATERIAL.plain, 0, 0, some('#a9785a', '#b1866a', '#9c7a62'), { flats: some('#8d8a5e', '#7f8656', '#9a8f68') }),
  style(MATERIAL.windows, 4.5, 4, some('#d8bd92', '#cfa981', '#e0cca8'), { tiled: 95 }),
  style(MATERIAL.glass, 3, 3.6, some('#8ea3b0', '#7f98a8', '#a3b3bb')),
  // byzantine, wooden, block (of flats in Istanbul), mosque
  style(MATERIAL.windows, 3.6, 3.6, some('#b98a68', '#c49a78', '#ad7d5e', '#cbb08c', '#b3957a'), { ...OLD, tiled: 84 }),
  style(MATERIAL.windows, 2.3, 3.1, some('#8a6d52', '#7a6049', '#9c8468', '#a89270', '#96584a', '#b3a083', '#6f5a48', '#8f7a5f'), { tiled: 98 }),
  style(MATERIAL.flats, 3.2, 3, some('#e2dccf', '#d9cdb9', '#e6d9c2', '#cfc6ba', '#d8bda0', '#dcd6d0', '#c9b8a0', '#d6c7b8', '#bfc4c4'), { tiled: 74 }),
  style(MATERIAL.windows, 4.5, 5, some('#cfc9b9', '#c4beae', '#d8d3c5'), { roofs: some('#8b9498', '#848d92', '#949da0'), flats: some('#9aa1a3', '#8f979a') }),
  // timbered, plastered, haussmann, slab (of flats), pavilion (in its garden)
  style(MATERIAL.timber, 2.4, 2.9, some('#d8c8a6', '#cfbd98', '#e0d3b6', '#c6b08a', '#d3bf9a'), { tiled: 94, roofs: some('#8f6a54', '#84604e', '#99745a', '#7c5f50', '#947a66', '#786659') }),
  style(MATERIAL.windows, 2.7, 3.2, some('#ddd2ba', '#d3c6ab', '#e4dbc8', '#cbbda2', '#d9ccb4', '#e0d4bd'), { tiled: 70, roofs: some('#96694f', '#8c634c', '#a37658', '#8d8b88', '#9b7c64', '#7e858b'), flats: ZINC }),
  style(MATERIAL.facade, 2.5, 3.3, some('#e2d6bd', '#dacdb2', '#e8ddc8', '#d3c6a9', '#ddd2bb', '#e5dbc3'), { flats: ZINC }),
  style(MATERIAL.flats, 3.3, 2.8, some('#e3e0da', '#d8d4cc', '#ebe8e2', '#cfcac0', '#ddd3c4', '#c8c6c3', '#d6c4ae'), { flats: some('#b9b6b0', '#aaa8a4', '#c4c0b8', '#a09f9d') }),
  style(MATERIAL.windows, 3.4, 3, some('#e2d6bf', '#d8c8a8', '#cdb48f', '#e8dfce', '#c2a582', '#dcccb2'), { tiled: 88, roofs: some('#a9674b', '#b5704f', '#9c6049', '#8c6a58', '#7f7d7c', '#b27d5c') }),
  // courtyard (of mud brick, with few windows), neoclassical, polykatoikia (the flats of Athens)
  style(MATERIAL.windows, 4.6, 3.1, some('#d8c6a2', '#cdb78f', '#e0d2b4', '#c6ac82', '#d3bd96'), { tiled: 92, roofs: some('#b57a58', '#a96e4e', '#bd8862', '#9f6b4e', '#b98e6c') }),
  style(MATERIAL.windows, 2.9, 4.3, some('#e2c48e', '#dcb27c', '#ead8b4', '#d9a88a', '#efe4cc', '#cf9f74', '#e6cfa0'), { tiled: 92, roofs: some('#b5694a', '#a9614a', '#bf7a58', '#9d5f48', '#b0765a') }),
  style(MATERIAL.balconies, 3.6, 3, some('#ebe6da', '#e2dccd', '#f0ece2', '#ddd2bd', '#e6dcc8', '#d8d4ca', '#e9dfcf', '#cfc9bc'), { flats: some('#c4beb0', '#b8b2a6', '#cec8ba', '#bba893', '#adaba4') }),
  // georgian, victorian, semi (a pair of houses in a suburb), council (flats of brick), portland (offices of white stone)
  style(MATERIAL.windows, 2.6, 3.2, some('#a98f6c', '#9c8262', '#b39a76', '#8f7458', '#a3775a', '#b9a584', '#d8cfbc'), { tiled: 50, roofs: SLATE, flats: LEADS }),
  style(MATERIAL.windows, 2.7, 3.1, some('#b5a07a', '#a58e6a', '#a8694e', '#9a5f49', '#b98a66', '#bda983', '#94654f', '#c9bda4'), { tiled: 55, roofs: SLATE, flats: LEADS }),
  style(MATERIAL.windows, 3.2, 2.8, some('#d9d2c2', '#b0765a', '#a86a50', '#e2dccd', '#c08e70', '#cfc5b0', '#b98468'), { tiled: 90, roofs: some('#9a5f48', '#8f5a47', '#a66a50', '#7f5a4b', '#86736a', '#95604c') }),
  style(MATERIAL.flats, 3.3, 2.9, some('#a8745a', '#b3846a', '#9c6a53', '#bfa58a', '#c6b49a', '#8f6754', '#d5cdc0'), { tiled: 25, roofs: some('#8c6253', '#77695f', '#94695a'), flats: some('#a9a59d', '#98958f', '#b5b0a6') }),
  style(MATERIAL.windows, 2.9, 3.8, some('#dcd7ca', '#d2ccbd', '#e3dfd4', '#cbc4b4', '#d8cdb8', '#bfb7a6'), { tiled: 30, roofs: SLATE, flats: LEADS }),
  // mudbrick, bayed (houses of old Cairo and Baghdad), khedival, dusty (blocks of flats in Cairo), redbrick
  style(MATERIAL.windows, 4.2, 3.4, some('#a98a64', '#9d7e59', '#b5966e', '#94764f', '#bfa27c'), { flats: some('#b59a70', '#a98d64', '#c0a67e') }),
  style(MATERIAL.bays, 3.4, 3.7, some('#cdb288', '#c2a67c', '#d8c09a', '#b89a70', '#ccb698', '#d2b890'), { flats: some('#c0a67e', '#b59b74', '#cbb38c', '#ab9069') }),
  style(MATERIAL.facade, 3, 4, some('#d6c4a2', '#cbb893', '#decfb3', '#c2ab85', '#d2bd9c', '#c9b7a0'), { flats: some('#b9aa90', '#ac9d85', '#c4b69c', '#a59781') }),
  style(MATERIAL.flats, 3.4, 3, some('#cfc0a6', '#c2b196', '#d9ccb6', '#b8a78d', '#c7b59c', '#bcae9c', '#d3c3aa', '#ada08e'), { flats: some('#b5a68e', '#a89a84', '#c0b29a', '#9f927f') }),
  style(MATERIAL.infill, 3.8, 3, some('#a5674a', '#b07354', '#99603f', '#ad7a5c', '#a06c50'), { flats: some('#a89a86', '#9b8d79', '#b3a58f', '#a3886f') }),
  // baghdadi (houses of yellow brick in Baghdad)
  style(MATERIAL.windows, 3.8, 3.4, some('#cdae78', '#c4a26c', '#d6bb88', '#bc9a66', '#d2b483', '#c8ac80', '#dccaa6'), { flats: some('#c2ad8a', '#b6a07c', '#cbb694', '#ad9a7c') }),
  // siheyuan (houses of grey brick around a court in Beijing, under grey tiles), rammed (walls of earth, before brick was common),
  // palatial (halls of the palace and the temples, red under yellow tiles)
  style(MATERIAL.windows, 4.8, 3.3, some('#9b9892', '#8f8c86', '#a6a39b', '#88857f', '#a09a90', '#948f86'), { tiled: 96, roofs: GREY_TILES, flats: some('#8c8b86', '#82817c', '#96948e') }),
  style(MATERIAL.plain, 0, 0, some('#b49c78', '#a88f6c', '#bea783', '#9f8a6a', '#b8a07c'), { tiled: 90, roofs: GREY_TILES, flats: some('#a99678', '#9c8a6e', '#b2a084') }),
  style(MATERIAL.colonnade, 4.2, 4, some('#963a2c', '#8c3528', '#9e4232', '#87382c'), { tiled: 100, roofs: some('#d6a43e', '#cc9a38', '#dcac48', '#c8963a') }),
  // adobe (houses of Tenochtitlan, whitewashed, with doors and no windows), tezontle (of New Spain, of red stone and plaster), painted (concrete of today's Mexico City)
  style(MATERIAL.plain, 0, 0, some('#e7dfcc', '#ddd3bd', '#e2d6bb', '#d3c4a6', '#c9b694', '#ece6d8', '#b59c7a'), { flats: some('#cfc3a9', '#c2b59b', '#d6ccb6', '#b9aa8d') }),
  style(MATERIAL.windows, 4.4, 4.8, some('#8e4e3e', '#9a5a46', '#a46a52', '#d8c3a0', '#c98f6a', '#e0d3bd', '#b47a5e', '#d4b07c'), { flats: some('#b3a690', '#a89a84', '#bdb09a', '#9f927e') }),
  style(MATERIAL.windows, 3.2, 2.9, some('#d9a46a', '#c97b6b', '#e3d3a8', '#9fb5a8', '#d98f52', '#e7e0d0', '#b8c4cc', '#d7b9c9', '#cfc8bc', '#e2c49a'), { flats: some('#a8a6a0', '#b6b3ab', '#9a9890', '#c1bdb4') }),
  // log (wooden houses of Russia, grey with age), pastel (plastered houses of Moscow under iron roofs painted green and red),
  // stalinka (flats of the 1930s to 1950s), panel (flats of concrete panels from 1955 on)
  style(MATERIAL.windows, 3.6, 3.2, some('#8d7a64', '#7f6d59', '#9a8770', '#76685a', '#a08c72', '#86705a'), { tiled: 97, roofs: some('#837d74', '#77716a', '#8c8579', '#6f6a64', '#7d6a58'), flats: some('#837d74', '#77716a') }),
  style(MATERIAL.windows, 3.5, 4.2, some('#e6cc84', '#ead9a6', '#ddb0a0', '#bfcac6', '#c6d2b0', '#ece4d4', '#dca684', '#e2c290'), { tiled: 92, roofs: some('#5f7d60', '#6d8a66', '#8e5040', '#9b5c46', '#86898b', '#577261', '#a0644c'), flats: some('#7f8486', '#8a8f90', '#6f7a72') }),
  style(MATERIAL.windows, 3.1, 3.5, some('#dcc8a2', '#cfb68e', '#d9b9a0', '#c9a27f', '#e3d6bc', '#c4b49c', '#d6b98a'), { tiled: 25, roofs: some('#7a7e80', '#6e7274', '#86898a'), flats: some('#7f8283', '#8b8d8c', '#747778') }),
  style(MATERIAL.flats, 3.2, 2.8, some('#dedcd6', '#d2d0c8', '#e6e2da', '#c9cdcc', '#d8d0c2', '#bfc6c8', '#e0d8cc', '#cdd2cf'), { flats: some('#76746f', '#83817b', '#6c6b67', '#8c8983') }),
  // gruenderzeit (Vienna's ornate blocks of flats of 1850 to 1918), biedermeier (plastered houses of the 18th and early 19th centuries),
  // gemeindebau (the city's blocks of flats of the 1920s and 1930s)
  style(MATERIAL.facade, 2.8, 3.8, some('#e3d3b2', '#d9c49e', '#e8dcc4', '#d2c2a8', '#e2c9a6', '#cfc8ba', '#e6d6b8', '#d8b99a'),
    { tiled: 70, roofs: some('#a2614a', '#9a5c47', '#ab6a50', '#8e8a86', '#7f7d7b', '#a8735a'), flats: ZINC }),
  style(MATERIAL.windows, 3.2, 3.4, some('#e8c878', '#e2c27c', '#ecd59c', '#efe2c0', '#dcb57a', '#e6d0a8', '#f0e6cc'), { tiled: 90 }),
  style(MATERIAL.windows, 3, 3, some('#d9b48e', '#cf9f7c', '#e0c9a6', '#c98a6a', '#d8cfc0', '#bfa58c', '#e4d6bd'), { tiled: 85 }),
  // machiya (the shops and houses of Edo's townspeople), yashiki (the houses of warriors behind their walls), mokuzo (wooden
  // houses of Tokyo from the 1870s to the 1960s), jiin (halls of the lesser temples), jutaku (today's houses of Tokyo)
  style(MATERIAL.timber, 1.8, 2.6, some('#6e5a48', '#5d4b3d', '#7a6450', '#4f4a46', '#d9d2c4', '#665446', '#83705c'), { tiled: 96, roofs: KAWARA, flats: KAWARA }),
  style(MATERIAL.timber, 2.4, 3, some('#e2ddd0', '#d8d1c2', '#cfc6b4', '#e6e1d6', '#bdb4a2'), { tiled: 96, roofs: some('#5f6266', '#6a6d70', '#55585c', '#6d6a64', '#7f7460'), flats: KAWARA }),
  style(MATERIAL.windows, 3, 2.9, some('#8a7058', '#7d6650', '#b9b2a6', '#a8a196', '#94806a', '#c4bcae', '#6f6052'), { tiled: 85, roofs: some('#5f6266', '#6a6d70', '#8c5a46', '#5d6a78', '#7b7f82', '#77655a'), flats: some('#8f8a80', '#9a948a', '#85817a') }),
  style(MATERIAL.timber, 2.2, 3.4, some('#7a5c44', '#6a4e3a', '#c9bfae', '#84654b'), { tiled: 100, roofs: some('#4f5257', '#5a5d62', '#55575a', '#6e9684'), flats: KAWARA }),
  style(MATERIAL.windows, 3.5, 3, some('#e8e4dc', '#ded6c8', '#cfc8bc', '#e6dccb', '#bfb8ad', '#d9cfc0', '#a8a39b', '#c8bfb2'), { tiled: 80, roofs: some('#5b5f66', '#6e6258', '#4e5560', '#7a6f64', '#8a8580', '#3f4a5a', '#6b6f72'), flats: some('#b4b0a8', '#a6a29a', '#c0bcb4', '#9c9890') }),
  // itaya (medieval town houses of Kyoto under roofs of boards), kayabuki (farmhouses under thick thatch of reed), shinden
  // (the halls of the Heian court and its mansions, under roofs of cypress bark)
  style(MATERIAL.timber, 2, 2.8, some('#8a7058', '#7a6250', '#a08466', '#d4c6aa', '#6e5a48', '#94785c'), { tiled: 90, roofs: some('#6f6a60', '#7a7266', '#65605a', '#827a6c', '#5d5853'), flats: some('#7a7266', '#6f6a60') }),
  style(MATERIAL.plain, 0, 0, some('#a8906c', '#9c8462', '#b49c78', '#8f785a'), { roof: MATERIAL.thatch, tiled: 100, roofs: some('#8c7650', '#7f6a46', '#977f58', '#75623f', '#8a7a5a'), flats: some('#8c7650', '#7f6a46') }),
  style(MATERIAL.colonnade, 3, 3, some('#8a6a4e', '#7d5f45', '#957557', '#6f5440'), { tiled: 100, roofs: some('#5e4636', '#664c3a', '#574131', '#6b5040'), flats: some('#5e4636', '#664c3a') }),
  // inca (rooms and walls of fitted grey andesite and limestone in Cusco, with doors and no windows, under steep thatch)
  style(MATERIAL.blocks, 0, 0, some('#9d978b', '#a8a092', '#918c83', '#b0a898', '#978e80', '#a39b8b'), {
    roof: MATERIAL.thatch, roofs: some('#a88f5f', '#9a8452', '#b39b6b', '#9e8657', '#a48a5a'), flats: some('#7f7a71', '#888277', '#77736b'),
  }),
  // canal (the narrow houses of Amsterdam: dark brick, a few fronts painted, white window frames close together, roofs of
  // red and black glazed tiles)
  style(MATERIAL.windows, 2.1, 3.1, some('#6f3f30', '#7c4836', '#5f3a2e', '#86513c', '#6a4534', '#e9e4d8', '#3f3d3b', '#8d5a43', '#74493a', '#d8d0c0'),
    { tiled: 92, roofs: some('#8e4a37', '#9c563f', '#3b3836', '#47423e', '#7f4434', '#5a5856'), flats: some('#5e5a55', '#6a645d', '#55524e') }),
  // falu (wooden houses of Sweden, painted falu red or ochre, under red tiles or dark boards)
  style(MATERIAL.windows, 2.8, 3, some('#8c3b2c', '#7f3428', '#97432f', '#8a3e30', '#c99a4e', '#b98a48', '#8f4232', '#d8cdb8'),
    { tiled: 85, roofs: some('#9a5a44', '#8f5240', '#6a5f56', '#5e5650', '#a2634a', '#77706a'), flats: some('#6f6862', '#7a726b') }),
  // wat (the lesser halls of Thai temples and palaces: whitewashed walls under steep roofs of glazed orange and green tiles)
  style(MATERIAL.windows, 4.5, 6, some('#ece6da', '#e6dfd0', '#f0ebe0', '#e2d9c6', '#ddd3c0'), {
    tiled: 100, roofs: some('#c45c2e', '#bc5630', '#cc6a34', '#3a764a', '#c9622c', '#b8502a', '#cc9a3e'), flats: some('#c45c2e', '#3a764a'),
  }),
  // stupa (the lesser stupas and towers of Thai temples: a whitewashed foot under a tall point of plaster, grey with age)
  style(MATERIAL.plain, 0, 0, some('#e4ddcc', '#d8d0bd', '#ebe5d6', '#cfc6b2'), {
    tiled: 100, roofs: some('#e2dccd', '#d6cfbe', '#ddd6c6', '#c9c1ae', '#d8c79a'), flats: some('#d6cfbe', '#c9c1ae'),
  }),
  // whitewashed (the houses of Córdoba and Andalusia: limewashed walls, a few doors and barred windows, some trims of ochre, under curved red tiles)
  style(MATERIAL.windows, 4.4, 3.6, some('#f2efe8', '#ece8de', '#f5f3ee', '#e9e3d6', '#efe9dc', '#e6dfcf', '#ecd8a4', '#f0ede6'), {
    tiled: 90, roofs: some('#b0674a', '#a65f45', '#ba7352', '#9e5c44', '#b57d5e', '#a86e55', '#c08260'), flats: some('#d9d4ca', '#cfc9bd', '#e2ddd3', '#c8bfae'),
  }),
  // venetian (houses of Venice: brick plastered in Venetian red, ochre, pink and cream, with many windows close together under
  // roofs of curved tiles)
  style(MATERIAL.windows, 2.6, 3.3, some('#b4573f', '#a64d3a', '#c86f52', '#d9a35f', '#e0b48c', '#d99a86', '#e8d9bd', '#c98a6e', '#b9785c', '#ecdcc8'),
    { tiled: 92, roofs: some('#b06a4c', '#a65f45', '#bb7656', '#9c5c46', '#b88262', '#a8705a'), flats: some('#b5a48c', '#a8977f', '#c0ae94') }),
  // marrakshi (the houses of Marrakesh: rammed earth and brick under lime plaster in the city's red ochre and pink, blind to
  // the lane but for a door and a few small windows, under flat terraces)
  style(MATERIAL.windows, 4.8, 3.5, some('#c47e62', '#bb7459', '#cd8b6e', '#d29a7c', '#b96f55', '#c8866a', '#d8a68a', '#ae6a52'),
    { flats: some('#c09078', '#b4856e', '#ca9c84', '#a87c66') }),
  // harled, ashlar (the tall lands of Edinburgh's Old Town, rubble under lime harl of pale buff and grey, under slate and
  // red pantiles; and the grey-buff sandstone of its New Town, tenements and villas, under slate)
  style(MATERIAL.windows, 2.4, 2.9, some('#cfc6b2', '#c4baa4', '#d8d0bf', '#b9ae98', '#ccb994', '#a89f90', '#d6c9ab'),
    { tiled: 80, roofs: some('#5f6368', '#686c70', '#575b60', '#9c5a42', '#a8644a', '#72706c'), flats: LEADS }),
  style(MATERIAL.windows, 2.8, 3.5, some('#b3a58c', '#a79a82', '#bcaf96', '#9d9079', '#c4b79c', '#8f8572', '#ab9b7e'),
    { tiled: 85, roofs: some('#5c6066', '#666a6f', '#53575d', '#70726f', '#5f625f'), flats: LEADS }),
  // swedish_log (log houses of Swedish towns and farms before the 18th century, unpainted and grey-brown with age, with few
  // windows, under turf or boards), swedish_red (timber houses painted falu red, a few in ochre, under red tiles, tarred
  // boards or black sheet iron), swedish_plastered (town houses plastered in ochre, white and pale pink, under red tiles or
  // black sheet iron)
  style(MATERIAL.windows, 3.8, 3, some('#7a6753', '#6c5b4a', '#86725c', '#625446', '#917d66', '#5a4c40', '#7f705f'),
    { gable: true, roof: MATERIAL.grass, tiled: 100, roofs: TURF, flats: TURF }),
  style(MATERIAL.windows, 2.8, 3, some('#82281f', '#8c3226', '#76261e', '#943a2b', '#7d2c24', '#8c3b2c', '#c99a4e', '#b98a48'),
    { gable: true, tiled: 95, roofs: some('#9a5a44', '#a2634a', '#8f5240', '#4e4844', '#58524d', '#3f3e3e'), flats: IRON }),
  style(MATERIAL.windows, 3, 3.4, some('#e2c27e', '#d9b46c', '#ebd49c', '#efe6d2', '#e6cbb0', '#d8cdb8', '#cf9e62', '#e9dcc0'),
    { gable: true, tiled: 85, roofs: some('#9c5641', '#a8604a', '#8e4c3a', '#b06a50', '#3f3f41', '#4b4948', '#7a3f33'), flats: IRON }),
  // danish_thatched (half-timbered long houses of Denmark, whitewashed or limewashed in yellow ochre between dark timbers,
  // under straw thatch), danish_tiled (the same under red tiles), danish_brick (farm and town houses of red brick, some of
  // yellow brick or whitewashed, under red tiles)
  style(MATERIAL.timber, 1.8, 2.8, LIMEWASH, { gable: true, roof: MATERIAL.thatch, tiled: 100, roofs: STRAW, flats: STRAW }),
  style(MATERIAL.timber, 1.8, 2.8, LIMEWASH, { gable: true, tiled: 95, roofs: [...RED_TILES, colour('#3d3a38')], flats: IRON }),
  style(MATERIAL.windows, 3, 3.1, some('#a4523e', '#9c4a37', '#b0614a', '#8f4434', '#b86e54', '#d6bd86', '#cdb07c', '#ede8dd'),
    { gable: true, tiled: 92, roofs: [...RED_TILES, colour('#5e6166')], flats: LEADS }),
  // tuscan (the houses and palaces of Florence: plaster in cream, straw and ochre, a few fronts of brown stone, under red-brown tiles)
  style(MATERIAL.windows, 3.3, 3.9, some('#e4d3ac', '#dcc48f', '#e9dcc0', '#d6b67e', '#d9c9a8', '#cda56c', '#b39a72', '#e6cf9f', '#a88f68'),
    { tiled: 97, roofs: some('#a9694c', '#9f6148', '#b37455', '#965a44', '#ae7a5c', '#a4705a') }),
  // flemish (the houses of Bruges: red and yellow-brown brick, many whitewashed or painted in cream, under orange tiles,
  // the gable to the street often in steps), flemish_wooden (its houses before brick: fronts of dark boards and timber
  // under thatch, boards and the first tiles)
  style(MATERIAL.windows, 2.4, 3.2, some('#a5654c', '#99583f', '#b27a5a', '#8c5341', '#c2a071', '#b8946a', '#efe9dc', '#e8dfc9', '#a86f55', '#e6d3a8'),
    { gable: true, stepped: 55, tiled: 92, roofs: some('#b5623f', '#a85a3c', '#bf6e49', '#9c5540', '#b4694b', '#8f4f3c'), flats: some('#8a837a', '#968e84', '#7d776f') }),
  style(MATERIAL.timber, 1.9, 2.7, some('#8a7358', '#78634c', '#cbb893', '#6a5743', '#b8a37e', '#9a8263'),
    { gable: true, tiled: 95, roofs: some('#8f7a54', '#83704d', '#9a8560', '#7a6a55', '#a3694c', '#6f6355'), flats: some('#83704d', '#7a6a55') }),
  // nabataean (houses of dressed sandstone at Petra, with doors to a court and few windows, under flat roofs), tent (of black
  // goat hair, long and low)
  style(MATERIAL.blocks, 0, 0, some('#c49a7c', '#b98d70', '#cfa88a', '#ae8268', '#d2b294', '#c0937a'), { roofs: some('#b3705a', '#a8674f'), flats: some('#c2a284', '#b59678', '#cdae90', '#ab8c70') }),
  style(MATERIAL.plain, 0, 0, some('#3f3833', '#4a423b', '#37312d', '#564a40'), { tiled: 100, roof: MATERIAL.thatch, roofs: some('#433b35', '#4d443c', '#3a332e', '#5a4d42'), flats: some('#433b35', '#4d443c') }),
  // harappan (the houses of Mohenjo-daro: walls of baked red brick without windows to the street, some with mud plaster, under
  // flat roofs of earth on beams)
  style(MATERIAL.plain, 0, 0, some('#a86c4c', '#b37553', '#9d6446', '#b98061', '#ab7250', '#c2946f', '#a5704f', '#bfa07a'),
    { flats: some('#b3966f', '#a88b66', '#bca27c', '#9f835f', '#b59c78') }),
  // teotihuacano (the apartment compounds of Teotihuacan: blind walls of adobe and volcanic stone under lime plaster, most of them
  // white and some painted red, under flat roofs of plaster)
  style(MATERIAL.plain, 0, 0, some('#ece5d2', '#e6ddc6', '#efe9da', '#e0d5bb', '#e9e1cd', '#a9493a', '#c98f78', '#dccfb2'), { flats: some('#d9cfb8', '#cfc4ab', '#e0d7c3', '#c8bca2') }),
  // roofless (the walls of Pompeii since they were dug out: rubble of lava, tuff and brick between rooms open to the sky)
  style(MATERIAL.blocks, 0, 0, some('#bfab92', '#b5a189', '#c8b59c', '#ab9883', '#c2a68c', '#cfbfa8', '#bb9580'), { flats: some('#cdbfa9', '#c2b49f', '#d6c9b4') }),
  // quincha (the rooms of Chan Chan and of the Moche: cane and clay on a foot of cobbles, without windows, under flat roofs of
  // mats and mud)
  style(MATERIAL.plain, 0, 0, some('#bfa27a', '#b39670', '#c9ae88', '#a98d68', '#c2a884', '#d2bc98'), { flats: some('#c4aa80', '#b89d74', '#cdb58e', '#ab9169', '#bfa67f') }),
  // pagan (the lesser monuments of Bagan as they stand: warm red brick that lost its stucco, with a trace of it here and there), pagan_white
  // (the same under their stucco and whitewash)
  style(MATERIAL.plain, 0, 0, some('#ae6c4e', '#a4654a', '#b87657', '#9b5f47', '#b47254', '#c08a6b', '#a96a4c', '#c9a78c'), {
    tiled: 100, roof: MATERIAL.plain, roofs: some('#a96a4d', '#b27354', '#9e6148', '#ba7d5e', '#a4664a'), flats: some('#a8714f', '#b07a58', '#9d6a4c'),
  }),
  style(MATERIAL.plain, 0, 0, some('#ece6d8', '#e5dece', '#f0ebdf', '#ddd4c1', '#e9e1d0'), {
    tiled: 100, roof: MATERIAL.plain, roofs: some('#ebe5d7', '#e2dac9', '#efe9dc', '#dcd2be'), flats: some('#e2dac8', '#d8cfbb'),
  }),
  // minoan (the town houses of Knossos: plaster in pale and warm colours between beams of timber, two or three floors under flat
  // roofs, as on the plaques of the Town Mosaic)
  style(MATERIAL.timber, 2.8, 3, some('#e2d2ae', '#d9c49a', '#e8dcc0', '#d2b888', '#dcb898', '#cfb48c', '#e4d6b8'),
    { flats: some('#bfa983', '#b39d78', '#c8b48f', '#ab9570') }),
  // senese (the houses of Siena: bare brick in red and brown, others plastered in ochre, straw and burnt earth, under faded tiles)
  style(MATERIAL.windows, 3.1, 3.5, some('#a97355', '#b17d5d', '#9d6a4f', '#b98a68', '#c49a74', '#a56f58', '#d3b184', '#c99f72', '#b88064', '#dcc49c'),
    { tiled: 97, roofs: some('#a8735a', '#9c6a54', '#b08064', '#94634f', '#ab7a62', '#a07058') }),
  // cotto (houses of medieval Lombardy, of bare red brick under tiles), milanese (houses of the 16th to the 19th century, plastered
  // in the yellow of Milan, in ochre, straw and grey, under tiles)
  style(MATERIAL.windows, 3.6, 3.4, some('#a8684c', '#b07556', '#9c5e45', '#b98566', '#a56f54', '#c39a78'), { tiled: 100, roofs: some('#9f6048', '#94573f', '#aa6c52', '#8b5340') }),
  style(MATERIAL.windows, 3, 3.7, some('#e0bf74', '#d9b56a', '#e6cc8f', '#dcc79c', '#d2ab6c', '#cfc2a4', '#e3d2a8', '#c9a878', '#d8cdb6'),
    { tiled: 100, roofs: some('#a5644a', '#9a5b43', '#af7056', '#8f5540', '#a87058') }),
  // genoese, genoese_stone (the tall plastered houses of Genoa in ochre, pink, red and straw with green shutters, and the older ones of
  // grey stone and brick, all under slabs of grey slate)
  style(MATERIAL.windows, 3.1, 3.7, some('#d9a566', '#d8957a', '#c9785c', '#e3c48c', '#dcae78', '#cf8a68', '#e6d3a8', '#d6b98a', '#e0a98c', '#bf7a5e', '#ddc9a0'),
    { tiled: 90, roofs: SLATES, flats: some('#b9aa98', '#a89c8e', '#c2b4a2', '#ad8f7c') }),
  style(MATERIAL.windows, 3.3, 3.4, some('#a39c8e', '#b0a693', '#968f82', '#b89a7c', '#a88468', '#bdb29c', '#9c8a76'),
    { tiled: 94, roofs: SLATES, flats: some('#a79d8f', '#9a9186') }),
  // shikumen (the terraces of Shanghai's lanes: grey and red brick with rows of windows, a narrow house every four metres, under dark tiles)
  style(MATERIAL.windows, 2.1, 3.2, some('#948f88', '#8a857f', '#9f9a91', '#a5735c', '#99634e', '#ae7f66', '#b5a48c', '#837e79', '#a88a74'),
    { gable: true, tiled: 92, roofs: some('#55565a', '#5f5f61', '#4c4e52', '#68676a', '#7c5a4c', '#5a5755'), flats: some('#8c8a86', '#9a9791', '#7f7d7a') }),
  // redwood (the wooden houses of San Francisco, painted in soft colours, under shingles, tar and gravel)
  style(MATERIAL.windows, 2.7, 3.4, some('#e6dfcf', '#d8cdb5', '#c6cecc', '#b9c3b4', '#dbc6a6', '#cdb09a', '#b8b3a9', '#ebe7dd', '#a9b6be', '#c7a681', '#d9d2c4'),
    { tiled: 90, roofs: some('#77716a', '#6d6964', '#857c72', '#7f756a', '#8c8479'), flats: some('#8d8983', '#9b968e', '#7f7b75', '#a8a298') }),
  // ragusan (the houses of Dubrovnik: pale grey and cream limestone in even courses with rows of windows, under tiles that are faded on some
  // roofs and new and bright on most since 1991)
  style(MATERIAL.windows, 3.1, 3.3, some('#d8cdb4', '#cfc3a8', '#e0d6c0', '#c8bba0', '#d4c8ae', '#dcd0b6', '#c2b69c'),
    { tiled: 100, roofs: some('#b9694a', '#c27350', '#a9614a', '#c67c58', '#b0705a', '#a87860', '#bd6c49'), flats: some('#c9bda4', '#bfb299', '#d2c7b0') }),
  // rowhouse (the brick rows of Philadelphia: red and brown brick under gables of shingles and slate, later under flat roofs of tar)
  style(MATERIAL.windows, 2.5, 3.1, some('#9c5644', '#a7604c', '#8f4d3d', '#b06c55', '#96584a', '#a4634f', '#874a3c', '#b27a62'),
    { tiled: 88, gable: true, roofs: some('#6f6a66', '#7a736c', '#625e5c', '#7b685c', '#6b6f73'), flats: some('#8d8a86', '#7f7c79', '#9a9792', '#a5a29d') }),
  // canvas (the tents of a refugee camp, of pale cloth under a ridge)
  style(MATERIAL.plain, 0, 0, some('#d9d2c0', '#cfc7b3', '#e2dccd', '#c8bfa9'),
    { gable: true, tiled: 100, roof: MATERIAL.plain, roofs: some('#dcd5c4', '#d1c9b6', '#e6e0d2', '#c9c0ab') }),
  // cotswold (the stone houses of Oxford and the Cotswolds: rubble and ashlar in grey, buff and honey, under gables and split slates of stone)
  style(MATERIAL.windows, 2.8, 3, some('#cdb88f', '#c2ae88', '#d6c39c', '#b8a684', '#c9b48a', '#dccba8', '#bfa980', '#d0bd98'),
    { gable: true, tiled: 98, roofs: some('#8a7f6b', '#7e7463', '#968a73', '#857a68', '#a0927a', '#77705f'), flats: some('#a39a87', '#968e7d') }),
];

/** Bytes of a wall, of a corner of a roof, of a tree, and of a house drawn as a block. */
export const WALL_STRIDE = 24;
export const ROOF_STRIDE = 20;
export const TREE_STRIDE = 12;
/** Bytes of a stand of 16 trees in a closed wood. */
export const STAND_STRIDE = 16;
export const BLOCK_STRIDE = 32;
/** Roof corners that 16-bit indices reach. A group with more is cut into parts. */
export const MOST_CORNERS = 65_536;

/** Houses of one age: those whose years end early, or the others. */
export interface Houses {
  from: number;
  to: number;
  walls: ArrayBuffer;
  roofs: ArrayBuffer;
  corners: Uint16Array<ArrayBuffer>;
}

export interface TileMesh {
  groups: Houses[];
  trees: ArrayBuffer;
  /** Stands of closed woods, as atlas/derivations/city/buildings.py describes them. */
  stands: ArrayBuffer;
}

/**
 * The houses of a tile far away, each as one block of BLOCK_STRIDE bytes, by age as in TileMesh. The first `sloped`
 * blocks of a group have roofs that slope, and the others flat ones, which need fewer corners.
 */
export interface TileBlocks {
  groups: { from: number; to: number; blocks: ArrayBuffer; sloped: number }[];
  /** Houses with large yards or bends, which keep their shapes. */
  kept: Houses[];
}

/** Houses that were gone by this year go in a group of their own, so that a date draws few that it does not show. */
const AGES = [-100, 900, 1460, 1800, 9_998, 9_999];

class Bytes {
  private view = new DataView(new ArrayBuffer(1 << 15));
  used = 0;

  row(stride: number, shorts: readonly number[], bytes: readonly number[]): void {
    if (this.used + stride > this.view.byteLength) {
      const larger = new Uint8Array(this.view.byteLength * 2);
      larger.set(new Uint8Array(this.view.buffer));
      this.view = new DataView(larger.buffer);
    }
    let at = this.used;
    for (const n of shorts) this.view.setInt16((at += 2) - 2, n, true);
    for (const n of bytes) this.view.setUint8(at++, n & 255);
    this.used += stride;
  }

  done(): ArrayBuffer {
    return this.view.buffer.slice(0, this.used) as ArrayBuffer;
  }
}

type Flat = [number, number];

/** Every corner of a ring moved to its left, so that each side moves by the same distance. buildings.py has the same sum. */
export function inset(ring: readonly Flat[], by: number): Flat[] {
  return ring.map(([x, y], i) => {
    const [a, b] = [ring[(i + ring.length - 1) % ring.length]!, ring[(i + 1) % ring.length]!];
    const [back, ahead] = [Math.hypot(x - a[0], y - a[1]) || 1, Math.hypot(b[0] - x, b[1] - y) || 1];
    const [p, q] = [[-(y - a[1]) / back, (x - a[0]) / back], [-(b[1] - y) / ahead, (b[0] - x) / ahead]] as [Flat, Flat];
    const out = by / Math.max(1 + p[0] * q[0] + p[1] * q[1], 0.2);
    return [x + out * (p[0] + q[0]), y + out * (p[1] + q[1])];
  });
}

/** Each house of the unpacked file, with its rings and the number of its age in AGES. Returns the file's trees and stands. */
function eachHouse(file: ArrayBuffer, visit: (rings: Flat[][], house: House, age: number) => void): { trees: ArrayBuffer; stands: ArrayBuffer } {
  const data = new Int16Array(file);
  if (data[0] !== VERSION && data[0] !== STANDS_VERSION) throw new Error(`a city tile has version ${data[0]}, and this page reads ${VERSION} and ${STANDS_VERSION}`);
  const [houses, trees, stands] = [data[1]! + 32_768 * data[3]!, data[2]!, data[0] === STANDS_VERSION ? data[4]! : 0];
  let at = data[0] === STANDS_VERSION ? 5 : 4;
  for (let i = 0; i < houses; i++) {
    const [first, points, courts, seed, foot, ground, eaves, rise, slope, from, to] = data.subarray(at, at + 11) as unknown as number[];
    at += 11;
    const lengths = [points!, ...data.subarray(at, at + courts!)];
    at += courts!;
    const rings = lengths.map((count) => Array.from({ length: count }, (): Flat => [data[at++]!, data[at++]!]));
    const age = AGES.findIndex((end) => to! <= end);
    visit(rings, { style: STYLES[first! & 255]!, roof: first! >> 8, seed: seed!, foot: foot!, low: ground! + eaves!, rise: rise!, slope: slope!, from: from!, to: to! }, age < 0 ? AGES.length - 1 : age);
  }
  const standsAt = at * 2 + trees * TREE_STRIDE;
  return { trees: file.slice(at * 2, standsAt), stands: file.slice(standsAt, standsAt + stands * STAND_STRIDE) };
}

/** Houses by age, as walls, roofs and their corners. A group whose roofs would have more than MOST_CORNERS corners goes on in another one of the same age. */
function shapesByAge() {
  const made = () => ({ from: Infinity, to: -Infinity, walls: new Bytes(), roofs: new Bytes(), corners: [] as number[] });
  const all: ReturnType<typeof made>[] = [];
  const open = AGES.map(() => {
    all.push(made());
    return all.at(-1)!;
  });
  return {
    add(rings: Flat[][], house: House, age: number): void {
      let group = open[age]!;
      const before = [group.walls.used, group.roofs.used, group.corners.length] as const;
      houseShape(group, rings, house);
      if (group.roofs.used / ROOF_STRIDE > MOST_CORNERS) {
        [group.walls.used, group.roofs.used, group.corners.length] = before;
        all.splice(all.indexOf(group) + 1, 0, (group = open[age] = made()));
        houseShape(group, rings, house);
        if (group.roofs.used / ROOF_STRIDE > MOST_CORNERS) throw new Error('a house in a city tile has too many corners');
      }
      group.from = Math.min(group.from, house.from);
      group.to = Math.max(group.to, house.to);
    },
    done: (): Houses[] => all.filter((g) => g.walls.used > 0).map(({ from, to, walls, roofs, corners }) => ({ from, to, walls: walls.done(), roofs: roofs.done(), corners: new Uint16Array(corners) })),
  };
}

/** `file` is the unpacked file. */
export function readTile(file: ArrayBuffer): TileMesh {
  const groups = shapesByAge();
  const { trees, stands } = eachHouse(file, (rings, house, age) => groups.add(rings, house, age));
  return { groups: groups.done(), trees, stands };
}

/**
 * Square decimetres of its rectangle that a house may leave empty and still be drawn as a block far away: 400 square
 * metres, 2% of the houses of the middle of Paris, with 7% of their corners. Larger yards and bends would show.
 */
const LEAVES_EMPTY = 40_000;

/** The houses of the unpacked file as blocks, for tiles far away, but for those that a block would not fit. */
export function readBlocks(file: ArrayBuffer): TileBlocks {
  const groups = AGES.map(() => ({ from: Infinity, to: -Infinity, sloped: new Bytes(), flat: new Bytes() }));
  const kept = shapesByAge();
  eachHouse(file, (rings, house, age) => {
    const box = boxAround(rings[0]!);
    if (!box) return;
    const area = (Math.abs(twiceArea(rings[0]!)) - rings.slice(1).reduce((sum, ring) => sum + Math.abs(twiceArea(ring)), 0)) / 2;
    // Kept houses are few, so they share one group of all ages, which saves draw calls.
    if (4 * box.halves[0] * box.halves[1] - area > LEAVES_EMPTY) return kept.add(rings, house, 0);
    const group = groups[age]!;
    block(group, rings, house, box, area);
    group.from = Math.min(group.from, house.from);
    group.to = Math.max(group.to, house.to);
  });
  return {
    groups: groups.filter((g) => g.sloped.used + g.flat.used > 0).map(({ from, to, sloped, flat }) => {
      const blocks = new Uint8Array(sloped.used + flat.used);
      blocks.set(new Uint8Array(sloped.done()));
      blocks.set(new Uint8Array(flat.done()), sloped.used);
      return { from, to, blocks: blocks.buffer, sloped: sloped.used / BLOCK_STRIDE };
    }),
    kept: kept.done(),
  };
}

interface House {
  style: Style;
  roof: number;
  seed: number;
  foot: number;
  /** The height of the eaves, above the sea. */
  low: number;
  rise: number;
  slope: number;
  from: number;
  to: number;
}

/** A house's colours, which its shape and its block share. No two houses have quite the same colour. */
function paint({ style, roof, seed }: House) {
  const pick = (list: Colour[], salt: number): Colour => list[(seed * salt) % list.length]!;
  const shade = 0.93 + ((seed * 7) % 13) / 90;
  const tone = (c: Colour) => c.map((v) => Math.min(255, Math.round(v * shade)));
  const zinc = roof === MANSARD;
  return {
    wall: [...tone(pick(style.walls, 1)), style.wall, Math.round(style.a * PATTERN_STEPS), Math.round(style.b * PATTERN_STEPS), seed & 255],
    /** The colour and material of a roof's slopes, or of a flat roof. */
    roof: (flat: boolean) => [...tone(pick(zinc ? ZINC : flat ? style.flats : style.roofs, 3)), zinc ? MATERIAL.zinc : flat ? MATERIAL.terrace : style.roof],
    /** Whether a house without slopes has a flat roof, and not one of tiles. */
    flat: (seed * 37) % 100 >= style.tiled,
  };
}

/** The steps of a stepped gable, and how far the last one stands above the ridge, in decimetres. */
const STEPS = 5;
const STEP_ABOVE = 5;

/** The highest gable a wall's last byte holds, in decimetres. */
const HIGHEST_GABLE = 255;

/**
 * The corners of a house with a gable roof, as a, b, c, d with the eaves along a to b and c to d, the longer sides, and
 * the gables over b to c and d to a. Null for a house whose roof is not a gable.
 */
function gableEnds(rings: readonly Flat[][], { style, roof, rise }: House): [Flat, Flat, Flat, Flat] | null {
  const ring = rings[0]!;
  if (!style.gable || roof !== HIP || rings.length !== 1 || ring.length !== 4 || rise < 1 || rise > HIGHEST_GABLE) return null;
  const [p, q, r, s] = ring as [Flat, Flat, Flat, Flat];
  const side = (a: Flat, b: Flat) => Math.hypot(b[0] - a[0], b[1] - a[1]);
  return side(p, q) + side(r, s) >= side(q, r) + side(s, p) ? [p, q, r, s] : [q, r, s, p];
}

function houseShape(out: { walls: Bytes; roofs: Bytes; corners: number[] }, rings: Flat[][], house: House): void {
  const { roof, seed, foot, low, rise, slope, from, to } = house;
  const paints = paint(house);
  const wall = [...paints.wall, 0];
  for (const ring of rings) {
    ring.forEach((a, i) => {
      const b = ring[(i + 1) % ring.length]!;
      if (a[0] !== b[0] || a[1] !== b[1]) out.walls.row(WALL_STRIDE, [...a, ...b, foot, low, from, to], wall);
    });
  }
  const face = (points: readonly (readonly [number, number, number])[], triangles: readonly number[], normal: readonly number[], flat: boolean) => {
    const first = out.roofs.used / ROOF_STRIDE;
    const look = [...paints.roof(flat), ...normal.map((n) => Math.round(n * 127))];
    // Last comes the height above the eaves in decimetres, by which dormer windows stand in a row.
    for (const [x, y, z] of points) out.roofs.row(ROOF_STRIDE, [Math.round(x), Math.round(y), Math.round(z), seed, from, to], [...look, Math.min(127, Math.max(0, Math.round(z - low)))]);
    for (const corner of triangles) out.corners.push(first + corner);
  };
  const lid = (shape: readonly Flat[][], z: number, flat: boolean) => {
    const all = shape.flat();
    const starts = shape.slice(1).map((_, i) => shape.slice(0, i + 1).reduce((sum, ring) => sum + ring.length, 0));
    const found = earcut(all.flat(), starts);
    if (found.length) face(all.map(([x, y]) => [x, y, z]), found, [0, 0, 1], flat);
  };
  /** The slope from each side of one ring up to another with as many corners. */
  const slopes = (eaves: readonly Flat[], ridge: readonly Flat[]) => eaves.forEach((a, i) => {
    const j = (i + 1) % eaves.length;
    const [b, c, d] = [eaves[j]!, ridge[j]!, ridge[i]!];
    const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
    if (length < 1) return;
    const steep = Math.hypot(rise, slope) || 1;
    const normal = [((b[1] - a[1]) / length) * (rise / steep), (-(b[0] - a[0]) / length) * (rise / steep), slope / steep];
    face([[...a, low], [...b, low], [...c, low + rise], [...d, low + rise]], [0, 1, 2, 0, 2, 3], normal, false);
  });
  const ends = gableEnds(rings, house);
  if (ends) {
    // Two slopes from the longer sides up to a ridge between the middles of the shorter ones, under which the walls at
    // both ends go up to a point: their last byte is the rise, which WALL_VERTEX in cityShaders.ts reads.
    const [a, b, c, d] = ends;
    const middle = (p: Flat, q: Flat): Flat => [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2];
    const [m, n] = [middle(b, c), middle(d, a)];
    const top = low + rise;
    for (const [p, q, r, s] of [[a, b, m, n], [c, d, n, m]] as const) {
      const [u, v] = [[q[0] - p[0], q[1] - p[1], 0], [r[0] - p[0], r[1] - p[1], rise]] as const;
      const normal = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
      const size = Math.hypot(...normal) || 1;
      face([[...p, low], [...q, low], [...r, top], [...s, top]], [0, 1, 2, 0, 2, 3], normal.map((x) => x / size), false);
    }
    const steps = (seed * 53) % 100 < (house.style.stepped ?? 0) ? STEPS : 0;
    for (const [p, q] of [[b, c], [d, a]] as const) {
      if (!steps) out.walls.row(WALL_STRIDE, [...p, ...q, foot, low, from, to], [...paints.wall, rise]);
      // Each step is a wall of its own, narrower than the one below, whose corners stand out above the roof.
      for (let i = 0; i < steps; i++) {
        const cut = i / (2 * steps);
        const [x, y] = [cut, 1 - cut].map((t): Flat => [Math.round(p[0] + (q[0] - p[0]) * t), Math.round(p[1] + (q[1] - p[1]) * t)]) as [Flat, Flat];
        const level = (n: number) => Math.round(low + (rise * n) / steps);
        out.walls.row(WALL_STRIDE, [...x, ...y, level(i), level(i + 1) + (i === steps - 1 ? STEP_ABOVE : 0), from, to], wall);
      }
    }
  } else if (roof === HIP) {
    const inner = inset(rings[0]!, slope);
    slopes(rings[0]!, inner);
    const area = inner.reduce((sum, [x, y], i) => sum + x * inner[(i + 1) % inner.length]![1] - inner[(i + 1) % inner.length]![0] * y, 0) / 2;
    if (area > 400) lid([inner], low + rise, false);
  } else if (roof === RING && rings[1]) {
    for (const ring of rings) slopes(ring, inset(ring, slope));
  } else if (roof === MANSARD) {
    // Steep on every side and around every yard, and almost flat above.
    const upper = rings.map((ring) => inset(ring, slope));
    rings.forEach((ring, i) => slopes(ring, upper[i]!));
    lid(upper, low + rise, true);
  } else {
    lid(rings, low, paints.flat);
  }
}


/** Twice the area of a ring, positive when it turns anticlockwise. */
const twiceArea = (ring: readonly Flat[]) => ring.reduce((sum, [x, y], i) => sum + x * ring[(i + 1) % ring.length]![1] - ring[(i + 1) % ring.length]![0] * y, 0);

/** The corners of the smallest convex ring around the points, anticlockwise. */
export function hull(points: readonly Flat[]): Flat[] {
  const sorted = [...points].sort((p, q) => p[0] - q[0] || p[1] - q[1]);
  const turn = (o: Flat, a: Flat, b: Flat) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const half = (list: Flat[]) => {
    const out: Flat[] = [];
    for (const p of list) {
      while (out.length >= 2 && turn(out.at(-2)!, out.at(-1)!, p) <= 0) out.pop();
      out.push(p);
    }
    out.pop();
    return out;
  };
  return [...half(sorted), ...half(sorted.reverse())];
}

/**
 * The rectangle around a ring, turned along the side of its hull that makes it smallest, as `lots.box_around` in the
 * pipeline does: its middle, its half sides along and across, and the direction of the first.
 */
export function boxAround(ring: readonly Flat[]): { middle: Flat; halves: Flat; along: Flat } | null {
  const corners = hull(ring);
  let best: { area: number; middle: Flat; halves: Flat; along: Flat } | null = null;
  for (let i = 0; i < corners.length; i++) {
    const [p, q] = [corners[i]!, corners[(i + 1) % corners.length]!];
    const length = Math.hypot(q[0] - p[0], q[1] - p[1]);
    if (length < 1e-6) continue;
    const [ax, ay] = [(q[0] - p[0]) / length, (q[1] - p[1]) / length];
    let [u0, u1, v0, v1] = [Infinity, -Infinity, Infinity, -Infinity];
    for (const [x, y] of corners) {
      const [u, v] = [x * ax + y * ay, y * ax - x * ay];
      [u0, u1, v0, v1] = [Math.min(u0, u), Math.max(u1, u), Math.min(v0, v), Math.max(v1, v)];
    }
    const area = (u1 - u0) * (v1 - v0);
    if (best && area >= best.area) continue;
    const [mu, mv] = [(u0 + u1) / 2, (v0 + v1) / 2];
    best = { area, along: [ax, ay], middle: [mu * ax - mv * ay, mu * ay + mv * ax], halves: [(u1 - u0) / 2, (v1 - v0) / 2] };
  }
  return best;
}

/**
 * A house far away as one block: the rectangle around its outline, shrunk to the area of its outline without its
 * yards, with walls as high as its own and a roof that slopes as its own does, in its own colours.
 */
function block(out: { sloped: Bytes; flat: Bytes }, rings: Flat[][], house: House, box: NonNullable<ReturnType<typeof boxAround>>, area: number): void {
  const shrink = Math.sqrt(Math.min(1, Math.max(0.25, area / (4 * box.halves[0] * box.halves[1]))));
  let halves = box.halves.map((h) => Math.max(1, Math.round(h * shrink))) as Flat;
  // The direction in steps of a 256th of a right angle, since a rectangle turned by a right angle is the same one.
  const turn = Math.atan2(box.along[1], box.along[0]) / (Math.PI / 2);
  let steps = Math.round((turn - Math.floor(turn)) * 256);
  const [odd, whole] = [(Math.floor(turn) & 1) !== 0, steps === 256];
  const swap = odd !== whole;
  if (swap) halves = [halves[1], halves[0]];
  steps %= 256;
  const { roof, foot, low, rise, slope, from, to } = house;
  const pitched = roof === HIP || roof === MANSARD || (roof === RING && rings.length > 1);
  const sloped = pitched && rise > 0 && slope > 0;
  const paints = paint(house);
  // A gable has its slope negative, and BLOCK_VERTEX runs its ridge along the longer half.
  const gable = gableEnds(rings, house) !== null;
  (sloped ? out.sloped : out.flat).row(
    BLOCK_STRIDE,
    [Math.round(box.middle[0]), Math.round(box.middle[1]), ...halves, foot, low, sloped ? rise : 0, sloped ? (gable ? -slope : slope) : 0, from, to],
    [...paints.wall, steps, ...paints.roof(pitched ? roof === MANSARD : paints.flat)],
  );
}

/**
 * The block that every house far away is drawn from, in the halves of its rectangle: each corner's place along and
 * across, its height (0 at the foot, 1 at the eaves, 2 at the top of the roof), and its face. Of the four walls only
 * the two that face the camera can be seen, so there are two, 0 along and 1 across, which the shader turns towards it.
 * Then come the top (8) and the slopes (4 to 7). A flat roof needs the first FLAT_CORNERS triangle corners only.
 * Bottoms are never seen.
 */
export function blockShape(): { corners: Int8Array<ArrayBuffer>; triangles: Uint16Array<ArrayBuffer>; flat: number } {
  const ring: Flat[] = [[1, -1], [1, 1], [-1, 1], [-1, -1]];
  const corners: number[] = [];
  const triangles: number[] = [];
  const face = (points: number[][], kind: number) => {
    const first = corners.length / 4;
    for (const p of points) corners.push(...p, kind);
    triangles.push(first, first + 1, first + 2, first, first + 2, first + 3);
  };
  ring.slice(0, 2).forEach((p, i) => face([[...p, 0], [...ring[i + 1]!, 0], [...ring[i + 1]!, 1], [...p, 1]], i));
  face(ring.map((p) => [...p, 2]), 8);
  const flat = triangles.length;
  ring.forEach((p, i) => {
    const q = ring[(i + 1) % 4]!;
    face([[...p, 1], [...q, 1], [...q, 2], [...p, 2]], 4 + i);
  });
  return { corners: new Int8Array(corners), triangles: new Uint16Array(triangles), flat };
}
