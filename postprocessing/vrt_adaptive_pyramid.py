from adaptive_pyramid import PyramidBuilder
import multiprocessing as mp

dir_tiles = r"\\lb-srv\fern_1\luftbild\he\flugzeug\2019\reinhardswald_nlf_friederike_herbst\dop\daten\kacheln"
vrt = r"\\lb-srv\fern_1\luftbild\he\flugzeug\2019\reinhardswald_nlf_friederike_herbst\dop\daten\he_reinhardswald_nlf_friederike_herbst_dop_2.vrt"

nodata_value = 0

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