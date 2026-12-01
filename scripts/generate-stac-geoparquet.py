"""Build stac-geoparquet for AHN products and high-res aerial images of the Netherlands (Beeldmateriaal)."""
# /// script
# requires-python = ">=3.13"
# dependencies = [
#     "geopandas",
#     "pyyaml",
#     "rustac",
#     "shapely",
# ]
# ///
import argparse
import asyncio
import pathlib
from typing import Any

import geopandas as gpd
import shapely
import yaml
from rustac.geoparquet import geoparquet_writer

CONFIG_PATH = pathlib.Path(__file__).parent / "generate-stac-geoparquet.yaml"

STAC_VERSION = "1.1.0"
STAC_EXTENSIONS = ["https://stac-extensions.github.io/projection/v1.0.0/schema.json"]


async def main() -> None:

    collection_id, src, dst = parse_args()
    dst.parent.mkdir(parents=True, exist_ok=True)

    # load template information about collections and assets
    config = load_config(CONFIG_PATH)
    collection_info = config.get("collections", {}).get(collection_id, {})
    assets_info = config.get("assets", {})

    start_datetime = collection_info.get("start_datetime")
    end_datetime = collection_info.get("end_datetime")

    # build item table
    assets = load_asset_urls(src)
    assets_cleaned = clean_assets(assets)
    item_table = generate_item_table(assets_cleaned, assets_info)

    collection_bbox = item_table.total_bounds.tolist()

    items = [
        create_item_dict(
            str(item_id),
            x.bbox,
            x.bbox_proj,
            x.proj_epsg,
            x.geometry,
            x.assets,
            start_datetime,
            end_datetime,
            collection_id,
        )
        for item_id, x in item_table.iterrows()
    ]
    collection = create_collection_dict(
        collection_id,
        collection_bbox,
        start_datetime,
        end_datetime,
        collection_info["title"],
        collection_info["description"],
        collection_info["license"],
    )

    # provide a first batch of items to define the schemas
    async with geoparquet_writer([items[0]], str(dst.resolve())) as gw:
        await gw.add_collection(collection)
        # now write all remaining items
        await gw.write(items[1:])


def load_config(config_path: str | pathlib.Path) -> dict:
    """Load the YAML configuration file."""
    with open(config_path) as f:
        return yaml.safe_load(f.read())


def parse_args() -> tuple[str, dict[str, pathlib.Path | None], pathlib.Path]:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(
        description=("Build stac-geoparquet for AHN products and high-res aerial images (Beeldmateriaal).")
    )
    subparsers = parser.add_subparsers()
    ahn_parser = subparsers.add_parser("ahn", help="Build stac-geoparquet for AHN data products.")
    ahn_parser.set_defaults(collection="AHN")
    ahn_parser.add_argument("--id", choices=[str(el) for el in range(2, 7)], required=True, help="AHN version identifier.")
    ahn_parser.add_argument("--DSM05", type=pathlib.Path, help="GeoJSON collection of digital surface model (5 cm) tiles.")
    ahn_parser.add_argument("--DSM5", type=pathlib.Path, help="GeoJSON collection of digital surface model (50 cm) tiles.")
    ahn_parser.add_argument("--DTM05", type=pathlib.Path, help="GeoJSON collection of digital terrain model (5 cm) tiles.")
    ahn_parser.add_argument("--DTM5", type=pathlib.Path, help="GeoJSON collection of digital terrain model (50 cm) tiles.")
    ahn_parser.add_argument("--PC", type=pathlib.Path, help="GeoJSON collection of point cloud tiles.")
    ahn_parser.add_argument("dst", type=pathlib.Path, help="Output stac-geoparquet file.")
    bm_parser = subparsers.add_parser("bm", help="Build stac-geoparquet for *Beeldmateriaal* data.")
    bm_parser.set_defaults(collection="BM")
    bm_parser.add_argument("--id", choices=[str(el) for el in range(2021, 2027)], required=True, help="BM version identifier")
    bm_parser.add_argument("--RGB", type=pathlib.Path, help="GeoJSON collection of RGB tiles.")
    bm_parser.add_argument("--CIR", type=pathlib.Path, help="GeoJSON collection of Color InfraRed (CIR) tiles.")
    bm_parser.add_argument("dst", type=pathlib.Path, help="Output stac-geoparquet file.")

    args = vars(parser.parse_args())
    collection_id = args.pop("collection") + args.pop("id")
    dst = args.pop("dst")
    src = {k.replace("_", "-"): v for k, v in args.items()}
    return collection_id, src, dst


def load_asset_urls(resource_files: dict[str, pathlib.Path | None]) -> dict[str, gpd.GeoDataFrame]:
    """Load and clean all asset URL tables."""
    assets_all = {}
    for asset_key, file_path in resource_files.items():
        if not file_path:
            continue

        assets = gpd.read_file(f"zip://{file_path}" if file_path.suffix == ".zip" else file_path)

        # keep only asset URL columns, rename them according to data type
        assets = assets[["file", "geometry"]]
        assets = assets.rename(columns={"file": asset_key})

        assets_all[asset_key] = assets
    return assets_all


def clean_assets(assets: dict[str, gpd.GeoDataFrame]) -> dict[str, gpd.GeoDataFrame]:
    """Clean asset tables from sidecar/metadata files.

    Some of the BM collections include sidecar files (.tif.aux.xml and .tif.xml), which we drop from the asset tables.
    """
    assets_cleaned = {}
    for asset_key in ("RGB", "CIR"):
        urls = assets.get(asset_key)
        if urls is not None:
            is_not_sidecar = urls[asset_key].str.lower().str.endswith(".tif")
            assets_cleaned[asset_key] = urls[is_not_sidecar].reset_index()
    return assets | assets_cleaned


def generate_item_table(
    assets: dict[str, gpd.GeoDataFrame], assets_info: dict[str, dict[str, str]]
) -> gpd.GeoDataFrame:
    """Merge all asset tables under unique items, and structure them according to the STAC spec."""
    # match all asset tables with a spatial join on the asset geometries
    items = None
    for a in assets.values():
        items = a if items is None else gpd.sjoin(items, a, how="left", predicate="within")
        items = items.drop(columns="index_right") if "index_right" in items else items

    # structure assets according to STAC spec
    def create_asset_dict(urls):
        """Generate STAC-compliant Asset dictionary."""
        assets = {}
        for key, href in urls.dropna().items():
            assets[key] = {
                "href": href,
                "title": assets_info[key]["title"],
                "type": assets_info[key]["type"],
                "roles": ["data"],
            }
        return assets

    items["assets"] = items[[key for key in assets_info if key in items.columns]].apply(create_asset_dict, axis=1)
    items = items[["assets", "geometry"]]

    # define item identifiers
    bounds = items.bounds
    items["id"] = bounds.apply(lambda x: f"{x.minx:.0f}_{x.miny:.0f}", axis=1)
    items = items.set_index("id")

    # also store crs and bounding boxes in projected coordinates
    items["proj_epsg"] = items.crs.to_epsg()
    items["bbox_proj"] = bounds.values.tolist()

    # transform item geometries to lat/lon, and calculate new bounding boxes
    items = items.to_crs("EPSG:4326")
    items["bbox"] = items.bounds.values.tolist()
    return items


def create_item_dict(
    id: str,
    bbox: list[float],
    bbox_proj: list[float],
    proj_epsg: int,
    geometry: shapely.Geometry,
    assets: dict,
    start_datetime: str,
    end_datetime: str,
    collection_id: str,
) -> dict[str, Any]:
    """Generate STAC-compliant Item dictionary."""
    return {
        "type": "Feature",
        "stac_version": STAC_VERSION,
        "stac_extensions": STAC_EXTENSIONS,
        "id": id,
        "bbox": bbox,
        "geometry": geometry.__geo_interface__,
        "assets": assets,
        "links": [],
        "collection": collection_id,
        "properties": {
            "datetime": None,
            "start_datetime": start_datetime,
            "end_datetime": end_datetime,
            "proj:bbox": bbox_proj,
            "proj:epsg": proj_epsg,
        },
    }


def create_collection_dict(
    id: str,
    bbox: list[float],
    start_datetime: str,
    end_datetime: str,
    title: str,
    description: str,
    license: str,
) -> dict[str, Any]:
    """Generate STAC-compliant Collection dictionary."""
    return {
        "type": "Collection",
        "stac_version": STAC_VERSION,
        "id": id,
        "title": title,
        "description": description,
        "license": license,
        "extent": {
            "spatial": {"bbox": [bbox]},
            "temporal": {"interval": [[start_datetime, end_datetime]]},
        },
        "links": [],
        "assets": {"data": {"href": f"./{id}.parquet", "type": "application/vnd.apache.parquet"}},
    }


if __name__ == "__main__":
    asyncio.run(main())
