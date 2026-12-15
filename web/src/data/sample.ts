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

/**
 * The four cells whose centres surround a point, and their weights for bilinear
 * interpolation. This matches regrid.bilinear_periodic in the pipeline: longitude
 * wraps, and beyond the outermost row centres the outermost row holds.
 */
export function bilinearCells(
  bbox: readonly [number, number, number, number],
  width: number,
  height: number,
  lat: number,
  lon: number,
): { x: number; y: number; weight: number }[] {
  const [west, south, east, north] = bbox;
  const across = ((lon - west) / (east - west)) * width - 0.5;
  const down = Math.min(height - 1, Math.max(0, ((north - lat) / (north - south)) * height - 0.5));
  const [left, top] = [Math.floor(across), Math.min(height - 2, Math.floor(down))];
  const [fx, fy] = [across - left, down - top];
  const column = (x: number) => ((x % width) + width) % width;
  return [
    { x: column(left), y: top, weight: (1 - fx) * (1 - fy) },
    { x: column(left + 1), y: top, weight: fx * (1 - fy) },
    { x: column(left), y: top + 1, weight: (1 - fx) * fy },
    { x: column(left + 1), y: top + 1, weight: fx * fy },
  ];
}

const bounds = (image: GeoTIFFImage) => image.getBoundingBox() as [number, number, number, number];

/** The value at a point, or null where the raster has no data. */
export async function sampleAt(url: string, lat: number, lon: number): Promise<number | null> {
  const image = await openImage(url);
  return readCell(image, ...pixelAt(bounds(image), image.getWidth(), image.getHeight(), lat, lon));
}

/** The value interpolated between cell centres, or null where a cell that counts has no data. */
export async function interpolateAt(url: string, lat: number, lon: number): Promise<number | null> {
  const image = await openImage(url);
  const cells = bilinearCells(bounds(image), image.getWidth(), image.getHeight(), lat, lon).filter((c) => c.weight > 0);
  const values = await Promise.all(cells.map(({ x, y }) => readCell(image, x, y)));
  return values.reduce<number | null>(
    (sum, value, i) => (sum === null || value === null ? null : sum + value * cells[i]!.weight), 0,
  );
}

async function readCell(image: GeoTIFFImage, x: number, y: number): Promise<number | null> {
  const rasters = await image.readRasters({ window: [x, y, x + 1, y + 1], samples: [0] });
  const value = Number((rasters[0] as ArrayLike<number>)[0]);
  const nodata = image.getGDALNoData();
  return Number.isNaN(value) || (nodata !== null && value === nodata) ? null : value;
}
