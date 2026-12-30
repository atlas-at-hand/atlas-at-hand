// The cities the atlas shows close up, as they looked at each date.

interface CityPlace {
  id: string;
  lat: number;
  lon: number;
  /** The camera can go down to the ground this far from the middle, in metres. */
  reach: number;
  /** Where the map flies to for the whole city: what it looks at, and from how far, how steep and which way. */
  home: { lat: number; lon: number; height: number; tilt: number; heading: number };
}

export const CITIES = [
  {
    id: 'rome', lat: 41.8925, lon: 12.4853, reach: 13_000,
    home: { lat: 41.8925, lon: 12.4853, height: 3_200, tilt: 58, heading: -35 },
  },
  {
    // From over the Sea of Marmara's end, with the old city before it and the Golden Horn behind.
    id: 'constantinople', lat: 41.013, lon: 28.955, reach: 13_000,
    home: { lat: 41.0125, lon: 28.9665, height: 4_200, tilt: 60, heading: -48 },
  },
  {
    // Up the Seine from the west, with the Louvre in front and the islands behind.
    id: 'paris', lat: 48.853, lon: 2.349, reach: 13_000,
    home: { lat: 48.8575, lon: 2.342, height: 3_400, tilt: 59, heading: 105 },
  },
  {
    // From over the Hill of the Muses, with the Acropolis in front and Lycabettus behind.
    id: 'athens', lat: 37.9715, lon: 23.726, reach: 13_000,
    home: { lat: 37.9732, lon: 23.7275, height: 2_700, tilt: 60, heading: 42 },
  },
  {
    // Down the Thames from Westminster to the City.
    id: 'london', lat: 51.5085, lon: -0.105, reach: 13_000,
    home: { lat: 51.5095, lon: -0.103, height: 4_200, tilt: 60, heading: 62 },
  },
  {
    // From over the river, with the Citadel on its hill behind the old city.
    id: 'cairo', lat: 30.034, lon: 31.243, reach: 13_500,
    home: { lat: 30.041, lon: 31.255, height: 3_600, tilt: 59, heading: 125 },
  },
  {
    // Down the Tigris from the north, with the old city on the left bank and al-Karkh on the right.
    id: 'baghdad', lat: 33.34, lon: 44.39, reach: 13_000,
    home: { lat: 33.352, lon: 44.384, height: 4_200, tilt: 59, heading: 160 },
  },
  {
    // From the south along the old axis, with Tiananmen and the Forbidden City in front and the lakes beside them.
    id: 'beijing', lat: 39.912, lon: 116.38, reach: 13_500,
    home: { lat: 39.914, lon: 116.3915, height: 4_400, tilt: 58, heading: 0 },
  },
  {
    // From the southwest, with the Zócalo and the Templo Mayor in front and the hills of Guadalupe behind.
    id: 'mexico_city', lat: 19.433, lon: -99.133, reach: 13_000,
    home: { lat: 19.4245, lon: -99.1435, height: 3_800, tilt: 60, heading: 35 },
  },
  {
    // From over Purana Qila, up the river to Shahjahanabad, with New Delhi on the left.
    id: 'delhi', lat: 28.61, lon: 77.22, reach: 13_500,
    home: { lat: 28.6, lon: 77.252, height: 5_200, tilt: 60, heading: -28 },
  },
  {
    // From over the river south of the Kremlin, with Red Square and St Basil's to the right.
    id: 'moscow', lat: 55.7505, lon: 37.6175, reach: 13_000,
    home: { lat: 55.7455, lon: 37.6150, height: 3_200, tilt: 60, heading: 20 },
  },
  {
    // From the south along the line of Zhuque Street, with the Ming walls and the Bell Tower in front.
    id: 'xian', lat: 34.275, lon: 108.93, reach: 13_000,
    home: { lat: 34.226, lon: 108.9423, height: 4_200, tilt: 58, heading: 0 },
  },
  {
    // From the south over the walled city, with the Umayyad Mosque in front and Mount Qasioun behind.
    id: 'damascus', lat: 33.511, lon: 36.305, reach: 13_000,
    home: { lat: 33.5095, lon: 36.306, height: 3_600, tilt: 59, heading: 15 },
  },
  {
    // From the south-west over Gur-e Amir and the Registan, with Bibi-Khanym and the plateau of Afrasiab behind.
    id: 'samarkand', lat: 39.662, lon: 66.976, reach: 13_000,
    home: { lat: 39.636, lon: 66.958, height: 3_600, tilt: 59, heading: 30 },
  },
  {
    // From the south-west over the Ring, with St Stephen's in front and the Danube behind.
    id: 'vienna', lat: 48.2085, lon: 16.3735, reach: 13_000,
    home: { lat: 48.2085, lon: 16.3735, height: 3_800, tilt: 59, heading: 40 },
  },
  {
    // From over the bay, with the old town of Nihonbashi in front and the castle's moats behind.
    id: 'tokyo', lat: 35.685, lon: 139.76, reach: 13_000,
    home: { lat: 35.6745, lon: 139.773, height: 4_200, tilt: 59, heading: -35 },
  },
  {
    // From the south over the station, up the old city towards the palace, with the eastern hills on the right.
    id: 'kyoto', lat: 35.0, lon: 135.75, reach: 13_000,
    home: { lat: 34.998, lon: 135.762, height: 4_400, tilt: 58, heading: 0 },
  },
  {
    // From over the Si-o-se-pol, up the Chahar Bagh to the square and the Friday Mosque beyond it.
    id: 'isfahan', lat: 32.655, lon: 51.676, reach: 13_500,
    home: { lat: 32.638, lon: 51.664, height: 4_200, tilt: 60, heading: 20 },
  },
  {
    // From the south-east down the valley, with the Plaza de Armas and Coricancha in front and Sacsayhuamán on the hill behind.
    id: 'cusco', lat: -13.5167, lon: -71.9787, reach: 13_000,
    home: { lat: -13.5265, lon: -71.9695, height: 3_000, tilt: 60, heading: -40 },
  },
  {
    // From the south over the river's valley, with the Qarawiyyin and the Andalusian bank in front and the Marinid tombs on the hill behind.
    id: 'fez', lat: 34.06, lon: -4.985, reach: 13_000,
    home: { lat: 34.0545, lon: -4.9745, height: 3_600, tilt: 58, heading: 345 },
  },
  {
    // From over Namsan's south side, with Namsan Tower in front and the old city, the palaces and Bugaksan behind.
    id: 'seoul', lat: 37.569, lon: 127.006, reach: 13_000,
    home: { lat: 37.562, lon: 126.986, height: 4_600, tilt: 58, heading: -8 },
  },
  {
    // From over the Neva west of the Spit, with the Admiralty and the Winter Palace on the right and the fortress on the left.
    id: 'st_petersburg', lat: 59.9375, lon: 30.31, reach: 13_000,
    home: { lat: 59.9395, lon: 30.2945, height: 3_600, tilt: 59, heading: 75 },
  },
  {
    // From over the Tagus, up the Baixa to the Rossio, with the castle hill on the right and the Bairro Alto on the left.
    id: 'lisbon', lat: 38.712, lon: -9.14, reach: 13_000,
    home: { lat: 38.7105, lon: -9.1385, height: 4_000, tilt: 60, heading: 5 },
  },
  {
    // From over the IJ, south over the station and the Damrak to the Dam, with the ring of canals around it.
    id: 'amsterdam', lat: 52.3731, lon: 4.8926, reach: 13_000,
    home: { lat: 52.3925, lon: 4.9035, height: 3_800, tilt: 59, heading: 200 },
  },
  {
    // From over Riddarfjärden in the west, with the City Hall on the left, the old town in front and Södermalm on the right.
    id: 'stockholm', lat: 59.3265, lon: 18.055, reach: 13_000,
    home: { lat: 59.3245, lon: 18.0570, height: 3_400, tilt: 59, heading: 80 },
  },
  {
    // From over the Red River in the south-east, with Hoàn Kiếm Lake and the old quarter in front, the citadel behind them and West Lake beyond.
    id: 'hanoi', lat: 21.035, lon: 105.847, reach: 13_000,
    home: { lat: 21.017, lon: 105.866, height: 4_200, tilt: 58, heading: -40 },
  },
  {
    // From over the south bank, with Trường Tiền bridge on the right, the flag tower and the palace behind it across the river.
    id: 'hue', lat: 16.464, lon: 107.587, reach: 13_000,
    home: { lat: 16.4655, lon: 107.5815, height: 2_600, tilt: 58, heading: -37 },
  },
  {
    // From over the south-west of the walled city, across the moat to the palace, with Mandalay Hill behind.
    id: 'mandalay', lat: 21.955, lon: 96.055, reach: 13_000,
    home: { lat: 21.9925, lon: 96.095, height: 3_000, tilt: 57, heading: 20 },
  },
  {
    // From over the Shwesandaw, across the Ananda and the Thatbyinnyu to the walls and the bend of the river.
    id: 'bagan', lat: 21.165, lon: 94.87, reach: 13_000,
    home: { lat: 21.1685, lon: 94.8655, height: 1_700, tilt: 62, heading: -30 },
  },
  {
    // From the north over the Ishtar Gate, along the Processional Way to the temple tower and Esagila, with the river on the right.
    id: 'babylon', lat: 32.54, lon: 44.424, reach: 13_000,
    home: { lat: 32.5405, lon: 44.4218, height: 1_900, tilt: 58, heading: 165 },
  },
  {
    // From the north over the Malwiya and the Great Mosque to the golden dome in the town and the barrage on the Tigris. The middle lies between them and
    // al-Mutawakkil's northern city, which is why the square ends before al-Ja'fari in the north and Balkuwara in the south.
    id: 'samarra', lat: 34.264, lon: 43.855, reach: 13_000,
    home: { lat: 34.2035, lon: 43.877, height: 2_000, tilt: 60, heading: 200 },
  },
  {
    // From over the south-west, with the citadel mound and its stupa in front and the lower town behind.
    id: 'mohenjo_daro', lat: 27.329, lon: 68.138, reach: 13_000,
    home: { lat: 27.3255, lon: 68.1345, height: 900, tilt: 57, heading: 50 },
  },
  {
    // From over the south of the avenue, up it to the Pyramid of the Moon before Cerro Gordo, with the Ciudadela and the Pyramid of the Sun on the right.
    id: 'teotihuacan', lat: 19.688, lon: -98.848, reach: 13_000,
    home: { lat: 19.6885, lon: -98.8465, height: 2_300, tilt: 60, heading: 15 },
  },
  {
    // From over the south-east of the ruins, with the Great Plaza between Temples I and II in the middle and Temple IV behind.
    id: 'tikal', lat: 17.222, lon: -89.623, reach: 13_000,
    home: { lat: 17.2215, lon: -89.6245, height: 1_500, tilt: 60, heading: -60 },
  },
  {
    // From the south-west over the old coast, across the forum and the theatres to the amphitheatre, with Vesuvius behind on the left.
    id: 'pompeii', lat: 40.765, lon: 14.48, reach: 13_000,
    home: { lat: 40.7497, lon: 14.4868, height: 1_700, tilt: 62, heading: 335 },
  },
  {
    // From over the valley below the old market, across the Campo to the cathedral on its hill.
    id: 'siena', lat: 43.318, lon: 11.331, reach: 13_000,
    home: { lat: 43.3182, lon: 11.3305, height: 1_500, tilt: 60, heading: 330 },
  },
  {
    // From over the breakwater, across the old port with the Lanterna on its left, to the old town, the villas on the slopes and the forts on the ridge.
    id: 'genoa', lat: 44.418, lon: 8.923, reach: 13_000,
    home: { lat: 44.4095, lon: 8.9275, height: 3_200, tilt: 62, heading: 15 },
  },
  {
    // From over the fields in the south, across the old town and its churches to the dock, the pinewoods and the lagoon.
    id: 'ravenna', lat: 44.417, lon: 12.21, reach: 13_000,
    home: { lat: 44.4127, lon: 12.2017, height: 2_100, tilt: 60, heading: 5 },
  },
  {
    // From over the Great Harbour, across Ortygia to the Small Harbour and the city on the mainland, up to the plateau of Epipolae.
    id: 'syracuse', lat: 37.079, lon: 15.266, reach: 13_000,
    home: { lat: 37.0635, lon: 15.2915, height: 2_300, tilt: 60, heading: 345 },
  },
  {
    // From over the south of Heijō-kyō, up the Suzaku avenue to the palace, with Kōfuku-ji and Tōdai-ji on the right.
    id: 'nara', lat: 34.68, lon: 135.812, reach: 13_000,
    home: { lat: 34.662, lon: 135.803, height: 4_600, tilt: 58, heading: 10 },
  },
  {
    // From over the river south of Wat Arun, with the Grand Palace and Wat Pho on the right and the old city behind.
    id: 'bangkok', lat: 13.75, lon: 100.5, reach: 13_000,
    home: { lat: 13.733, lon: 100.4905, height: 3_800, tilt: 59, heading: 10 },
  },
  {
    // From the west over the Brandenburg Gate, with Unter den Linden leading to the palace and the television tower behind.
    id: 'berlin', lat: 52.516, lon: 13.395, reach: 13_000,
    home: { lat: 52.5155, lon: 13.3880, height: 3_800, tilt: 60, heading: 80 },
  },
  {
    // From over the Manzanares in the west, with the Royal Palace and the Almudena on their bluff in front and the old town behind.
    id: 'madrid', lat: 40.4165, lon: -3.708, reach: 13_000,
    home: { lat: 40.4140, lon: -3.7330, height: 3_800, tilt: 59, heading: 80 },
  },
  {
    // From over the Old Town across the Vltava and Charles Bridge, with the castle and St Vitus on the ridge behind.
    id: 'prague', lat: 50.0865, lon: 14.413, reach: 13_000,
    home: { lat: 50.0865, lon: 14.4125, height: 3_600, tilt: 59, heading: -75 },
  },
  {
    // From over the Namcheon in the south-west, with Wolseong and Cheomseongdae in front, the tombs of Daereungwon on the left
    // and Hwangnyongsa behind.
    id: 'gyeongju', lat: 35.831, lon: 129.233, reach: 13_000,
    home: { lat: 35.8335, lon: 129.2215, height: 3_200, tilt: 58, heading: 25 },
  },
  {
    // From over the Bacino di San Marco in the south, with the Doge's Palace, San Marco and its campanile in front and the city behind.
    id: 'venice', lat: 45.45, lon: 12.34, reach: 13_000,
    home: { lat: 45.4230, lon: 12.3420, height: 3_600, tilt: 58, heading: -10 },
  },
  {
    // From over Pest across the Danube and the Chain Bridge, with the palace and Matthias Church on Castle Hill behind.
    id: 'budapest', lat: 47.503, lon: 19.045, reach: 13_000,
    home: { lat: 47.4990, lon: 19.0560, height: 3_600, tilt: 59, heading: -80 },
  },
  {
    // From the south-west over Mount Zion, with the Old City and the Temple Mount ahead and the Mount of Olives behind.
    id: 'jerusalem', lat: 31.776, lon: 35.233, reach: 13_000,
    home: { lat: 31.7695, lon: 35.2265, height: 3_600, tilt: 59, heading: 45 },
  },
  {
    // From over the Chao Phraya south-west of the island, with Wat Chaiwatthanaram in front and the palace and its temples behind.
    id: 'ayutthaya', lat: 14.348, lon: 100.566, reach: 13_000,
    home: { lat: 14.326, lon: 100.540, height: 3_800, tilt: 59, heading: 40 },
  },
  {
    // From over the Guadalquivir south of the Roman bridge, looking north at the Great Mosque and the old town.
    id: 'cordoba', lat: 37.884, lon: -4.8, reach: 13_000,
    home: { lat: 37.8700, lon: -4.7810, height: 2_600, tilt: 59, heading: -10 },
  },
  {
    // From over the sea in the north, with Qaitbay where the lighthouse stood on the right, the Eastern Harbour in front and the Canopic Way behind it.
    id: 'alexandria', lat: 31.198, lon: 29.898, reach: 13_000,
    home: { lat: 31.2005, lon: 29.8975, height: 3_800, tilt: 59, heading: 160 },
  },
  {
    // From the south-west over the moat of Angkor Wat, with its towers in front and Phnom Bakheng and Angkor Thom behind.
    id: 'angkor', lat: 13.405, lon: 103.865, reach: 13_000,
    home: { lat: 13.398, lon: 103.858, height: 4_200, tilt: 58, heading: 30 },
  },
  {
    id: 'krakow', lat: 50.056, lon: 19.941, reach: 13_000,
    home: { lat: 50.0585, lon: 19.9385, height: 3_200, tilt: 58, heading: 10 },
  },
  {
    // From over the Dnieper in the east, with the Lavra on the left, Saint Michael's and Saint Sophia on the hills ahead and Podil on the right.
    id: 'kyiv', lat: 50.448, lon: 30.53, reach: 13_000,
    home: { lat: 50.4500, lon: 30.5480, height: 3_800, tilt: 59, heading: 260 },
  },
  {
    // From over the harbour south of Slotsholmen, looking north-north-west over the medieval town towards the lakes.
    id: 'copenhagen', lat: 55.68, lon: 12.585, reach: 13_000,
    home: { lat: 55.6770, lon: 12.5850, height: 3_400, tilt: 58, heading: -30 },
  },
  {
    // From the hills of the cigarrales across the gorge of the Tagus, with the Alcázar and the cathedral on the rock.
    id: 'toledo', lat: 39.859, lon: -4.026, reach: 13_000,
    home: { lat: 39.8535, lon: -4.0230, height: 2_800, tilt: 59, heading: -15 },
  },
  {
    // From over the bay, north to the Royal Palace and Castel Nuovo, with the old centre behind and Castel Sant'Elmo on its hill to the left.
    id: 'naples', lat: 40.845, lon: 14.252, reach: 13_000,
    home: { lat: 40.8400, lon: 14.2530, height: 4_000, tilt: 60, heading: 10 },
  },
  {
    // From over the lake shore east of the medina of Tunis, with the Zaytuna, the souks and the Kasbah on its hill behind.
    // The middle lies over the lake, halfway to the Byrsa of Carthage.
    id: 'tunis', lat: 36.826, lon: 10.247, reach: 13_000,
    home: { lat: 36.7915, lon: 10.1890, height: 3_400, tilt: 58, heading: -62 },
  },
  {
    // From over the Bagmati south of the old city, with Kathmandu's Durbar Square in front, Patan behind on the right and Swayambhu on the left.
    id: 'kathmandu', lat: 27.695, lon: 85.33, reach: 13_000,
    home: { lat: 27.6905, lon: 85.3105, height: 3_400, tilt: 59, heading: 10 },
  },
  {
    // From the south over the Kasbah, with the Koutoubia, Jemaa el-Fnaa and the medina in front and the palm grove behind.
    id: 'marrakesh', lat: 31.626, lon: -7.993, reach: 13_000,
    home: { lat: 31.6105, lon: -7.9905, height: 3_600, tilt: 58, heading: 5 },
  },
  {
    // From over the Realejo in the south-west, with the Alhambra on its hill to the right, the Albaicín ahead and the cathedral below.
    id: 'granada', lat: 37.18, lon: -3.61, reach: 13_000,
    home: { lat: 37.1680, lon: -3.6020, height: 2_800, tilt: 59, heading: 30 },
  },
  {
    // From the south over Zhonghua Gate, up the old city to Xinjiekou, with Xuanwu Lake and Purple Mountain behind.
    id: 'nanjing', lat: 32.032, lon: 118.79, reach: 13_000,
    home: { lat: 32.027, lon: 118.787, height: 4_200, tilt: 58, heading: 10 },
  },
  {
    // From the south-east over the walled city, with the Badshahi Mosque and the fort ahead and the Ravi behind.
    id: 'lahore', lat: 31.575, lon: 74.32, reach: 13_000,
    home: { lat: 31.5790, lon: 74.3215, height: 3_600, tilt: 59, heading: -40 },
  },
  {
    // From over the New Town across Princes Street Gardens to the castle on its rock and the Old Town running down to Holyrood.
    id: 'edinburgh', lat: 55.96, lon: -3.185, reach: 13_000,
    home: { lat: 55.9560, lon: -3.1960, height: 3_000, tilt: 58, heading: 160 },
  },
  {
    // From over the airport's side in the south, with the old town and its three mosques in front and the dunes behind.
    id: 'timbuktu', lat: 16.755, lon: -3.003, reach: 13_000,
    home: { lat: 16.7625, lon: -3.0075, height: 2_600, tilt: 58, heading: 0 },
  },
  {
    // From the south-west over Agra Fort, with the Yamuna bending past it and the Taj Mahal to the right.
    id: 'agra', lat: 27.184, lon: 78.03, reach: 13_000,
    home: { lat: 27.168, lon: 78.012, height: 3_600, tilt: 58, heading: 40 },
  },
  {
    // From over the sand across the Ganges, with Dashashwamedh in the middle and the ghats running away on both sides.
    id: 'varanasi', lat: 25.315, lon: 83.01, reach: 13_000,
    home: { lat: 25.3095, lon: 83.0135, height: 1_500, tilt: 62, heading: -62 },
  },
  {
    // From over the Liffey by Temple Bar, west-south-west up the river to the castle, Christ Church and the Liberties.
    id: 'dublin', lat: 53.3455, lon: -6.262, reach: 13_000,
    home: { lat: 53.3445, lon: -6.2640, height: 3_200, tilt: 56, heading: 250 },
  },
  {
    // From over the old city in the east across the lake, with Wushan in front, the Su and Bai causeways on the water and
    // the hills of Lingyin behind.
    id: 'hangzhou', lat: 30.248, lon: 120.16, reach: 13_000,
    home: { lat: 30.2470, lon: 120.1700, height: 3_800, tilt: 59, heading: 265 },
  },
  {
    // From over Kowloon's tip across the harbour to Victoria, with the Peak behind it.
    id: 'hong_kong', lat: 22.305, lon: 114.172, reach: 13_000,
    home: { lat: 22.2840, lon: 114.1620, height: 4_600, tilt: 62, heading: 205 },
  },
  {
    // From over Hongkou up the Huangpu, with the Bund and the old city to the right of the river and Lujiazui to the left.
    id: 'shanghai', lat: 31.233, lon: 121.485, reach: 13_000,
    home: { lat: 31.2370, lon: 121.4920, height: 3_400, tilt: 60, heading: 200 },
  },
  {
    // From over the Vistula and Praga, with the Royal Castle and the Old Town on the escarpment in front and the towers of the
    // centre behind.
    id: 'warsaw', lat: 52.24, lon: 21.014, reach: 13_000,
    home: { lat: 52.2480, lon: 21.0240, height: 3_600, tilt: 59, heading: -80 },
  },
  {
    id: 'vilnius', lat: 54.684, lon: 25.284, reach: 13_000,
    home: { lat: 54.6820, lon: 25.2870, height: 3_000, tilt: 58, heading: 10 },
  },
  {
    // From over the Luo south of the Sui and Tang palace, looking up its axis at the Yingtian Gate, the Mingtang and the Tiantang.
    id: 'luoyang', lat: 34.652, lon: 112.52, reach: 13_000,
    home: { lat: 34.6580, lon: 112.4590, height: 3_000, tilt: 58, heading: 354 },
  },
  {
    // From over the Plaza Mayor looking southwest, with the old city and the Rímac in front and the coast and Callao behind.
    id: 'lima', lat: -12.052, lon: -77.045, reach: 13_000,
    home: { lat: -12.0405, lon: -77.0215, height: 3_600, tilt: 58, heading: 230 },
  },
  {
    // From the south-east over the Machángara, with the Panecillo on the left, the old town ahead and Pichincha behind.
    id: 'quito', lat: -0.215, lon: -78.51, reach: 13_000,
    home: { lat: -0.2330, lon: -78.4990, height: 3_400, tilt: 60, heading: -35 },
  },
  {
    // From over the Caretaker's hut, down the ridge to the citadel with Huayna Picchu behind it.
    id: 'machu_picchu', lat: -13.1632, lon: -72.5452, reach: 13_000,
    home: { lat: -13.1668, lon: -72.5441, height: 1_100, tilt: 60, heading: 335 },
  },
  {
    // From the north-west over the Lower City and the Great Temple, up to Büyükkale and the Upper City with Yerkapı on its crest.
    id: 'hattusa', lat: 40.017, lon: 34.618, reach: 13_000,
    home: { lat: 40.0255, lon: 34.6085, height: 2_600, tilt: 58, heading: 145 },
  },
  {
    // From over the lower city in the south, up to the citadel, with the plain that was a bay behind it and the straits beyond.
    id: 'troy', lat: 39.9575, lon: 26.2389, reach: 13_000,
    home: { lat: 39.9566, lon: 26.2391, height: 900, tilt: 60, heading: -20 },
  },
  {
    // From over the harbour, up the Arcadiane to the theatre, with the library on the right and Ayasuluk far behind.
    id: 'ephesus', lat: 37.934, lon: 27.338, reach: 13_000,
    home: { lat: 37.9402, lon: 27.3415, height: 1_700, tilt: 60, heading: 110 },
  },
  {
    // From the south along the Imperial Way, with Xiangguo Si in front, the Dragon Pavilion behind and the Iron Pagoda to the right.
    id: 'kaifeng', lat: 34.8, lon: 114.35, reach: 13_000,
    home: { lat: 34.7745, lon: 114.3440, height: 3_600, tilt: 58, heading: 5 },
  },
  {
    // From over the Upper Bay, with the Battery and Lower Manhattan in front, Brooklyn Heights on the right and Midtown behind.
    id: 'new_york', lat: 40.725, lon: -73.999, reach: 13_000,
    home: { lat: 40.6880, lon: -74.0230, height: 4_200, tilt: 60, heading: 28 },
  },
  {
    // From over the Lincoln Memorial, along the Mall to the Monument and the Capitol.
    id: 'washington', lat: 38.8915, lon: -77.03, reach: 13_000,
    home: { lat: 38.8890, lon: -77.0390, height: 4_200, tilt: 59, heading: 85 },
  },
  {
    // From over the Delaware, along Penn's grid from the old city to City Hall and the towers of Center City.
    id: 'philadelphia', lat: 39.9515, lon: -75.1585, reach: 13_000,
    home: { lat: 39.9510, lon: -75.1540, height: 3_600, tilt: 59, heading: 285 },
  },
  {
    // From over the bay, the towers of downtown and Brickell on both sides of the river's mouth, with the port on the right.
    id: 'miami', lat: 25.775, lon: -80.195, reach: 13_000,
    home: { lat: 25.7705, lon: -80.1870, height: 3_200, tilt: 58, heading: -62 },
  },
  {
    id: 'los_angeles', lat: 34.05, lon: -118.24, reach: 13_000,
    home: { lat: 34.0520, lon: -118.2440, height: 3_000, tilt: 56, heading: 330 },
  },
  {
    // From over the river by Algiers Point, across Jackson Square to the Quarter and the Central Business District.
    id: 'new_orleans', lat: 29.96, lon: -90.06, reach: 13_000,
    home: { lat: 29.9500, lon: -90.0560, height: 2_800, tilt: 58, heading: 315 },
  },
  {
    // From over the river south of the town, with the castle on its ridge on the left, the cathedral ahead and Gamla Uppsala far behind.
    id: 'uppsala', lat: 59.877, lon: 17.635, reach: 13_000,
    home: { lat: 59.8520, lon: 17.6400, height: 3_000, tilt: 58, heading: 335 },
  },
  {
    // From over the town south of the castle lake, north to Frederiksborg Castle on its islands with the baroque garden
    // behind it and Gribskov beyond.
    id: 'hillerod', lat: 55.932, lon: 12.306, reach: 13_000,
    home: { lat: 55.9230, lon: 12.2990, height: 2_600, tilt: 58, heading: 10 },
  },
  {
    // From over the Ume river in the south-west, with the town of 1888 on the far bank and the university beyond it.
    id: 'umea', lat: 63.808, lon: 20.26, reach: 13_000,
    home: { lat: 63.8150, lon: 20.2450, height: 3_200, tilt: 58, heading: 40 },
  },
  {
    // From over the hill of San Miniato, with the bridges in front and the cathedral behind them.
    id: 'florence', lat: 43.77, lon: 11.254, reach: 13_000,
    home: { lat: 43.7705, lon: 11.2555, height: 3_000, tilt: 60, heading: 335 },
  },
  {
    // From over the Minnewater, north along the Reie to the three towers and the belfry.
    id: 'bruges', lat: 51.26, lon: 3.23, reach: 13_000,
    home: { lat: 51.2085, lon: 3.2262, height: 2_100, tilt: 60, heading: 12 },
  },
  {
    // From over the Volkhov south of the town, with the Detinets on the left bank and the market on the right.
    id: 'novgorod', lat: 58.514, lon: 31.28, reach: 13_000,
    home: { lat: 58.5180, lon: 31.2800, height: 1_700, tilt: 60, heading: 345 },
  },
  {
    // From the south-west over the old city, with the Ark on the left and the Kalan minaret in front.
    id: 'bukhara', lat: 39.77, lon: 64.434, reach: 13_000,
    home: { lat: 39.7750, lon: 64.4135, height: 1_900, tilt: 61, heading: 25 },
  },
  {
    // From over the basin in the west, with the colonnaded street and the temples in front and the Royal Tombs in the cliff behind them.
    id: 'petra', lat: 30.329, lon: 35.443, reach: 13_000,
    home: { lat: 30.3295, lon: 35.4440, height: 1_700, tilt: 62, heading: 95 },
  },
  {
    id: 'herat', lat: 34.335, lon: 62.2, reach: 13_000,
    home: { lat: 34.3465, lon: 62.1885, height: 1_900, tilt: 61, heading: 345 },
  },
  {
    // From over the south-west of the walled town, with the citadel on its hill in the middle and the markets in front of it.
    id: 'aleppo', lat: 36.199, lon: 37.16, reach: 13_000,
    home: { lat: 36.1978, lon: 37.1602, height: 1_500, tilt: 61, heading: 40 },
  },
  {
    id: 'persepolis', lat: 29.94, lon: 52.8645, reach: 13_000,
    home: { lat: 29.935, lon: 52.8902, height: 900, tilt: 60, heading: 70 },
  },
  {
    // From over the harbour's mouth to the south-west, with the old city in front, La Cabaña on the left and the Capitolio behind.
    id: 'havana', lat: 23.128, lon: -82.365, reach: 13_000,
    home: { lat: 23.1395, lon: -82.3530, height: 2_100, tilt: 60, heading: 225 },
  },
  // Between Monks Mound and St. Louis, so that both lie on its ground (atlas/derivations/city/place.py). It opens over the plaza and the great mound.
  {
    id: 'cahokia', lat: 38.65, lon: -90.09, reach: 13_000,
    home: { lat: 38.6578, lon: -90.0636, height: 1_900, tilt: 60, heading: 12 },
  },
  {
    // From the south over the dug houses, up to the ziggurat, with the plain and the bed of the old river behind it.
    id: 'ur', lat: 30.98, lon: 46.14, reach: 13_000,
    home: { lat: 30.9617, lon: 46.1045, height: 1_500, tilt: 58, heading: -25 },
  },
  {
    // From over the valley in the south, with the Great Enclosure in front, the hill behind it and the lake beyond on the right.
    id: 'great_zimbabwe', lat: -20.25, lon: 30.93, reach: 13_000,
    home: { lat: -20.2715, lon: 30.9343, height: 900, tilt: 60, heading: -8 },
  },
  {
    // From over the Temple of Bel, up the great street to the tetrapylon, with the valley of the tombs and the castle behind.
    id: 'palmyra', lat: 34.551, lon: 38.268, reach: 13_000,
    home: { lat: 34.5503, lon: 38.2695, height: 1_500, tilt: 60, heading: 300 },
  },
  {
    id: 'thebes', lat: 25.718, lon: 32.629, reach: 13_000,
    home: { lat: 25.7186, lon: 32.6572, height: 1100, tilt: 60, heading: 118 },
  },
  {
    // From the north-east over the old bed of the plain, across the walled palaces of Chan Chan to the sea.
    id: 'chan_chan', lat: -8.122, lon: -79.06, reach: 13_000,
    home: { lat: -8.0990, lon: -79.0670, height: 2_000, tilt: 58, heading: 215 },
  },
  {
    // From over the south-west of the great terrace, with the Castillo in the middle, the Warriors behind it and the ball court on the left.
    id: 'chichen_itza', lat: 20.68, lon: -88.569, reach: 13_000,
    home: { lat: 20.6832, lon: -88.5685, height: 900, tilt: 60, heading: 25 },
  },
  {
    // Between the ruins and the hills, so that Papantla and Poza Rica lie on its ground too. It opens over the south of the plazas, with the
    // Pyramid of the Niches in the middle and Tajín Chico on its hill behind.
    id: 'el_tajin', lat: 20.454, lon: -97.386, reach: 13_000,
    home: { lat: 20.4482, lon: -97.3777, height: 620, tilt: 60, heading: 5 },
  },
  {
    // From over the north-east of the ruins, with the Palace and its tower in the middle, the Temple of the Inscriptions behind it and the mountains beyond.
    id: 'palenque', lat: 17.489, lon: -92.035, reach: 13_000,
    home: { lat: 17.4841, lon: -92.0463, height: 750, tilt: 60, heading: 205 },
  },
  {
    // From over the old bed of the Tigris in the south-west, with the palace on its mound in front and the walls behind it.
    id: 'nineveh', lat: 36.355, lon: 43.15, reach: 13_000,
    home: { lat: 36.3575, lon: 43.1525, height: 2_300, tilt: 60, heading: 45 },
  },
  // Between the ancient town and New Corinth, so that Acrocorinth and both seas lie on its ground. It opens over the forum, the temple and the rock.
  {
    id: 'corinth', lat: 37.913, lon: 22.898, reach: 13_000,
    home: { lat: 37.9035, lon: 22.8785, height: 2_300, tilt: 62, heading: 200 },
  },
  // By the White Tower, so that the port, the old city up to the Heptapyrgion, Kalamaria, the plain in the west and the airport lie on its ground. It opens
  // over the gulf, with the harbour on the left, the old city in front and the fortress above it.
  {
    id: 'thessaloniki', lat: 40.62, lon: 22.948, reach: 13_000,
    home: { lat: 40.6355, lon: 22.9475, height: 2_300, tilt: 60, heading: 32 },
  },
  // In the plain between Mycenae and Nafplio, so that both lie on its ground with Argos and Tiryns. It opens over the citadel of Mycenae.
  {
    id: 'mycenae', lat: 37.65, lon: 22.76, reach: 13_000,
    home: { lat: 37.7307, lon: 22.7566, height: 900, tilt: 60, heading: 70 },
  },
  {
    // From over the south of the palace, up the central court, with the town on the hill and Heraklion and the sea behind.
    id: 'knossos', lat: 35.3100, lon: 25.1550, reach: 13_000,
    home: { lat: 35.2965, lon: 25.1634, height: 700, tilt: 58, heading: 10 },
  },
  {
    // Merv, in Turkmenistan. The view looks north over Sultan Kala, the city of the Seljuks, with the older walls of Gyaur Kala and Erk Kala beyond it on the right.
    id: 'merv', lat: 37.66, lon: 62.18, reach: 13_000,
    home: { lat: 37.6628, lon: 62.1722, height: 3600, tilt: 55, heading: 20 },
  },
  {
    // From over the southern quarters, with Eanna and its ziggurat in the middle, the White Temple on its left and the wall all around.
    id: 'uruk', lat: 31.315, lon: 45.638, reach: 13_000,
    home: { lat: 31.3236, lon: 45.6385, height: 2_300, tilt: 60, heading: -30 },
  },
  {
    // From over the Governor's Palace, with the Nunnery in the middle and the Pyramid of the Magician to its right.
    id: 'uxmal', lat: 20.345, lon: -89.753, reach: 13_000,
    home: { lat: 20.3602, lon: -89.7705, height: 850, tilt: 60, heading: 15 },
  },
  {
    // From over the Orontes, across the old town and the great street, to the walls on Mount Silpius.
    id: 'antioch', lat: 36.2, lon: 36.158, reach: 13_000,
    home: { lat: 36.2060, lon: 36.1690, height: 2_600, tilt: 58, heading: 100 },
  },
  // Between Mit Rahina and Saqqara, so that both lie on the finer ground with Abusir and Dahshur beyond it. It opens over the Step Pyramid.
  {
    id: 'memphis', lat: 29.835, lon: 31.225, reach: 13_000,
    home: { lat: 29.8700, lon: 31.2170, height: 1_500, tilt: 60, heading: 325 },
  },
  {
    // From the south over the old city, past the shrines and Karim Khan's citadel, to the gorge and the tomb of Hafez below the hills.
    id: 'shiraz', lat: 29.615, lon: 52.543, reach: 13_000,
    home: { lat: 29.609, lon: 52.5455, height: 3_600, tilt: 60, heading: 20 },
  },
  {
    // From over the tomb of Daniel and the Shaur in the south-west, up to the Acropolis, with the palace of Darius and the Royal City behind it.
    id: 'susa', lat: 32.189, lon: 48.25, reach: 13_000,
    home: { lat: 32.1905, lon: 48.2485, height: 1_300, tilt: 60, heading: 45 },
  },
  {
    // East of the old town, since the stored heights begin at 35 E. It opens over the enclosure of the tombs, with the old town and Tell er-Rumeideh behind.
    id: 'hebron', lat: 31.525, lon: 35.14, reach: 13_000,
    home: { lat: 31.5244, lon: 35.1098, height: 750, tilt: 58, heading: 300 },
  },
  {
    // Over the main plaza of Monte Albán from the south, with the North Platform beyond it.
    id: 'monte_alban', lat: 17.045, lon: -96.74, reach: 13_000,
    home: { lat: 17.0395, lon: -96.7687, height: 900, tilt: 57, heading: 15 },
  },
  {
    // From over the south-eastern corner of the walls, across Wat Mahathat and its ponds to Wat Phra Phai Luang and the hills.
    id: 'sukhothai', lat: 17.015, lon: 99.755, reach: 13_000,
    home: { lat: 17.0175, lon: 99.7045, height: 1_900, tilt: 60, heading: 320 },
  },
  {
    // From over Deutz, with the cathedral and the Hohenzollern Bridge ahead and Great Saint Martin to the left.
    id: 'cologne', lat: 50.937, lon: 6.957, reach: 13_000,
    home: { lat: 50.9402, lon: 6.9592, height: 1500, tilt: 62, heading: -62 },
  },
  // West of Delphi, so that Amfissa and Galaxidi lie on its ground with it. It opens over the sanctuary, with the cliffs behind.
  {
    id: 'delphi', lat: 38.46, lon: 22.47, reach: 13_000,
    home: { lat: 38.4822, lon: 22.5012, height: 620, tilt: 58, heading: 335 },
  },
  {
    // From over the isthmus that grew on Alexander's mole, with the old island and its two bays ahead.
    id: 'tyre', lat: 33.26, lon: 35.215, reach: 13_000,
    home: { lat: 33.2705, lon: 35.1990, height: 2_300, tilt: 56, heading: 285 },
  },
  {
    // From over the south of the old city, with the cathedral in the middle, the castle behind it and Porta Nuova's towers beyond.
    id: 'milan', lat: 45.47, lon: 9.185, reach: 13_000,
    home: { lat: 45.4680, lon: 9.1875, height: 3_000, tilt: 60, heading: 345 },
  },
  {
    // From over the desert east of the pyramids of the North Cemetery, with the plain, the city and the Nile behind them.
    id: 'meroe', lat: 16.938, lon: 33.73, reach: 13_000,
    home: { lat: 16.9383, lon: 33.7489, height: 560, tilt: 64, heading: 285 },
  },
  {
    // From over the south of Caral, with the sunken plaza of the amphitheatre temple below, the Great Pyramid ahead and the green valley behind it.
    id: 'caral', lat: -10.893, lon: -77.52, reach: 13_000,
    home: { lat: -10.8915, lon: -77.5212, height: 620, tilt: 58, heading: 12 },
  }, {
    // Up the old river from the south, with the Golden Tower and the cathedral on the right and Triana on the left.
    id: 'seville', lat: 37.386, lon: -5.992, reach: 13_000,
    home: { lat: 37.3865, lon: -5.9955, height: 1_900, tilt: 60, heading: 350 },
  },
  {
    // From over the bay by the Ferry Building, up Market Street to Twin Peaks, with the towers and Telegraph Hill on the right.
    id: 'san_francisco', lat: 37.79, lon: -122.42, reach: 13_000,
    home: { lat: 37.7945, lon: -122.3975, height: 3_600, tilt: 58, heading: 262 },
  },
  {
    // From Wukro Maray in the west to the airport in the east, with Beta Giyorgis, the stelae, the quarries of Gobedra and the plain in the south.
    id: 'aksum', lat: 14.13, lon: 38.72, reach: 13_000,
    home: { lat: 14.1312, lon: 38.7190, height: 900, tilt: 62, heading: 15 },
  },
  {
    // From over Kamalapura, with the royal centre in front, and the ridges, the temples of Hampi and the river behind.
    id: 'vijayanagara', lat: 15.31, lon: 76.44, reach: 13_000,
    home: { lat: 15.3235, lon: 76.4680, height: 3_600, tilt: 58, heading: 345 },
  },
  {
    // From the south-west over the forum and the arch, along the main street to the Zerhoun.
    id: 'volubilis', lat: 34.07, lon: -5.548, reach: 13_000,
    home: { lat: 34.0738, lon: -5.5540, height: 1_300, tilt: 58, heading: 35 },
  },
  {
    // From over the town, up the steep southern and western sides of the hill to the theatre and Trajan's temple.
    id: 'pergamon', lat: 39.125, lon: 27.179, reach: 13_000,
    home: { lat: 39.1295, lon: 27.1820, height: 1_900, tilt: 62, heading: 20 },
  },
  {
    // From over Honam in the south, across the Pearl River to the old city, with Yuexiu Hill and the hills of Baiyun behind.
    id: 'guangzhou', lat: 23.123, lon: 113.268, reach: 13_000,
    home: { lat: 23.1230, lon: 113.2620, height: 3_600, tilt: 58, heading: 10 },
  },
  {
    // From over the harbour, across the Barceloneta and the old town to the grid of the Eixample, with the Sagrada Família behind and Collserola at the back.
    id: 'barcelona', lat: 41.385, lon: 2.17, reach: 13_000,
    home: { lat: 41.3868, lon: 2.1745, height: 3_600, tilt: 60, heading: 330 },
  },
  {
    // From the southwest over the river front, along the Royal Road past the two temples, to the bay of cliffs behind them.
    id: 'amarna', lat: 27.684, lon: 30.88, reach: 13_000,
    home: { lat: 27.6475, lon: 30.8985, height: 1_900, tilt: 60, heading: 45 },
  },
  {
    // From over the station, with the Porta Nigra to the right, the cathedral and the Roman hall ahead and the Mosel behind.
    id: 'trier', lat: 49.755, lon: 6.642, reach: 13_000,
    home: { lat: 49.7556, lon: 6.6425, height: 900, tilt: 62, heading: 255 },
  },
  {
    // From over the Alpheios, across the temples to the hill of Kronos.
    id: 'olympia', lat: 37.64, lon: 21.628, reach: 13_000,
    home: { lat: 37.6384, lon: 21.6304, height: 950, tilt: 60, heading: 340 },
  },
  {
    // From over the north-east of the plaza, across it to Structure II, with the great swamp behind on the right.
    id: 'calakmul', lat: 18.107, lon: -89.809, reach: 13_000,
    home: { lat: 18.1056, lon: -89.8102, height: 1_300, tilt: 60, heading: 200 },
  },
  {
    // From over the oasis, across the tell to the Mount of Temptation.
    id: 'jericho', lat: 31.862, lon: 35.448, reach: 13_000,
    home: { lat: 31.8700, lon: 35.4445, height: 1_500, tilt: 62, heading: 300 },
  },
  {
    // From over the sea south-east of the old town, with the harbour in front, the walls, and Lovrijenac and Lapad behind them.
    id: 'dubrovnik', lat: 42.646, lon: 18.1, reach: 13_000,
    home: { lat: 42.6405, lon: 18.1098, height: 1_050, tilt: 60, heading: 315 },
  },
  {
    // From over the castle and the Ouse, across the walled town to the minster.
    id: 'york', lat: 53.9590, lon: -1.0830, reach: 13_000,
    home: { lat: 53.9590, lon: -1.0825, height: 1_900, tilt: 58, heading: 350 },
  },
  {
    // From the south-west over the harbour side of the merchants' city, with its rivers in front and the castle on its ridge behind.
    id: 'osaka', lat: 34.655, lon: 135.5, reach: 13_000,
    home: { lat: 34.6835, lon: 135.511, height: 4_800, tilt: 59, heading: 55 },
  },
  {
    // From over the Rhône, with the cathedral across the Saône and the theatres and the basilica on the hill behind it.
    id: 'lyon', lat: 45.758, lon: 4.832, reach: 13_000,
    home: { lat: 45.7605, lon: 4.8265, height: 1_700, tilt: 62, heading: 290 },
  },
  {
    // From over the southern blocks, along the main avenue to the theatre and the acropolis, with Taygetos to the left.
    id: 'sparta', lat: 37.066, lon: 22.43, reach: 13_000,
    home: { lat: 37.0785, lon: 22.4265, height: 1_900, tilt: 61, heading: 330 },
  },
  {
    // From over the Daugava, with the towers of the old town on the bank in front and the boulevards behind them.
    id: 'riga', lat: 56.955, lon: 24.11, reach: 13_000,
    home: { lat: 56.9490, lon: 24.1070, height: 3_000, tilt: 58, heading: 60 },
  },
  {
    // From over the southern meadows, across Christ Church and the towers of the old town to North Oxford.
    id: 'oxford', lat: 51.756, lon: -1.268, reach: 13_000,
    home: { lat: 51.7529, lon: -1.2560, height: 950, tilt: 62, heading: 345 },
  },
  {
    // From the fields over the temple of Seti I, with that of Ramesses II, the enclosures and the desert way to the royal tombs behind it.
    id: 'abydos', lat: 26.205, lon: 31.945, reach: 13_000,
    home: { lat: 26.1862, lon: 31.9165, height: 1_500, tilt: 60, heading: 235 },
  },
  {
    // From over the mouth of the Vieux-Port, between its two forts, up the harbour to the Canebière, with the hill of the Garde on the right.
    id: 'marseille', lat: 43.295, lon: 5.376, reach: 13_000,
    home: { lat: 43.2952, lon: 5.3700, height: 1_700, tilt: 62, heading: 95 },
  },
] as const satisfies readonly CityPlace[];

/** The id of each city in CITIES. pipeline/src/atlas/derivations/city/place.py has the same ones. */
export type CityId = (typeof CITIES)[number]['id'];

export interface City extends CityPlace {
  id: CityId;
}

/** Below this height, in metres, the panel and the names on the map are the city's. */
const CLOSE = 32_000;
const DEGREE = (6_371_008.8 * Math.PI) / 180;

type Place = { lat: number; lon: number };

/** Metres from a place to a city's middle, well enough for places near it. */
const metresTo = (city: City, { lat, lon }: Place) => Math.hypot((((lon - city.lon + 540) % 360) - 180) * Math.cos((city.lat * Math.PI) / 180), lat - city.lat) * DEGREE;

/** The city that a camera looks at from close by. */
export function cityUnder({ height, ...place }: Place & { height: number }): City | null {
  if (height > CLOSE) return null;
  // The nearest one, since the squares of two cities can overlap, as those of Cairo and Memphis do.
  return [...CITIES].filter((city) => metresTo(city, place) < city.reach * 1.2).sort((a, b) => metresTo(a, place) - metresTo(b, place))[0] ?? null;
}

/** The nearest of some cities, which the map gets ready first. */
export const nearestCity = (place: Place, ids: readonly string[]): City | null =>
  CITIES.filter(({ id }) => ids.includes(id)).sort((a, b) => metresTo(a, place) - metresTo(b, place))[0] ?? null;
