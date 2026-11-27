// Read single values from a snapshot's Cloud Optimized GeoTIFF with range
// requests, so inspecting a point never downloads a whole raster.

import { fromUrl, type GeoTIFFImage } from 'geotiff';

const images = new Map<string, Promise<GeoTIFFImage>>();

function openImage(url: string): Promise<GeoTIFFImage> {
  let image = images.get(url);
  if (!image) {
    image = fromUrl(url).then((tiff) => tiff.getImage(0));
    // Forget failures, so a later click can retry.
    image.catch(() => images.delete(url));
    images.set(url, image);
  }
  return image;
}

/**
 * The pixel holding a point on a global north-up grid. Longitude wraps round
 * the globe, and latitude clamps to the outermost rows.
 */
export function pixelAt(
  bbox: readonly [number, number, number, number],
  width: number,
  height: number,
  lat: number,
  lon: number,
): [number, number] {
  const [west, south, east, north] = bbox;
  const x = Math.floor(((lon - west) / (east - west)) * width);
  const y = Math.floor(((north - lat) / (north - south)) * height);
  return [((x % width) + width) % width, Math.min(height - 1, Math.max(0, y))];
}

/** The value at a point, or null where the raster has no data. */
export async function sampleAt(url: string, lat: number, lon: number): Promise<number | null> {
  const image = await openImage(url);
  const [x, y] = pixelAt(
    image.getBoundingBox() as [number, number, number, number],
    image.getWidth(),
    image.getHeight(),
    lat,
    lon,
  );
  const rasters = await image.readRasters({ window: [x, y, x + 1, y + 1], samples: [0] });
  const value = Number((rasters[0] as ArrayLike<number>)[0]);
  const nodata = image.getGDALNoData();
  return Number.isNaN(value) || (nodata !== null && value === nodata) ? null : value;
}
