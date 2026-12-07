import os
import numpy as np
import rasterio
from rasterio.enums import ColorInterp
from concurrent.futures import ProcessPoolExecutor, as_completed

INPUT_FOLDER = r"\\lb-srv\fern_1\luftbild\ni\flugzeug\2016\ahlhorn_nlf_fe\dop\daten\rohdaten"
CIR_FOLDER = os.path.join(INPUT_FOLDER, "cir_tif")
RGB_FOLDER = os.path.join(INPUT_FOLDER, "rgb_tif")
OUTPUT_FOLDER = os.path.join(INPUT_FOLDER, "rgbi")
MAX_WORKERS = 8  # tune to your disk / RAM


def merge_rgb_and_cir(rgb_image_path, cir_image_path, output_image_path):
    with rasterio.open(rgb_image_path) as rgb_src, \
         rasterio.open(cir_image_path) as cir_src:

        rgb_bands = rgb_src.read([1, 2, 3])
        alpha_band = rgb_src.read(4)
        nir_band = cir_src.read(1)

        merged_data = np.concatenate([rgb_bands, nir_band[np.newaxis]], axis=0)
        merged_data[:, alpha_band == 0] = 0

        out_meta = rgb_src.meta.copy()
        out_meta.update({
            "count": 4,
            "dtype": merged_data.dtype,
            "driver": "GTiff",
            # "nodata": 0,
            "alpha": "UNSPECIFIED",
        })

        with rasterio.open(output_image_path, "w", **out_meta) as dest:
            dest.write(merged_data)
            # Fourth band explicitly undefined, NOT alpha
            dest.colorinterp = [
                ColorInterp.red,
                ColorInterp.green,
                ColorInterp.blue,
                ColorInterp.undefined,
            ]

    return output_image_path


def process_pair(cir_image_name):
    base_filename = os.path.splitext(cir_image_name)[0]
    rgb_image_name = "ef" + base_filename[3:] + ".tif"

    cir_image_path = os.path.join(CIR_FOLDER, cir_image_name)
    rgb_image_path = os.path.join(RGB_FOLDER, rgb_image_name)
    output_image_path = os.path.join(OUTPUT_FOLDER, base_filename + "_rgbi.tif")

    if not os.path.exists(rgb_image_path):
        return f"RGB file not found for {cir_image_name}"

    merge_rgb_and_cir(rgb_image_path, cir_image_path, output_image_path)
    return f"Done: {output_image_path}"


def main():
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)
    cir_images = [f for f in os.listdir(CIR_FOLDER)
                  if f.lower().endswith((".tif", ".tiff"))]

    with ProcessPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {executor.submit(process_pair, name): name for name in cir_images}
        for future in as_completed(futures):
            try:
                print(future.result())
            except Exception as exc:
                print(f"Failed: {futures[future]} -> {exc}")


if __name__ == "__main__":  # required on Windows for multiprocessing
    main()