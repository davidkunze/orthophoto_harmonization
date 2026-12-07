from adaptive_pyramid import PyramidBuilder
import multiprocessing as mp

dir_tiles = r"\\lb-srv\fern_2\luftbild\st\flugzeug\2024\st_lverm\tdop\daten\kacheln"
vrt = r"\\lb-srv\fern_2\luftbild\st\flugzeug\2024\st_lverm\tdop\daten\st_flugzeug_2024_st_lverm_tdop.vrt"

nodata_value = None

builder = PyramidBuilder(
        dir_tiles
    )

result = builder.plan()
for k,v in result.items():

    print(
        k,
        ":",
        v
    )

vrt_options = [
    "-srcnodata", nodata_value,  
]

builder.create_vrt(
    vrt,
    gdal_options=vrt_options
)


builder.create_overviews(
    vrt,
    workers=mp.cpu_count()-2
)