// What a release knows of a city (pipeline/src/atlas/derivations/city). Places are metres
// east and north of the city's middle, on the plane that touches the Earth there.

/** How a landmark looked: whole, or as what time left of it. The pipeline's checks know the same words. */
export type Look = 'whole' | 'ruin' | 'early' | 'grass' | 'garden' | 'castle' | 'floor' | 'vaults';

/** A side of a building, as its front faces its `turn`. */
export type Side = 'front' | 'right' | 'back' | 'left';

/** What a building of ancient Egypt was made of. */
export type EgyptianStone = 'sandstone' | 'limestone' | 'mudbrick' | 'granite' | 'quartzite';

/** In metres to the right of the building's middle and in front of it. */
export interface Minaret {
  at: [x: number, y: number];
  height: number;
  galleries?: number;
}

/**
 * A minaret of Cairo: square, octagonal and round storeys (mamluk), two heads (double), a pepper pot (fatimid), an outer stair (spiral), or a pencil.
 * Or one of Iraq: a round shaft of brick and tiles with one balcony (iraqi), gilded above it at a shrine (golden).
 * Or one of Damascus: a square shaft of stone with a small lantern (syrian), or an octagonal one with a tall cap on a square base (needle).
 */
export interface Spire {
  at: readonly [x: number, y: number];
  height: number;
  style?: 'mamluk' | 'double' | 'fatimid' | 'spiral' | 'ottoman' | 'iraqi' | 'golden' | 'syrian' | 'needle';
  /** Metres above the ground where it begins, on a gate. */
  low?: number;
}

/** Its top is the lantern's. The heights of the lantern and of the dome itself follow from its width where they are not given. */
export interface Dome {
  diameter: number;
  top: number;
  lantern?: number;
  rise?: number;
  surface?: 'lead' | 'stone' | 'gold';
}

/** The glaze of a dome or a minaret in Isfahan, or bare brick. */
export type Glaze = 'turquoise' | 'blue' | 'cream' | 'brick' | 'green';

/** A gate tower in a side of a temple's court, `along` metres to the right of its middle as one sees it from outside. */
export interface KoilGate {
  side: 'front' | 'back' | 'left' | 'right';
  width: number;
  depth: number;
  height: number;
  along?: number;
}
/** What stands in a temple's court, in metres from its middle. `top` is the height of a shrine's tower, or of that on a chariot. */
export interface KoilPart {
  as: 'shrine' | 'hall' | 'closed' | 'gopura' | 'pool' | 'chariot';
  at: [x: number, y: number];
  size: [width: number, depth: number, height: number];
  top?: number;
}

export type Shape =
  | { kind: 'temple'; width: number; depth: number; podium: number; column: number; front: number; around?: boolean; standing?: number }
  | { kind: 'tholos'; diameter: number; height: number; columns: number }
  | { kind: 'pantheon'; height: number }
  | { kind: 'amphitheatre'; length: number; width: number; height: number; arena: [number, number]; storeys: number; gap?: [number, number] }
  | { kind: 'stadium'; length: number; width: number; height: number; field: [number, number]; roof?: boolean; arches?: number; /** The height of one arch over it. */ arch?: number }
  | { kind: 'theatre'; diameter: number; height: number; storeys: number; palace?: number }
  | { kind: 'circus'; length: number; width: number; height: number; obelisks: number }
  | { kind: 'court'; width: number; depth: number; height: number; porch: number; ground?: 'paving' | 'marble' | 'grass' | 'water'; open?: boolean; stone?: boolean }
  | { kind: 'hall'; width: number; depth: number; height: number; apse?: boolean; face?: 'arches' | 'columns' | 'brick' }
  | {
      kind: 'church'; width: number; depth: number; height: number; brick?: boolean; roof?: 'lead'; facade?: boolean; transept?: number; atrium?: number; towers?: number;
      dome?: Dome & { along: number };
      tower?: { x: number; y: number; side: number; height: number };
    }
  | { kind: 'baths'; width: number; depth: number; height: number; precinct?: [number, number] }
  | { kind: 'palace'; width: number; depth: number; height: number; courts: number; wing: number; storey?: number; colour?: 'brick' | 'plaster' | 'travertine' | 'marble' | 'tezontle'; roof?: 'tiles' | 'flat' | 'lead' }
  | { kind: 'drum'; diameter: number; height: number; base?: number; top: 'trees' | 'statue' }
  | { kind: 'arch'; width: number; depth: number; height: number; openings: 1 | 3; four?: boolean }
  | { kind: 'column'; height: number; diameter: number }
  /** `base: false` is of white marble and stands on the ground without a pedestal, as the Washington Monument does. */
  | { kind: 'obelisk'; height: number; base?: boolean }
  | { kind: 'pyramid'; side: number; height: number; glass?: boolean }
  | { kind: 'tower'; side: number; height: number; steps?: number; stone?: boolean }
  | { kind: 'block'; width: number; depth: number; height: number; style: 'brick' | 'plaster' | 'marble' | 'columns' | 'arches' | 'glass' | 'flats' | 'concrete'; roof?: 'hip' | 'slate' }
  | { kind: 'rotunda'; diameter: number; height: number; dome?: number; aisle?: number; surface?: 'brick' | 'concrete' | 'glass'; roof?: 'lead' }
  | { kind: 'colonnade'; length: number; width: number; height: number; deep: number }
  | { kind: 'monument'; width: number; depth: number; height: number }
  | { kind: 'basilica'; width: number; depth: number; height: number; dome?: number }
  | { kind: 'statue'; height: number }
  | {
      kind: 'mosque'; width: number; depth: number; height: number;
      /** The great dome's diameter, and its top above the ground. */
      dome: number; top: number;
      /** Half domes: one at the back, two at the back and the front, or four. */
      halves?: 0 | 1 | 2 | 4;
      court?: [width: number, depth: number]; minarets?: Minaret[]; colour?: 'stone' | 'brick' | 'white';
    }
  | { kind: 'sophia'; width: number; depth: number; height: number; minarets?: Minaret[] }
  | { kind: 'crossed'; width: number; depth: number; height: number; dome: number; top: number; domes?: number; minaret?: number }
  | { kind: 'forum'; diameter: number; height: number }
  | { kind: 'spire'; diameter: number; height: number; cap: 'cone' | 'dome' | 'none'; tiled?: boolean; stone?: 'stone' | 'white' | 'concrete' | 'banded' | 'red'; galleries?: number; storey?: number }
  /**
   * `towers` are x, y, diameter and height, in the order of the walls between them. x and y are metres east and north of the
   * landmark's place, whatever its turn; `landmarks.yaml` gives them as latitude and longitude instead, and placed() in
   * landmarks.py turns them into metres.
   */
  | { kind: 'fort'; towers: [number, number, number, number][]; wall: number; town?: boolean; cones?: boolean; light?: boolean; square?: boolean; /** Of brick instead of stone. */ brick?: boolean }
  | { kind: 'basin'; width: number; depth: number; height: number; dry?: boolean }
  | { kind: 'hanging'; length: number; side: number; width: number; deck: number; height: number; leaning?: boolean; /** Painted red, as in Lisbon. */ red?: boolean; /** Held by straight cables in fans from the towers, without main cables. */ stayed?: boolean; /** Towers of stone with pointed arches, as the Brooklyn Bridge's. */ stone?: boolean }
  | { kind: 'gate'; width: number; depth: number; height: number; tower: number }
  /** Gothic: its height is that of the roof, `towers` are the left and the right one's, 0 where there is none, and `spire` is the top of the one over the crossing. `crossing` is the top of a square tower there. */
  | {
      kind: 'cathedral'; width: number; depth: number; height: number; transept?: number; towers: [left: number, right: number]; spire?: number; crossing?: number; burned?: boolean; brick?: boolean;
      /** Low baroque caps with lanterns on the towers instead of spires, as Uppsala's of 1748 to 1889. */
      helm?: boolean;
    }
  /** A tower of iron on four legs. */
  | { kind: 'lattice'; side: number; height: number; /** Bands of orange and white, as for aircraft. */ colour?: 'aviation' }
  | { kind: 'steps'; width: number; depth: number; height: number }
  /**
   * A Greek temple on steps all around: columns on the front and on the side (corners count twice), `rows` of them around it.
   * In a ruin `gap` is the part of both sides that fell, from front to back, and `standing` counts the columns that are left at the front on the right.
   */
  | {
      kind: 'greek'; width: number; depth: number; step: number; column: number; front: number; side: number;
      order?: 'doric' | 'ionic' | 'corinthian'; rows?: 1 | 2; around?: boolean; stone?: 'marble' | 'poros'; painted?: boolean; open?: boolean;
      gap?: [from: number, to: number]; standing?: number; minaret?: number; inside?: [width: number, depth: number, height: number];
      /** Tiles of marble over walls of poros. */
      tiles?: 'marble';
    }
  /** Their plans are like no other building's, so the sizes are in the drawing. */
  | { kind: 'erechtheion' }
  | { kind: 'propylaia' }
  /** A long hall open to its front, with wings that stand out if it has them. */
  | { kind: 'stoa'; width: number; depth: number; height: number; storeys?: 1 | 2; wings?: number; ionic?: boolean; stone?: 'marble' | 'poros' }
  /** Seats on a slope, over an angle of so many degrees, with a stage in front. */
  | { kind: 'cavea'; diameter: number; height: number; orchestra: number; angle?: number; stage?: [width: number, depth: number, height: number]; arches?: boolean; roof?: boolean; /** Cut out of the rose rock of Petra. */ rose?: boolean }
  /** A running track between banks of seats, open at its front. */
  | { kind: 'stade'; length: number; width: number; height: number; track: [width: number, length: number] }
  /** A house with a porch of columns under a gable, and lower wings if it has them. */
  | {
      kind: 'portico'; width: number; depth: number; height: number; columns: number; porch: [width: number, depth: number];
      wings?: [width: number, depth: number, height: number]; storey?: number; colour?: 'marble' | 'ochre' | 'rose' | 'white'; roof?: 'tiles' | 'flat'; court?: number;
    }
  | { kind: 'octagon'; diameter: number; height: number }
  /** A small round house of columns on a tall foot, or a square one. `solid` is a pillar tomb without rooms, as at Igel. */
  | { kind: 'shrine'; side: number; foot: number; height: number; square?: boolean; solid?: boolean }
  /** Roofs side by side, for ships drawn out of the water. */
  | { kind: 'sheds'; width: number; depth: number; height: number; count: number; roof?: 'tiles' | 'slate' }
  /** A parish church with a tower of this side at its front, up to `top`. `open` is one without a roof. A `saddle` tip is a saddle roof between stepped gables. */
  | {
      kind: 'steeple'; width: number; depth: number; height: number; side: number; top: number; tip: 'none' | 'spire' | 'lantern' | 'stages' | 'saddle';
      brick?: boolean; portico?: boolean; dome?: number; open?: boolean;
      /** Lime-washed walls under red tiles, as on the village churches of Denmark. */
      whitewash?: boolean;
    }
  /** Its dome is as wide as the columns around it, or 0 before it was built. */
  | { kind: 'stpauls'; width: number; depth: number; height: number; transept: number; dome: number; top: number }
  | { kind: 'keep'; width: number; depth: number; height: number; turret: number }
  | { kind: 'longhall'; width: number; depth: number; height: number }
  | { kind: 'clock'; side: number; height: number }
  | { kind: 'pinnacled'; side: number; height: number; slim?: boolean }
  | { kind: 'playhouse'; diameter: number; height: number; thatch?: boolean }
  | { kind: 'crystal'; width: number; depth: number; height: number }
  | { kind: 'shed'; width: number; depth: number; height: number; spans: number; face?: 'brick' | 'stone' }
  /** `chimneys` are in metres to the right of its middle and in front of it, and `top` is theirs. */
  | { kind: 'power'; width: number; depth: number; height: number; top: number; chimneys: [number, number][] }
  /** A round hall under a dome of metal, a cloth hung from `masts`, or a `cone` of concrete ribs from the ground to the top. */
  | { kind: 'tent'; diameter: number; height: number; masts?: number; cone?: boolean }
  | { kind: 'skylon'; height: number }
  | { kind: 'mast'; diameter: number; height: number }
  | { kind: 'ship'; width: number; depth: number; height: number; masts?: number; war?: boolean }
  | { kind: 'barrier'; length: number; height: number; piers: number }
  | { kind: 'mandir'; width: number; depth: number; height: number }
  | { kind: 'wheel'; diameter: number; height: number }
  /** A bridge that opens: `gap` is the way between its towers, and `side` how deep they are. */
  | { kind: 'bascule'; length: number; gap: number; side: number; width: number; deck: number; height: number }
  | { kind: 'skyscraper'; width: number; depth: number; height: number; form: 'bullet' | 'spike' | 'wedge' | 'blade' | 'flared' | 'peaked' | 'stepped' | 'vault' | 'twisted' }
  /** An Egyptian king's pyramid. `built` is the share of its height that stands while it is built, `granite` the share that is cased in red granite. */
  | { kind: 'cased'; side: number; height: number; casing?: 'whole' | 'cap' | 'none'; built?: number; granite?: number }
  | { kind: 'mastabas'; width: number; depth: number; rows: number; columns: number; height: number }
  | { kind: 'sphinx'; length: number; height: number; sand?: number }
  | { kind: 'pylon'; width: number; depth: number; height: number; courts: number; masts?: boolean }
  /** A mosque, school or tomb of Cairo around its court. The front is the side away from Mecca. */
  | {
      kind: 'cairene'; width: number; depth: number; height: number; court?: [width: number, depth: number]; plan?: 'arcades' | 'iwans';
      stripes?: boolean; portal?: number; fountain?: boolean; colour?: 'stone' | 'brick' | 'plaster' | 'white';
      domes?: { at: [x: number, y: number]; diameter: number; top: number; style?: 'plain' | 'carved' | 'ribbed' | 'green' | 'lead' | 'tiled' | 'gold' }[];
      minarets?: Spire[];
    }
  | { kind: 'bab'; width: number; depth: number; height: number; round?: boolean; minarets?: Spire[]; dome?: { diameter: number; top: number; style?: 'plain' | 'green' | 'tiled' } }
  | { kind: 'lotus'; diameter: number; height: number }
  | { kind: 'hindu'; width: number; depth: number; height: number; top: number }
  /** A tomb under a cone of niches in tiers, on an octagon `drum` metres high. */
  | { kind: 'muqarnas'; diameter: number; height: number; drum: number }
  /** A dome split in two halves, `width` across and `gap` apart, on a round terrace `diameter` across. */
  | { kind: 'shaheed'; diameter: number; height: number; width: number; gap: number }
  /** Two arms with swords that cross over a road `width` wide, at `height`. */
  | { kind: 'swords'; width: number; depth: number; height: number }
  /** A round shield leaning on its edge over a stepped hill, on a terrace. */
  | { kind: 'shield'; width: number; depth: number; height: number }
  /** A tower with a round house of `floors` floors at the share `at` of its height. */
  | { kind: 'pod'; diameter: number; height: number; at: number; floors?: number }
  /** Beijing (beijing.ts). `height` is the top above the ground, terraces included. `terrace` is the height of the terraces, how many there are, and how far each stands out. */
  | {
      kind: 'dian'; width: number; depth: number; height: number; roof?: 'hip' | 'gable' | 'pyramid'; eaves?: 1 | 2; storeys?: number;
      tiles?: 'yellow' | 'green' | 'grey' | 'blue' | 'black'; terrace?: [height: number, tiers: number, margin?: number]; walls?: 'red' | 'grey' | 'earth';
    }
  /** A gate on a wall: its platform `base` high, a hall, an archers' tower or a corner tower on it, and the archers' tower in front with the yard between. */
  | {
      kind: 'gatehouse'; width: number; depth: number; height: number; base: number; style?: 'hall' | 'arrows' | 'corner' | 'open';
      tiles?: 'yellow' | 'green' | 'grey' | 'blue' | 'black'; walls?: 'red' | 'grey' | 'earth'; upper?: 'red' | 'grey'; arches?: number; eaves?: 1 | 2;
      hall?: [width: number, depth: number]; arrows?: [ahead: number, width: number, depth: number, height: number]; barbican?: number; wings?: [ahead: number, width: number]; precinct?: [number, number];
    }
  | { kind: 'pagoda'; diameter: number; height: number; eaves: number; sides?: number; style?: 'dense' | 'storeys'; surface?: 'grey' | 'white' | 'brick'; tiles?: 'yellow' | 'green' | 'grey' | 'blue' | 'black' }
  | { kind: 'dagoba'; base: number; diameter: number; height: number }
  | {
      kind: 'roundhall'; diameter: number; height: number; roofs: number; tiles?: 'yellow' | 'green' | 'grey' | 'blue' | ('yellow' | 'green' | 'grey' | 'blue')[];
      terrace?: [diameter: number, height: number, tiers: number]; ring?: [diameter: number, height: number];
    }
  | { kind: 'stele'; width: number; depth: number; height: number; terrace?: [width: number, height: number] }
  | { kind: 'loop'; width: number; depth: number; height: number }
  | { kind: 'egg'; width: number; depth: number; height: number }
  | { kind: 'tvtower'; diameter: number; height: number; pod: [low: number, high: number, diameter: number] }
  | { kind: 'nest'; length: number; width: number; height: number; field: [number, number] }
  /**
   * A temple of Tenochtitlan on stepped tiers, with its stair on the front: two stairs and two shrines where it is `twin`, a round body and a cone of thatch
   * where it is `round`. `shrine` is the height of the shrines on top, 0 for none.
   */
  | { kind: 'teocalli'; width: number; depth: number; height: number; tiers?: number; twin?: boolean; shrine?: number; round?: boolean; colour?: 'white' | 'red' | 'stone' | 'adobe' }
  /** A court for the ball game, in the shape of an I, with its long side along the front. */
  | { kind: 'ballcourt'; length: number; width: number; height: number }
  /**
   * A platform of rammed earth in steps, faced with brick where it is `faced`, with a hall of `hall` width, depth and height on top. A tomb's mound
   * narrows to `top` of its foot.
   */
  | {
      kind: 'tai'; width: number; depth: number; height: number; tiers?: number; faced?: boolean; hall?: [width: number, depth: number, height: number]; top?: number;
      roof?: 'hip' | 'gable' | 'pyramid'; eaves?: 1 | 2; tiles?: 'yellow' | 'green' | 'grey' | 'blue' | 'black';
    }
  /** A square pagoda of brick: its platform `width` wide and `base` high, a first storey `body` wide, and storeys or dense eaves above. */
  | { kind: 'ta'; width: number; depth: number; height: number; body: number; storeys: number; base?: number; style?: 'storeys' | 'dense'; broken?: boolean }
  /** A church of New Spain. `towers` is the top of its bell towers on the front, one of them where it is `single`, and `tower` their side. */
  | {
      kind: 'baroque'; width: number; depth: number; height: number; towers?: number; single?: boolean; tower?: number; dome?: { diameter: number; top: number };
      transept?: number; colour?: 'tezontle' | 'stone' | 'plaster' | 'ochre' | 'andesite' | 'cantera'; atrium?: number;
    }
  /** Cusco (cusco.ts). A walled compound of the Inca with `rooms` along each side, or a great `hall` on a square. `curve` closes its back with a round wall, and `fine` is fitted stone rather than field stone. */
  | { kind: 'kancha'; width: number; depth: number; height: number; rooms?: number; hall?: boolean; curve?: boolean; fine?: boolean }
  /** A round tower within `rings` of walls, the innermost the tower. */
  | { kind: 'torreon'; diameter: number; height: number; rings?: number }
  /** A carved outcrop of rock. */
  | { kind: 'rock'; width: number; depth: number; height: number }
  /** A tower of storeys that narrow upwards, with balconies between them: `top` is its diameter at the top, `marble` how many storeys at the top have white bands, `cupola` the size of a kiosk on it. */
  | { kind: 'minar'; diameter: number; height: number; top: number; storeys: number; marble?: number; cupola?: number; rubble?: boolean }
  /** A tomb under a dome of Delhi. `plinth` is the side and height of its platform, `chhatris` the size of the kiosks on its roof, `towers` the height of towers at its corners, `minarets` the height of minarets at the corners of its platform. Heights of tops count from the ground. */
  | {
      kind: 'mausoleum'; side: number; height: number; plan?: 'square' | 'octagon' | 'chamfered';
      dome?: { diameter: number; top: number; bulb?: boolean; surface?: 'white' | 'red' | 'grey' | 'gold' | 'plaster' | 'blue' };
      plinth?: [side: number, height: number]; chhatris?: number; verandah?: boolean; colour?: 'red' | 'grey' | 'white' | 'buff' | 'plaster'; towers?: number; sloped?: boolean; minarets?: number;
    }
  /** A mosque of the sultans and the Mughals: a court with cloisters and gates, and the prayer hall at the back, towards Mecca. `keep` draws the hall of a ruin. The tops of domes and minarets count from the ground, the rest from the platform. */
  | {
      kind: 'masjid'; width: number; depth: number; height: number; plinth?: number; hall: [width: number, depth: number, height: number];
      domes?: number; dome?: { diameter: number; top: number; bulb?: boolean; striped?: boolean; surface?: 'white' | 'red' | 'grey' | 'gold' | 'plaster' | 'blue' };
      minarets?: number; gates?: number; colour?: 'red' | 'grey' | 'white' | 'buff' | 'plaster'; court?: boolean; screen?: number; keep?: boolean;
      /** The height of four minarets at the outer corners of the court, as at Lahore. */
      corners?: number;
    }
  /** An open hall under a flat roof, with kiosks on its corners and small domes along it. */
  | { kind: 'pavilion'; width: number; depth: number; height: number; colour?: 'red' | 'grey' | 'white' | 'buff' | 'plaster'; chhatris?: boolean; open?: boolean; domes?: number }
  /** A gate between towers of eight sides. */
  | { kind: 'darwaza'; width: number; depth: number; height: number; towers?: number; colour?: 'red' | 'grey' | 'white' | 'buff' | 'plaster'; chhatris?: boolean }
  /** Rings of petals around a hall, as of a lotus flower. */
  | { kind: 'petals'; diameter: number; height: number }
  /**
   * A Russian church: walls up to `height` with apses at the back, and `domes` onions (1, 3 with two by the front, 5, or 9 with
   * four small ones over the corners). `dome` is the middle drum's diameter, `top` its cross's. `refectory` is a lower hall in front. `crown` is
   * the colour of the middle dome where the others have another. `helm` domes are shaped like a helmet, as the oldest were, and
   * `stair` is a tower for the stairs at `at` with a dome of its own.
   */
  | {
      kind: 'onion'; width: number; depth: number; height: number; top: number; domes?: number; dome?: number;
      gilt?: 'gold' | 'green' | 'blue' | 'silver' | 'black'; crown?: 'gold' | 'green' | 'blue' | 'silver' | 'black';
      wall?: 'white' | 'red' | 'plaster' | 'green' | 'blue'; apses?: number;
      belfry?: { at: [x: number, y: number]; side: number; height: number; tent?: boolean };
      refectory?: [width: number, depth: number, height: number]; helm?: boolean;
      stair?: { at: [x: number, y: number]; side: number; dome: number; top: number };
    }
  /** A church under a tall tent of eight sides up to `top`, with chapels around it under onions. */
  | {
      kind: 'tented'; width: number; height: number; top: number; wall?: 'white' | 'red' | 'plaster' | 'green'; gilt?: 'gold' | 'green' | 'blue' | 'silver' | 'black';
      chapels?: { at: [x: number, y: number]; diameter: number; top: number; gilt?: 'gold' | 'green' | 'blue' | 'silver' | 'black' }[];
      belfry?: { at: [x: number, y: number]; side: number; height: number; tent?: boolean };
    }
  /** A tower of a Kremlin or a gate: a square or round foot up to `height`, and `tiers` storeys under a tent up to `top`, if it has one. `pair` is a gate of two such towers this far apart. */
  | { kind: 'kremlin'; side: number; height: number; top?: number; round?: boolean; tiers?: number; star?: boolean; wall?: 'red' | 'white'; pair?: number }
  /** A bell tower of `tiers` storeys of eight sides under a gilded helmet. */
  | { kind: 'belfry'; side: number; height: number; tiers: number; gilt?: 'gold' | 'green' | 'blue' | 'silver' | 'black' }
  /** A tall tower of Moscow in the 1950s: setbacks over a body `height` high, wings beside it, and a spire up to `top`. */
  | { kind: 'vysotka'; width: number; depth: number; height: number; top: number; wings?: [width: number, depth: number, height: number]; colour?: 'cream' | 'brick' }
  /** A tower of steel bars in rings, `sections` of them. */
  | { kind: 'hyperboloid'; diameter: number; height: number; sections: number }
  /** A tomb of steps. */
  | { kind: 'stepped'; width: number; depth: number; height: number; steps: number; stone?: 'granite' | 'wood' | 'grey' }
  /** A television tower: a cone, a shaft with rooms at `pod` metres, and a mast. */
  | { kind: 'telecom'; diameter: number; height: number; pod: number }
  // Tokyo. `height` is the top of each, and `eaves` where a hall's roof begins.
  | { kind: 'hondo'; width: number; depth: number; height: number; eaves: number; roofs?: 1 | 2; wall?: 'red' | 'wood' | 'white' | 'black'; roof?: 'tiles' | 'copper' | 'bark'; gable?: boolean }
  | { kind: 'gojunoto'; side: number; height: number; storeys: number; wall?: 'red' | 'wood' }
  | { kind: 'tenshu'; width: number; depth: number; base: number; height: number; storeys: number; wall?: 'white' | 'black'; roof?: 'tiles' | 'copper' }
  | { kind: 'goten'; width: number; depth: number; height: number; halls: number; wall?: 'white' | 'wood'; roof?: 'tiles' | 'copper' | 'bark' }
  | { kind: 'torii'; width: number; height: number; wall?: 'red' | 'wood' | 'black' }
  | { kind: 'spindle'; diameter: number; height: number; decks: [at: number, diameter: number, thick: number][] }
  /** Low heaps of shells along a bow open to the shore. */
  | { kind: 'kaizuka'; width: number; depth: number; height: number; heaps: number }
  /** Wet rice fields, each level at its height above the sea, and the stream between them with the ground's height along it. */
  | { kind: 'tanbo'; width: number; depth: number; fields: [z: number, ring: [number, number][]][]; stream?: [number, number, number][] }
  /** Kyoto (kyoto.ts). `height` is the top above the ground, `base` the stone floor's height. `colours` are the walls of each storey from the ground up. */
  | {
      kind: 'kondo'; width: number; depth: number; height: number; roof?: 'irimoya' | 'hip' | 'pyramid' | 'gable';
      cover?: 'tiles' | 'bark' | 'copper' | 'thatch' | 'gold' | 'green' | 'shingle'; walls?: 'red' | 'wood' | 'white' | 'gold' | 'black';
      colours?: ('red' | 'wood' | 'white' | 'gold' | 'black')[]; base?: number; skirt?: boolean; storeys?: number; gate?: boolean;
      stage?: [width: number, depth: number, drop: number];
    }
  | { kind: 'tou'; side: number; height: number; storeys: number; walls?: 'red' | 'wood'; cover?: 'tiles' | 'bark' | 'copper' }
  | { kind: 'otorii'; width: number; height: number; colour?: 'red' | 'stone' | 'wood' }
  | { kind: 'tenshukaku'; width: number; depth: number; height: number; base: number; storeys: number; walls?: 'white' | 'black'; cover?: 'tiles' | 'copper' }
  | { kind: 'shinden'; width: number; depth: number; height: number; cover?: 'bark' | 'tiles'; pond?: boolean }
  | { kind: 'kairo'; width: number; depth: number; height: number; walls?: 'red' | 'wood' | 'white'; cover?: 'tiles' | 'bark' | 'green'; floor?: 'gravel' | 'brick' | 'earth' }
  | { kind: 'candle'; width: number; depth: number; height: number; base: number }
  /**
   * Isfahan (isfahan.ts). A mosque, school or shrine of Iran: a court with a great arch on two or four of its sides, a dome behind the
   * one towards Mecca, at the back, and a portal on the front. Tops of domes and heights of minarets count from the ground.
   */
  | {
      kind: 'iwan'; width: number; depth: number; height: number; court?: [width: number, depth: number]; iwans?: 0 | 2 | 4; iwan?: number;
      /** A dome's `ribs` are the ridges around a melon-shaped dome of the Timurids. */
      dome?: { diameter: number; top: number; glaze?: Glaze; at?: [x: number, y: number]; ribs?: number };
      domes?: { at: [x: number, y: number]; diameter: number; top: number; glaze?: Glaze; ribs?: number }[];
      minarets?: { at: [x: number, y: number]; height: number; glaze?: Glaze; low?: number }[]; portal?: [width: number, height: number];
      /** Small domes over the roof of the halls, this many metres apart. */
      vaults?: number; colour?: 'brick' | 'tiled' | 'plaster' | 'mud';
      /** Its portal and the great arches of its court are of plain brick, without tiles. */
      bare?: boolean;
    }
  /** A palace hall behind a porch of wooden columns, `porch` deep with so many columns across, on a gatehouse `base` high; or a garden pavilion of eight sides. */
  | { kind: 'talar'; width: number; depth: number; height: number; porch?: [depth: number, columns: number]; base?: number; plan?: 'square' | 'octagon'; colour?: 'plaster' | 'brick'; lantern?: number }
  /** A round tower for pigeons with turrets on its top. */
  | { kind: 'dovecote'; diameter: number; height: number; turrets?: number }
  /** A minaret that stands alone. */
  | { kind: 'menar'; diameter: number; height: number; glaze?: Glaze }
  /**
   * A covered lane of the bazaar under a row of small domes, along `path` in metres east and north of its place. `landmarks.yaml`
   * gives the path as latitudes and longitudes.
   */
  | { kind: 'bazaar'; width: number; height: number; path: [x: number, y: number][]; /** Of stone instead of mud brick. As a ruin its vaults have fallen in. */ stone?: boolean }
  /** The Umayyad Mosque: walls, a `court` in front, and a prayer hall `hall` metres deep at the back under a dome. */
  | {
      kind: 'umayyad'; width: number; depth: number; height: number; court: [width: number, depth: number]; hall: number;
      dome: { diameter: number; top: number }; minarets?: Spire[];
    }
  /**
   * Fez (fez.ts). A mosque, school or shrine: a prayer hall of `aisles` under green tiled gables at the back, cut by a higher
   * `nave`, a `court` in front with galleries `gallery` high, a square minaret, and a green pyramid over a tomb.
   */
  | {
      kind: 'jamaa'; width: number; depth: number; height: number; court?: [width: number, depth: number]; aisles?: number; nave?: number;
      colour?: 'white' | 'ochre' | 'stone'; roofs?: 'green' | 'flat'; gallery?: number;
      minaret?: { at: [x: number, y: number]; height: number; side?: number };
      pyramid?: { at: [x: number, y: number]; side: number; top: number };
    }
  /** A palace or great house around a garden `court`, under flat terraces or green tiles, with a long `pool`. */
  | { kind: 'riad'; width: number; depth: number; height: number; court: [width: number, depth: number]; colour?: 'white' | 'ochre' | 'stone'; roofs?: 'green' | 'flat'; pool?: boolean }
  /** A tannery's yard of round dye pits in `rows` and `columns`. */
  | { kind: 'tannery'; width: number; depth: number; rows: number; columns: number }
  /**
   * A building of St Petersburg on its outline of today, or on a rectangle `width` by `depth` where it is gone: plaster walls
   * in a colour with white trim up to `height`, a roof of painted iron, and towers with spires (gilded unless their `skin` says
   * otherwise) and domes. Here the `at` of a spire, a dome or the portico is in metres east and north of the landmark's place,
   * whatever its turn. In `landmarks.yaml` it is [latitude, longitude], and placed() in landmarks.py turns it into metres. A phase
   * that gives its own `width` and `depth` is drawn on that rectangle, as a house that stood before today's.
   */
  | {
      kind: 'facade'; height: number; width?: number; depth?: number;
      colour: 'green' | 'yellow' | 'ochre' | 'pink' | 'red' | 'blue' | 'white' | 'grey' | 'sand' | 'brick' | 'wood' | 'granite';
      storey?: number; roof?: 'iron' | 'green' | 'red' | 'flat' | 'gable' | 'thatch' | Pitched;
      spires?: { at: [x: number, y: number]; side: number; height: number; top: number; skin?: 'gold' | 'lead' | 'green' | 'blue' }[];
      domes?: { at: [x: number, y: number]; diameter: number; top: number; surface?: 'gold' | 'lead' | 'green' | 'blue' }[];
      portico?: { at: [x: number, y: number]; width: number; columns: number; turn: number };
    }
  /**
   * A fort of bastions (petersburg.ts): ramparts `height` high and `rampart` wide along its `trace`, around its yards (`core`),
   * in metres east and north of its place. In `landmarks.yaml` a `trace` and the `at` of a face are latitudes and longitudes.
   * Their faces are of earth grown over with grass until the `stone` year of the nearest of its `faces`, then of brick, and of
   * granite from its `granite` year where they look within 80 degrees of `toward`. A `facing` replaces the granite, on every side.
   */
  | {
      kind: 'bastions'; height: number; rampart: number; gorge?: number; parapet?: number; facing?: 'limestone';
      trace: [x: number, y: number][]; core: [x: number, y: number][][];
      faces: { at: [x: number, y: number]; stone?: number; granite?: number; toward?: number; name?: string }[];
    }
  /**
   * A domed church or hall of the 18th and 19th centuries: a body `width` by `depth` up to `height`, a cross where it is `cross`, porches of
   * columns on `porticos` sides (1 the front, 2 front and back, 4 all), a dome on a drum, smaller domes or belfries on the corners, and
   * a curved colonnade in front where it has a `curve` of that radius.
   */
  | {
      kind: 'domed'; width: number; depth: number; height: number; cross?: boolean; porticos?: 0 | 1 | 2 | 4;
      dome: { diameter: number; top: number; surface?: 'gold' | 'lead' | 'green' | 'blue'; columns?: boolean };
      corners?: { diameter: number; top: number; surface?: 'gold' | 'lead' | 'green' | 'blue' };
      colour?: 'grey' | 'yellow' | 'white' | 'blue' | 'ochre' | 'pink' | 'granite';
      /** A bell tower at metres right and ahead of the middle. */
      curve?: number; tower?: { at: [x: number, y: number]; side: number; top: number };
    }
  /** Lisbon (lisbon.ts). The Tower of Belém: a tower `width` square and `height` high at the back of a bastion that stands out into the river. */
  | { kind: 'belem'; width: number; depth: number; height: number; bastion: [width: number, depth: number, height: number] }
  /** The Monument to the Discoveries: a slab with a sword, and the prow of a ship with figures on its ramps. */
  | { kind: 'padrao'; width: number; depth: number; height: number }
  /** Cristo Rei: a portal up to its platform at `foot`, and the figure with its arms held out up to `height`. */
  | { kind: 'cristo'; height: number; foot: number }
  /** Amsterdam (amsterdam.ts). A windmill of eight sides on a foot of brick `base` high, thatched or of `brick`, with sails `sails` from tip to tip. */
  | { kind: 'windmill'; diameter: number; height: number; base?: number; sails?: number; brick?: boolean }
  /**
   * Nara (nara.ts). A tomb of the Kofun period, `length` long: a round mound `diameter` across at the back up to `height`,
   * or one with square corners if it is `square`, and a front that widens to `width` and rises to `front`, in `tiers` steps.
   * A round tomb has no `width`.
   */
  | {
      kind: 'kofun'; length: number; diameter: number; height: number; width?: number; front?: number; tiers?: number; square?: boolean; moat?: number;
      /** A round mound of Silla under grass, without tiers or trees (gyeongju.ts), on kerb stones `kerb` high. */
      dome?: boolean; kerb?: number;
      /** A round one grown over with grass but no trees, like the mounds of Kraków (nara.ts). */
      bare?: boolean;
    }
  /**
   * Bangkok (bangkok.ts). A Thai hall under a steep roof that steps down in `tiers` towards both ends, on a plinth `base` high,
   * with a gallery of pillars around it and a porch at the front where given.
   */
  | { kind: 'ubosot'; width: number; depth: number; height: number; tiers?: number; base?: number; wall?: 'white' | 'marble' | 'ochre' | 'red' | 'gold'; roof?: 'orange' | 'green' | 'blue' | 'gold' | 'grey'; gallery?: boolean; porch?: number }
  /** A bell-shaped stupa on square terraces, twelve-cornered where `redented`, and on an artificial hill `mound` wide and high. */
  | { kind: 'chedi'; diameter: number; height: number; surface?: 'white' | 'gold' | 'tiled' | 'brick' | 'grey' | 'green' | 'blue'; redented?: boolean; mound?: [diameter: number, height: number] }
  /** A tower of Khmer form on stepped terraces, with `satellites` smaller ones at the corners. */
  | { kind: 'prang'; side: number; height: number; surface?: 'white' | 'gold' | 'tiled' | 'brick' | 'grey'; satellites?: number; terraces?: number }
  /** A hall under one or more tall spires, as a cross of gabled wings or one body, or a European body with Thai spires on top. */
  | { kind: 'prasat'; width: number; depth: number; height: number; body: number; cross?: boolean; spires?: number; wall?: 'white' | 'marble' | 'ochre' | 'red' | 'gold'; roof?: 'orange' | 'green' | 'blue' | 'gold' | 'grey'; european?: boolean }
  /** Two tall red posts with a beam across their tops. */
  | { kind: 'swing'; width: number; height: number }
  /** A bastion of whitewashed brick, square or with eight sides, with arrowhead `bastions` at the corners where given, under a parapet of merlons, and with a watch pavilion `tower` high where given. */
  | { kind: 'pom'; side: number; height: number; sides?: 4 | 8; tower?: number; bastions?: boolean }
  /** Slabs standing around a turret, as on the Democracy Monument. */
  | { kind: 'wings'; diameter: number; height: number; wings: number; turret: number }
  /** Samarkand (samarkand.ts). Ulugh Beg's round observatory of three storeys, with its meridian arc `arc` metres across. */
  /**
   * Córdoba (cordoba.ts). A prayer hall of the Great Mosque: `naves` from the front to the back, each under its own gable of
   * red tiles, walls of golden stone with `buttresses` so many metres apart on its `outer` sides, ribbed `domes` and a
   * square `minaret`.
   */
  | {
      kind: 'mezquita'; width: number; depth: number; height: number; naves: number; buttresses?: number; outer?: 'left' | 'right' | 'both';
      domes?: { at: [x: number, y: number]; diameter: number; top: number }[];
      minaret?: { at: [x: number, y: number]; height: number; side?: number };
    }
  /** The bell tower of Córdoba around the old minaret: a shaft, a belfry, a clock stage and a lantern under a cupola, or the square `minaret` before it. */
  | { kind: 'campanario'; side: number; height: number; minaret?: boolean }
  /** A water wheel in the river, `diameter` across and `width` wide, its face along x. */
  | { kind: 'noria'; diameter: number; width: number }
  | { kind: 'observatory'; diameter: number; height: number; arc?: number }
  /**
   * Gyeongju (gyeongju.ts). A stone pagoda of Silla with a base of two tiers and `storeys` bodies under thin roofs, `base`
   * wide at its foot, or of dark stone cut like bricks where it is `brick`. `standing` storeys are left of a broken one, `height` high.
   * Cheomseongdae: a round body that narrows from `diameter` to `top` on a square base, under a frame of beams.
   */
  | { kind: 'seoktap'; base: number; height: number; storeys: number; brick?: boolean; standing?: number }
  | { kind: 'cheomseong'; base: number; diameter: number; top: number; height: number }
  /** Jerusalem (jerusalem.ts). The Dome of the Rock: an octagon `width` across the flats, a `drum` across and up to its top, and its dome. */
  | { kind: 'qubba'; width: number; depth: number; height: number; drum: [across: number, top: number]; dome: { diameter: number; top: number; surface?: 'gold' | 'lead' } }
  /**
   * The Holy Sepulchre, its front to the west: the round Anastasis `rotunda` across and up to `top`, and behind it a church with a dome and a
   * bell tower, or Constantine's court, `basilica` and `atrium`.
   */
  | {
      kind: 'sepulchre'; width: number; depth: number; height: number; rotunda: number; top: number; dome?: { diameter: number; top: number };
      tower?: { at: [x: number, y: number]; side: number; height: number }; basilica?: [width: number, depth: number, height: number]; atrium?: number;
    }
  /**
   * Kathmandu (kathmandu.ts). A Newar temple of `roofs` tiered roofs over a body of brick or white plaster, on a plinth `plinth` high in
   * so many tiers; the top `gilt` roofs are of gilded copper, and an `open` one stands on posts at the ground. `body` is the side of
   * its lowest storey, and `sides` 8 makes it octagonal.
   */
  | {
      kind: 'degah'; width: number; depth: number; height: number; roofs: number; plinth?: [height: number, tiers: number]; body?: number;
      gilt?: number; open?: boolean; sides?: 4 | 8; walls?: 'brick' | 'white';
    }
  /** A stupa: a white dome `diameter` across on terraces `base` wide and high, the gilded cube with painted eyes, and a spire up to `height`; or a mound of `grass`. */
  | { kind: 'stupa'; diameter: number; height: number; base?: [side: number, height: number, tiers: number]; round?: boolean; grass?: boolean }
  /** A stone tower that curves in to its top, with `storeys` floors of open pavilions around its foot, of terracotta where `brick`, plastered where `white`. */
  | { kind: 'shikhara'; width: number; depth: number; height: number; storeys?: number; brick?: boolean; white?: boolean }
  /**
   * Hattusa (hattusa.ts). A building of mud brick on a footing of stone `socle` high, under a flat roof of earth: rooms around a
   * `court`, a `cella` at the back that stands higher (width, depth and height), rows of storerooms across its depth (`rows`),
   * or a `gate` of two towers with the way between them. `fallen` walls are pale heaps as a ruin, not burned red.
   */
  | { kind: 'hittite'; width: number; depth: number; height: number; court?: [width: number, depth: number]; cella?: [width: number, depth: number, height: number]; rows?: number; gate?: boolean; socle?: number; fallen?: boolean }
  /** The Temple: a porch `width` wide and `height` high, and the house behind it `body` wide and high. */
  | { kind: 'hekhal'; width: number; depth: number; height: number; body: [width: number, height: number] }
  /** Venice (venice.ts). A bell tower: a square shaft, an open belfry up to `height`, a cube `attic` high, and a spire up to `top`. */
  | { kind: 'campanile'; side: number; height: number; top: number; belfry?: number; attic?: number; spire?: 'pyramid' | 'cone' | 'onion' | 'flat'; stone?: boolean; copper?: boolean }
  /** Alexandria (alexandria.ts). The lighthouse on Pharos in its square, octagonal and round storeys, `width` by `depth` at its foot. */
  | { kind: 'pharos'; width: number; depth: number; height: number }
  /** Alexandria. A round hall under a roof that tilts down to its front, from `height` at the back to `low`. */
  | { kind: 'tilted'; width: number; depth: number; height: number; low: number }
  /**
   * Angkor (angkor.ts). A Khmer temple: terraces in steps from the ground (width, depth and the height of each top), covered
   * galleries around courts (width, depth, the height they stand on, the height of their walls and how wide they are),
   * towers (x, y, side and top, standing on the highest terrace under them), walls without a roof, long vaulted halls
   * (x, y, width, depth, height), small towers along the terraces' edges (side, height, metres apart), and faces on the towers.
   */
  | {
      kind: 'khmer'; width: number; depth: number; height: number; stone?: 'sandstone' | 'laterite' | 'brick' | 'grey'; faces?: boolean;
      tiers?: [width: number, depth: number, top: number][];
      galleries?: ([width: number, depth: number, low: number, high: number] | [width: number, depth: number, low: number, high: number, thick: number])[];
      towers?: [x: number, y: number, side: number, top: number][];
      walls?: [width: number, depth: number, high: number][];
      halls?: [x: number, y: number, width: number, depth: number, high: number][];
      small?: [side: number, high: number, gap: number];
    }
  /**
   * Machu Picchu (machu.ts). A building of granite, `width` along its front: rooms side by side under one ridge with
   * gables of stone, `open` without a front wall, `curve` with a half-round back, `windows` in its back wall, a walled
   * `yard` without a roof, a `gate` (with `open`, a gap with logs across it), or a `fountain`. `fine` is stone cut to
   * fit, and `plinth` a platform under it.
   */
  | {
      kind: 'wasi'; width: number; depth: number; height: number; rooms?: number; open?: boolean; curve?: boolean; windows?: number;
      yard?: boolean; gate?: boolean; fountain?: boolean; fine?: boolean; plinth?: number;
    }
  /** Kyiv (kyiv.ts). The Motherland Monument: the museum `base` high under a figure of steel up to `height`. */
  | { kind: 'motherland'; width: number; depth: number; height: number; base: number }
  /** An arch of steel bands `width` across, `height` high and `depth` deep, as the People's Friendship Arch. */
  | { kind: 'rainbow'; width: number; depth: number; height: number }
  /**
   * Timbuktu (timbuktu.ts). A mosque or tomb of banco: walls `height` high that lean in a little, with buttresses every `step`
   * metres that rise above the parapet as pinnacles; a prayer hall under a flat roof at the back and an open `court` in front;
   * `towers` that narrow to their tops with wooden stakes standing out of them. A `tomb` is a small closed room.
   */
  | {
      kind: 'sahel'; width: number; depth: number; height: number; court?: [width: number, depth: number];
      towers?: { at: [x: number, y: number]; side: number; height: number }[]; step?: number; colour?: 'grey' | 'pale' | 'white'; tomb?: boolean;
    }
  /**
   * Luoyang (luoyang.ts). A cave temple cut into a cliff that faces the front, `width` wide, `height` high and `depth` deep,
   * with a seated Buddha `figure` high at its back.
   */
  | { kind: 'niche'; width: number; depth: number; height: number; figure?: number }
  /** A bronze pillar `diameter` thick on a mountain of iron `width` by `depth` and `base` high, with a canopy at its top. */
  | { kind: 'tianshu'; width: number; depth: number; height: number; base: number; diameter: number }
  /**
   * New York (newyork.ts). A tower in setbacks: `tiers` are the width, depth and top of each block from the ground up, centred
   * on its middle, or one block `width` by `depth` up to `height` where there are none. Its `crown` goes up to `top`: a
   * mast, a needle, a pyramid, a gothic crown of pinnacles, arches in rising rings under a needle (the Chrysler), a dome, or a
   * taper that turns its square by an eighth up to `height` (One World Trade Center), from a cube of a seventh of the height
   * where there are no tiers. `face` is the stone or skin of its walls.
   */
  | {
      kind: 'setback'; width: number; depth: number; height: number; tiers?: [width: number, depth: number, top: number][];
      crown?: 'none' | 'mast' | 'needle' | 'pyramid' | 'gothic' | 'arched' | 'dome' | 'taper'; top?: number;
      face?: 'limestone' | 'brick' | 'terracotta' | 'granite' | 'steel' | 'glass';
    }
  /** The Statue of Liberty: the walls of a star fort `star` metres across, a pedestal of granite up to `pedestal`, and the copper figure up to the torch at `height`. */
  | { kind: 'liberty'; height: number; pedestal: number; star: number }
  /** New Orleans (neworleans.ts). A cantilever bridge of steel trusses over a river. */
  | { kind: 'cantilever'; length: number; span: number; width: number; deck: number; height: number; pair?: number }
  /** Umeå (umea.ts). A Sami kåta of turf and bark, a long house of the Bronze Age under thatch, timber sheds and a bell tower. */
  | { kind: 'kata'; width: number; depth: number; height: number }
  | { kind: 'longhouse'; width: number; depth: number; height: number }
  | { kind: 'barn'; width: number; depth: number; height: number; count?: number; paint?: 'red' | 'grey' }
  | { kind: 'klockstapel'; width: number; depth: number; height: number }
  /** Novgorod (novgorod.ts). The monument of 1862, a wall with bells in its `arches`, and a church of logs under a gable, a tent or 13 domes. */
  | { kind: 'millennium'; diameter: number; height: number }
  | { kind: 'zvonnitsa'; width: number; depth: number; height: number; arches: number }
  | { kind: 'logchurch'; width: number; depth: number; height: number; top: number; domes?: 1 | 13; tented?: boolean }
  /**
   * Riga (riga.ts). A brick church with a square tower at its front up to `square`, which carries `tiers` galleries one over another and
   * a needle up to `top`. `low` is the eaves of its aisles where the nave rises above them. Its metal is copper, or `tin` under a roof of tiles.
   */
  | {
      kind: 'riga'; width: number; depth: number; height: number; side: number; square: number; top: number; tiers: 1 | 2 | 3;
      low?: number; tin?: boolean; plaster?: boolean;
    }
  /** The TV tower on its three legs, `diameter` across at their feet, and the National Library, a hill of glass along `depth`. */
  | { kind: 'tripod'; diameter: number; height: number }
  | { kind: 'gaisma'; width: number; depth: number; height: number }
  /**
   * Florence (florence.ts). Santa Maria del Fiore with its front to the west: `width` over its apses, `depth` long, the nave's
   * roof at `height`, the top of the `drum`, the dome `across` and the cross at `top`. `built` is how far it had come, and
   * `front` clads its front in marble.
   */
  | { kind: 'fiore'; width: number; depth: number; height: number; drum: number; top: number; across: number; built?: 'nave' | 'drum' | 'dome' | 'whole'; front?: boolean }
  /** The baptistery: an octagon `width` across in marble, or of `bare` stone, under a pyramid. */
  | { kind: 'battistero'; width: number; depth: number; height: number; bare?: boolean }
  /** A palace of the commune with merlons, a `gallery` that stands out at its top, and a tower at metres right and ahead of its middle, whose belfry ends at `top`. `court` is the dark of its yard: x, y, width and depth. */
  | {
      kind: 'comune'; width: number; depth: number; height: number; gallery?: boolean; plain?: boolean; /** Of the red brick of Siena. */ brick?: boolean; court?: [x: number, y: number, width: number, depth: number];
      tower?: { at: [x: number, y: number]; side: number; height: number; top?: number };
    }
  /** A bridge of three flat arches, `depth` long and its `deck` above the water, with shops on both sides up to `height` and a covered `corridor` over those on its left. */
  | { kind: 'shopbridge'; width: number; depth: number; height: number; deck: number; corridor?: boolean }
  /** Giotto's bell tower of marble, with a flat top. `built` is how many of its four storeys stand, all without it. */
  | { kind: 'giotto'; side: number; height: number; built?: number }
  /** An eight-sided chapel `width` across, its walls up to `height`, under a pointed dome of tiles with a lantern up to `top`. `foot` is where it begins, over a church. */
  | { kind: 'ottagono'; width: number; depth: number; height: number; top: number; foot?: number; stone?: 'plaster' | 'stone' | 'marble' | 'brick' }
  /**
   * A church of Florence: a nave between aisles, or without them where it is `open`, with its roof at `height`, a `transept` that wide, a front
   * of marble, stone or plaster or left rough, a bell tower at metres right and ahead of its middle, and an eight-sided dome over the nave.
   */
  | {
      kind: 'toscana'; width: number; depth: number; height: number; transept?: number; open?: boolean; /** Of the red brick of Siena, its bell tower with merlons where its `top` is its `height`. */ brick?: boolean; front?: 'marble' | 'gothic' | 'rough' | 'plaster' | 'stone';
      tower?: { x: number; y: number; side: number; height: number; top?: number }; dome?: { along: number; diameter: number; drum: number; top: number };
    }
  /**
   * Bruges (bruges.ts). The halls around their court under roofs up to `height`, and the belfry in the middle of their front,
   * `side` wide up to `top`: over a stone foot of `wood`, two storeys under a `spire`, or the octagon with its `steeple`, bare or with its `crown`.
   */
  | { kind: 'halletoren'; width: number; depth: number; height: number; side: number; top: number; built?: 'wood' | 'spire' | 'steeple' | 'octagon' | 'crown' }
  /** A gate between two towers `tower` across, `width` over both, their eaves at `height`. `fore` is the gate on the bridge before it: metres ahead, width and height. */
  | { kind: 'stadspoort'; width: number; depth: number; height: number; tower: number; square?: boolean; white?: boolean; flat?: boolean; fore?: [ahead: number, width: number, height: number] }
  /** A Gothic town hall, its roof from `eaves` up to `height`, with turrets along its front and a bell turret up to `bell`. */
  | { kind: 'raadhuis'; width: number; depth: number; height: number; eaves: number; turrets?: number; bell?: number }
  /** A church of Flanders: naves of one height, or a `high` one between aisles, a transept that wide, a `choir` over that share of its depth, and a tower at metres right and ahead of its middle. */
  | {
      kind: 'kerk'; width: number; depth: number; height: number; naves?: 1 | 2 | 3; high?: boolean; transept?: number; choir?: number; ambulatory?: boolean;
      stone?: 'brick' | 'sand' | 'tournai'; roof?: 'slate' | 'tiles';
      tower?: { at: [x: number, y: number]; side: number; height: number; top: number; tip?: 'spire' | 'brick' | 'pyramid' | 'saddle' | 'crown' | 'flat' };
    }
  /** The town's crane with its two tread wheels. */
  | { kind: 'kraan'; width: number; depth: number; height: number }
  /** A post mill, the ridge of its house at `height`, with sails that long from tip to tip. */
  | { kind: 'staakmolen'; width: number; depth: number; height: number; sails?: number }
  /**
   * Bukhara (bukhara.ts). The walls of the Ark along `trace`, in metres east and north of its place: they hold ground that lies `drop` metres
   * above the city and stand `height` over it. `landmarks.yaml` gives the trace as latitudes and longitudes.
   */
  | { kind: 'ark'; trace: [x: number, y: number][]; drop: number; height: number }
  /** A gate of mud brick, or of fired `brick`, between two round towers, with a lodge on top (`gallery`) and a `ramp` before it where given. */
  | { kind: 'darvoza'; width: number; depth: number; height: number; tower: number; brick?: boolean; gallery?: boolean; ramp?: number }
  /** The tomb of the Samanids: a cube of patterned brick, its walls `wall` high, under a dome that reaches `height`. */
  | { kind: 'samanid'; width: number; depth: number; wall: number; height: number }
  /** A minaret in bands of patterned brick, from `diameter` at its foot to `narrow` below its lantern. */
  | { kind: 'kalon'; diameter: number; narrow: number; height: number }
  /** Chor Minor: a hall with walls `wall` high between four towers with blue domes. */
  | { kind: 'chorminor'; width: number; depth: number; wall: number; height: number }
  /** A dome over a crossing of the bazaar, `dome` across and up to `top`, with small domes over the shops around it. */
  | { kind: 'toqi'; width: number; depth: number; height: number; dome: number; top: number }
  /**
   * Herat (herat.ts). The citadel: walls along `trace` that hold ground `drop` metres above the city and stand `height` over it, and round
   * `towers` of x, y, diameter and height over that ground. Both are in metres east and north of its place; `landmarks.yaml` gives them as
   * latitudes and longitudes.
   */
  | {
      kind: 'arg'; trace: [x: number, y: number][]; towers: [x: number, y: number, diameter: number, height: number][]; drop: number; height: number;
      /** Of cut limestone with square towers, as at Aleppo, instead of mud brick with round ones. */
      stone?: boolean;
    }
  /** A tiled minaret of the Timurids that stands alone, `narrow` across at its top, which leans `lean` metres to the west. As a ruin it is a stump. */
  | { kind: 'manar'; diameter: number; narrow: number; height: number; balconies?: 1 | 2; lean?: number }
  /** Huế (hue.ts). A bridge of steel arches in a row, with the numbers of the spans that lie in the river, and bronze urns in a row. */
  | { kind: 'bowstring'; length: number; spans: number; width: number; deck: number; height: number; down?: number[] }
  | { kind: 'urns'; count: number; spacing: number; height: number }
  /** A Burmese hall `wall` high on a platform `base` high, under `roofs` roofs or white `flat` terraces, with a spire of `tiers` on a square of `side`, `ahead` of its middle. */
  | {
      kind: 'pyatthat'; width: number; depth: number; height: number; tiers: number; base?: number; wall?: number; roofs?: number; side?: number; ahead?: number;
      colour?: 'teak' | 'red' | 'gold' | 'white' | 'ochre'; flat?: boolean;
    }
  /** Pavilions along a city wall `foot` high: each its place, its side and its top. */
  | { kind: 'turrets'; towers: [x: number, y: number, side: number, top: number][]; foot: number }
  /** Rows of small white stupas around an open court. */
  | { kind: 'stelae'; width: number; depth: number; height: number; pitch: number; hole: number }
  /** A foot bridge of teak posts along a path. */
  | { kind: 'teak'; path: [x: number, y: number][]; width: number; height: number }
  | { kind: 'kaunghmu'; diameter: number; height: number; gold?: boolean }
  | { kind: 'meru'; diameter: number; height: number }
  | { kind: 'pahto'; side: number; height: number }
  | { kind: 'chinthe'; height: number; gap: number }
  /**
   * Babylon (babylon.ts). Walls of brick with buttresses around `courts` (the middle, to the right and ahead of the building's, then the size),
   * with the gate `door` metres to the right of the front's middle and a glazed front on halls behind courts at least `throne` wide.
   */
  | {
      kind: 'babylonian'; width: number; depth: number; height: number; baked?: boolean; courts?: [x: number, y: number, width: number, depth: number][]; door?: number; throne?: number;
      /** A temple tower: the side and the top of each step, from below up, and the width, reach and top of the stair before it. */
      tiers?: [side: number, top: number][]; stair?: [width: number, out: number, top: number];
      gate?: boolean; glazed?: 'lions' | 'beasts'; /** Steps of a garden. */ terraces?: number; /** Rebuilt without roofs. */ roofless?: boolean; /** Without battlements, towers and blue brick. */ plain?: boolean;
    }
  /**
   * Samarra (samarra.ts). A tower that a ramp climbs in rounds (malwiya), on a square foot, with a `ramp` of this length and width up to it.
   * `broken` has lost a part of its top.
   */
  | { kind: 'malwiya'; base: number; podium: number; diameter: number; height: number; turns: number; ramp?: [length: number, width: number]; broken?: boolean }
  /**
   * A palace, a mansion or a mosque inside walls `height` high with half-round towers so many metres apart. Places inside it are metres to the right
   * and ahead of its middle: `blocks` of rooms, `courts` with rooms around them, `domes` with their diameter and top, and a round `pool`. `aisles`
   * makes it a mosque around a court of this width and depth, so far ahead of the middle. With `piers` rows of arches stand on without their roof.
   * `wings` are rows of small courts of this width and depth along both sides.
   */
  | {
      kind: 'samarran'; width: number; depth: number; height: number; wall?: number; towers?: number; brick?: boolean; doors?: number;
      blocks?: [x: number, y: number, width: number, depth: number, height: number][]; courts?: [x: number, y: number, width: number, depth: number][];
      domes?: [x: number, y: number, diameter: number, top: number][]; pool?: [x: number, y: number, diameter: number]; dry?: boolean;
      aisles?: [width: number, depth: number, ahead: number]; piers?: number; wings?: [width: number, depth: number];
    }
  /** The Public Gate of the caliphs: three deep arched halls, open to the front. */
  | { kind: 'amma'; width: number; depth: number; height: number; plastered?: boolean }
  /** A tomb with eight sides and a walk around its room. */
  | { kind: 'sulaybiyya'; diameter: number; height: number; dome?: { diameter: number; top: number } }
  /** A round mound with a flat `top`, a ditch `moat` wide around it, and a square `pavilion`. */
  | { kind: 'viewmound'; diameter: number; height: number; top: number; moat?: number; pavilion?: number }
  /**
   * Persepolis (persepolis.ts). A columned hall under a flat roof, `width` by `depth` over walls `wall` thick, `height` above its `plinth`, with
   * `columns` in rows across and along, `column` high. `porches` with `rows` of `count` columns stand on its sides, `deep` out of the wall and `wide`
   * along it, between corner towers `towers` metres higher than the roof, and closed `rooms` on others. `stairs` climb the plinth on these sides and
   * `bulls` guard these. Each side has so many `doors`, with `frames` of stone that outlive the walls. `standing` columns are left as a ruin.
   */
  | {
      kind: 'apadana'; width: number; depth: number; height: number; wall: number; columns: [across: number, along: number]; column: number;
      porches?: { side: Side; rows: number; count: number; deep: number; wide?: number }[]; rooms?: { side: Side; deep: number; height: number }[];
      towers?: number; plinth?: number; stairs?: Side[]; bulls?: Side[]; doors?: number; frames?: boolean; standing?: number;
    }
  /**
   * The terrace: walls along `trace` down to `drop` metres below its top, with `steps` of other heights on it, and a double `stair` up its wall that
   * faces `turn`, `width` wide in each flight, that climbs `height` metres to `top`. All places are in metres east and north of its own; `landmarks.yaml` gives latitudes and longitudes.
   */
  | {
      kind: 'takht'; trace: [x: number, y: number][]; drop: number; steps?: { trace: [x: number, y: number][]; height: number }[];
      stair?: { at: [x: number, y: number]; turn: number; width: number; height: number; top?: number };
    }
  /** A cliff whose face runs along `path`, looking to the right of one who walks it, and goes back `deep` into the hill. The path is in metres as the terrace's trace. */
  | { kind: 'crag'; path: [x: number, y: number][]; height: number; deep: number }
  /** A royal tomb, a cross cut into the rock, its foot `lift` above the ground. `cut` is the rock around it, where no crag stands. */
  | { kind: 'cruciform'; width: number; height: number; lift?: number; cut?: [width: number, depth: number, height: number] }
  /** A relief of the Sasanians with `riders` or standing `people`. `rock` is the depth and the height of its own rock, where no crag stands. */
  | { kind: 'relief'; width: number; height: number; lift?: number; riders?: number; people?: number; rock?: [depth: number, height: number] }
  /** The Cube of Zoroaster, with a stair that comes out `stair` metres. As a ruin the top of the stair is broken. */
  | { kind: 'kaba'; side: number; height: number; stair?: number }
  /** The tents of 1971 in `rows` around a fountain, and the `great` ones for the welcome and the feast, `ahead` of it. As a ruin their frames. */
  | { kind: 'tentcity'; radius: number; rows: number; tents: number; great?: { honour: number; hall: [width: number, depth: number]; ahead: number } }
  /** Troy (troy.ts). A long hall with an open `porch` as deep as given, a paved ramp that rises to its back, an excavator's trench between its heaps (`bare` where no grass grows), and the wooden horse. */
  | { kind: 'megaron'; width: number; depth: number; height: number; porch: number }
  | { kind: 'ramp'; width: number; depth: number; height: number }
  | { kind: 'trench'; width: number; depth: number; height: number; bare?: boolean }
  | { kind: 'horse'; width: number; depth: number; height: number }
  /**
   * Petra (petra.ts). A front cut into a cliff, `facade` wide and high, with the piece of cliff around it, `width` by `depth` by `height`. Its place
   * is the foot of the front. `row` is many plain tombs side by side and in tiers, `terrace` a court on vaults before it, so deep and so high,
   * and `free` a tomb cut free of the rock on all sides.
   */
  | {
      kind: 'rockcut'; width: number; depth: number; height: number; facade: [width: number, height: number];
      style: 'treasury' | 'monastery' | 'storeys' | 'corinthian' | 'arched' | 'urn' | 'gable' | 'steps' | 'crows' | 'obelisks' | 'cave';
      columns?: number; row?: [count: number, tiers: number]; terrace?: [depth: number, height: number]; free?: boolean;
    }
  /** A built temple of the Nabataeans with `columns` across its porch, a `court` before it, `colonnades` rows of columns on each side of that, and `seats` inside if it has them. `stands` is the share of the walls' height that a ruin keeps. */
  | {
      kind: 'nabtemple'; width: number; depth: number; height: number; podium: number; columns: number; court?: [width: number, depth: number];
      colonnades?: number; seats?: number; stands?: number;
    }
  /** A street `width` wide between two rows of columns, with shops `shops` deep behind them. `standing` is the share of the columns that stand in a ruin. */
  | { kind: 'colonnades'; length: number; width: number; height: number; spacing: number; shops?: number; standing?: number }
  /**
   * Mohenjo-daro (mohenjo.ts). A building of baked brick on a platform `plinth` high: rooms around a `court`, with an `upper`
   * floor over that share of its depth at the back; a tank `pool` (width, depth, how deep) in the court; or rows of `piers`
   * under one roof (across, along); or solid `blocks` of brick in rows (across, along) under a store of timber.
   */
  | {
      kind: 'harappan'; width: number; depth: number; height: number; plinth?: number; court?: [width: number, depth: number]; upper?: number;
      pool?: [width: number, depth: number, deep: number]; piers?: [across: number, along: number]; blocks?: [across: number, along: number]; /** The way between two towers. */ gate?: number;
    }
  /** A well of brick whose shaft stands above the ground that was dug away around it. */
  | { kind: 'khuhi'; diameter: number; height: number }
  /** A Buddhist stupa: a plinth `width` by `depth` and `plinth` high, and a dome `diameter` across with a parasol up to `height`. */
  | { kind: 'thul'; width: number; depth: number; plinth: number; diameter: number; height: number }
  /**
   * Teotihuacan (teotihuacan.ts). A platform of `tiers` bodies, plain slopes or each with a `tablero`, up to a flat `top` ([width, depth]). `stair` is the width
   * of its stair, `sides` gives it one on every side, `front` is the platform built against its front ([width, depth, height]), `shrine` the height of the
   * temple on top, and `heads` rows of stone serpents' heads. An apartment compound with columns and rows of `patios`, as a ruin under sheet roofs with `cover`.
   * Balloons, each at metres to the right, in front and up, with its width.
   */
  | {
      kind: 'talud'; width: number; depth: number; height: number; tiers?: number; top?: [width: number, depth: number]; tablero?: boolean; stair?: number; sides?: boolean;
      front?: [width: number, depth: number, height: number]; shrine?: number; colour?: 'red' | 'white'; heads?: 'all' | 'front';
    }
  | { kind: 'compound'; width: number; depth: number; height: number; patios: [columns: number, rows: number]; paint?: 'white' | 'red' | 'stone'; cover?: boolean }
  | { kind: 'balloons'; at: [right: number, ahead: number, up: number, width: number][] }
  /**
   * Varanasi (varanasi.ts). A ghat: steps `width` wide that fall `height` over `depth` metres into the river at its front. Its heights
   * count from the water. Round `platforms` stand out of the steps, with priests' `umbrellas` of straw, and small `shrines` on the landings.
   */
  | { kind: 'ghat'; width: number; depth: number; height: number; platforms?: number; umbrellas?: number; shrines?: number; stripes?: true }
  /**
   * A palace over the river on a blank wall up to `base`, with floors of windows and balconies up to `height`, round bastions `towers` across
   * at its front corners and `between` them, kiosks, a portico of `columns`, and the `instruments` of an observatory on its roof.
   */
  | {
      kind: 'mahal'; width: number; depth: number; height: number; base: number; towers?: number; between?: number;
      colour?: 'chunar' | 'red' | 'cream' | 'white'; chhatris?: true; columns?: true; instruments?: true;
    }
  /** A north Indian temple: a spire with lesser spires against it over the sanctum, a `hall` under a low dome before it, or one at each of its `corners`. It leans `lean` degrees. */
  | { kind: 'nagara'; width: number; depth: number; height: number; colour?: 'stone' | 'red' | 'white' | 'ochre' | 'gold'; hall?: false; corners?: true; lean?: number }
  /** Sarnath: the Dhamek stupa, faced with stone up to `ring` under a narrower drum of brick. */
  | { kind: 'dhamek'; diameter: number; height: number; ring: number }
  /** The stupa of Chaukhandi: square terraces, or a mound as a ruin, with a `tower` of eight sides on top, given by its width and height. */
  | { kind: 'chaukhandi'; side: number; height: number; tiers: number; tower?: [width: number, height: number] }
  /** A polished pillar of Ashoka's, with four `lions` under a wheel. As a ruin it is a stump. */
  | { kind: 'lat'; height: number; diameter: number; lions?: true }
  /** A bridge of flat steel trusses in a row on stone piers, with trains between them and a road on top. Its front looks along it. */
  | { kind: 'trussed'; length: number; spans: number; width: number; deck: number; height: number }
  /**
   * Tikal (tikal.ts). A temple on a steep pyramid `height` high in `tiers`, whose top is the share `top` of its foot: a stair
   * `stair` wide up its front, a shrine `shrine` high with one door, and a roof comb `comb` high over that. A `radial` one has a
   * stair on every side. `tablero` gives its tiers upright panels as at Teotihuacan, and `masks` great faces beside its stairs.
   */
  | {
      kind: 'peten'; width: number; depth: number; height: number; tiers?: number; top?: number; shrine?: number; comb?: number; stair?: number;
      radial?: boolean; tablero?: boolean; masks?: boolean; colour?: 'red' | 'white' | 'stone';
    }
  /** A long house of vaulted rooms in `storeys` on a platform `base` high, or on a wider `terrace` in tiers, or four of them around a `court`. */
  | {
      kind: 'vaulted'; width: number; depth: number; height: number; doors?: number; storeys?: number; base?: number; terrace?: [width: number, depth: number]; court?: boolean;
      comb?: number; thatch?: boolean; colour?: 'red' | 'white' | 'stone';
    }
  /** A twin-pyramid group: two pyramids `side` wide in the west and the east of a platform, plain stelae, a walled yard and a long house. */
  | { kind: 'twins'; width: number; depth: number; side: number; height: number; stelae?: number }
  /** Rows of stelae, each with a round altar before it unless `altars` is false. */
  | { kind: 'estelas'; width: number; depth: number; count: number; spacing: number; height: number; rows?: number; gap?: number; altars?: boolean }
  /**
   * The great pyramid of Calakmul (calakmul.ts): a platform `height` high in `tiers`, whose top is the share `top` of its foot, with one or
   * three `flights` of stairs on its front, the middle one `stair` wide, `masks` rows of great faces between them, and `tops`: small
   * pyramids on it, each `at` metres to the right and ahead of its middle, with its `size` (width, depth, height), the way it looks and its temple.
   */
  | {
      kind: 'triada'; width: number; depth: number; height: number; tiers?: number; top?: number; stair?: number; flights?: 1 | 3; masks?: number;
      tops: { at: [number, number]; size: [width: number, depth: number, height: number]; turn?: number; top?: number; shrine?: number; comb?: number; stair?: number }[];
      colour?: 'red' | 'white' | 'stone';
    }
  /** A low platform with a stair on its front. */
  | { kind: 'platform'; width: number; depth: number; height: number; colour?: 'red' | 'white' | 'stone' }
  /**
   * Pompeii (pompeii.ts). A Roman house or public building, `width` along its front, under tiled roofs around open courts given as x,
   * y, width and depth in metres from its middle: `atria` with a pool, `gardens` and paved `yards` between columns. `upper` is a
   * higher part: x, y, width, depth and its height over the roof's edge. As a ruin it has walls without roofs.
   */
  | {
      kind: 'domus'; width: number; depth: number; height: number; colour?: 'plaster' | 'red' | 'tuff';
      atria?: [x: number, y: number, width: number, depth: number][]; gardens?: [x: number, y: number, width: number, depth: number][];
      yards?: [x: number, y: number, width: number, depth: number][]; upper?: [x: number, y: number, width: number, depth: number, rise: number];
    }
  /**
   * Cahokia (cahokia.ts). A mound of earth: a `platform`, a `cone` or a `ridge`, with the blocks of its `terraces` (x, y,
   * width, depth and height of the top), a `ramp` that wide up its front and a `hall` of thatch on top (width, depth,
   * height) inside a `fence`. A circle of posts, great houses of thatch in a row, one big post, the Gateway Arch with the
   * share of it that is `built`, a bridge on arches under its road, a steamboat and a water tower shaped like a bottle.
   */
  | {
      kind: 'earthwork'; width: number; depth: number; height: number; form: 'platform' | 'cone' | 'ridge';
      terraces?: [number, number, number, number, number][]; ramp?: number; hall?: [number, number, number]; fence?: boolean;
    }
  | { kind: 'henge'; diameter: number; posts: number; height: number; off?: number }
  | { kind: 'thatched'; width: number; depth: number; height: number; round?: boolean; count?: number }
  | { kind: 'post'; diameter: number; height: number }
  | { kind: 'catenary'; width: number; height: number; foot: number; built?: number }
  | { kind: 'deckarch'; length: number; spans: number; width: number; deck: number; rise: number; approach?: number }
  | { kind: 'steamboat'; width: number; depth: number; height: number; stern?: boolean }
  | { kind: 'bottle'; diameter: number; height: number; legs: number }
  /**
   * Ur (ur.ts). A temple tower on a rectangle: the width, the depth and the top of each of its `tiers` from below up, the last of them a `temple` if it has
   * one, and the width, the reach and the top of the `stair` before it. What is left of it stands up to `stump`, and `rebuilt` puts new brick around that.
   */
  | {
      kind: 'ziggurat'; width: number; depth: number; height: number; tiers: [width: number, depth: number, top: number][]; stair?: [width: number, out: number, top: number];
      temple?: 'blue' | 'white'; stump?: number; rebuilt?: boolean;
    }
  /** A grave cut into the ground, between banks `height` high, with a `ramp` down to it and a stone `chamber` at its back. */
  | { kind: 'shaftgrave'; width: number; depth: number; height: number; ramp?: [width: number, length: number]; chamber?: [width: number, depth: number] }
  /** A hall of reeds as in the marshes, a boat of reeds or of `planks` with its mast up to `height`, and a concrete shelter for a war plane. */
  | { kind: 'reedhall'; width: number; depth: number; height: number }
  | { kind: 'reedboat'; width: number; depth: number; height: number; planks?: boolean }
  | { kind: 'shelter'; width: number; depth: number; height: number }
  /** Great Zimbabwe (zimbabwe.ts). A round house of clay under thatch, a solid tower of dry stone that narrows to `crown` metres, stones that stand in a row, with soapstone `birds` or without, and a heap of granite boulders. */
  | { kind: 'daga'; diameter: number; height: number; veranda?: boolean }
  | { kind: 'stonecone'; diameter: number; height: number; crown: number }
  | { kind: 'monoliths'; count: number; spacing: number; height: number; birds?: boolean }
  | { kind: 'boulders'; width: number; depth: number; height: number }
  /**
   * Palmyra (palmyra.ts). `height` is that of the columns, or of the whole building for `bel`, a tower, the tetrapylon and the arch. `standing` is the
   * share of its columns that stand in a ruin. `level` makes the ground under it flat.
   */
  | {
      kind: 'palmyrene'; form: 'bel' | 'temple' | 'street' | 'court' | 'tower' | 'hypogeum' | 'tetrapylon' | 'arch' | 'theatre' | 'market' | 'row';
      width: number; depth: number; height: number; standing?: number; level?: boolean;
      /** Columns of a porch, and whether they go around the building. */ columns?: number; around?: boolean; /** Metres from the ground to its floor. */ base?: number;
      /** A street: the way between its columns, how much the ground rises from its front to its back, and the metres between columns. */ street?: number; slope?: number; spacing?: number;
      /** How deep the halls along a street or around a court are, and how many rows of columns they have. */ walk?: number; rows?: number;
      /** A court: the width of the porch before its front, its doors, its basin, and the height of its wall. */ gate?: number; doors?: number; pool?: [width: number, depth: number]; wall?: number;
      /** Of field stone, or a wall without pilasters. */ plain?: boolean; granite?: boolean; /** Degrees between the two fronts of the arch. */ bend?: number;
      stage?: [width: number, depth: number, height: number];
    }
  /**
   * Thebes in Egypt (thebes.ts). `stone` is what a building there is made of. A pylon `width` wide over its two towers, with a `gate` between them and
   * `masts` poles before each. `left` and `right` are the shares of the height that the towers reached or kept, as one comes to the gate.
   */
  | { kind: 'bekhen'; width: number; depth: number; height: number; gate: [width: number, height: number]; masts?: number; left?: number; right?: number; stone?: EgyptianStone }
  /**
   * A hall or a court of papyrus columns, as many `columns` across and along. `nave` is how many middle rows stand higher, and how high. `court` is how many rows
   * stand around an open middle, on these `sides` or on all. `square` pillars may have `osirides` before them. `open` sides have no wall, `tables` of offerings fill the
   * middle. A ruin keeps the share `standing` of its columns and `walls` of the height of its walls, which are `thick`.
   */
  | {
      kind: 'papyrus'; width: number; depth: number; height: number; columns: [across: number, along: number]; nave?: [rows: number, height: number]; court?: number; sides?: Side[]; open?: Side[];
      square?: boolean; osirides?: boolean; tables?: boolean; roof?: boolean; standing?: number; walls?: number; thick?: number; stone?: EgyptianStone;
    }
  /** A chapel or the closed rooms of a temple under a hollow moulding, with a porch of `columns`, or a `gate` to walk through. A ruin keeps the share `walls` of its height. */
  | { kind: 'naos'; width: number; depth: number; height: number; columns?: number; gate?: [width: number, height: number]; plinth?: number; walls?: number; stone?: EgyptianStone }
  /** A temple on `terraces`, each with its depth and the height of the porch behind it, with ramps, a highest terrace `top` deep, and perhaps a `tomb` like a square mass on it. */
  | { kind: 'djeser'; width: number; terraces: [depth: number, height: number][]; top: number; ramp: number; tomb?: [side: number, height: number]; standing?: number; stone?: EgyptianStone }
  /** Seated or `standing` giants in a row. A ruin keeps about the share `left` of their height. */
  | { kind: 'colossi'; count: number; spacing: number; height: number; standing?: boolean; left?: number; stone?: EgyptianStone }
  /** Sphinxes on both sides of a way `gap` wide, `spacing` apart, with heads of men or of a `ram`. `path` is in metres east and north of the place; `landmarks.yaml` gives latitudes and longitudes. */
  | { kind: 'sphinxes'; path: [x: number, y: number][]; gap: number; spacing: number; ram?: boolean; left?: number; paved?: boolean }
  /** Doors of tombs in a hillside, `count` of them in a row, each with a yard `court` deep before it. */
  | { kind: 'hypogeum'; width: number; height: number; count?: number; spacing?: number; court?: number; stone?: EgyptianStone }
  /** Storerooms side by side under vaults of mud brick. */
  | { kind: 'vaults'; width: number; depth: number; height: number; count: number }
  /**
   * Chan Chan (chimu.ts). A walled palace with its gate to the front, its courts, audiencias and storerooms, the burial `platform` (x, y, width, depth and
   * height, from its middle) and a walk-in `well`. `rest` is the share of its walls that a ruin keeps, and `covers` are the sheds over the reliefs of one dug out (`floor`).
   */
  | {
      kind: 'ciudadela'; width: number; depth: number; height: number; platform?: [x: number, y: number, width: number, depth: number, height: number];
      well?: [x: number, y: number, width: number, depth: number]; rest?: number; covers?: boolean;
    }
  /** A platform of adobe, or several `parts` (x, y, width, depth, top, steps), with `walls` around courts, `ramps` (x, y of the top, width, run to the front, from, to), a painted front, and a `roof` of today over a ruin. */
  | {
      kind: 'huaca'; width: number; depth: number; height: number; parts?: [x: number, y: number, width: number, depth: number, top: number, steps?: number][];
      walls?: [x: number, y: number, width: number, depth: number, height: number][]; ramps?: [x: number, y: number, width: number, run: number, low: number, high: number][];
      paint?: 'moche' | 'chimu'; roof?: [x: number, y: number, width: number, depth: number, top: number];
    }
  /**
   * Caral (caral.ts). A platform in terraces, or several `parts` (x, y, width, depth, top, terraces), with `stairs` up the front (x, y of the top, width, top, run),
   * `rooms` on the parts of those numbers, `walls` around courts, and a round `plaza` (x, y, across the outside, across the floor, depth below the ground, height of
   * the ring above it) with tall `stones` by its stairs, so many metres above the ring, or rows of `seats` inside. `paint` is the coat of its walls.
   */
  | {
      kind: 'supe'; width: number; depth: number; height: number; parts?: [x: number, y: number, width: number, depth: number, top: number, terraces?: number][];
      stairs?: [x: number, y: number, width: number, top: number, run?: number][]; rooms?: number[]; walls?: [x: number, y: number, width: number, depth: number, height: number][];
      plaza?: [x: number, y: number, outer: number, inner: number, deep: number, rise: number]; stones?: number; seats?: number; paint?: 'white' | 'yellow' | 'red' | 'grey';
    }
  /**
   * Amarna (amarna.ts). By its `form`: a temple without a roof (`sunlit`) with so many `courts` of offering tables, the first with columns if it has a `porch`, `masts`
   * before each tower of its front, and as it is laid out today some `columns` put up again; a field of offering tables `gap` metres apart (`altars`), around a platform with a
   * `stair`; the covered `bridge` over the road; an `estate` with the size of its `house`, `silos` and a `shrine` in the garden; the `village` of workmen in `rows`; a platform (`dais`)
   * with `ramps` and a `kiosk`; a `stela` in the cliff with `statues` on each side, a modern `stair`, or `lost`; `graves`, so many as `count`; `rows` of vaulted `stores`, and of flat-roofed `offices`.
   */
  | {
      kind: 'akhet'; form: 'sunlit' | 'altars' | 'bridge' | 'estate' | 'village' | 'dais' | 'stela' | 'graves' | 'stores' | 'offices' | 'tomb'; width: number; depth: number; height: number;
      courts?: number; porch?: boolean; masts?: number; columns?: number; gap?: number; stair?: boolean; house?: [width: number, depth: number]; silos?: number; shrine?: boolean;
      rows?: number; ramps?: number; kiosk?: boolean; statues?: number; lost?: boolean; count?: number;
      /** Heights of the ground under a cemetery, in rows from its back to its front. The pipeline adds them. */
      relief?: number[][];
      /** The pipeline makes the ground under it level. */
      level?: boolean;
    }
  /** Boats of reeds stood up to dry in a row `width` long. */
  | { kind: 'caballitos'; width: number; depth: number; height: number; count: number }
  /**
   * Chichen Itza (chichen.ts). A square pyramid `height` high in `tiers`, whose top is the share `top` of its foot, with a stair `stair`
   * wide on every side, or on its front only if `single`, serpents' heads at the foot of the front one, and a temple `temple` high on top.
   */
  | {
      kind: 'kukulkan'; width: number; height: number; tiers?: number; top?: number; temple?: number; stair?: number; single?: boolean; serpents?: boolean;
      colour?: 'red' | 'white' | 'stone';
    }
  /** A wide temple with pillars inside on a pyramid of few tiers, with one stair (none if `stair` is 0), and a hall of columns `porch` at its foot. */
  | {
      kind: 'guerreros'; width: number; depth: number; height: number; tiers?: number; temple: [width: number, depth: number, height: number];
      porch?: [width: number, depth: number]; stair?: number; colour?: 'red' | 'white' | 'stone';
    }
  /** A hall of columns `rows` deep on a platform `base` high, with vaults or `thatch`, `open` at the back too, or with a columned yard `patio` behind it. */
  | {
      kind: 'hypostyle'; width: number; depth: number; height: number; rows?: number; base?: number; patio?: [width: number, depth: number]; thatch?: boolean;
      open?: boolean; colour?: 'red' | 'white' | 'stone';
    }
  /** The Great Ball Court: an `alley` between two upright walls `wall` long and `height` high, inside a yard `length` by `width`. */
  | { kind: 'pelota'; length: number; width: number; height: number; wall: number; alley: number }
  /** A low platform with stairs on `flights` of its sides: `round`, with `skulls` and their rack, with `serpents` at its stairs, or with a roof on `posts`. */
  | {
      kind: 'dais'; width: number; depth: number; height: number; flights?: 0 | 1 | 2 | 4; round?: boolean; skulls?: boolean; serpents?: boolean; posts?: boolean;
    }
  /** The Caracol: a round tower `diameter` wide and `height` high from the ground, on a terrace `base` high and a smaller one, `upper`. */
  | { kind: 'caracol'; width: number; depth: number; base: number; upper: [width: number, depth: number, height: number]; diameter: number; height: number }
  /** A Puuc house with a wall of stone mosaic above its doors, on a terrace `base` high, with `masks`, a roof `comb`, doors on both `sides`, or an `upper` house on top. */
  | {
      kind: 'puuc'; width: number; depth: number; height: number; doors?: number; base?: number; terrace?: [width: number, depth: number]; masks?: boolean;
      comb?: number; upper?: [width: number, depth: number, height: number]; sides?: boolean; colour?: 'red' | 'white' | 'stone';
    }
  /**
   * Ephesus (ephesus.ts). A front with columns in `pairs` that carry gables in `storeys`, on steps `podium` high: a library with its `hall` behind,
   * a fountain with `wings` round a basin of `water`, or a small temple with an `arch` in its gable.
   */
  | {
      kind: 'aedicula'; width: number; depth: number; height: number; storeys?: number; pairs?: number; podium?: number; hall?: boolean; wings?: number;
      arch?: boolean; water?: boolean;
    }
  /** Tombs and sarcophagi in `rows` on both sides of a way or a canal `gap` wide, which runs across the front. */
  | { kind: 'necropolis'; length: number; gap: number; height: number; rows?: number }
  /** A church on the plan of a cross under six domes, its transept `width` across and its `nave` narrower, behind a court `atrium` deep. */
  | { kind: 'crossdomes'; width: number; depth: number; nave: number; height: number; dome: number; top: number; atrium: number }
  /**
   * Palenque (palenque.ts). A temple on a pyramid `height` high in `tiers`, with a flat `top` that lies `back` metres behind the
   * middle, and on it a `temple` (width, depth and height without its comb) with `doors` between thin piers, a sloping roof and a
   * pierced `comb`. What was `kept` stands with its vaults under the forest and as a ruin; the rest are walls or mounds.
   */
  | {
      kind: 'mansard'; width: number; depth: number; height: number; tiers?: number; top?: [width: number, depth: number]; back?: number;
      temple: [width: number, depth: number, height: number]; doors?: number; comb?: number; stair?: number; kept?: boolean; colour?: 'red' | 'white' | 'stone';
    }
  /** A vaulted gallery on a plinth `base` high, `lift` metres over the ground where it stands on the Palace's platform, open to `both` sides, or four around a `court`. */
  | {
      kind: 'casa'; width: number; depth: number; height: number; doors?: number; lift?: number; base?: number; both?: boolean; comb?: number;
      court?: boolean; kept?: boolean; colour?: 'red' | 'white' | 'stone';
    }
  /** A great platform with a stair `stair` wide to its front and others to its sides. */
  | {
      kind: 'basamento'; width: number; depth: number; height: number; tiers?: number; stair?: number; right?: number; rear?: number; left?: number;
      colour?: 'red' | 'white' | 'stone';
    }
  /** The tower of the Palace, without its roof where it is `open`. Its height counts from the platform, `lift` metres up. */
  | { kind: 'torre'; side: number; height: number; storeys: number; lift: number; open?: boolean }
  /** A stream under a vault that runs from back to front, and a bridge over a vault. */
  | { kind: 'conduit'; length: number; width: number; height: number; fallen?: number }
  | { kind: 'corbel'; width: number; length: number; height: number; span: number; kept?: boolean }
  /**
   * Bagan (bagan.ts). A hollow temple: a body `body` high with porches in front or on all four sides, which reach out `porch` metres
   * (those beside and behind shorter where not `even`), terraces, a second body where it has two `storeys`, and a tower.
   */
  | {
      kind: 'gu'; width: number; depth: number; height: number; body?: number; storeys?: 1 | 2; porches?: 1 | 4; porch?: number; even?: boolean; terraces?: number;
      tower?: 'sikhara' | 'stupa' | 'none'; surface?: 'brick' | 'white' | 'worn' | 'stone' | 'ochre'; gilded?: boolean;
      /** Metres of road between its two halves, for a gate with a shrine on each side. */
      passage?: number;
    }
  /**
   * A solid pagoda: `terraces` with four or five `sides` that take up `foot` of its height, and a bell, a bulb, a dome or a gourd under a
   * ringed point, whose foot is `round` times as wide as the lowest terrace. `foundation` is the skin of the terraces where it differs.
   */
  | {
      kind: 'zedi'; base: number; height: number; terraces?: number; form?: 'bell' | 'bulb' | 'dome' | 'gourd'; sides?: 4 | 5; corners?: boolean; foot?: number; round?: number;
      surface?: 'brick' | 'white' | 'worn' | 'gold'; foundation?: 'brick' | 'white' | 'worn' | 'gold';
    }
  /**
   * Nineveh and Mosul (nineveh.ts). A palace, temple or gate of the Assyrians: Babylon's rooms around `courts`, or a `gate` of two towers,
   * on a `foot` of dressed stone so many metres high, with winged bulls `bulls` metres high at the door.
   */
  | {
      kind: 'assyrian'; width: number; depth: number; height: number; courts?: [x: number, y: number, width: number, depth: number][]; door?: number;
      gate?: boolean; foot?: number; bulls?: number; plain?: boolean; roofless?: boolean;
    }
  /** The leaning minaret of Mosul: a square foot up to `base`, and a round shaft `diameter` across with bands of patterned brick up to `height`, which leans `lean` metres to the left of its front. */
  | { kind: 'hadba'; width: number; depth: number; base: number; diameter: number; height: number; lean?: number }
  /** A tomb: a cube of brick up to `wall` under a tall roof of `sides` sides up to `height`, with a band of blue `tiles`. */
  | { kind: 'mawsili'; width: number; depth: number; wall: number; height: number; sides?: number; tiles?: boolean }
  /**
   * Mycenae (mycenae.ts). A beehive tomb: a chamber `diameter` across and `height` high under a mound, a passage (`dromos`, width and
   * length) and a `door` (width and height), with green half columns where it has `columns`. The Lion Gate: `width` of its opening and
   * `depth` of the court before it. A circle of graves inside a wall, of upright `slabs` or of field stones. The hall of a palace
   * behind its `court`. A vaulted passage through a wall, with doors to `bays` along it. The round building of Tiryns.
   */
  | { kind: 'beehive'; diameter: number; height: number; dromos: [width: number, length: number]; door: [width: number, height: number]; columns?: boolean }
  | { kind: 'liongate'; width: number; depth: number; height: number }
  | { kind: 'shaftgraves'; diameter: number; height: number; stelae: number; slabs?: boolean }
  | { kind: 'palatial'; width: number; depth: number; height: number; court: [width: number, depth: number] }
  | { kind: 'postern'; width: number; depth: number; height: number; bays?: number }
  | { kind: 'rundbau'; diameter: number; height: number }
  /**
   * A palace, a villa or a town house of Minoan Crete (knossos.ts) on a ground `width` by `depth`. `blocks` are its parts from its
   * middle, each with a height of its own, `restored` those built up in concrete by Arthur Evans, on posts where the last number is 1. `court` is a
   * paved court, `wells` are light wells, and a row of `columns` runs along the depth where `along` says so.
   */
  | {
      kind: 'minoan'; width: number; depth: number; height: number;
      blocks?: [x: number, y: number, width: number, depth: number, height: number][];
      restored?: [x: number, y: number, width: number, depth: number, height: number, posts?: number][];
      court?: [x: number, y: number, width: number, depth: number]; wells?: [x: number, y: number, width: number, depth: number][];
      columns?: { at: [x: number, y: number]; length: number; count: number; height: number; along?: boolean; low?: number }[];
      horns?: boolean; relief?: boolean;
    }
  /** A round pit walled with rubble in the west court of a Minoan palace. */
  | { kind: 'kouloura'; diameter: number; height: number }
  /** A paved place with rows of shallow steps on two sides. */
  | { kind: 'theatral'; width: number; depth: number; height: number }
  /** A great pair of horns of limestone, the sign of a Minoan shrine. */
  | { kind: 'horns'; width: number; height: number }
  /** The Morosini fountain of Candia: a basin of eight lobes, four lions and a bowl on their backs, once with a statue. */
  | { kind: 'lobed'; diameter: number; height: number; statue?: boolean }
  /**
   * Hebron (hebron.ts). A walled place of Herod's time, its yard `floor` above the ground before its walls, with what later ages put
   * into it: a `parapet`, a `hall` at its back (depth, height of the aisles and of the ridge, 0 for a flat roof), `rooms` for the
   * cenotaphs, a `minaret` at two or four corners, a `cover` over the yard, a `basilica` (width, depth, height), or a `tree` that high.
   */
  | {
      kind: 'haram'; width: number; depth: number; height: number; thick: number; floor: number; parapet?: number;
      hall?: [depth: number, aisle: number, ridge: number]; rooms?: boolean; minaret?: { height: number; count: 2 | 4 }; cover?: boolean;
      basilica?: [width: number, depth: number, height: number]; tree?: number;
    }
  /** A tree in a walled place, as Minoan rings show it. */
  /** Miami (miami.ts). An Art Deco hotel with rounded corners, a shade over each row of windows and a fin or tower in the middle of its front up to `top`. */
  | {
      kind: 'deco'; width: number; depth: number; height: number; storeys: number; top?: number; round?: number; porch?: number;
      colour?: 'white' | 'cream' | 'pink' | 'green' | 'blue' | 'yellow'; trim?: 'white' | 'pink' | 'green' | 'blue' | 'yellow' | 'dark';
    }
  /**
   * Aleppo (aleppo.ts). The entrance of the citadel: an outer tower at the street, a `bridge` on arches (length, width, and how high its far
   * end is) and the gate `block` behind it (width, depth, and its top over the street), with nine `domes` on its hall.
   */
  | { kind: 'citadelgate'; width: number; depth: number; height: number; bridge: [length: number, width: number, rise: number]; block: [width: number, depth: number, top: number]; domes?: boolean }
  /** A square minaret in five storeys. `built` is the share of it that stands while it goes up. As a ruin it is a heap of blocks. */
  | { kind: 'storeyed'; side: number; height: number; built?: number }
  /**
   * Merv (merv.ts). A mud brick house of the rich: walls of half columns, `ribs` of them along its width and along its depth, on a sloping
   * foot `base` high, around a `court` if it has one. `height` counts from the ground.
   */
  | { kind: 'koshk'; width: number; depth: number; height: number; base: number; ribs: [wide: number, deep: number]; court?: [width: number, depth: number] }
  /** The tomb of Sultan Sanjar: a cube with walls up to `wall`, a gallery around its top, and a `dome` that wide up to `height`, with its outer shell of blue tiles if `glaze`. */
  | { kind: 'sanjar'; side: number; wall: number; height: number; dome: number; glaze?: boolean }
  /** An ice house: a cone of mud brick in `rings`, each further in than the one below. As a ruin its top has fallen in. */
  | { kind: 'icehouse'; diameter: number; height: number; rings?: number }
  /** `count` tall tiled portals side by side with nothing behind them. */
  | { kind: 'portals'; width: number; depth: number; height: number; count: number }
  /** A camp of `count` round felt tents inside `radius`. */
  | { kind: 'yurts'; radius: number; count: number; height: number }
  /**
   * Uruk (uruk.ts). A temple or hall with a long hall between rows of rooms, on a `podium` so many metres high. `cross` gives the hall a wider
   * head, `skin` is what covers its walls, and `altar` a table for offerings before its front.
   */
  | { kind: 'tripartite'; width: number; depth: number; height: number; podium?: number; skin?: 'mud' | 'lime' | 'red' | 'stone' | 'cones'; cross?: boolean; altar?: boolean }
  /**
   * A court with cones of coloured clay in its walls, or a hall of `pillars` (rows, how many in each, how thick), `roofed` or open, round or
   * `square`. `benches` makes it a sunken court with steps so many metres high around it.
   */
  | { kind: 'conecourt'; width: number; depth: number; height: number; pillars?: [rows: number, count: number, thick: number]; roofed?: boolean; square?: boolean; benches?: number }
  /** A high terrace of mud brick that leans in to its `top`, with a white `temple` (width, depth, height) on it. Not whole, it is the mound that was left. */
  | { kind: 'anu'; width: number; depth: number; height: number; top: [width: number, depth: number]; temple?: [width: number, depth: number, height: number] }
  /** The Kassite temple with gods and goddesses of moulded brick, and the Parthian temple of Gareus. */
  | { kind: 'karaindash'; width: number; depth: number; height: number }
  | { kind: 'gareus'; width: number; depth: number; height: number }
  /**
   * The Pyramid of the Magician at Uxmal (uxmal.ts): an oval pyramid `width` by `depth` at its foot and `height` high, with stairs before and
   * behind and a long temple `temple` high on top. With `mouth` a lower temple whose door is the mouth of a mask stands over the front stair.
   */
  | { kind: 'adivino'; width: number; depth: number; height: number; temple: number; mouth?: boolean; back?: boolean }
  /**
   * A long Puuc house on a terrace `base` high (uxmal.ts), with a wall of stone mosaic above its doors: its pattern is `frieze`. `arch` is the width of
   * a passage through its middle, `wings` the share of its length that each wing takes beyond two vaulted passages, `stacks` piles of masks and
   * `gables` pierced walls on the roof (count, height), `columns` how many stand in its open front. Of a `fallen` one the ruin has only its back.
   */
  | {
      kind: 'range'; width: number; depth: number; height: number; doors?: number; base?: number; terrace?: [width: number, depth: number]; stair?: number;
      frieze?: 'frets' | 'drums' | 'lattice'; masks?: boolean; arch?: number; wings?: number; stacks?: [count: number, height: number]; gables?: [count: number, height: number];
      columns?: number; sides?: boolean; fallen?: boolean; colour?: 'red' | 'white' | 'stone';
    }
  /** An arch of overlapping stones that stands alone on a low platform, `span` wide inside. */
  | { kind: 'portal'; width: number; depth: number; height: number; span: number; base?: number }
  /** The mouth of a cistern for rain in the middle of a round floor of plaster `diameter` wide. */
  | { kind: 'chultun'; diameter: number }
  /**
   * Siena (siena.ts). The cathedral in stripes of white and dark marble: `width` over its transept and `body` over its nave and aisles, `depth` long,
   * the nave's roof at `height`, a dome `across` on a `drum` that ends at that height, at a share `along` of its depth from the middle, up to `top`, a
   * bell tower at metres right and ahead of its middle, and its marble `front` and the dome's `lantern` unless they are false.
   */
  | {
      kind: 'assunta'; width: number; depth: number; height: number; body: number; along: number; across: number; drum: number; top: number;
      front?: boolean; lantern?: boolean; tower?: { at: [x: number, y: number]; side: number; height: number; top: number };
    }
  /** The new nave of the cathedral that was given up: its front wall, the arcade of its left aisle, `aisle` wide with so many `bays`, and that aisle's rooms where it is `closed`. `built` is the share of its height that stands. */
  | { kind: 'nuovo'; width: number; depth: number; height: number; aisle: number; bays: number; closed?: boolean; built?: number }
  /** The town hall: a middle `centre` wide up to `height` between wings up to `wings`, stone below and brick above, with merlons. */
  | { kind: 'pubblico'; width: number; depth: number; height: number; centre: number; wings: number }
  /** Its tower: a shaft of brick `side` wide up to `height`, and a crown of white stone with the bells up to `top`, or the `bare` shaft. */
  | { kind: 'mangia'; side: number; height: number; top: number; bare?: boolean }
  /** The brick floor of the Campo between `rays` from its foot to its rim, in metres east and north of its place and above it. `landmarks.yaml` gives the two ends of each as latitudes and longitudes. */
  | { kind: 'conca'; rays: [x: number, y: number, z: number][][] }
  /** A gate of the city walls: a tower with a `way` that wide through it, and an outer gate `fore` at metres ahead and of that height. */
  | { kind: 'portone'; width: number; depth: number; height: number; way?: number; fore?: [ahead: number, height: number]; plain?: boolean }
  /** A fountain house with a pool behind so many pointed `arches`, of brick or of `stone`. */
  | { kind: 'fonte'; width: number; depth: number; height: number; arches: number; merlons?: boolean; stone?: boolean }
  /**
   * Antioch (antioch.ts): Constantine's church of eight sides, a church like a cross with naves `nave` wide, the wall across a gorge, the bust in the
   * rock, the front of a cave church, a fountain wall, and a house that fell in an earthquake, of concrete floors or of `stone`.
   */
  | { kind: 'antiochene'; form: 'octagon' | 'cross' | 'dam' | 'bust' | 'cave' | 'nymphaeum' | 'fallen'; width: number; depth: number; height: number; nave?: number; stone?: boolean }
  /**
   * Memphis (memphis.ts). A pyramid in `steps`, of which only `done` were finished. A pyramid that turns less steep at `bend` of its height, where it is `neck` of
   * its side across. What is left of a pyramid that fell apart, perhaps with a steep `core` (side and height). A temple of the sun with an obelisk on a `base`
   * that many metres across. A tomb of mud brick with niches like a palace. A colossus on its back. A palace on a platform `base` high. Two rows of dummy chapels.
   */
  | { kind: 'steppyramid'; width: number; depth: number; height: number; steps: number; done?: number }
  | { kind: 'bentpyramid'; side: number; height: number; bend: number; neck: number }
  | { kind: 'heap'; side: number; height: number; stone?: 'limestone' | 'mudbrick' | 'dark'; core?: [side: number, height: number] }
  | { kind: 'suntemple'; width: number; depth: number; height: number; base: number }
  | { kind: 'niched'; width: number; depth: number; height: number; niches?: number }
  | { kind: 'lying'; length: number; stone?: 'limestone' | 'granite' }
  | { kind: 'qasr'; width: number; depth: number; base: number; height: number }
  | { kind: 'sedcourt'; width: number; depth: number; height: number; count: number }
  /**
   * Shapes of Shiraz (shiraz.ts): a shrine under a dome like a pear, whose `diameter` is that of its belly, behind a porch of columns. The
   * open pavilion over the tomb of Hafez, with columns `column` metres high. The house for the Quran with four round towers `tower` across.
   * A mansion whose porch is `open` wide and `ahead` deep on its columns, under a tiled crest. A gate with a room over its arch. The tomb
   * of Saadi, a cube under a dome `span` across beside a gallery `porch` high.
   */
  | {
      kind: 'gonbad'; width: number; depth: number; height: number; porch?: [depth: number, columns: number];
      dome: { diameter: number; top: number; at?: [number, number]; glaze?: 'floral' | 'turquoise' | 'brick' };
      /** Their height is counted from the roof. */
      minarets?: { at: [number, number]; height: number }[];
    }
  | { kind: 'hafezieh'; diameter: number; column: number; height: number; columns?: number }
  | { kind: 'khoda'; width: number; depth: number; height: number; tower: number }
  | { kind: 'emarat'; width: number; depth: number; height: number; porch: [open: number, ahead: number, columns: number]; crest?: number; colour?: 'brick' | 'plaster' }
  | { kind: 'taq'; width: number; depth: number; height: number; arch: [width: number, height: number]; room?: number }
  | { kind: 'saadieh'; width: number; depth: number; height: number; span: number; porch: number }
  /**
   * Monte Albán (zapotec.ts). A platform of `tiers`, each a slope under the Zapotecs' hanging panel, with a broad `stair` on its front, 0 for none, and a
   * `temple` (width, depth, height) with two columns on top. `lift` is the height of the platform it stands on, and `slabs` how many carved
   * stones stand along its front to the right of the stair.
   */
  | { kind: 'zapotec'; width: number; depth: number; height: number; tiers?: number; stair?: number; temple?: [width: number, depth: number, height: number]; lift?: number; slabs?: number; colour?: 'white' | 'red' }
  /** The same with a plan like the head of an arrow, whose stair is its base, with carved `slabs` in the walls behind. */
  | { kind: 'arrowhead'; width: number; depth: number; height: number; temple?: [width: number, depth: number, height: number]; slabs?: number; lift?: number }
  /** A great platform with a `stair` on its front, a hall of two rows of `columns` at the head of it, and behind that a sunken `patio` so many metres `deep`. */
  | { kind: 'sunkcourt'; width: number; depth: number; height: number; patio: [width: number, depth: number]; deep: number; stair: number; columns?: number }
  /** A basilica without a roof, its three naves between so many round `arches`, with two round towers on its front. */
  | { kind: 'arcaded'; width: number; depth: number; height: number; arches?: number }
  /** An open-air theatre whose seats fan down a hillside over `angle` degrees to a `stage`, with the top of its `sail` of cloth above the stage, if it has one. */
  | { kind: 'velaria'; diameter: number; height: number; angle?: number; stage: [width: number, depth: number, height: number]; sail?: number }
  /** A Montezuma cypress with a crown `diameter` wide and a `trunk` so many metres across. */
  | { kind: 'ahuehuete'; diameter: number; height: number; trunk: number }
  /**
   * Sukhothai (sukhothai.ts). A tower under a closed lotus bud on terraces `side` wide, in stucco or bare brick. With `ring` eight smaller towers
   * stand around it on one platform, four of them of Khmer form.
   */
  | { kind: 'phum'; side: number; height: number; surface?: 'white' | 'worn' | 'brick' | 'laterite'; ring?: boolean }
  /**
   * A bell-shaped stupa on square terraces, which take up `base` of its height, with so many `elephants` on each side of the lowest one, `niches` for a
   * Buddha on each side, and a square of columns `gallery` metres wide around it.
   */
  | {
      kind: 'lankan'; side: number; height: number; base?: number; tiers?: number; elephants?: number; niches?: boolean; gallery?: number;
      surface?: 'white' | 'worn' | 'brick' | 'laterite';
    }
  /**
   * A hall with `rows` rows of columns on a platform `base` high, open over low walls or `closed`, under roofs in tiers, with a Buddha at the back, seated and
   * `buddha` metres wide or standing and so many high. `statue` is what covers the image once the roof is gone. A ruin keeps its columns and the image.
   */
  | {
      kind: 'wihan'; width: number; depth: number; height: number; base?: number; rows?: number; buddha?: number; posture?: 'seated' | 'standing'; closed?: boolean;
      columns?: 'laterite' | 'brick'; statue?: 'white' | 'worn' | 'brick' | 'laterite';
    }
  /**
   * A square shrine with thick walls `wall` high and a tall slit of a door, around a Buddha `buddha` metres wide who sits or so many high who stands, with a `porch`
   * where given. With `four` images on the outer sides of a block instead. A ruin has lost its roof.
   */
  | {
      kind: 'mondop'; width: number; depth: number; height: number; wall: number; buddha?: number; posture?: 'seated' | 'standing'; four?: boolean; porch?: number;
      statue?: 'white' | 'worn' | 'brick'; roof?: 'steps' | 'gable';
    }
  /** `count` Khmer towers side by side, `gap` metres apart, with a `hall` (width, depth) before them where given. Of a ruin those numbered in `left` stand. */
  | { kind: 'prangs'; side: number; height: number; count: number; gap: number; surface?: 'white' | 'worn' | 'brick' | 'laterite'; hall?: [width: number, depth: number]; left?: number[]; stump?: number }
  /** `count` potters' kilns side by side, `spacing` metres apart and `length` long. */
  | { kind: 'kilns'; count: number; spacing: number; length?: number }
  /** A gate through ramparts of earth, with a watch house of teak over the road. */
  | { kind: 'pratu'; width: number; depth: number; height: number; passage?: number }
  /** A Buddha in the open on a plinth, who sits, stands or walks. */
  | { kind: 'phra'; height: number; posture?: 'seated' | 'standing' | 'walking'; surface?: 'white' | 'worn' | 'brick' | 'laterite' | 'gold'; plinth?: number }
  /**
   * Cologne (cologne.ts). The cathedral as far as it was `built`; a Romanesque church of the Rhineland with towers of [side, eaves, top,
   * number of sides]; a gate or a tower of the wall of 1180; the tower of the town hall; a bridge that hangs from one tower shaped
   * like an A, `at` metres along it; and a house shaped like a crane, whose upper `arm` metres reach out over the quay.
   */
  | { kind: 'dom'; width: number; depth: number; height: number; tower: number; built?: 'choir' | 'crane' | 'nave' | 'whole' }
  | {
      kind: 'romanik'; width: number; depth: number; height: number; choir?: 'apse' | 'trefoil' | 'flat'; transept?: number; crossing?: Turm; corners?: boolean;
      pair?: Turm; at?: 'choir' | 'west'; west?: Turm; decagon?: [across: number, eaves: number, top: number]; stone?: 'tuff' | 'basalt';
    }
  | { kind: 'torburg'; width: number; depth: number; height: number; tower?: number; form?: 'twin' | 'keep' | 'watch'; roofs?: boolean }
  | { kind: 'ratsturm'; side: number; height: number; top: number }
  | { kind: 'schraegseil'; length: number; width: number; deck: number; high: number; at: number; piers?: number[] }
  | { kind: 'kranhaus'; width: number; depth: number; height: number; arm: number }
  /**
   * Delphi (delphi.ts). A treasury: one room behind a porch with two columns or maidens between the ends of its walls, `height` metres to its eaves,
   * or with `prostyle` columns that stand free. `stands` is the share of its walls that a ruin keeps.
   */
  | {
      kind: 'treasury'; width: number; depth: number; height: number; order: 'doric' | 'ionic' | 'aeolic' | 'maidens' | 'plain';
      step?: number; stone?: 'marble' | 'poros'; prostyle?: number; painted?: boolean; stands?: number;
    }
  /** A round building with columns around a round `room`, or around nothing. `standing` columns are left in a ruin, or were put up again. */
  | { kind: 'peripteros'; diameter: number; height: number; columns: number; room: number; step?: number; stone?: 'marble' | 'poros'; standing?: number; ionic?: boolean }
  /** A `gift` that is `crown` high on a tall shaft with a `foot` so wide and so deep. A ruin keeps `stump` metres of the shaft. */
  | {
      kind: 'votive'; height: number; foot: [width: number, depth: number]; shaft: 'column' | 'pillar' | 'acanthus' | 'snakes';
      gift: 'sphinx' | 'rider' | 'chariot' | 'dancers' | 'tripod' | 'bull' | 'figure' | 'gold'; crown: number; stump?: number;
    }
  /** A row of `figures` of bronze, `tall` metres high, on a base, or with `round` along the back of a half circle. The first `horses` of them are horses. */
  | { kind: 'exvoto'; width: number; depth: number; height: number; figures: number; tall: number; round?: boolean; horses?: number }
  /** A stadium on a slope, with `rows` of seats on its `uphill` side (1 is the right of one who looks out of the entrance, -1 the left) and on the other, and the Romans' `arch`. */
  | { kind: 'stadion'; track: [width: number, length: number]; rows: [uphill: number, downhill: number]; height: number; uphill?: 1 | -1; arch?: boolean }
  /** The fountain of Castalia, a paved `court` before a wall with spouts, a front cut into the `rock`, or a round `pool`. */
  | { kind: 'castalia'; width: number; depth: number; height: number; form: 'court' | 'rock' | 'pool' }
  /** The mouth of a cave in a face of rock. */
  | { kind: 'grotto'; width: number; depth: number; height: number }
  /**
   * Tyre (tyre.ts): a Phoenician temple in its court, with `pillars` of gold and emerald, a siege tower on wheels, works for purple dye, a
   * stone coffin on a high foot, a spring held in by eight walls, a burial ground of urns, and a hall with seats on four sides.
   */
  | { kind: 'tyrian'; form: 'temple' | 'engine' | 'dyeworks' | 'tomb' | 'cistern' | 'urnfield' | 'arena'; width: number; depth: number; height: number; pillars?: boolean }
  /**
   * Dubrovnik (dubrovnik.ts): a round tower with a corbelled crown, with a slim one on top where it has a `turret` (rondel), Fort Lovrijenac, a
   * fountain with a dome, or the small one with a cup (`turret`), the Sponza, the Rector's Palace, a small church with a bell-cote for so many `bells`, a `dome` with its top so high
   * or a `porch` so deep, a baroque church with a `transept` so wide, a `dome` or two `towers` with their tops so high, a large house, the halls of the Lazareti, the knight Orlando with a flagstaff (`turret`), a cross, a cruise ship, small boats in rows and a tram.
   */
  | {
      kind: 'ragusan'; form: 'rondel' | 'lovrijenac' | 'fountain' | 'sponza' | 'rector' | 'chapel' | 'church' | 'house' | 'lazaret' | 'orlando' | 'cross' | 'liner' | 'tram' | 'boats';
      width: number; depth: number; height: number; turret?: boolean; bells?: 1 | 3; dome?: number; porch?: number; transept?: number; towers?: number;
    }
  /**
   * Milan (milan.ts). The cathedral with its front to the west: `width` over its transept, `depth` long, the nave's roof at `height` and the
   * Madonna's head at `top`. `built` is how far it had come: the choir, the tower over the crossing with half the nave, the nave with a rough
   * front, the great spire, or all of it with its front.
   */
  | { kind: 'duomo'; width: number; depth: number; height: number; top: number; built?: 'choir' | 'dome' | 'nave' | 'spire' | 'whole' }
  /** The castle: walls up to `height` around a yard and two courts, corner towers up to `high`, those in front round and `round` across where given, and a gate `tower`. As `barracks` its towers are cut down. */
  | { kind: 'castello'; width: number; depth: number; height: number; high?: number; round?: number; tower?: number; barracks?: boolean }
  /** Two covered streets `street` wide that cross under glass, between blocks up to `height`, with a dome up to `top`. */
  | { kind: 'galleria'; width: number; depth: number; height: number; street: number; top: number }
  /** A tower whose floors above the share `neck` of its height stand out on struts. */
  | { kind: 'velasca'; width: number; depth: number; height: number; neck?: number }
  /** A football ground with `rings` of stands. `roof` is the top of the four towers that carry its roof on red girders. */
  | { kind: 'sansiro'; length: number; width: number; height: number; field: [number, number]; rings?: 1 | 2 | 3; roof?: number }
  /** A tower of flats with trees on its balconies. */
  | { kind: 'bosco'; width: number; depth: number; height: number }
  /** San Lorenzo: four round bays around a hall, four corner `towers`, and a dome on a `drum` up to `top`, or a `bare` low roof of eight sides. `court` is the yard in front. */
  | { kind: 'lorenzo'; width: number; depth: number; height: number; drum: number; top: number; towers: number; court?: number; bare?: boolean }
  /**
   * A brick church of Lombardy under one gable, or with a higher `nave`. `atrium` is the depth of the yard before it, `towers` stand at metres right
   * and ahead of its middle, `lantern` is the eight-sided tower over its roof, as a tall `spire` in rings at Chiaravalle, and `tribune` a domed cube as Bramante's.
   */
  | {
      kind: 'lombarda'; width: number; depth: number; height: number; nave?: boolean; plastered?: boolean; front?: 'brick' | 'plaster' | 'stone' | 'striped' | 'marble';
      transept?: number; atrium?: number; towers?: { x: number; y: number; side: number; height: number; tip?: 'flat' | 'cone'; stone?: boolean }[];
      lantern?: { along: number; across: number; top: number; spire?: boolean }; tribune?: { side: number; height: number; top: number };
    }
  /** A hall of the commune over open arches, so many along its side, with an `attic` above it. */
  | { kind: 'broletto'; width: number; depth: number; height: number; arches: number; attic?: boolean }
  /** The Pirelli Tower: a slab whose ends narrow to an edge. */
  | { kind: 'pirellone'; width: number; depth: number; height: number; /** The top of a mast on its roof. */ spire?: number }
  /** Two houses of the customs, `gap` apart, beside the road through a gate. */
  | { kind: 'caselli'; width: number; depth: number; height: number; gap: number }
  /** A row of `count` columns that carry a wall with an arch in the middle. */
  | { kind: 'colonne'; width: number; depth: number; height: number; count: number }
  /**
   * Ravenna (ravenna.ts). A basilica of bare brick with a high nave, or `five` naves, an apse, a hall across the front (`narthex` metres deep) and a yard
   * before it (`atrium`). `tower` stands at metres right and ahead of the middle, round where it has a `diameter`.
   */
  | {
      kind: 'ravennate'; width: number; depth: number; height: number; five?: boolean; narthex?: number; atrium?: number; transept?: number; front?: 'brick' | 'marble' | 'plaster';
      tower?: { x: number; y: number; diameter?: number; side?: number; height: number };
    }
  /** San Vitale: eight sides around eight higher ones, with a hall askew before it between two round towers, one of which carries bells up to `belfry`. */
  | { kind: 'vitale'; width: number; depth: number; height: number; narthex?: number; belfry?: number }
  /** The mausoleum of Theoderic: two storeys of ten sides under one block of stone. */
  | { kind: 'teodorico'; diameter: number; height: number }
  /** A small church in the shape of a cross, its arms `arm` wide, with a square tower over the middle up to `tower`. */
  | { kind: 'sacello'; width: number; depth: number; height: number; arm?: number; tower?: number }
  /** A round bell tower of brick. */
  | { kind: 'cilindro'; diameter: number; height: number }
  /** Roman war galleys `length` metres long, so many side by side with their bows to the front. */
  | { kind: 'liburna'; length: number; count: number; spacing: number }
  /** A cooling tower of concrete, `diameter` metres wide at its foot. */
  | { kind: 'refrigerante'; diameter: number; height: number }
  /**
   * Genoa (genoa.ts). The Lanterna: a square shaft `side` wide up to `lower`, a smaller one on it, each under a terrace, and the lamp's house up to
   * `height`. With `merlons` it is the medieval tower with its open fire.
   */
  | { kind: 'lanterna'; side: number; lower: number; height: number; merlons?: boolean }
  /** San Lorenzo: a nave between aisles, its `front` in stripes with a bell tower on the right up to `tower` and a loggia on the left, and an eight-sided dome over the crossing. */
  | { kind: 'sanlorenzo'; width: number; depth: number; height: number; tower?: number; dome?: { diameter: number; top: number }; front?: boolean }
  /**
   * A church of Genoa under slate, its front with a gable, a round window and a door, in `stripes` of white and black or in grey stone; a nave between
   * aisles, or one room where it is `open`. Its tower, square or with 8 `sides`, stands at metres right and ahead of its middle, with a spire up to `top`.
   */
  | {
      kind: 'ligure'; width: number; depth: number; height: number; stripes?: boolean; open?: boolean; apse?: boolean;
      tower?: { x: number; y: number; side: number; height: number; top: number; sides?: 4 | 8 };
    }
  /** A gate of the walls of 1155: a pointed `way` between two towers with round fronts, `tower` across. */
  | { kind: 'soprana'; width: number; depth: number; height: number; tower: number; way: number }
  /** The Bigo: white arms of steel that spread `reach` metres from one foot, with a round lift. The Biosphere: a ball of glass. The Matitone: a tower of eight sides with a point. */
  | { kind: 'bigo'; height: number; reach: number }
  | { kind: 'bolla'; diameter: number }
  | { kind: 'matitone'; diameter: number; height: number }
  /**
   * Morandi's viaduct over the Polcevera, its front along it: `towers` at metres along it, each with four stays cased in concrete, and the `gap` that fell. Heights
   * count from the ground of the valley. The bridge that took its place, on oval piers `pitch` metres apart.
   */
  | { kind: 'morandi'; length: number; width: number; deck: number; height: number; towers: number[]; gap?: [from: number, to: number] }
  | { kind: 'scafo'; length: number; width: number; deck: number; pitch: number }
  /** A road on posts along a path, in metres east and north of its place. `landmarks.yaml` gives latitudes and longitudes. */
  | { kind: 'flyover'; path: [x: number, y: number][]; width: number; height: number; pitch?: number }
  /** Cranes for containers in a row, their arms out over the water at their front. */
  | { kind: 'gantries'; count: number; spacing: number; height: number }
  /** The stadium of 1989: straight red stands and a square tower at each corner up to `tower`. */
  | { kind: 'ferraris'; width: number; depth: number; height: number; tower: number }
  /**
   * Sailing ships at anchor or laid up, about `depth` metres long, one at each point of the path, which is in metres east and north of the
   * place. They head `heading` degrees from north, each up to `spread` more or less. `bare` ships have lost their upper masts.
   * `single` ones have one mast with one long yard, as many merchant ships had before the 15th century, and `yachts` are white boats of today.
   */
  | { kind: 'fleet'; path: [x: number, y: number][]; depth: number; heading?: number; spread?: number; bare?: boolean; single?: boolean; yachts?: boolean }
  /** A row of `count` painted houses of wood with bays, porches and steep gables, each `step` metres higher than the one before it. */
  | { kind: 'ladies'; count: number; width: number; depth: number; height: number; step?: number }
  /** The Transamerica Pyramid, `side` metres wide at its foot. The Sutro Tower, its three legs `side` metres apart. */
  | { kind: 'transamerica'; side: number; height: number }
  | { kind: 'sutro'; side: number; height: number }
  /** The Cathedral of Saint Mary: curved walls of concrete from a square on a low hall up to a cross. */
  | { kind: 'saddles'; side: number; base: number; height: number }
  /**
   * Aksum (aksum.ts): a stela, carved as a house of so many `storeys` or plain, one `fallen` and broken (`depth` is its length on the ground and
   * `height` how thick it is), a field of `count` rough ones, a mansion around a pavilion `side` metres square, the church of five aisles on
   * its platform, the later churches on the same platform (`zion`, one of them under `thatch`), two tombs under one terrace, a slab over a tomb,
   * the door of a tomb in its court, and a row of `count` thrones.
   */
  | {
      kind: 'aksumite'; form: 'stela' | 'fallen' | 'field' | 'palace' | 'basilica' | 'zion' | 'tombs' | 'slab' | 'door' | 'thrones' | 'rooms'; width: number; depth: number; height: number;
      storeys?: number; count?: number; side?: number; thatch?: boolean; level?: boolean;
    }
  /**
   * Vijayanagara (vijayanagara.ts). A gate tower of a temple, a hall of pillars in one or more `storeys`, and a temple in its court with a
   * wall `height` high, or with none in the open. `stepped` shrines have pyramids of stone and the others towers of brick.
   */
  | { kind: 'gopura'; width: number; depth: number; height: number }
  | { kind: 'mandapa'; width: number; depth: number; height: number; base?: number; closed?: boolean; storeys?: number; /** Washed with lime while it was whole. */ lime?: boolean }
  | { kind: 'koil'; width: number; depth: number; height: number; gates?: KoilGate[]; cloister?: number; parts?: KoilPart[]; stepped?: boolean }
  /** Rows of open shops, `deep` metres deep, along both sides of a street `width` wide. `standing` is the share that a ruin keeps. */
  | { kind: 'salu'; length: number; width: number; deep: number; height: number; standing?: number }
  /** A platform in `tiers` of stone, with a `pavilion` of wood so many metres high on it. `facing` is of green stone on its front. */
  | { kind: 'dibba'; tiers: [width: number, depth: number, height: number][]; pavilion?: number; facing?: boolean }
  /** A palace of wood in `storeys` on a platform of stone `plinth` metres high, with two `wings` so wide around a yard. */
  | { kind: 'aramane'; width: number; depth: number; height: number; plinth: number; storeys?: number; wings?: number }
  /** The Lotus Mahal, and the stables of the elephants with so many `bays`. */
  | { kind: 'kamal'; width: number; height: number }
  | { kind: 'gajashala'; width: number; depth: number; height: number; bays: number }
  /** A bath whose `pool` is that share of its width, square or with eight `sides`, and a watch tower. */
  | { kind: 'snana'; width: number; height: number; sides?: 8; pool?: number; dry?: boolean }
  | { kind: 'kaval'; width: number; height: number; sides?: 4 | 8 }
  /** A shrine like a chariot, once with a `tower` of brick up to that height, and a figure cut from one boulder. */
  | { kind: 'ratha'; width: number; depth: number; height: number; tower?: number }
  | { kind: 'murti'; height: number; of: 'narasimha' | 'ganesha' | 'linga' | 'nandi' }
  /** A tank with steps, `deep` metres deep, which the pipeline digs out. `water` is the share of its depth that is full. */
  | { kind: 'kalyani'; width: number; depth: number; deep: number; water?: number; pavilion?: number; walk?: number; rim?: number }
  /**
   * Meroe (meroe.ts). A steep pyramid of Kush with a flat top, in steps, smooth or of plastered `brick`, and a `chapel` (width, depth, height) before it, or none.
   * `bare` stone shows on one that was rebuilt in our time. A ruin keeps the share `left` of its height. And buildings by their `form`: a temple on a walled
   * platform, a water basin among rooms, an open kiosk, workshops of iron smelters and a field of low grave mounds, `count` of them.
   */
  | { kind: 'kushite'; side: number; height: number; finish?: 'stepped' | 'smooth' | 'brick'; chapel?: [width: number, depth: number, height: number] | null; bare?: boolean; left?: number }
  | { kind: 'meroitic'; form: 'podium' | 'basin' | 'kiosk' | 'furnaces' | 'tumuli'; width: number; depth: number; height: number; count?: number }
  /**
   * Pergamon (pergamon.ts): the Great Altar, whose stair climbs its front between two wings, and the Red Hall of brick with its porch. The
   * altar's `floor` is the core of its podium, and `early` the hall as a church.
   */
  | { kind: 'pergamene'; form: 'altar' | 'redhall'; width: number; depth: number; height: number }
  /**
   * Olympia (olympia.ts), by `form`: the altar of ash; a track for runners or horses between banks of earth, `bank` metres deep, on the sides
   * named in `banks` (r, l, b and f), with the judges' `seat`, the horses' `gates` and turning `posts`; the tunnel to the stadium; the council house
   * with its `porch`; the guest house, later with a `pool` in its court; the fountain house; the temple of Zeus without the roof over its statue,
   * of which `height` is the statue's; the Victory on her pillar; the pillar of Oenomaus; a house with a round end; and the crowd's tents, each
   * with its place and height in metres from the landmark's, its size, its turn, and its kind (0 a tent, 1 a booth, 2 a shelter of boughs).
   */
  | {
      kind: 'olympian'; form: 'ashaltar' | 'track' | 'tunnel' | 'council' | 'guesthouse' | 'nymphaeum' | 'zeus' | 'victory' | 'oenomaus' | 'apsidal' | 'camp' | 'fallen' | 'drums';
      width: number; depth: number; height: number; bank?: number; banks?: string; seat?: boolean; gates?: boolean; posts?: boolean; porch?: boolean; pool?: boolean; side?: number; standing?: number;
      tents?: [x: number, y: number, z: number, size: number, turn: number, kind: number][];
    }
  /**
   * Sparta (sparta.ts), by `form`: the throne of Apollo at Amyclae around the god, who is `statue` metres high with his base (`early` without the
   * throne); a round altar of steps; a terrace with a ramp and a `shrine` so high on it, for Menelaus and Helen; and the round building of the acropolis.
   */
  | { kind: 'lakonian'; form: 'throne' | 'altar' | 'heroon' | 'round'; width: number; depth: number; height: number; statue?: number; shrine?: number }
  /**
   * Jericho (jericho.ts), by `form`: the Neolithic tower, `width` across its foot and `depth` across its top; `rooms` of the same town without
   * their roofs; Herod's sunken `garden`; the hall of the `bath` of Khirbat al-Mafjar, and the `cover` of 2021 over its mosaic; a sugar `mill` on
   * steps in a slope, whose water comes from the back; and a monastery on a `cliff`, `height` metres high with the wall under it as deep again.
   */
  | { kind: 'ariha'; form: 'tower' | 'rooms' | 'garden' | 'bath' | 'cover' | 'mill' | 'cliff'; width: number; depth: number; height: number }
  /**
   * Shanghai (shanghai.ts). The Oriental Pearl Tower, `diameter` across its largest ball; the Jin Mao Tower and the World Financial Center, `width` across the
   * side of their square foot; the Shanghai Tower, `diameter` across its rounded triangle; and the China Pavilion, `width` across its roof.
   */
  | { kind: 'pearl'; diameter: number; height: number }
  | { kind: 'jinmao'; width: number; depth: number; height: number }
  | { kind: 'aperture'; width: number; depth: number; height: number }
  | { kind: 'helix'; diameter: number; height: number }
  | { kind: 'dougong'; width: number; depth: number; height: number }
  /**
   * Seville (seville.ts). The Giralda, a square minaret with `orbs` on top until 1356, then a `cross`, and since 1568 a `belfry`.
   * The Golden Tower with its twelve sides, and with `lantern` its round top. The cathedral, half built with `works`. The Plaza de
   * España, half an oval with a tower at each end up to `towers`, whose place is the middle of its open side. The timber parasols
   * of the Plaza de la Encarnación.
   */
  | { kind: 'giralda'; side: number; height: number; crown: 'orbs' | 'cross' | 'belfry' }
  | { kind: 'torreoro'; diameter: number; height: number; lantern?: boolean }
  | { kind: 'hispalense'; width: number; depth: number; height: number; works?: boolean }
  | { kind: 'hemiciclo'; width: number; reach: number; depth: number; height: number; towers: number }
  | { kind: 'setas'; width: number; depth: number; height: number }
  /** The Canton Tower: straight tubes between two ovals turned against each other, `width` by `depth` at the foot, up to `height`, and a mast up to `top`. */
  | { kind: 'canton'; width: number; depth: number; height: number; top: number }
  /** The Sun Yat-sen Memorial Hall of Guangzhou, a hall of eight sides under blue tiles with four porches. */
  | { kind: 'zhongshan'; width: number; height: number }
  /** Barcelona (barcelona.ts). The Sagrada Família in the steps in which it grew, each with what came before it, up to `height`. */
  | { kind: 'sagrada'; width: number; depth: number; height: number; built: 'crypt' | 'apse' | 'nativity' | 'passion' | 'nave' | 'evangelists' | 'mary' | 'whole' }
  /**
   * A church of Catalan Gothic with `bays` between its buttresses. Its aisles reach the share `aisles` of the height of the nave, and with 1 it is one broad room.
   * `bells` are towers with eight sides, at metres right and ahead of its middle. `spire` is the top of the openwork spire behind the front of the cathedral.
   */
  | {
      kind: 'catalana'; width: number; depth: number; height: number; aisles?: number; bays?: number; bells?: { x: number; y: number; side: number; height: number }[];
      spire?: number; front?: 'plain' | 'rose' | 'gothic';
    }
  /** Gaudí's Casa Milà, drawn from its outline, Casa Batlló, and the hall of columns and the gatehouses of the Park Güell. */
  | { kind: 'gaudi'; form: 'mila' | 'batllo' | 'hall' | 'lodge'; width: number; depth: number; height: number }
  /** Calatrava's white tower on Montjuïc, Foster's guyed tower on Collserola, and the hotel like a sail. */
  | { kind: 'calatrava'; width: number; depth: number; height: number }
  | { kind: 'collserola'; width: number; depth: number; height: number }
  | { kind: 'vela'; width: number; depth: number; height: number }
  /** The Porta Nigra (trier.ts): the bare gate, Saint Simeon's church in it, or the gate with the church's apse. `fresh` is its stone before it went dark. */
  | { kind: 'nigra'; width: number; depth: number; height: number; form?: 'gate' | 'church' | 'apse'; fresh?: boolean }
  /** Trier Cathedral, by how far it had come. */
  | { kind: 'trierdom'; width: number; depth: number; height: number; built?: 'twin' | 'quadrat' | 'west' | 'choir' | 'gothic' | 'baroque' | 'today' }
  /** The Church of Our Lady in Trier, its middle tower up to `tower`. */
  | { kind: 'liebfrauen'; width: number; depth: number; height: number; tower: number }
  /** Constantine's audience hall in Trier: the hall, the archbishop's castle in its walls, or a wing of the elector's palace. `plastered` as the Romans had it. */
  | { kind: 'aula'; width: number; depth: number; height: number; form?: 'hall' | 'castle' | 'palace'; plastered?: boolean }
  /** The hot room of Trier's Imperial Baths, its middle `ahead` metres before the landmark's place, with a `court` behind it. */
  | { kind: 'caldarium'; width: number; depth: number; height: number; ahead?: number; court?: [width: number, depth: number]; form?: 'barracks' | 'castle' | 'ruin' }
  /** A crane in a round stone tower, its roof up to `top`. */
  | { kind: 'krahnen'; diameter: number; height: number; top: number; arms: 1 | 2 }
  /**
   * Hong Kong (hongkong.ts). The Bank of China Tower, `roof` metres high below its masts; the Hongkong Bank of 1985; a hill that was cut away later, with a
   * boulder of `stone` metres on its top or none; a junk, whose sails are down when `furled`, or `count` of them over a circle `spread` metres wide; and
   * `across` by `along` salt pans.
   */
  | { kind: 'prisms'; width: number; depth: number; roof: number; height: number }
  | { kind: 'hangers'; width: number; depth: number; height: number }
  | { kind: 'gull'; width: number; depth: number; height: number }
  | { kind: 'knoll'; width: number; depth: number; height: number; stone?: number }
  | { kind: 'junk'; length: number; height: number; masts?: 1 | 2 | 3; furled?: boolean; count?: number; spread?: number }
  | { kind: 'pans'; width: number; depth: number; across: number; along: number }
  /**
   * York (york.ts). `minster`: a church on a cross with a square east end, whose `choir` may be lower than its nave, a square tower or a `spire`
   * over the `crossing`, west `towers` that high or none, and a `chapter` house north of it. `burned` is the part without a roof. `motte`: a mound
   * as wide as its foot with a `keep` that is `tall`, of timber, whole of stone on four lobes, its empty shell, or that with a deck. `bar`: a gate
   * with hanging `turrets`, a `barbican` that reaches so far out and a house of timber at the `back`. `multangular`: a tower of ten sides, of whose
   * height the uppermost metres were `raised` in the Middle Ages.
   */
  | {
      kind: 'eboracan'; form: 'minster'; width: number; depth: number; height: number; transept: number; crossing: number; towers?: number; spire?: number; chapter?: boolean; choir?: number;
      burned?: 'nave' | 'choir' | 'transept';
    }
  | { kind: 'eboracan'; form: 'motte'; width: number; height: number; keep?: 'timber' | 'stone' | 'shell' | 'deck'; tall?: number }
  | { kind: 'eboracan'; form: 'bar'; width: number; depth: number; height: number; barbican?: number; turrets?: boolean; back?: boolean }
  | { kind: 'eboracan'; form: 'multangular'; width: number; height: number; raised?: number }
  /**
   * Volubilis (volubilis.ts): the basilica with its long front of eight arches, the arch of Caracalla, the Capitol on its stair, the arcades along the
   * main street, a town gate between round towers, an olive press built again, rooms around a `yard`, and the burial mound. In a ruin `standing` is the share of the
   * columns or piers that stand. Above a half the front, the arch or the gate stands too, as restored.
   */
  | {
      kind: 'volubilitan'; form: 'basilica' | 'arch' | 'capitol' | 'arcade' | 'gate' | 'press' | 'yard' | 'mound'; width: number; depth: number; height: number;
      standing?: number; /** Of the Capitol's podium. */ base?: number; openings?: 1 | 2 | 3; /** How much the ground rises along an arcade, from left to right as one looks out of it. */ slope?: number;
      /** Whether the pipeline levels the ground under it. */ level?: boolean;
    }
  /**
   * El Tajín (tajin.ts). By its `form`: a `pyramid` or platform in `tiers`, the lowest `rows` of them, or all, with niches so many metres apart, a `stair` that wide on its
   * front, or on its back too with two `flights`, `divided` by a balustrade or by `blocks` of niches one over the other. On its `summit`, `back` metres behind the middle, stand a `temple`
   * (width, depth, height) or several `temples` side by side, a `hall` of rooms under concrete in `storeys` behind `piers` or round `columns`, or `battlements` that high. `stones` stand in a
   * row before it. What was `kept` shows its tiers under the forest too. A `court` for the ball game has an `alley` along its depth, upright or `sloped` walls, and carved `panels`. The
   * `fret` is a wall of niches on the plan of a stepped fret. A market has `count` stalls. The pole of the `volador` stands in a ring `width` wide.
   */
  | {
      kind: 'tajin'; form: 'pyramid' | 'court' | 'fret' | 'stalls' | 'volador'; width: number; depth: number; height: number; tiers?: number; summit?: [width: number, depth: number];
      niches?: number; rows?: number; stair?: number; flights?: 1 | 2; divided?: boolean; blocks?: number; back?: number; temple?: [width: number, depth: number, height: number]; temples?: number;
      hall?: [width: number, depth: number, height: number]; piers?: number; storeys?: 1 | 2; columns?: 1; battlements?: number; stones?: number; kept?: boolean; lift?: number;
      alley?: number; sloped?: boolean; panels?: number; count?: number; colour?: 'red' | 'blue' | 'white' | 'fret';
    }
  /**
   * A college, a hall, a chapel or a church of Oxford (oxford.ts), on its outline of today, or on a plan `width` by `depth` with `courts` in it. One
   * that reaches past the right side leaves it open there.
   * `height` is where its walls end. `buttresses` are so many metres apart. Without a pitched `roof` it is flat behind the `edge` of its walls.
   */
  | {
      kind: 'quad'; height: number; width?: number; depth?: number; courts?: [x: number, y: number, width: number, depth: number][]; storey?: number;
      stone?: 'gold' | 'grey' | 'white' | 'rubble' | 'brick' | 'keble' | 'plaster' | 'timber' | 'concrete';
      windows?: 'small' | 'sash' | 'tracery' | 'wide' | 'none'; edge?: 'battlements' | 'balustrade'; buttresses?: number; roof?: 'lead' | 'flat' | 'glass' | Pitched;
      /** How wide the way through the middle of a gate is, on a plan. */
      gate?: number;
      /**
       * In metres east and north of its place on an outline, or to the right and to the front on a plan. Its walls end at `height`, and its
       * tip at `top`. `from` is where it begins, on a roof, `turn` its own turn, and `plain` one with windows at the top alone.
       */
      towers?: {
        at: [x: number, y: number]; side: number; height: number; top?: number; tip?: 'spire' | 'ogee' | 'pyramid' | 'cupola' | 'rotunda' | 'octagon' | 'saddle';
        pinnacles?: number; sides?: number; turn?: number; from?: number; plain?: boolean; stone?: 'gold' | 'grey' | 'white' | 'rubble' | 'brick';
      }[];
    }
  /** The Radcliffe Camera, a round library under a dome. */
  | { kind: 'camera'; diameter: number; height: number }
  /**
   * Abydos in Egypt (abydos.ts). By its `form`: the tomb of a `royal` person under a low mound with two `stelae` and `graves` small ones in rows around it, laid open with `rooms` across and
   * along, or a hollow between banks of `sherds`; the walled enclosure of a king (`fort`) with walls `thick` metres deep, a lower `outer` one and a `chapel`, of which a ruin keeps the share `left`; `count` graves of
   * `boats`; the hall of the `osireion`, `sunk` that many metres into the ground at the end of a passage `reach` long; a `brewery` of `count` sheds; a field of `count` small `chapels`; and a monastery (`deir`)
   * with `rooms` domes across and along.
   */
  | {
      kind: 'abydene'; form: 'royal' | 'fort' | 'boats' | 'osireion' | 'brewery' | 'chapels' | 'deir'; width: number; depth: number; height: number;
      rooms?: [across: number, along: number]; graves?: number; sherds?: boolean; stelae?: boolean; thick?: number; outer?: boolean; chapel?: boolean; left?: number;
      sunk?: number; reach?: number; count?: number;
      /** Heights of the ground under a field of chapels, in rows from its back to its front. The pipeline adds them. */
      relief?: number[][];
      /** Whether the pipeline levels the ground under it. */
      level?: boolean;
    }
  /**
   * Marseille (marseille.ts): the church of the Garde, `height` to the top of its statue; the cathedral; the transporter bridge, `depth` its beam's length and
   * `width` the way between its legs, of which a ruin has the southern pylon alone; the Unité d'habitation; the Mucem; the Villa Méditerranée; the mirror roof by the harbour; and
   * Palais Longchamp, `width` from the end of one colonnade to that of the other.
   */
  | { kind: 'marseillais'; form: 'garde' | 'major' | 'transporter' | 'unite' | 'mucem' | 'villa' | 'ombriere' | 'longchamp'; width: number; depth: number; height: number }
  | {
      kind: 'outline'; height: number; storey?: number;
      wall?: 'brick' | 'plaster' | 'travertine' | 'marble' | 'glass' | 'concrete' | 'tezontle' | 'pietraforte' | 'rose';
      roof?: 'tiles' | 'flat' | 'lead' | 'paving' | 'grass' | 'earth' | Pitched;
      /** Small domes all over the roof, this many metres apart. */
      vaults?: number;
      /** The height of the arcades along its foot. */
      arcades?: number;
      minarets?: Minaret[];
      domes?: (Dome & { at: [number, number] })[];
      /** Bell towers, or with `flat` plain square blocks in the outline's own wall under a flat roof, as in a skyscraper. */
      towers?: { at: [number, number]; side: number; height: number; flat?: boolean }[];
    };

/** A tower of a Romanesque church of Cologne: 4 sides if the last is not given. */
export type Turm = [side: number, eaves: number, top: number, sides?: number];

/** The names of roof colours (ROOF_COLOURS in roofs.ts). */
export type RoofColour = 'tiles' | 'slate' | 'lead' | 'copper' | 'iron' | 'green' | 'red';
/**
 * A pitched roof over a facade or an outline (roofs.ts): hipped or with gables, `pitch` degrees steep (45 if not given), at most
 * `rise` metres high, with a flat top where a wing is too wide for that. Its colour is a name of ROOF_COLOURS or "#rrggbb";
 * without one it is the kind's usual roof. Gables can rise in steps, and the slopes can have dormers.
 */
export interface Pitched {
  kind: 'hipped' | 'gable';
  pitch?: number;
  rise?: number;
  colour?: RoofColour | `#${string}`;
  gables?: 'stepped';
  dormers?: boolean;
}

export interface Phase {
  /** Astronomical years: it shows from the first until before the second. */
  from: number;
  to: number;
  look: Look;
  shape?: Shape;
  /** Where it shows only in every so many years from the first on, as a camp at games that were held every fourth year. */
  every?: number;
}

export interface Landmark {
  id: string;
  name: string;
  /** What it was called before a year. */
  earlier?: { name: string; until: number };
  at: [x: number, y: number, z: number];
  lat: number;
  lon: number;
  /** The compass direction of its front. */
  turn: number;
  /** 1 for the best known, whose names show first. */
  rank: number;
  /** Metres from the ground to its name. */
  top: number;
  shape: Shape;
  phases: Phase[];
  /** Its outline today: areas of rings around its place, in metres. */
  outline?: [number, number][][][];
  built: string;
  text: string;
  sources: string[];
  /** How sure its place and its shape are. */
  evidence: 'standing' | 'excavated' | 'inferred';
}

export interface Line {
  kind: 'wall' | 'bridge' | 'aqueduct';
  name: string;
  from: number;
  to: number;
  width: number;
  height: number;
  /** `causeway` is a causeway or a dike in a lake: stone sides and an earth top. `bank` is a grassed bank of earth with sloping sides, and `loess` a bare one.
   * `rampart` is a rampart of bastions: a brick face with a parapet on the ditch's side, a flat grass top and a grass slope behind. */
  surface: 'brick' | 'tuff' | 'travertine' | 'concrete' | 'banded' | 'wood' | 'earth' | 'greybrick' | 'red' | 'causeway' | 'sandstone' | 'quartzite' | 'bank' | 'plaster' | 'mound' | 'turf' | 'loess' | 'rampart' | 'laterite';
  /** The side of a bank its ditch lies on, going along the points (1 for the right), and the ditch's width. */
  ditch?: [side: 1 | -1, width: number];
  span?: number;
  towers?: number;
  /** Its towers where they are not small ones: how far they stand out, how wide they are, and how far they rise over the wall. */
  tower?: [deep: number, wide: number, rise: number];
  /** The side the towers stand out on, and the merlons stand on, going along the points: 1 for the right. */
  towerSide?: 1 | -1;
  /** Metres between the merlons along the outer edge of a wall's top. */
  merlons?: number;
  /** The top of a bridge in the grey of a road instead of pale paving. */
  deck?: 'road';
  /** Whether its sides meet at each bend and its ends are closed. Without it a thick wall has a gap at the outer side of every bend. */
  joined?: boolean;
  /** x, y, and the heights of its foot and its top above the sea. */
  points: [number, number, number, number][];
}

/** Streets and roads, and channels and brooks too narrow for the map's water, as strips on the ground. */
export interface Way {
  from: number;
  to: number;
  width: number;
  surface: 'stone' | 'earth' | 'asphalt' | 'rail' | 'water' | 'grass' | 'stream';
  points: [number, number][];
}

export interface Stage {
  year: number;
  title: string;
  text: string;
  view: { at: [lat: number, lon: number]; height: number; tilt: number; heading: number };
  sources: string[];
}

export interface Population {
  year: number;
  low: number;
  high: number;
  kind: 'estimate' | 'count';
  source?: string;
  note?: string;
}

export interface Quarter {
  name: string;
  lat: number;
  lon: number;
  z: number;
  kind: 'hill' | 'quarter' | 'water';
  from: number;
  to: number;
}

export interface TileEntry {
  path: string;
  x: number;
  y: number;
  buildings: number;
  /** The years its first building came and its last one went. */
  from: number;
  to: number;
  /** Metres above the sea: its lowest ground and its highest roof. */
  low: number;
  high: number;
}

/** The ground until a year. A city that has several of them lists them in the order of their years. */
export interface GroundBefore {
  until: number;
  /** The whole ground. Without it the change lies in the finer middle alone. */
  path?: string;
  /** The finer middle, where the change reaches into it. */
  inner?: string;
  /** A small piece of the finer middle that differs from today's, with the column and row of its north-west cell, in place of `inner`. */
  patch?: { path: string; at: [column: number, row: number] };
}

export interface CityIndex {
  id: string;
  name: string;
  /** What it was called over time, each name until a year. The last one is today's. */
  names?: { name: string; until: number }[];
  lat: number;
  lon: number;
  /** Half the side of the ground, and of the finer ground in the middle, in metres. */
  half: number;
  inner: number;
  /** The middle of the finer ground, where it is not the city's own: metres east and north. */
  inner_at?: [x: number, y: number];
  first_year: number;
  ground: string;
  inner_ground: string;
  /** The heights of the whole ground before a year in which people changed the land itself, such as by cutting a canal through it. */
  ground_before?: GroundBefore | GroundBefore[];
  cover: string;
  land: string;
  /** The same pictures with half the cells each way, for phones. Releases before 2026-12-18 have none. */
  cover_half?: string;
  land_half?: string;
  /** The fields of each age, for a city whose ground places its fields by them (atlas/derivations/city/fields.py), and its copy at half size. */
  fields?: string;
  fields_half?: string;
  /** Heights are stored in steps of this many metres above `low`. */
  step: number;
  low: number;
  /** The height that the ground lies near, where the city lies high above the sea. */
  base?: number;
  /** Heights in the tiles of houses count from this many metres above the sea, where 16 bits of decimetres would not reach. */
  datum?: number;
  tile: number;
  tiles: TileEntry[];
  landmarks: Landmark[];
  lines: Line[];
  ways: Way[];
  stages: Stage[];
  population: Population[];
  quarters: Quarter[];
  /** The lake in Nero's garden, and the park around it: the middle and the half sides of an oval. */
  lake?: { at: [number, number]; size: [number, number]; from: number; to: number };
  park?: CityIndex['lake'];
  /** The first year and the step of the codes in `cover` for the older houses, where they are not the usual ones. */
  old_years?: [first: number, step: number];
  /** True where the water is the sea, which lies level, and not a river. */
  sea?: boolean;
  /** The height of the river where the tide reaches it. Land below its old banks is drawn at it while it is water. */
  tide?: number;
  /** Ground lower than this lies at the tide's height while it is water, 10 m if not given. */
  tide_below?: number;
  /** Where the water is the sea: ground higher than this lies at its own height while it is water, as a loch does. */
  sea_below?: number;
  /** True where the atlas's landscape has sea on low ground that is land, so the city's own ground shows there from high up too. */
  lowland?: boolean;
  /** Where the water was before a year, as far as it differs from today's: a channel of a picture like `land`. */
  shores?: { until: number; path: string; channel: 0 | 1 | 2; half?: string }[];
  /** Small buildings that are drawn like landmarks but have no name on the map: today's lesser mosques. */
  minor?: Pick<Landmark, 'at' | 'turn' | 'shape' | 'phases'>[];
  method: string;
  uncertainty: string;
  attribution: string;
  sources: { name: string; licence: string; url: string }[];
}

export const shownIn = (year: number, { from, to, every = 1 }: { from: number; to: number; every?: number }): boolean => year >= from && year < to && (year - from) % every === 0;

/** What the city is called in a year. */
export const cityNameIn = ({ name, names }: Pick<CityIndex, 'name' | 'names'>, year: number): string => names?.find(({ until }) => year < until)?.name ?? name;

/** What a landmark is called in a year. */
export const nameIn = ({ name, earlier }: Pick<Landmark, 'name' | 'earlier'>, year: number): string => (earlier && year < earlier.until ? earlier.name : name);

/** The phase of a landmark in a year, or null when nothing of it shows. */
export const phaseAt = (landmark: Landmark, year: number): Phase | null => landmark.phases.find((phase) => shownIn(year, phase)) ?? null;

/** The stage that a year belongs to, or -1 before the first. */
export function stageAt(stages: readonly Stage[], year: number): number {
  let at = -1;
  while (at + 1 < stages.length && stages[at + 1]!.year <= year) at++;
  return at;
}

/** The range of the number of inhabitants in a year, on a straight line between the years that have one. */
export function populationAt(list: readonly Population[], year: number): { low: number; high: number; given: Population | null } | null {
  const next = list.findIndex((entry) => entry.year >= year);
  if (next === 0 && list[0]!.year !== year) return null;
  if (next < 0) {
    const last = list.at(-1);
    return last ? { low: last.low, high: last.high, given: last } : null;
  }
  const to = list[next]!;
  if (to.year === year) return { low: to.low, high: to.high, given: to };
  const from = list[next - 1]!;
  const part = (year - from.year) / (to.year - from.year);
  // Numbers that grow tenfold are better joined by factors than by differences.
  const mix = (a: number, b: number) => a * (b / a) ** part;
  return { low: mix(from.low, to.low), high: mix(from.high, to.high), given: null };
}
