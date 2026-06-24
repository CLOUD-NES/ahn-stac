import asyncio
import os
from typing import Any
from urllib.parse import urlsplit

import click
import obstore
import rustac
from obstore.store import LocalStore

STAC_HREF_TEMPLATE = "https://raw.githubusercontent.com/cloud-nes/ahn-stac/main/data/AHN{ahn_version}.parquet"


@click.group()
def main() -> None:  # noqa: D103
    pass


@main.command()
@click.option(
    "--bbox",
    nargs=4,
    type=float,
    required=True,
    metavar="MINX MINY MAXX MAXY",
    help="Bounding box (in lat/lon) to spatially filter STAC items.",
)
@click.option(
    "--ahn-version",
    type=click.IntRange(2, 6),
    required=False,
    default=None,
    help="AHN version.",
)
@click.option(
    "--destination", required=False, default="./", help="Destination path or URI where to download the assets."
)
@click.option(
    "--output",
    required=False,
    help="File where to write the STAC items with the updated links.",
)
@click.option(
    "--asset-key",
    "asset_keys",
    multiple=True,
    required=False,
    help="Asset key to download. Can be repeated for multiple keys. If not provided, all assets will be downloaded.",
)
@click.option(
    "--stac-href",
    required=False,
    help="Use custom STAC catalog URL or path. Mutually exclusive with `--ahn-version`.",
)
@click.option(
    "--dry-run",
    is_flag=True,
    required=False,
    help="Only query the STAC catalog, skip actual downloading.",
)
def download(
    bbox: tuple[float, ...],
    asset_keys: tuple[str, ...],
    destination: str,
    ahn_version: int | None,
    stac_href: str | None,
    output: str | None,
    dry_run: bool,
) -> None:
    """Download AHN data products."""
    if not stac_href != ahn_version:
        raise ValueError("Either provide `--stac-href` or `--ahn-version`.")
    stac_href = stac_href if stac_href is not None else STAC_HREF_TEMPLATE.format(ahn_version=ahn_version)
    asyncio.run(
        _download(
            bbox=list(bbox),
            destination=destination,
            stac_href=stac_href,
            asset_keys=list(asset_keys),
            output=output,
            dry_run=dry_run,
        )
    )


async def _download(
    bbox: list[float],
    destination: str,
    stac_href: str,
    asset_keys: list[str],
    output: str | None = None,
    dry_run: bool = False,
) -> None:
    items = await rustac.search(href=stac_href, bbox=bbox)
    click.echo(f"Found {len(items)} matching items ...")
    if not dry_run:
        click.echo("Downloading assets ...")
        items = [await _download_assets(item, destination, asset_keys) for item in items]
        if output:
            click.echo(f"Writing the STAC items with the updated links to {output} ...")
            await _write_items(items, output)
    click.echo("Done!")


async def _download_assets(item: dict[str, Any], destination: str, asset_keys: list[str]) -> dict[str, Any]:
    """Download assets associated to the given item.

    Directories named as the asset keys will be created in the destination path.
    """
    item = item.copy()

    assets = item.pop("assets", {})
    asset_keys = asset_keys if asset_keys else assets.keys()

    item["assets"] = {}
    for asset_key in asset_keys:
        asset = assets[asset_key].copy()
        asset["href"] = await _download_file(src=asset["href"], dst=os.path.join(destination, asset_key))
        item["assets"][asset_key] = asset
    return item


async def _download_file(src: str, dst: str) -> str:
    """Download a file and return the destination URI."""
    prefix, filename = os.path.split(src)
    store_src = _get_store(prefix)
    resp = await store_src.get_async(path=filename)
    store_dst = _get_store(dst)
    await store_dst.put_async(path=filename, file=resp)
    return os.path.join(dst, filename)


async def _write_items(items: list[dict[str, Any]], dst: str) -> None:
    """Write the STAC item collection to the destination URI."""
    dst_base, filename = os.path.split(dst)
    store = _get_store(dst_base)
    await rustac.write(href=filename, value=items, store=store)


def _get_store(uri: str) -> obstore.store.ObjectStore:
    """Set up a store for the given URI.

    If a protocol is missing, we assume a LocalStore.
    """
    protocol = urlsplit(uri).scheme
    store = obstore.store.from_url(uri) if protocol else LocalStore(prefix=uri, mkdir=True)
    return store
