"""Land and water of the coast of Louisiana in several years, from surveys, pictures from the air and satellites (USGS).

One GeoTIFF per year in UTM zone 15 north, with 1 for land, 2 for water and 0 outside the survey. The file of "about 1932"
rests on surveys of the 1930s, that of 1956 on pictures from the air of 1956 to 1958, and the later ones on Landsat.
"""

from __future__ import annotations

from atlas.fetch import Download

SOURCE_ID = "usgs-louisiana-land-2018"
CRS = "EPSG:32615"
OUTSIDE, LAND, WATER = 0, 1, 2
# Each year's item in the USGS's catalogue, with its file.
FILES = {
    1932: "5be09dd0e4b0b3fc5cf33e61?f=__disk__45%2F84%2Fdc%2F4584dcf1ac940f9750b2607c1f1d5504e91a38fb",
    1956: "5bfc4210e4b045bfcae30369?f=__disk__88%2Fbe%2Fbb%2F88bebb924e7621f9e8ac537b7014b3f0d4c54675",
    1973: "5be09f77e4b0b3fc5cf33e74?f=__disk__7d%2F8c%2F7b%2F7d8c7b5b2e8215e5bf54ddb969b5c50b4f93c05b",
    1990: "5be09fefe4b0b3fc5cf33e85?f=__disk__79%2Ffa%2F2e%2F79fa2ef700344fad7162497599313960c13b0a48",
    2004: "5be0a0a2e4b0b3fc5cf33e96?f=__disk__c6%2F97%2Fde%2Fc697deb00235099ef8a412d9f312c506168f5f72",
    2006: "5be0a0fce4b0b3fc5cf33e9b?f=__disk__bd%2Ff9%2Fb2%2Fbdf9b202b7c9122e628d25c44c67b984daadb291",
    2016: "5be0a4a2e4b0b3fc5cf33eb2?f=__disk__e6%2F03%2F53%2Fe603535290e48d385fadd5d44ba02fba9feb086d",
}
DOWNLOADS = [Download(f"land-water-{year}.tif", f"https://www.sciencebase.gov/catalog/file/get/{path}", None) for year, path in FILES.items()]
