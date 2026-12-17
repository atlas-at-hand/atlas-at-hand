"""Fossil and modern pollen of northern Africa and Arabia, with each pollen type's range (NAMPHORA, Solano et al. 2026).

The Zenodo archive is a copy of the GitHub repository in which every CSV file is a Git LFS pointer: the name and SHA-256
of the real file, which GitHub serves. So the archive comes first, and the files the atlas reads come from GitHub's LFS
store at the same tag. `lfs_oids` reads the pointers, and a test checks every file against them.

Quirks are in the source-import skill.
"""

from __future__ import annotations

import csv
import io
import re
import zipfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from atlas.fetch import Download

SOURCE_ID = "namphora-0.3"
ARCHIVE = "NAMPHORA_database-NAMPHORA_v.0.3.zip"
# The folder at the top of the archive, from the commit of the tag.
ROOT = "Irene131998-NAMPHORA_database-68510d2"
LFS = "https://media.githubusercontent.com/media/Irene131998/NAMPHORA_database/NAMPHORA_v.0.3"
SITES = "metadata/pollen_data/database.csv"
AFFINITY = "data/processed_data/taxonomy/phytogeographic_affinity_list.csv"
HABIT = "data/processed_data/taxonomy/habit_list.csv"
FROM_AUTHORS = "metadata/pollen_data/pollen_data_received_from_authors_information.csv"
PERCENTAGES = "data/processed_data/pollen_data/{kind}/harmonised_percentages/{site}.csv"

# The records on land between 7.5 N and 31.5 N, from the Atlantic to the Gulf of Oman, with data. Left out are the cores from
# the sea, whose pollen the wind brought from far away, and three records that hold a copy of another one's samples:
# Tiguent_Mauritania (Tigalmamine in Morocco, with cedar), South_west_Fourtchiak_Chad (South El Obeid in Sudan) and
# Mowo_Cameroon (Mouskorbe in Chad). `selected` makes the lists again from the site list.
FOSSIL = (
    "Adrar_Bous_Niger", "Air_Niger", "Al_Balid_1_Oman", "Al_Balid_2_Oman", "Al_Hawa_Yemen", "Amara_West_Sudan",
    "Amekni_Algeria", "Anambe_Senegal", "Angela_Kete_Chad", "Atakor_Algeria", "Badda_bog_Ethiopia",
    "Baie_Saint_Jean_Mauritania", "Bemba_Yanga_Mali", "Bilgoy_Chad", "Bir_Atrun_Sudan", "Bogue_Senegal", "Chemchane_Mauritania",
    "Danka_Valley_Ethiopia", "Dega_Sala_Ethiopia", "Dhofar_Oman", "Diogo_1_Senegal", "Diogo_2_Senegal", "Ein_Gedi_Israel",
    "Ein_Ziq_Israel", "El_Atrun_Sudan", "Emi_Koussi_2_Chad", "Emi_Koussi_Chad", "Enneri_Achelouma_10_Niger",
    "Enneri_Achelouma_10a_Niger", "Enneri_Achelouma_11_Niger", "Enneri_Achelouma_12_Niger", "Enneri_Achelouma_13_Niger",
    "Enneri_Achelouma_15_Niger", "Enneri_Achelouma_9_Niger", "Enneri_Bardague_2_Chad", "Enneri_Bardague_Chad",
    "Enneri_Serde_Chad", "Fayium_Oasis_Egypt", "Filim_Oman", "Gabrong_Chad", "Gobero_1_Niger", "Gobero_2_Niger",
    "Groumoi_Cameroon", "Haroa_Israel", "Hassi_Meniet_Algeria", "Hayla_Cave_Somaliland", "I_n_Ecker_Algeria",
    "I_n_Itinen_Algeria", "In_Taharin_TH94_Libya", "Jikariya_Nigeria", "Kaigama_Nigeria", "Kajemarum_Oasis_Nigeria",
    "Kamala_Chad", "Kaortchi_Chad", "Khant_Senegal", "Khor_FB_Qatar", "Khor_M_Qatar", "Kouka_Chad", "Kuluwu_Oasis_Nigeria",
    "Kwar_Jaramah_Oman", "La_Calderilla_Spain", "Lake_Abiyata_ABIJATA_Ethiopia", "Lake_Abiyata_ABIYATA_AB5CV_Ethiopia",
    "Lake_Abiyata_ABIYATA_Ethiopia", "Lake_Bal_Nigeria", "Lake_Chad", "Lake_Guiers_1_Senegal", "Lake_Guiers_2_Senegal",
    "Lake_Hardibo_Ethiopia", "Lake_Hayk_Ethiopia", "Lake_Langeno_LC_Ethiopia", "Lake_Qarun_Egypt", "Lake_Rkiz_Mauritania",
    "Lake_Tilla_Nigeria", "Lake_Yoa_Chad", "Lodoba_Chad", "Lompoul_Senegal", "Mandi_Chad", "Mangrove_Suwayh_1_Oman",
    "Mangrove_Suwayh_2_Oman", "Mare_de_Kissi_Burkina_Fasso", "Mare_Oursi_Burkina_Faso", "Mashabe_Sade_Israel", "Mboro_Senegal",
    "Messak_Settafet_Lybia", "Mont_Badda_Ethiopia", "Mouskorbe_Chad", "Mundafan_Saudi_Arabia", "Nahal_Boqer_66_Israel",
    "Nemra_Chad", "Nile_Delta_S2_Egypt", "Nile_Delta_S6_Egypt", "Nile_Delta_S7_Egypt", "Nile_Delta_S8_Egypt",
    "North_Dilling_Sudan", "Ogo_Senegal", "Ouanofou_Chad", "Oued_Outoul_Algeria", "Oyo_Sudan", "Potou_Senegal",
    "Ravin_Mouche_Mali", "Rawri_1_Oman", "Rawri_2_Oman", "Sai_island_Sudan", "Salut_Oman", "Saqqara_Egypt",
    "Selima_oasis_Sudan", "Site_36_Qatar", "Sonjokoya_Sudan", "South_El_Obeid_Sudan", "St_Louis_Senegal", "Sumhuran_Oman",
    "Taessa_Algeria", "Takarkori_Rock_Shelter_Libya", "Tan_Tartait_Algeria", "Tarso_Yega_1_Chad", "Tarso_Yega_2_Chad",
    "Tayma_Saudi_Arabia", "TH113_Libya", "TH120_Libya", "TH124_Libya", "TH125_Libya", "TH129_Libya", "TH85_Libya", "TH88_Libya",
    "Thiaye_Senegal", "Tjeri_Chad", "Tjolumi_Chad", "Touba_Diaye_Senegal", "Trou_au_Natron_1_Chad", "Trou_au_Natron_2_Chad",
    "Uan_Afuda_Libya", "Uan_Amil_Libya", "Uan_Muhuggiag_Libya", "Uan_tabu_Libya", "Uan_Telocat_Libya", "Wadi_Kurkur_Egypt",
    "Wadi_Sana_Yemen", "Wadi_Shati_Libya", "Webi_Schebelli_Ethiopia", "Wenchi_Ethiopia", "Yebbi_Bou_Chad", "Yogoum_Chad",
)
# The modern samples on land between the equator and 37 N, from 20 W to 62 E, which tell what each kind of pollen looks like today.
MODERN = (
    "098-10_Oman", "098-11_Oman", "098-17_Oman", "098-18_Oman", "098-24_Oman", "098-25_Oman", "098-26_Oman", "098-27_Oman",
    "098-2b_Oman", "098-35_Oman", "098-36_Oman", "098-3b_Oman", "098-40_Oman", "098-41_Oman", "098-42_Oman", "098-47_Oman",
    "098-50_Oman", "098-51_Oman", "098-53_Oman", "098-54_Oman", "098-55_Oman", "098-6_Oman", "098-8_Oman", "098-9_Oman",
    "099-12_Oman", "099-12b_Oman", "099-13_Oman", "099-14b_Oman", "099-15_Oman", "099-19_Oman", "107-2b_Dhofar_Oman",
    "108-1b_Dhofar_Oman", "135-1_Dhofar_Oman", "135-2_Dhofar_Oman", "135-3_Dhofar_Oman", "136-1_Dhofar_Oman",
    "Algeria_Hoggar_DZ01", "Algeria_Hoggar_DZ02", "Algeria_Hoggar_DZ10", "Algeria_Hoggar_DZ11", "Algeria_Hoggar_DZ12",
    "Algeria_Hoggar_DZ13", "Algeria_Hoggar_DZ14", "Algeria_Hoggar_Irafizene", "Bandia_Senegal", "BKO_Nigeria",
    "C1_Camel_Dhofar_Oman", "C1_Nigeria", "C2_Camel_Dhofar_Oman", "Chad_Schulz_APKN_trans_APKN_I",
    "Chad_Schulz_APKN_trans_APKN_IV", "Chad_Schulz_APKN_trans_APKN_XII", "Chad_Schulz_APKN_trans_APKN_XIII",
    "Chad_Ybert_1977_trans", "Chad1_delta_Chad", "Chad2_Eaux_libres_du_Sud_Chad", "Chad3_Yakoua_Archipel_Sud",
    "Chad4_Baga_Sola_8", "Chad5_Grande_Barriere_Chad", "Chad6_Embouchure_Koumadougou", "Chad7_Archipel_du_Nord_Ouest",
    "Chad8_Nguigmi", "Chari_River_Chad", "Dharan_A_Saudi_Arabia", "Dharan_B_Saudi_Arabia", "Dialam_Senegal",
    "Diogo_Senegal_S82-13", "Diogo_Senegal_S82-14", "Diogo_Senegal_S82-15", "Diogo_Senegal_S82-16", "Diogo_Senegal_S82-17",
    "Diogo_Senegal_S82-18", "Diogo_Senegal_S82-19", "Djermaya_Chad", "DM4_Nigeria", "DT4_Nigeria", "Egypt_Saad_1967_trans",
    "GD_Nigeria", "Grande-Barriere_station_168_Chad", "Hajjer_Bigli_Chad", "JEDDAH-D_Saudi_Arabia", "KCO_Nigeria",
    "Khor_FBK3Sa_Qatar", "Khor_M7_Qatar", "Kouiklea_Chad", "Koukou_Chad", "KT_Nigeria", "Latir_Chad", "Malalie_Chad",
    "Mali_Lezine_1990_trans_MALI1V86", "Mali_Lezine_1990_trans_MALI2V86", "Mali_Lezine_1990_trans_MALI3V86",
    "MAU-8802_Mauritania", "NDjamena_Chad", "Niamey_1_Niger", "Niger_Caratini_1988_trans", "Ouadi_Chad",
    "Ouest_Delta_station_186_Chad", "Ouest_Delta_station_30_Chad", "Palm_Terrace_site_1_Jordan", "Palm_Terrace_site_2_Jordan",
    "Palm_Terrace_site_3_Jordan", "Palm_Terrace_site_4_Jordan", "Palm_Terrace_site_5_Jordan", "Palm_Terrace_site_6_Jordan",
    "Petit_Trou_Natron_Chad", "PFD5_Nigeria", "PFU2_Nigeria", "PFU4_Nigeria", "Plateau_Chad", "RaK_01_Saudi_Arabia",
    "RaK_02_Saudi_Arabia", "RaK_03_Saudi_Arabia", "RaK_04_Saudi_Arabia", "RaK_05_Saudi_Arabia", "RaK_06_Saudi_Arabia",
    "RaK_07_Saudi_Arabia", "RaK_08_Saudi_Arabia", "Relict_1_Egypt", "Relict_2_Egypt", "RIHYAD_C_Saudi_Arabia",
    "RIM_1_Mauritania", "RIM_11_Mauritania", "RIM_2_Mauritania", "RIM_3_Mauritania", "RIM_8_Mauritania", "RIM_9_Mauritania",
    "S14-01_Senegal", "S14-04_Senegal", "S14-06_Senegal", "S82-1_Senegal", "S82-16bis_Senegal", "S82-46_Senegal",
    "S82-47_Senegal", "S82-51_Senegal", "S82-53_Senegal", "S82-67_Senegal", "S82-73_Senegal", "S82-77_Senegal",
    "S82-78_Senegal", "S82-79_Senegal", "S83-100_Senegal", "S83-101_Senegal", "S83-102_Senegal", "S83-103_Senegal",
    "S83-115_Senegal", "S83-116_Senegal", "S83-120_Senegal", "S83-122_Senegal", "S83-127_Senegal", "S83-135_Senegal",
    "S83-14_Senegal", "S83-15_Senegal", "S83-150_Senegal", "S83-151_Senegal", "S83-155_Senegal", "S83-165_Senegal",
    "S83-20_Senegal", "S83-25_Senegal", "S83-30_Senegal", "S83-35_Senegal", "S83-4_Senegal", "S83-43_Senegal", "S83-46_Senegal",
    "S83-48_Senegal", "S83-62_Senegal", "S83-65_Senegal", "S83-68_Senegal", "S83-70_Senegal", "S83-75_Senegal",
    "S83-79_Senegal", "S83-8_Senegal", "S83-83_Senegal", "S83-95_Senegal", "S83-96_Senegal", "S83-97_Senegal", "S83-98_Senegal",
    "S83-99_Senegal", "S85_Senegal", "SD1_Nigeria", "Sed_1_Egypt", "Sed_10_Egypt", "Sed_11_Egypt", "Sed_12_Egypt",
    "Sed_13_Egypt", "Sed_14_Egypt", "Sed_15_Egypt", "Sed_16_Egypt", "Sed_17_Egypt", "Sed_18_Egypt", "Sed_2_Egypt",
    "Sed_3_Egypt", "Sed_4_Egypt", "Sed_5_Egypt", "Sed_6_Egypt", "Sed_7_Egypt", "Sed_8_Egypt", "Sed_9_Egypt", "Sil2_Senegal",
    "Site_36_M_104_a_Qatar", "SUD1-1_Sudan", "SUD12-2A_Sudan", "SUD17-2A_Sudan", "SUD19-2B_Sudan", "SUD20-2B_Sudan",
    "SUD21-2B_Sudan", "SUD25-3B_Sudan", "SUD30-3B_Sudan", "SUD3-1_Sudan", "SUD5-1_Sudan", "SUD9-2A_Sudan",
    "Tauber_traps_1_Egypt", "Tauber_traps_2_Egypt", "Tauber_traps_3_Egypt", "Tauber_traps_4_Egypt", "Tauber_traps_5_Egypt",
    "Tin_Tarabine_408-6F_Algeria", "Tin_Timaroudia_408-7F_Algeria", "V15_Senegal", "V16_Senegal", "V17_Senegal", "V18_Senegal",
    "V19_Senegal", "V20_Senegal", "V21_Senegal", "V22_Senegal", "V23_Senegal", "V82_24_Senegal", "V82-1_Senegal",
    "V82-10_Senegal", "V82-11_Senegal", "V82-2_Senegal", "V82-25_Senegal", "V82-26_Senegal", "V82-27_Senegal", "V82-4_Senegal",
    "V82-5_Senegal", "V82-7_Senegal", "V82-8_Senegal", "V83-1_Senegal", "V83-2_Senegal", "V83-3_Senegal", "V83-4_Senegal",
    "V83-5_Senegal", "V83-7_Senegal", "V83-NP_Senegal", "WP18_Dhofar_Oman", "WP19_Dhofar_Oman", "WP45-2_Dhofar_Oman",
    "WP48-1B_Dhofar_Oman", "WP57-4_Dhofar_Oman", "WP61-1_Dhofar_Oman", "WP61-2_Dhofar_Oman", "WP79-2c_Dhofar_Oman",
    "WP83-1_Dhofar_Oman", "Y96-03_Yemen", "Y96-08_Yemen", "Y96-138_Yemen", "Y96-139_Yemen", "Y96-140_Yemen", "Y96-40_Yemen",
)

FILES = (SITES, AFFINITY, HABIT, FROM_AUTHORS, *(PERCENTAGES.format(kind="fossil", site=site) for site in FOSSIL),
         *(PERCENTAGES.format(kind="modern", site=site) for site in MODERN))
DOWNLOADS = [Download(ARCHIVE, "https://zenodo.org/api/records/18977151/files/Irene131998/NAMPHORA_database-NAMPHORA_v.0.3.zip/content",
                      "02bcef9976c546093ff025b5fd36fcdb"),
             *(Download(name, f"{LFS}/{name}", None) for name in FILES)]
# Columns that hold a sample's calibrated age in years before 1950, best first. `recal_median_BP` is NAMPHORA's own
# calibration with IntCal20. The others are the original authors' calibrated ages, for records that NAMPHORA did not
# calibrate again. Columns of uncalibrated radiocarbon ages are left out.
AGE_COLUMNS = ("recal_median_BP", "Sample age (cal yr BP) [cal yr BP]", "Sample age (cal yr BP)", "Sample Age (cal yr BP)",
               "Sample Age (cal yr BP) [cal yr BP]", "Sample age (cal BP) [cal yr BP]", "age_Calendar_years_BP",
               "age_Calibrated_radiocarbon_years_BP", "Median Calibrated Age (cal yr BP)",
               "Lezine et al 2017 Calibrated radiocarbon years BP", "age CAL BP")


@dataclass(frozen=True)
class Taxon:
    # The regions of NAMPHORA's ranges (White 1983) where the plants that make the pollen grow, such as "Sahel".
    regions: frozenset[str]
    # "Widespread" or "Cosmopolitan" for plants of nearly everywhere, else the regions again.
    summary: str
    # Such as "Trees", "Herbs or Shrubs" or "Aquatic".
    habit: str


@dataclass(frozen=True)
class Sample:
    site: str
    latitude: float
    longitude: float
    # The biogeographic area of the site, such as "Sahara".
    area: str
    # Calibrated years before 1950, or None for a modern sample or one without a calibrated age.
    age_bp: float | None
    # Percent of the pollen of land plants, by pollen type.
    pollen: dict[str, float]


@dataclass(frozen=True)
class Namphora:
    taxa: dict[str, Taxon]
    fossil: list[Sample]
    modern: list[Sample]


def _table(path: Path) -> list[dict[str, str]]:
    # The site list and the taxonomy are in Windows-1252, the pollen files in UTF-8 with a byte order mark.
    raw = path.read_bytes()
    text = raw.decode("utf-8-sig") if raw.startswith(b"\xef\xbb\xbf") else raw.decode("cp1252", errors="replace")
    return list(csv.DictReader(io.StringIO(text)))


def _number(value: str | None) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def selected(sites: list[dict[str, str]]) -> tuple[list[str], list[str]]:
    """The fossil and the modern records that FOSSIL and MODERN list, chosen again from the site list."""
    copies = {"Tiguent_Mauritania", "South_west_Fourtchiak_Chad", "Mowo_Cameroon"}
    fossil, modern = [], []
    for site in sites:
        latitude, longitude = _number(site["Latitude"]), _number(site["Longitude"])
        if latitude is None or site["Archive type"] == "Marine core" or not site["Published"].startswith("Yes"):
            continue
        name = site["Site_name_machine_readable"]
        if site["Record type"] == "Fossil" and 7.5 <= latitude <= 31.5 and -19 <= longitude <= 62 and name not in copies:
            fossil.append(name)
        elif site["Record type"] == "Modern" and 0 <= latitude <= 37 and -20 <= longitude <= 62:
            modern.append(name)
    return fossil, modern


def _samples(path: Path, site: dict[str, str], taxa: dict[str, Taxon], dated: bool) -> list[Sample]:
    rows = _table(path)
    out = []
    for row in rows:
        age = next((value for column in AGE_COLUMNS if (value := _number(row.get(column))) is not None), None) if dated else None
        pollen = {name: value for name, text in row.items() if name in taxa and (value := _number(text))}
        out.append(Sample(site["Site_name_machine_readable"], float(site["Latitude"]), float(site["Longitude"]),
                          site["Biogeographic area"], age, pollen))
    return out


def read(path_of: Callable[[str], Path]) -> Namphora:
    """`path_of` gives the stored file for a name of FILES."""
    habits = {row["Pollen_type_harmonised"]: row["Habit_summarised (for percentage calculation)"] for row in _table(path_of(HABIT))}
    taxa = {}
    for row in _table(path_of(AFFINITY)):
        name = row["Pollen_type_harmonised"]
        taxa[name] = Taxon(frozenset(part.strip() for part in row["Phytogeographical affinity"].split(",")),
                           row["Phytogeographical affinity - summarised"], habits.get(name, ""))
    # A few types have a habit but no range, among them Typhaceae.
    for name, habit in habits.items():
        taxa.setdefault(name, Taxon(frozenset(), "", habit))
    sites = {row["Site_name_machine_readable"]: row for row in _table(path_of(SITES))}
    if selected(list(sites.values())) != (list(FOSSIL), list(MODERN)):
        raise ValueError("the site list no longer gives FOSSIL and MODERN")
    fossil = [s for name in FOSSIL for s in _samples(path_of(PERCENTAGES.format(kind="fossil", site=name)), sites[name], taxa, True)]
    modern = [s for name in MODERN for s in _samples(path_of(PERCENTAGES.format(kind="modern", site=name)), sites[name], taxa, False)]
    return Namphora(taxa, fossil, modern)


def lfs_oids(archive: Path) -> dict[str, str]:
    """The SHA-256 of each file in FILES, from its pointer in the archive."""
    oid = re.compile(r"^oid sha256:([0-9a-f]{64})$", re.MULTILINE)
    with zipfile.ZipFile(archive) as z:
        return {name: oid.search(z.read(f"{ROOT}/{name}").decode())[1] for name in FILES}
