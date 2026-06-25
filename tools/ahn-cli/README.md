# ahn-cli

A command-line tool to search and download [AHN](https://www.ahn.nl) (Actueel Hoogtebestand Nederland) data products using the STAC catalogs in this repository.

## Installation

Requires Python >= 3.11. Install with pip:

```shell
pip install "git+https://github.com/CLOUD-NES/ahn-stac.git/#egg=ahn-cli&subdirectory=tools/ahn-cli"
```

## Usage

### Download

```
ahn download [OPTIONS]
```

Search the AHN STAC catalog for items within a bounding box and download their assets.

**Options:**

| Option | Description |
|--------|-------------|
| `--bbox MINX MINY MAXX MAXY` | Bounding box in WGS84 (lon/lat) to spatially filter items. **Required.** |
| `--ahn-version INTEGER` | AHN version to use (2–6). Mutually exclusive with `--stac-href`. |
| `--asset-key TEXT` | Asset key to download. Repeat to select multiple keys. If omitted, all assets are downloaded. |
| `--destination TEXT` | Destination path or S3 URL for downloaded files (default: `./`). |
| `--output TEXT` | File path or S3 URL where to write the STAC item collection with updated asset links (can be .json or .parquet). |
| `--stac-href TEXT` | Path or URL to a custom STAC catalog (geoparquet). Mutually exclusive with `--ahn-version`. |
| `--dry-run` | Query the catalog without downloading any files. |

### Asset keys

Each AHN item exposes the following asset keys:

| Key | Description |
|-----|-------------|
| `DSM05` | Digital Surface Model at 0.5 m resolution |
| `DSM5` | Digital Surface Model at 5 m resolution |
| `DTM05` | Digital Terrain Model at 0.5 m resolution |
| `DTM5` | Digital Terrain Model at 5 m resolution |
| `PC` | Point cloud |

## Examples

Download all assets for AHN4 tiles intersecting a bounding box:

```shell
ahn download \
  --ahn-version 4 \
  --bbox 5.085297 52.050390 5.197220 52.117516 \
  --destination ./output
```

Download only the point cloud and the 0.5 m DTM for AHN5:

```shell
ahn download \
  --ahn-version 5 \
  --bbox 5.085297 52.050390 5.197220 52.117516 \
  --asset-key PC \
  --asset-key DTM05 \
  --destination ./output
```

Perform a dry run to check which items match without downloading:

```shell
ahn download \
  --ahn-version 3 \
  --bbox 5.085297 52.050390 5.197220 52.117516 \
  --dry-run
```

Download assets and save the resulting STAC item collection (with updated local paths) to a file:

```shell
ahn download \
  --ahn-version 4 \
  --bbox 5.085297 52.050390 5.197220 52.117516 \
  --destination ./output \
  --output items.json
```

Retrieve assets to a S3 store, where we also save the STAC item collection as a geoparquet file (the environment variables AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, and AWS_ENDPOINT_URL should be defined):

```shell
ahn download \
  --ahn-version 4 \
  --bbox 5.085297 52.050390 5.197220 52.117516 \
  --destination s3://mybucket/path/to/dir \
  --output s3://mybucket/path/to/dir/items.parquet
```

Use a custom STAC catalog (local file or remote URL):

```shell
ahn download \
  --stac-href /path/to/catalog.parquet \
  --bbox 5.085297 52.050390 5.197220 52.117516
```

## Development

Install with development dependencies after cloning the GitHub repository:

```shell
git clone git@github.com:CLOUD-NES/ahn-stac.git
cd ahn-stac/tools/ahn-cli
pip install -e .[dev]
```

Run the linter:

```shell
ruff check src/
ruff format src/
```

Run tests:

```shell
pytest
```
