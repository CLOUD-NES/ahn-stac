# STAC Catalogs for AHN and *Beeldmateriaal Nederland*

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24732867.svg)](https://doi.org/10.5281/zenodo.24732867)

SpatioTemporal Asset Catalog (STAC) collections for the [Actueel Hoogtebestand Nederland (AHN)](https://www.ahn.nl/) dataset and high-resolution [aerial images of the Netherlands (*Beeldmateriaal Nederland*)](https://www.beeldmateriaal.nl/), built according the [stac-geoparquet](https://radiantearth.github.io/stac-geoparquet-spec) specification.

> [!NOTE]
> This is not an official release of the AHN and *Beeldmateriaal Nederland* datasets. The material in this repository is offered on a best-effort basis only, without any guarantee of completeness, correctness, or maintenance.

## Static collections

The [`data`](./data) folder contains the static STAC collections. You can explore the collections with the [stac-map](https://github.com/developmentseed/stac-map) viewer at the following links:

- AHN (version):
  - [AHN2][stac-map-ahn2]
  - [AHN3][stac-map-ahn3]
  - [AHN4][stac-map-ahn4]
  - [AHN5][stac-map-ahn5]
  - [AHN6][stac-map-ahn6]

- Beeldmateriaal Nederland (year):
  - [2021][stac-map-bm2021]
  - [2022][stac-map-bm2022]
  - [2023][stac-map-bm2023]
  - [2024][stac-map-bm2024]
  - [2025][stac-map-bm2025]
  - [2026][stac-map-bm2026]


[stac-map-ahn2]: https://developmentseed.org/stac-map/?href=https://raw.githubusercontent.com/cloud-nes/ahn-stac/main/data/AHN2.parquet
[stac-map-ahn3]: https://developmentseed.org/stac-map/?href=https://raw.githubusercontent.com/cloud-nes/ahn-stac/main/data/AHN3.parquet
[stac-map-ahn4]: https://developmentseed.org/stac-map/?href=https://raw.githubusercontent.com/cloud-nes/ahn-stac/main/data/AHN4.parquet
[stac-map-ahn5]: https://developmentseed.org/stac-map/?href=https://raw.githubusercontent.com/cloud-nes/ahn-stac/main/data/AHN5.parquet
[stac-map-ahn6]: https://developmentseed.org/stac-map/?href=https://raw.githubusercontent.com/cloud-nes/ahn-stac/main/data/AHN6.parquet
[stac-map-bm2021]: https://developmentseed.org/stac-map/?href=https://raw.githubusercontent.com/cloud-nes/ahn-stac/main/data/BM2021.parquet
[stac-map-bm2022]: https://developmentseed.org/stac-map/?href=https://raw.githubusercontent.com/cloud-nes/ahn-stac/main/data/BM2022.parquet
[stac-map-bm2023]: https://developmentseed.org/stac-map/?href=https://raw.githubusercontent.com/cloud-nes/ahn-stac/main/data/BM2023.parquet
[stac-map-bm2024]: https://developmentseed.org/stac-map/?href=https://raw.githubusercontent.com/cloud-nes/ahn-stac/main/data/BM2024.parquet
[stac-map-bm2025]: https://developmentseed.org/stac-map/?href=https://raw.githubusercontent.com/cloud-nes/ahn-stac/main/data/BM2025.parquet
[stac-map-bm2026]: https://developmentseed.org/stac-map/?href=https://raw.githubusercontent.com/cloud-nes/ahn-stac/main/data/BM2026.parquet

### Search the collections

The STAC collection files can be searched using [`rustac`](https://stac-utils.github.io/rustac), which can be installed with:

```shell
python -m pip install rustac
```

Using `rustac` you can run queries like the following (change the name of the parquet file in the URL to search the corresponding AHN/BM collection):

```shell
# find all items intersecting the given bbox
rustac search --bbox 5.085297,52.050390,5.197220,52.117516 https://raw.githubusercontent.com/cloud-nes/ahn-stac/main/data/AHN2.parquet > results.json
```

Check `rustac search --help` to see other options. The `results.json` file contains the resulting items (you can visualize the file e.g. on [stac-map](https://developmentseed.org/stac-map/)).

### Download assets

You can download the assets linked to a set of items using [`stac-asset`](https://github.com/stac-utils/stac-asset), which can be installed with:

```shell
python -m pip install stac-asset[cli]
```

To download assets from a selection of items identified as above:

```shell
# only donwload point cloud assets ("PC" key) from the selected items
stac-asset download -i PC --max-concurrent-downloads 1 results.json
```

Note that `stac-asset` also read items from standard input, so that `rustac` and `stac-asset` commands can be chained:

```shell
rustac search --bbox 5.085297,52.050390,5.197220,52.117516 https://raw.githubusercontent.com/cloud-nes/ahn-stac/main/data/AHN2.parquet | \
  stac-asset download -i PC --max-concurrent-downloads 1
```

## Development

### Building the STAC collections

Use the [Makefile](./Makefile) to download the GeoJSON files with the URLs of all the required data products from basisdata.nl, and build the stac-geoparquet files:

```shell
make
# ...
ls data/*.parquet
# data/AHN2.parquet    data/AHN4.parquet    data/AHN6.parquet    data/BM2022.parquet  data/BM2024.parquet  data/BM2026.parquet
# data/AHN3.parquet    data/AHN5.parquet    data/BM2021.parquet  data/BM2023.parquet  data/BM2025.parquet
```

Consecutive calls to `make` download the GeoJSON files and rebuild the STAC collections only after updates on the remote files. `make` also extract collection metadata to the `data/collections.json` files, which can be used to serve the collections as a STAC API (see [below](#stac-api)).

### STAC API

Serve the collections as a STAC API using [`stac-fastapi-geoparquet`](https://github.com/stac-utils/stac-fastapi-geoparquet) using:

```shell
docker compose up
```

The STAC API should run at http://127.0.0.1:8000 (you can inspect the catalog using the [STAC Browser](https://radiantearth.github.io/stac-browser/#/external/http:/127.0.0.1:8000/)).


