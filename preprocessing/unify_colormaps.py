import glob
import os

import numpy as np
from osgeo import gdal

gdal.UseExceptions()

SRC_DIR = r"Y:\David\vrt_cog\testdaten\mosaic_btk2\tiles"
DST_DIR = r"Y:\David\vrt_cog\testdaten\mosaic_btk2\tiles_unified"
CHUNK_ROWS = 1024

os.makedirs(DST_DIR, exist_ok=True)
files = sorted(glob.glob(os.path.join(SRC_DIR, "*.tif")))


def read_palette(band):
    """Return the color table as a list of (r, g, b, a) tuples."""
    ct = band.GetColorTable()
    return [ct.GetColorEntry(i) for i in range(ct.GetCount())]


def used_indices(band):
    """Collect all palette indices that actually occur in the band."""
    used = np.zeros(256, dtype=bool)
    ysize = band.YSize
    for y in range(0, ysize, CHUNK_ROWS):
        rows = min(CHUNK_ROWS, ysize - y)
        arr = band.ReadAsArray(0, y, band.XSize, rows)
        used[np.unique(arr)] = True
    return np.flatnonzero(used)


# Pass 1: build the unified palette from all colors that are really used
unified = []          # list of (r, g, b, a)
color_to_index = {}   # (r, g, b, a) -> new index
luts = {}             # file -> lookup table old index -> new index

for path in files:
    ds = gdal.Open(path)
    band = ds.GetRasterBand(1)
    palette = read_palette(band)
    lut = np.zeros(256, dtype=np.uint8)
    nodata = band.GetNoDataValue()
    indices = set(used_indices(band).tolist())
    if nodata is not None:
        indices.add(int(nodata))
    for idx in indices:
        color = tuple(palette[idx])
        if color not in color_to_index:
            if len(unified) >= 256:
                raise RuntimeError(
                    f"More than 256 unique colors (at {path}), "
                    "use the quantization variant instead."
                )
            color_to_index[color] = len(unified)
            unified.append(color)
        lut[idx] = color_to_index[color]
    luts[path] = lut
    ds = None

print(f"Unified palette: {len(unified)} colors")

# Pass 2: write remapped tiles that all share the same color table
drv = gdal.GetDriverByName("GTiff")
for path in files:
    src = gdal.Open(path)
    sband = src.GetRasterBand(1)
    lut = luts[path]
    nodata = sband.GetNoDataValue()

    dst = drv.Create(
        os.path.join(DST_DIR, os.path.basename(path)),
        src.RasterXSize, src.RasterYSize, 1, gdal.GDT_Byte,
        options=["COMPRESS=DEFLATE", "TILED=YES"],
    )
    dst.SetGeoTransform(src.GetGeoTransform())
    dst.SetProjection(src.GetProjection())

    ct = gdal.ColorTable()
    for i, color in enumerate(unified):
        ct.SetColorEntry(i, color)
    dband = dst.GetRasterBand(1)
    dband.SetRasterColorTable(ct)
    dband.SetRasterColorInterpretation(gdal.GCI_PaletteIndex)
    if nodata is not None:
        dband.SetNoDataValue(int(lut[int(nodata)]))

    for y in range(0, src.RasterYSize, CHUNK_ROWS):
        rows = min(CHUNK_ROWS, src.RasterYSize - y)
        arr = sband.ReadAsArray(0, y, src.RasterXSize, rows)
        dband.WriteArray(lut[arr], 0, y)

    dband.FlushCache()
    dst = None
    src = None