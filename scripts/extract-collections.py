"""Extract collection metadata from stac-geoparquet file(s)."""
# /// script
# requires-python = ">=3.11"
# dependencies = [
#    "pyarrow",
# ]
# ///
import argparse
import json
import pathlib

import pyarrow.parquet


def main() -> None:

    stac_geoparquet_files, out_file = parse_args()

    collections = []
    for file in stac_geoparquet_files:
        pf = pyarrow.parquet.ParquetFile(file)
        meta = json.loads(pf.metadata.metadata[b"stac-geoparquet"])
        for collection in meta["collections"].values():
            # use the relative path to the stac-geoparquet file
            if out_file:
                relative_path = file.relative_to(out_file.parent, walk_up=True)
                collection["assets"]["data"]["href"] = str(relative_path)
            collections.append(collection)

    collections_json = json.dumps(collections, indent=2)
    if out_file:
        out_file.write_text(collections_json)
    else:
        print(collections_json)


def parse_args() -> tuple[list[pathlib.Path], pathlib.Path | None]:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "-o",
        "--output",
        type=pathlib.Path,
        help="Optional JSON file where to write collection metadata."
    )
    parser.add_argument(
        "parquet_file",
        nargs="+",
        type=pathlib.Path,
        help="stac-geoparquet file(s) where to extract collection metadata information from.",
    )
    args = parser.parse_args()
    return args.parquet_file, args.output


if __name__ == "__main__":
    main()
