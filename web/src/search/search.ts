// Finding countries, states of all times, commanders, places, wars and steps of wars by name.

import type { CityIndex, Landmark } from '../city/model';
import type { CommanderEntry } from '../regions/timeline';
import type { Story } from '../state/mapState';
import type { StepLine } from '../wars/stories';
import type { WarEntry } from '../wars/wars';
import { type FoundPlace, OTHER_PLACE_NAMES } from './places';

/** Names readers may look for that differ from the ones shown. */
const OTHER_NAMES: Record<string, string> = {
  bo: 'Bolivia', ci: 'Ivory Coast', cv: 'Cape Verde', cz: 'Czech Republic', gb: 'UK Great Britain England Scotland Wales', cd: 'DR Congo Zaire',
  ir: 'Persia', kr: 'Korea', kp: 'Korea', lk: 'Ceylon', mk: 'Macedonia', mm: 'Burma', nl: 'Holland', ps: 'Palestine', sz: 'Swaziland',
  tl: 'East Timor', tr: 'Turkey', us: 'USA America', va: 'Holy See',
};

/** The same for states of the past, by the name shown. */
const OTHER_STATE_NAMES: Record<string, string> = {
  'Byzantine Empire': 'Eastern Roman Empire', 'Achaemenid Empire': 'Persian Empire Persia', 'Sasanian Empire': 'Persian Empire Persia Sassanid',
  'Parthian Empire': 'Persia Arsacid', 'Soviet Union': 'USSR', 'Aztec Empire': 'Mexica', 'Ottoman Empire': 'Turkish Empire',
  'Holy Roman Empire': 'First Reich',
};

/** The same for a city's landmarks. */
const OTHER_LANDMARK_NAMES: Record<string, string> = {
  Rome: 'Roma City of Rome', Istanbul: 'City of Constantinople Byzantion Stambul', Colosseum: 'Colosseo Flavian Amphitheatre Coliseum', 'Trevi Fountain': 'Fontana di Trevi',
  'Saint Peter’s': 'St Peter Vatican San Pietro',
  'Hagia Sophia': 'Ayasofya Saint Sophia', 'Blue Mosque': 'Sultan Ahmed Mosque Sultanahmet', 'Galata Tower': 'Galata Kulesi', 'Maiden’s Tower': 'Kız Kulesi Leander’s Tower',
  'Grand Bazaar': 'Kapalıçarşı Covered Market', 'Spice Bazaar': 'Mısır Çarşısı Egyptian Bazaar', 'Basilica Cistern': 'Yerebatan Sunken Palace', 'New Mosque': 'Yeni Cami',
  'Chora Church': 'Kariye', 'Bosphorus Bridge': '15 July Martyrs Bridge Boğaziçi', Hippodrome: 'Hippodrome of Constantinople At Meydanı', 'Topkapı Palace': 'Seraglio',
  Paris: 'City of Paris Lutetia Lutèce', 'Notre-Dame': 'Cathedral of Our Lady', 'Eiffel Tower': 'Tour Eiffel', 'Place des Vosges': 'Place Royale', 'Panthéon': 'Sainte-Geneviève',
  'Palais Garnier': 'Opéra Paris Opera', 'Musée d’Orsay': 'Orsay Museum Gare d’Orsay', 'Baths of Cluny': 'Thermes de Cluny', 'Luxor Obelisk': 'Place de la Concorde', 'Les Invalides': 'Hôtel des Invalides',
  Athens: 'City of Athens Athina Athenae Piraeus', Parthenon: 'Temple of Athena Parthenos Acropolis', Erechtheion: 'Erechtheum Caryatids Karyatides', Propylaia: 'Propylaea', 'Church of the Holy Trinity': 'Russian Church Lykodemos', 'The Ilisian': 'Athens Hilton', 'Temple of Hephaistos': 'Hephaisteion Hephaestus Theseion Theseum',
  'Temple of Olympian Zeus': 'Olympieion', 'Monument of Lysikrates': 'Lysicrates Lantern of Demosthenes', 'Tower of the Winds': 'Horologion of Andronikos', 'Painted Stoa': 'Stoa Poikile', 'Panathenaic Stadium': 'Kallimarmaro',
  'Theatre of Dionysos': 'Theatre of Dionysus', 'Odeon of Herodes Atticus': 'Herodeion', 'Old Royal Palace': 'Greek Parliament', 'Olympic Stadium': 'OAKA Spyros Louis', 'Niarchos Cultural Center': 'SNFCC National Opera',
  London: 'City of London Londinium Lundenwic Lundenburh', 'St Paul’s Cathedral': 'Saint Paul’s', 'Big Ben': 'Elizabeth Tower St Stephen’s Tower Clock Tower', 'Houses of Parliament': 'Palace of Westminster',
  'The Gherkin': '30 St Mary Axe', 'The O2': 'Millennium Dome', 'The Cheesegrater': 'Leadenhall Building', 'The Walkie-Talkie': '20 Fenchurch Street', 'Old Bailey': 'Central Criminal Court',
  'Tower of London': 'Traitors’ Gate', 'Westminster Abbey': 'Collegiate Church of Saint Peter', 'BT Tower': 'Post Office Tower', 'Tower 42': 'NatWest Tower', 'London Eye': 'Millennium Wheel',
  'Old Royal Naval College': 'Greenwich Hospital', 'Victoria and Albert Museum': 'V&A South Kensington Museum', 'Bethlem Hospital': 'Bedlam', 'British Museum': 'Montagu House', 'MI6': 'SIS Building',
  Cairo: 'City of Cairo al-Qahira Fustat Misr Babylon Giza pyramids', 'Great Pyramid of Khufu': 'Pyramid of Cheops Giza', 'Pyramid of Khafre': 'Chephren', 'Pyramid of Menkaure': 'Mykerinos Mycerinus',
  'Great Sphinx': 'Sphinx of Giza', 'Grand Egyptian Museum': 'GEM', 'Obelisk of Senusret I': 'Heliopolis Matariya Al-Masalla', Citadel: 'Citadel of Cairo Saladin Salah al-Din', 'Mosque of Muhammad Ali': 'Alabaster Mosque Mehmet Ali',
  'Khan al-Khalili': 'Khan el-Khalili bazaar', 'Egyptian Museum': 'Tahrir Square', 'Hanging Church': 'Coptic Cairo al-Muallaqa', 'al-Husayn Mosque': 'Hussein', 'Ramses Station': 'Cairo railway station',
  Baghdad: 'City of Baghdad Bagdad Madinat al-Salam City of Peace round city', 'Palace of the Golden Gate': 'Green Dome Bab al-Dhahab', 'al-Kadhimiya Shrine': 'Kadhimain Kazimayn Kazimiyya',
  'Abu Hanifa Mosque': 'Adhamiya Imam al-Adham', Mustansiriya: 'Mustansiriyya Madrasa', 'Tomb of Zumurrud Khatun': 'Sitt Zubayda', 'Al-Shaheed Monument': 'Martyr Monument',
  'Victory Arch': 'Swords of Qadisiyah Hands of Victory Crossed Swords', Qishla: 'Qushla', 'Baghdad Tower': 'Saddam Tower', 'Khan Mirjan': 'Khan Murjan', 'Shrine of Abd al-Qadir al-Gilani': 'Gaylani Jilani Qadiriyya',
  'Mexico City': 'Ciudad de México CDMX México Tenochtitlan Mexico-Tenochtitlan Tlatelolco Distrito Federal',
  'Templo Mayor': 'Great Temple Huey Teocalli', 'Metropolitan Cathedral': 'Catedral Metropolitana', 'National Palace': 'Palacio Nacional', 'Angel of Independence': 'El Ángel de la Independencia',
  'Palacio de Bellas Artes': 'Palace of Fine Arts', 'Chapultepec Castle': 'Castillo de Chapultepec', 'Basilica of Our Lady of Guadalupe': 'Basílica de Guadalupe', 'Casa Azul': 'Frida Kahlo Museum',
  'National Museum of Anthropology': 'Museo Nacional de Antropología', 'Monument to the Revolution': 'Monumento a la Revolución', 'Palace of Communications': 'MUNAL Museo Nacional de Arte',
  Delhi: 'City of Delhi Dilli Dehli New Delhi Old Delhi Shahjahanabad Indraprastha', 'Qutb Minar': 'Qutub Minar Kutub', 'Lahori Gate': 'Red Fort Lal Qila Qila-i-Mubarak',
  'Jama Masjid': 'Masjid-i-Jahan-Numa Friday Mosque', 'Humayun’s Tomb': 'Humayun ka Maqbara', 'Bara Darwaza': 'Purana Qila Old Fort Dinpanah Shergarh',
  'Tomb of Ghiyasuddin Tughlaq': 'Tughlaqabad Tughlakabad', 'Ashoka pillar of Firoz Shah Kotla': 'Feroz Shah Kotla Firozabad', 'Lotus Temple': 'Bahai House of Worship',
  'Laxminarayan Temple': 'Birla Mandir', 'Swaminarayan Akshardham': 'Akshardham', 'Samvidhan Sadan': 'Old Parliament House Sansad Bhavan',
  Seoul: 'City of Seoul Hanyang Hanseong Gyeongseong Keijō Keijo Namgyeong Wiryeseong 서울 한양', Gyeongbokgung: 'Gyeongbok Palace 경복궁', Changdeokgung: 'Changdeok Palace 창덕궁',
  Sungnyemun: 'Namdaemun South Gate 숭례문 남대문', Heunginjimun: 'Dongdaemun East Gate 흥인지문 동대문', 'N Seoul Tower': 'Namsan Tower Seoul Tower', 'Lotte World Tower': '롯데월드타워',
  'Government-General Building': 'Capitol Joseon Chongdokbu 조선총독부', 'Cheong Wa Dae': 'Blue House 청와대', 'Jeongjeon of Jongmyo': 'Jongmyo Shrine 종묘',
  'Myeongdong Cathedral': 'Myeong-dong Cathedral 명동성당', 'Seoul Station': 'Keijo Station Culture Station 284', 'Dongdaemun Design Plaza': 'DDP',
  Tokyo: 'City of Tokyo Edo Tōkyō', 'Keep of Edo Castle': 'Edo-jō tenshu donjon', 'Imperial Palace': 'Kōkyo Kyūden', 'Sensō-ji': 'Senso-ji Asakusa Kannon',
  Kaminarimon: 'Thunder Gate', 'Tokyo Skytree': 'Sky Tree', 'Ryōunkaku': 'Asakusa Twelve Storeys', 'Meiji Shrine': 'Meiji Jingū', 'Zōjō-ji': 'Zojo-ji',
  'National Diet Building': 'Kokkai Gijidō Parliament', 'Tokyo Metropolitan Government Building': 'Tochō City Hall', 'Holy Resurrection Cathedral': 'Nikolai-dō',
  'Tsukiji fish market': 'Tsukiji Market', 'Rainbow Bridge': 'Odaiba', 'Ryōgoku Kokugikan': 'Sumo hall', 'Third Battery': 'Daiba Odaiba',
  Isfahan: 'City of Isfahan Esfahan Ispahan Sepahan Aspadana Jay Gabae Yahudiyya half the world', 'Naqsh-e Jahan Square': 'Imam Square Maidan-i Shah Meydan Shah Square',
  'Shah Mosque': 'Imam Mosque Masjed-e Shah Masjid-i Shah Abbasi', 'Jameh Mosque of Isfahan': 'Friday Mosque Masjed-e Jameh Atiq', 'Ali Qapu': 'Aali Qapu Ali Qapu palace',
  'Chehel Sotoun': 'Chehel Sotun Forty Columns', 'Si-o-se-pol': 'Allahverdi Khan Bridge Thirty-three arches Sio-se pol', 'Khaju Bridge': 'Pol-e Khaju',
  'Sheikh Lotfollah Mosque': 'Lotf Allah', 'Vank Cathedral': 'Holy Saviour Cathedral Amenaprkich New Julfa', 'Menar Jonban': 'Monar Jonban Shaking Minarets',
  Lisbon: 'City of Lisbon Lisboa Olisipo Felicitas Julia al-Ushbuna Lishbuna Ulixbona', 'Belém Tower': 'Torre de Belém', 'Monument of the Discoveries': 'Padrão dos Descobrimentos',
  'Lisbon Cathedral': 'Sé de Lisboa', 'São Jorge Castle': 'Castelo de São Jorge', 'Jerónimos Monastery': 'Mosteiro dos Jerónimos', 'Church of Santa Engrácia': 'Panteão Nacional National Pantheon',
  'Estrela Basilica': 'Basílica da Estrela', 'Carmo Convent': 'Convento do Carmo', 'Ribeira Palace': 'Paço da Ribeira', 'Praça do Comércio': 'Terreiro do Paço Commerce Square',
  'Rua Augusta Arch': 'Arco da Rua Augusta', 'Santa Justa Lift': 'Elevador de Santa Justa', '25 de Abril Bridge': 'Ponte 25 de Abril Ponte Salazar', 'Vasco da Gama Bridge': 'Ponte Vasco da Gama',
  'Christ the King': 'Cristo Rei', 'São Bento Palace': 'Palácio de São Bento Assembleia da República', 'Palace of Ajuda': 'Palácio da Ajuda', 'Belém Palace': 'Palácio de Belém',
  'Palace of Queluz': 'Palácio de Queluz', 'Tejo Power Station': 'Central Tejo', 'Belém Cultural Center': 'Centro Cultural de Belém CCB', 'Lisbon Oceanarium': 'Oceanário de Lisboa',
  'Oriente Station': 'Gare do Oriente', 'MEO Arena': 'Altice Arena Pavilhão Atlântico', 'Royal Hospital of All Saints': 'Hospital de Todos os Santos', 'Campo Pequeno Bullring': 'Praça de Touros do Campo Pequeno',
  'Little Hagia Sophia': 'Küçük Ayasofya', 'Palace of the Porphyrogenitus': 'Tekfur Sarayı',
  Beijing: 'City of Beijing Peking Beiping Peiping Khanbaliq Dadu Zhongdu Yanjing Ji Forbidden City', 'Hall of Supreme Harmony': 'Taihedian Forbidden City',
  'Gate of Heavenly Peace': 'Tiananmen', 'Meridian Gate': 'Wumen', 'Hall of Prayer for Good Harvests': 'Qiniandian Temple of Heaven Tiantan', 'Circular Mound Altar': 'Huanqiu',
  'Yonghe Temple': 'Lama Temple Yonghegong', Zhengyangmen: 'Qianmen', 'Tower of Buddhist Incense': 'Summer Palace Foxiangge Yiheyuan', 'White Dagoba of Beihai': 'Beihai Park',
  'National Stadium': 'Bird\'s Nest', 'National Aquatics Center': 'Water Cube', 'National Centre for the Performing Arts': 'NCPA Egg Opera House', 'CITIC Tower': 'China Zun',
  Amsterdam: 'City of Amsterdam Amstelredam Amstelledamme Mokum', 'Royal Palace': 'Paleis op de Dam Koninklijk Paleis Town Hall Stadhuis', 'Nieuwe Kerk': 'New Church',
  'Oude Kerk': 'Old Church', Waag: 'Sint Antoniespoort Weigh House', 'Portuguese Synagogue': 'Esnoga Portugese Synagoge', 'Amsterdam Centraal': 'Central Station Centraal Station',
  'Anne Frank House': 'Anne Frank Huis Achterhuis', 'Beurs van Berlage': 'Exchange of Berlage', 'Rembrandt House': 'Rembrandthuis', 'Johan Cruijff ArenA': 'Amsterdam Arena Ajax',
  Hanoi: 'City of Hanoi Hà Nội Ha Noi Thăng Long Thang Long Đông Kinh Tonkin Kẻ Chợ Ke Cho Đại La Dai La Tống Bình Tong Binh Đông Đô',
  'Cổ Loa': 'Co Loa citadel Loa Thành An Dương Vương', 'Temple of Literature': 'Văn Miếu Van Mieu Quốc Tử Giám Quoc Tu Giam', 'One Pillar Pagoda': 'Chùa Một Cột Chua Mot Cot Diên Hựu',
  'Hoàn Kiếm Lake': 'Hoan Kiem Sword Lake Hồ Gươm Ho Guom Lục Thủy', 'Long Biên Bridge': 'Long Bien Paul Doumer bridge', 'Flag Tower of Hanoi': 'Cột cờ Hà Nội Cot co',
  'Ho Chi Minh Mausoleum': 'Lăng Chủ tịch Hồ Chí Minh Lang Bac', 'Kính Thiên Palace': 'Kinh Thien Imperial Citadel of Thăng Long Hoàng thành',
  "St. Joseph's Cathedral": 'Nhà thờ Lớn Nha tho Lon Hanoi cathedral', 'Hanoi Opera House': 'Nhà hát Lớn Nha hat Lon', 'Trấn Quốc Pagoda': 'Tran Quoc Khai Quốc',
  Nara: 'City of Nara Heijō-kyō Heijo-kyo Heijokyo Nanto Yamato', Daibutsuden: 'Great Buddha Hall Todaiji Tōdai-ji Daibutsu', 'Five-storey pagoda of Kōfuku-ji': 'Kofukuji pagoda',
  'Kondō of Hōryū-ji': 'Horyuji Hōryū-ji Ikaruga', 'Kondō of Tōshōdai-ji': 'Toshodaiji', 'East pagoda of Yakushi-ji': 'Yakushiji', 'Kasuga Taisha': 'Kasuga shrine Kasugataisha',
  Suzakumon: 'Heijo palace Heijō-kyū Heijokyu', 'Gosashi kofun': 'Saki tombs Jingū', 'Keep of Kōriyama castle': 'Koriyama castle Yamato-Koriyama',
  Prague: 'City of Prague Praha Prag', 'St Vitus Cathedral': 'Katedrála svatého Víta Prague Castle Pražský hrad', 'Old Town Bridge Tower': 'Staroměstská mostecká věž Charles Bridge Karlův most',
  'Church of Our Lady before Týn': 'Týnský chrám Tyn Church', 'Old Town Hall Tower': 'Astronomical clock Orloj Staroměstská radnice', 'Powder Tower': 'Prašná brána',
  'Municipal House': 'Obecní dům', 'National Museum': 'Národní muzeum', 'National Theatre': 'Národní divadlo', 'Dancing House': 'Tančící dům Fred and Ginger',
  'Žižkov Television Tower': 'Žižkovský vysílač', 'Petřín Lookout Tower': 'Petřínská rozhledna', 'Old New Synagogue': 'Staronová synagoga Altneuschul',
  'Wallenstein Palace': 'Valdštejnský palác', Clementinum: 'Klementinum', 'Vladislav Hall': 'Vladislavský sál', 'Strahov Monastery': 'Strahovský klášter',
  'Queen Anne\'s Summer Palace': 'Letohrádek královny Anny Belvedere', 'Industrial Palace': 'Průmyslový palác', 'Trade Fair Palace': 'Veletržní palác',
  'Prague Main Station': 'Praha hlavní nádraží Wilson Station', 'Emmaus Monastery': 'Emauzy Na Slovanech', 'Lesser Town Bridge Towers': 'Malostranské mostecké věže',
  Kyoto: 'City of Kyoto Kyōto Heian-kyō Heiankyo Miyako Kyo Saikyo', Kinkaku: 'Golden Pavilion Kinkaku-ji Rokuon-ji', Ginkaku: 'Silver Pavilion Ginkaku-ji Jisho-ji',
  'Kiyomizu-dera': 'Kiyomizudera', 'Sanjūsangen-dō': 'Sanjusangendo Rengeō-in', 'Five-storey pagoda of Tō-ji': 'Toji pagoda', 'Phoenix Hall of Byōdō-in': 'Byodoin Hoodo Uji',
  'Fushimi Inari shrine': 'Fushimi Inari Taisha', Daigokuden: 'Heian palace Daidairi', Rashōmon: 'Rajomon Rashomon', 'Keep of Nijō castle': 'Nijo castle Nijo-jo',
  'Mausoleum of Mao Zedong': 'Chairman Mao Memorial Hall', 'Great Fountain of the Old Summer Palace': 'Yuanmingyuan Dashuifa', 'Drum Tower': 'Gulou', 'Bell Tower': 'Zhonglou',
  Moscow: 'City of Moscow Moskva Москва Muscovy Kremlin', "Saint Basil's Cathedral": 'Cathedral of Vasily the Blessed Intercession Pokrovsky', "Lenin's Mausoleum": 'Lenin Mausoleum',
  GUM: 'Upper Trading Rows State Department Store', 'Ivan the Great Bell Tower': 'Ivan Veliky', 'Spasskaya Tower': 'Saviour Tower Kremlin clock', 'Dormition Cathedral': 'Assumption Cathedral Uspensky',
  'Moscow State University': 'MGU MSU Lomonosov Seven Sisters', 'Shukhov Tower': 'Shabolovka radio tower', 'Federation Tower': 'Moscow City', 'White House': 'House of Government Moscow',
  'Lubyanka Building': 'KGB FSB', 'Hotel Rossiya': 'Rossiya Hotel Zaryadye', 'Bolshoi Theatre': 'Bolshoy', 'Novodevichy Convent': 'Novodevichy Monastery', 'Sukharev Tower': 'Sukharevskaya',
  "Xi'an": "City of Xi'an Xian Sian Chang'an Changan Daxing Jingzhao Fengyuan Xijing", 'Big Wild Goose Pagoda': 'Giant Wild Goose Pagoda Dayanta',
  'Small Wild Goose Pagoda': 'Xiaoyanta Jianfu Temple', 'Hanyuan Hall': 'Daming Palace', 'Front Hall of the Weiyang Palace': 'Weiyang Palace', 'Front hall of the Epang Palace': 'Afang Palace Epanggong',
  'Yongning Gate': 'South Gate Nanmen', 'Anding Gate': 'West Gate Ximen', 'Changle Gate': 'East Gate Dongmen', 'Anyuan Gate': 'North Gate Beimen', 'Stele Forest': 'Beilin',
  'Great Mosque': 'Huajue Lane Mosque', 'Banpo Museum': 'Banpo Neolithic Village',
  Vienna: 'City of Vienna Wien Vindobona Wenia Bécs Vídeň Ring Ringstrasse', "St Stephen's Cathedral": 'Stephansdom Steffl', 'Neue Burg': 'Hofburg Heldenplatz',
  'Schönbrunn Palace': 'Schloss Schönbrunn', 'Upper Belvedere': 'Oberes Belvedere', 'Lower Belvedere': 'Unteres Belvedere', 'State Opera': 'Staatsoper Vienna Opera',
  'City Hall': 'Rathaus', Parliament: 'Parlament Reichsrat', Riesenrad: 'Giant Ferris Wheel Prater', 'Kunsthistorisches Museum': 'Museum of Art History KHM',
  'Natural History Museum': 'Naturhistorisches Museum NHM', Karlskirche: "St Charles's Church", 'State Hall of the National Library': 'Prunksaal Hofbibliothek',
  Donauturm: 'Danube Tower', Ringturm: 'Wiener Städtische', 'Church of St Leopold at Steinhof': 'Kirche am Steinhof Otto Wagner', 'Postal Savings Bank': 'Postsparkasse',
  'Vienna International Centre': 'UNO City United Nations', 'Spittelau incinerator': 'Müllverbrennungsanlage Spittelau', 'Karl-Marx-Hof': 'Gemeindebau council housing',
  'Flak tower in the Augarten': 'Flakturm', 'Flak tower in Arenbergpark': 'Flakturm', 'Flak tower at the Stiftskaserne': 'Flakturm', 'Haus des Meeres': 'Flakturm Esterhazypark',
  Cusco: 'Cuzco Qosqo Qusqu Inca capital', Coricancha: 'Qorikancha Qurikancha Koricancha Temple of the Sun', 'Santo Domingo': 'Church and Convent of Santo Domingo Cusco',
  Sacsayhuamán: 'Saqsaywaman Saksaywaman Sacsahuaman', Muyuqmarka: 'Muyucmarca Muyuq Marka', "Q'enqo": 'Qenqo Kenko Qenko', 'Amaru Marka Wasi': 'Temple of the Moon Templo de la Luna',
  'Cusco Cathedral': 'Catedral del Cusco', 'La Compañía': 'Iglesia de la Compañía de Jesús', Qasana: 'Cassana Casana', Kusicancha: 'Kusikancha Cusicancha', 'Puka Pukara': 'Puca Pucara',
  'Palace of Inca Roca': 'Hatun Rumiyoc twelve-angled stone', 'Monument to Pachacuti': 'Pachacutec Pachacuteq', 'Estadio Garcilaso': 'Estadio Inca Garcilaso de la Vega',
  Damascus: 'City of Damascus Dimashq Dimashk al-Sham Sham Damas Damaskus دمشق', 'Umayyad Mosque': 'Great Mosque of Damascus Jami al-Umawi', 'Mausoleum of Saladin': 'Tomb of Saladin Salah al-Din',
  'Roman arch on Straight Street': 'Via Recta Straight Street', 'Midhat Pasha Souq': 'Straight Street Via Recta Souq Tawil', 'Bab Tuma': 'Bab Touma Gate of Thomas', 'Al-Hamidiyah Souq': 'Hamidiyya Souq Hamidiye',
  'Nur al-Din Bimaristan': 'Maristan Nuri hospital', 'Sulaymaniyya Takiyya': 'Tekkiye Takiyya Sulaymaniyya', 'Azm Palace': 'Qasr al-Azm', "Khan As'ad Pasha": 'Khan Asad Pasha',
  'Hejaz railway station': 'Hijaz station', 'Tishreen Palace': 'Teshreen', "People's Palace": 'Qasr al-Shaab Presidential palace', 'Masts on Qasioun': 'Mount Qasioun Jabal Qasyun',
  'St Petersburg': 'City of Saint Petersburg Sankt-Peterburg Санкт-Петербург Petrograd Leningrad Piter Petersburg Nyen Nyenschantz Nevanlinna',
  'Winter Palace': 'Hermitage Museum Zimny Dvorets', 'Peter and Paul Cathedral': 'Petropavlovsky Peter and Paul Fortress', "Saint Isaac's Cathedral": 'Isaakievsky Sobor St Isaac',
  'Kazan Cathedral': 'Kazansky Sobor', 'Church of the Saviour on Spilled Blood': 'Church of the Resurrection Spas na Krovi', 'Smolny Cathedral': 'Smolny Convent Resurrection',
  'Bronze Horseman': 'Monument to Peter the Great Thunder Stone', Kunstkamera: 'Museum of Anthropology and Ethnography', 'Stock Exchange': 'Bourse Exchange Naval Museum',
  'Lakhta Center': 'Lakhta Tower Gazprom', 'Krestovsky Stadium': 'Gazprom Arena Zenit Arena', 'Cruiser Aurora': 'Avrora', 'Mariinsky Theatre': 'Kirov Theatre',
  'Bolshoy Dom': 'Big House NKVD KGB', 'Mikhailovsky Castle': "Engineers' Castle Saint Michael's Castle", 'Twelve Collegia': 'Saint Petersburg State University',
  'Trinity Cathedral of the Alexander Nevsky Lavra': 'Alexander Nevsky Monastery', 'Singer House': 'House of Books Dom Knigi Zinger', 'Saint Petersburg Mosque': 'Cathedral Mosque',
  Landskrona: 'Landskron Swedish fort', 'Datsan Gunzechoinei': 'Buddhist temple',
  Fez: 'City of Fez Fes Fès Fas Faas Madinat Fas فاس', 'Qarawiyyin Mosque': 'Al-Qarawiyyin Karaouine Quaraouiyine University of al-Qarawiyyin القرويين',
  'Zawiya of Moulay Idris II': 'Moulay Idriss II Mausoleum Shrine', 'Mosque of the Andalusians': 'Al-Andalus Mosque Andalusiyyin Jamaa al-Andalus',
  'Bou Inania Madrasa': 'Bou Inaniya Medersa Bouanania', 'Al-Attarine Madrasa': 'Attarin Medersa', 'Chouara Tannery': 'Chouwara Tanneries Dar Dbagh',
  'Bab Bou Jeloud': 'Bab Boujloud Blue Gate', 'Dar al-Makhzen': 'Royal Palace of Fez Dar el-Makhzen', 'Great Mosque of Fes el-Jdid': 'Fes Jdid Fez Jdid New Fez',
  'Saffarin Madrasa': 'Seffarine Medersa', 'Cherratine Madrasa': 'Chrratine Rachidia Medersa', 'Borj Nord': 'Burj al-Shamal', 'Borj Sud': 'Burj al-Janub',
  Stockholm: 'City of Stockholm Holmia Tukholma Gamla stan Staden mellan broarna', 'Tre Kronor': 'Three Crowns castle Slottet Tre Kronor',
  'Stockholm Palace': 'Royal Palace Kungliga slottet Stockholms slott', Storkyrkan: 'Stockholm Cathedral Church of Saint Nicholas Sankt Nikolai kyrka',
  'German Church': 'Tyska kyrkan Saint Gertrude', 'Riddarholmen Church': 'Riddarholmskyrkan Greyfriars Gråbrödraklostret', 'House of Nobility': 'Riddarhuset',
  'Stock Exchange Building': 'Börshuset Nobel Prize Museum Swedish Academy', 'Stockholm City Hall': 'Stadshuset Blue Hall', 'Stockholm Concert Hall': 'Konserthuset',
  'Hötorget buildings': 'Hötorgsskraporna Hötorgscity', 'Kaknäs Tower': 'Kaknästornet', 'Avicii Arena': 'Globen Ericsson Globe Globe Arena',
  'Katarina Church': 'Katarina kyrka', 'Klara Church': 'Klara kyrka', 'Saint James\'s Church': 'Sankt Jakobs kyrka', 'Vasa Museum': 'Vasamuseet Wasa',
  Vasa: 'Wasa warship regalskeppet', 'Nordic Museum': 'Nordiska museet', 'Stockholm Public Library': 'Stadsbiblioteket Asplund', 'Stockholm Olympic Stadium': 'Stadion',
  'Royal Swedish Opera': 'Kungliga Operan', 'Gustav III\'s Opera': 'Gustav III:s operahus', 'Royal Dramatic Theatre': 'Dramaten', 'Drottningholm Palace': 'Drottningholms slott',
  'Copper Tents': 'Koppartälten Haga', 'Woodland Crematorium': 'Skogskyrkogården Woodland Cemetery', 'Stockholm City Museum': 'Stadsmuseet Södra stadshuset',
  'Holy Spirit House': 'Helgeandshuset', 'Blackfriars convent': 'Svartbrödraklostret Dominicans', 'Convent of Saint Clare': 'Klara kloster',
  Bangkok: 'City of Bangkok Krung Thep Maha Nakhon Krung Thep กรุงเทพมหานคร Bang Kok Thonburi Rattanakosin', 'Wat Arun': 'Temple of Dawn Wat Chaeng Wat Makok',
  'Wat Phra Kaew': 'Temple of the Emerald Buddha Grand Palace', 'Wat Pho': 'Wat Phra Chettuphon Temple of the Reclining Buddha', 'Golden Mount': 'Phu Khao Thong Wat Saket',
  'Loha Prasat': 'Metal Castle Wat Ratchanatdaram', 'Wat Benchamabophit': 'Marble Temple', 'Giant Swing': 'Sao Ching Cha', 'Bangkok Railway Station': 'Hua Lamphong',
  'Wat Traimit': 'Temple of the Golden Buddha', 'City Pillar Shrine': 'Lak Mueang', 'Sappaya-Sapasathan': 'Parliament House of Thailand', 'King Power MahaNakhon': 'MahaNakhon',
  'Fort of Bangkok': 'French fort Siege of Bangkok', 'Chakri Maha Prasat': 'Grand Palace throne hall',
  Berlin: 'City of Berlin Cölln Kölln Spree-Athen East Berlin West Berlin Ost-Berlin West-Berlin Berlin Wall Mauer',
  "St Nicholas' Church": 'Nikolaikirche Nikolaiviertel', "St Mary's Church": 'Marienkirche', 'Franciscan Friary Church': 'Franziskaner-Klosterkirche Graues Kloster',
  'Julius Tower': 'Juliusturm', 'Spandau Citadel': 'Zitadelle Spandau', 'Köpenick Palace': 'Schloss Köpenick',
  'Humboldt Forum': 'Berliner Schloss Stadtschloss Berlin Palace City Palace', 'Palace of the Republic': 'Palast der Republik', 'Berlin Cathedral': 'Berliner Dom',
  Zeughaus: 'Arsenal German Historical Museum Deutsches Historisches Museum', 'State Council Building': 'Staatsratsgebäude',
  'Brandenburg Gate': 'Brandenburger Tor Quadriga', 'Humboldt University': 'Humboldt-Universität Prince Henry Palace', 'Neue Wache': 'New Guardhouse',
  "St Hedwig's Cathedral": 'Sankt-Hedwigs-Kathedrale', 'Konzerthaus Berlin': 'Schauspielhaus Gendarmenmarkt', 'French Dome': 'Französischer Dom',
  'German Dome': 'Deutscher Dom', 'Checkpoint Charlie': 'Friedrichstraße border crossing',
  'Gestapo headquarters': 'Topography of Terror Topographie des Terrors Prinz-Albrecht-Straße', 'Gropius Bau': 'Martin-Gropius-Bau',
  'Detlev-Rohwedder-Haus': 'Reich Air Ministry Reichsluftfahrtministerium', 'New Reich Chancellery': 'Neue Reichskanzlei Hitler', 'Anhalter Bahnhof': 'Anhalt Station',
  Reichstag: 'Bundestag Reichstagsgebäude Parliament', 'Federal Chancellery': 'Bundeskanzleramt', 'Berlin Hauptbahnhof': 'Central Station Lehrter Bahnhof',
  'Victory Column': 'Siegessäule Goldelse', 'Bellevue Palace': 'Schloss Bellevue', 'Memorial to the Murdered Jews of Europe': 'Holocaust Memorial Holocaust-Mahnmal',
  'Red Town Hall': 'Rotes Rathaus', Fernsehturm: 'Television Tower TV tower Alex Alexanderplatz', 'New Synagogue': 'Neue Synagoge Oranienburger Straße',
  Tränenpalast: 'Palace of Tears Friedrichstraße station', 'Oberbaum Bridge': 'Oberbaumbrücke',
  'Kaiser Wilhelm Memorial Church': 'Kaiser-Wilhelm-Gedächtniskirche Gedächtniskirche hollow tooth', 'Europa-Center': 'Europa Center', KaDeWe: 'Kaufhaus des Westens',
  'Rathaus Schöneberg': 'Schöneberg Town Hall Ich bin ein Berliner', 'Tempelhof Airport': 'Flughafen Tempelhof airlift',
  'Charlottenburg Palace': 'Schloss Charlottenburg', Olympiastadion: 'Olympic Stadium', Funkturm: 'Radio Tower', 'International Congress Centre': 'ICC',
  'AEG turbine factory': 'AEG-Turbinenfabrik Behrens', 'Tegel Airport': 'Flughafen Tegel Otto Lilienthal', 'Haus des Lehrers': 'House of the Teacher',
  Philharmonie: 'Berlin Philharmonic Scharoun', 'Pergamon Museum': 'Pergamonmuseum Museum Island Museumsinsel',
  'Soviet War Memorial in Treptower Park': 'Sowjetisches Ehrenmal Treptow',
  Madrid: 'City of Madrid Mayrit Magerit Majrit Villa y Corte', 'Royal Palace of Madrid': 'Palacio Real Palacio de Oriente', 'Alcázar of Madrid': 'Real Alcázar',
  'Prado Museum': 'Museo del Prado', 'Palacio de Cibeles': 'Palacio de Comunicaciones Ayuntamiento City Hall', 'Telefónica Building': 'Edificio Telefónica',
  'Santiago Bernabéu Stadium': 'Bernabeu Real Madrid', 'Metropolitano Stadium': 'Wanda Metropolitano Atlético', Torrespaña: 'Pirulí', 'Torre Moeve': 'Torre Cepsa Torre Foster Torre Caja Madrid',
  'Torre Emperador Castellana': 'Torre Espacio', 'Gate of Europe, east tower': 'Torres KIO Puerta de Europa', 'Gate of Europe, west tower': 'Torres KIO Puerta de Europa',
  'Royal House of the Post Office': 'Real Casa de Correos Puerta del Sol', 'Palacio de las Cortes': 'Congreso de los Diputados Congress', 'Hall of Realms': 'Salón de Reinos',
  'General Hospital of Madrid': 'Museo Reina Sofía Hospital de San Carlos Edificio Sabatini', 'Palacio de Villahermosa': 'Museo Thyssen-Bornemisza', 'Temple of Debod': 'Templo de Debod',
  'Palace of the Buen Retiro': 'Palacio del Buen Retiro', 'Air Ministry': 'Cuartel General del Ejército del Aire Ministerio del Aire', 'Almudena Cathedral': 'Catedral de la Almudena',
  'Monastery of the Incarnation': 'Encarnación', 'Fountain of Cybele': 'Cibeles', 'Atocha station': 'Estación de Atocha Mediodía', 'Estación del Norte': 'Príncipe Pío',
};

/** Letters that no accent makes, as a reader without them types them. */
const PLAIN: Record<string, string> = { đ: 'd', ð: 'd', ı: 'i', ł: 'l', ø: 'o', æ: 'ae', œ: 'oe', ß: 'ss', þ: 'th' };

/** Small letters without accents, with one space before each word. */
export const fold = (text: string) =>
  ` ${text.normalize('NFD').replace(/\p{M}|\p{Lm}|['’‘]/gu, '').toLowerCase().replace(/[đðıłøæœßþ]/g, (letter) => PLAIN[letter]!).replace(/[^\p{L}\p{N}]+/gu, ' ').trim()}`;

/** A name a state had, from states.json. */
export type StateTime = [
  polity: number,
  name: string,
  /** The first and last years it was on the map. The last is null for today. */
  spans: [first: number, last: number | null][],
  /** A year when it was largest, and the middle, width and height in kilometres of its land then. */
  largest: number,
  place: [lon: number, lat: number, width: number, height: number],
];

export interface FoundState {
  kind: 'state';
  spans: StateTime[2];
  largest: number;
  place: StateTime[4];
}

/** The year to show a state at: the one on the map if it was there, or else when it was largest. */
export const yearFor = ({ spans, largest }: FoundState, year: number) =>
  (spans.some(([first, last]) => year >= first && (last === null || year <= last)) ? year : largest);

/** A city, or a landmark in it. */
export interface FoundLandmark {
  kind: 'landmark';
  /** The city's id and name. */
  city: string;
  cityName: string;
  /** Null for the city itself. */
  landmark: Landmark | null;
}

export interface Entry {
  group: 'commanders' | 'countries' | 'states' | 'landmarks' | 'places' | 'wars' | 'steps';
  name: string;
  /** What choosing it opens: a story, a state, or a place on the map. */
  to: Story | FoundState | FoundPlace | FoundLandmark;
  /** The war of the entry, or of the step. */
  war?: WarEntry;
  /** A step's date, as the source writes it. */
  written?: string;
  commander?: CommanderEntry;
  /** What the search reads. */
  folded: string;
}

export interface Index {
  countries: Record<string, unknown>;
  commanders: readonly CommanderEntry[];
  states: readonly StateTime[];
  places: readonly FoundPlace[];
  wars: readonly WarEntry[];
  steps: readonly StepLine[][];
  cities: readonly CityIndex[];
}

/** Everything that can be found, in the order it is listed. */
export function entriesOf({ countries, commanders, states, places, wars, steps, cities }: Index, countryName: (code: string) => string): Entry[] {
  return [
    ...commanders.map((commander): Entry => ({
      group: 'commanders', name: commander.name, commander, folded: fold(commander.name), to: { kind: 'commander', id: commander.id, step: null },
    })),
    ...Object.keys(countries).map((code): Entry => {
      const name = countryName(code);
      return { group: 'countries', name, folded: fold(`${name} ${OTHER_NAMES[code] ?? ''}`), to: { kind: 'country', id: code, step: null } };
    }).sort((a, b) => a.name.localeCompare(b.name)),
    ...states.map(([, name, spans, largest, place]): Entry => (
      { group: 'states', name, folded: fold(`${name} ${OTHER_STATE_NAMES[name] ?? ''}`), to: { kind: 'state', spans, largest, place } }
    )).sort((a, b) => a.name.localeCompare(b.name)),
    ...cities.flatMap((city) => [{ name: city.name, landmark: null, also: (city.names ?? []).map(({ name }) => name).join(' ') }, ...city.landmarks.map((landmark) => ({ name: landmark.name, landmark, also: landmark.earlier?.name ?? '' }))].map(({ name, landmark, also }): Entry => (
      { group: 'landmarks', name, folded: fold(`${name} ${also} ${OTHER_LANDMARK_NAMES[name] ?? ''}`), to: { kind: 'landmark', city: city.id, cityName: city.name, landmark } }
    ))),
    ...places.map((place): Entry => ({ group: 'places', name: place.name, folded: fold(`${place.name} ${OTHER_PLACE_NAMES[place.name] ?? ''}`), to: place })),
    ...wars.map((war): Entry => ({ group: 'wars', name: war.name, war, folded: fold(war.name), to: { kind: 'war', id: war.id, step: 0 } })),
    ...wars.flatMap((war, i) => (steps[i] ?? []).map(([name, written], step): Entry => (
      { group: 'steps', name, war, written, folded: fold(name), to: { kind: 'war', id: war.id, step } }
    ))),
  ];
}

/** The groups listed before anything is typed. */
const BROWSED: ReadonlySet<Entry['group']> = new Set(['commanders', 'countries']);

/** The most of one group that are listed. */
const MOST = 20;

export interface Found {
  group: Entry['group'];
  entries: Entry[];
  /** How many more there are. */
  more: number;
}

/**
 * The entries with a word that starts with each word of the query, by group. Those whose
 * name starts with the query come first. An empty query lists all commanders and countries.
 */
export function find(entries: readonly Entry[], query: string): Found[] {
  const wanted = fold(query);
  const words = wanted.trim().split(' ').map((word) => ` ${word}`);
  const groups = new Map<Entry['group'], [first: Entry[], rest: Entry[]]>();
  for (const entry of entries) {
    if (wanted === ' ' ? !BROWSED.has(entry.group) : !words.every((word) => entry.folded.includes(word))) continue;
    if (!groups.has(entry.group)) groups.set(entry.group, [[], []]);
    groups.get(entry.group)![entry.folded.startsWith(wanted) ? 0 : 1].push(entry);
  }
  return [...groups].map(([group, [first, rest]]) => {
    const all = [...first, ...rest];
    const shown = wanted === ' ' ? all : all.slice(0, MOST);
    return { group, entries: shown, more: all.length - shown.length };
  });
}
