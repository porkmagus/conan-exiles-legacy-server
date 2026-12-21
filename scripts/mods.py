"""Stage a complete, ordered Legacy Workshop set before changing the active modlist."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlencode
from urllib.request import urlopen

from world import MODS, SAVED, backup_world, sync_directory, write_atomic

DETAILS = "https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/"
PAK_NAME = re.compile(r"[\w .()-]+\.pak", re.ASCII | re.IGNORECASE)
ITEM_ID = re.compile(r"[1-9][0-9]{0,19}")
ACTIVE = re.compile(r"\*([0-9]+)\\(content-[a-z0-9_]+)\\([^\\]+)")
DOWNLOADER = "/depotdownloader/DepotDownloader"


@dataclass(frozen=True)
class WorkshopItem:
    updated: int
    legacy: bool


def mod_ids(raw):
    if not raw.strip():
        return []
    ids = [entry.strip() for entry in raw.split(",")]
    if len(ids) > 100 or any(not ITEM_ID.fullmatch(item) or int(item) >= 2**64 for item in ids):
        raise ValueError("MODS must contain at most 100 positive Workshop IDs separated by commas")
    unique = list(dict.fromkeys(ids))
    if len(unique) != len(ids):
        print("[WARN]   Ignoring duplicate Workshop IDs", flush=True)
    return unique


def workshop_items(ids):
    if not ids:
        return {}
    data = {"itemcount": len(ids)}
    data.update((f"publishedfileids[{index}]", item) for index, item in enumerate(ids))
    try:
        with urlopen(DETAILS, data=urlencode(data).encode(), timeout=10) as response:
            details = json.loads(response.read(2_000_000))["response"]["publishedfiledetails"]
        items = {}
        for item in details:
            if str(item.get("publishedfileid")) not in ids:
                continue
            tags = {entry.get("tag", "").lower() for entry in item.get("tags", [])}
            current = item.get("time_updated")
            if item.get("result") != 1 or not isinstance(current, int) or current <= 0:
                continue
            items[str(item["publishedfileid"])] = WorkshopItem(
                current, item.get("consumer_app_id") == 440900 and "legacy" in tags and "enhanced" not in tags,
            )
        return items
    except (OSError, KeyError, TypeError, ValueError):
        print("[WARN]   Workshop metadata unavailable; verified installed content can be reused", flush=True)
        return {}


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def installed(folder, verify=True, *, expected_update=None):
    try:
        if folder.is_symlink():
            return None
        metadata = json.loads((folder / ".verified.json").read_text())
        name = metadata["name"]
        if not PAK_NAME.fullmatch(name) or not isinstance(metadata["updated"], int) or metadata["updated"] <= 0:
            return None
        if expected_update is not None and metadata["updated"] != expected_update:
            return None
        pak = folder / name
        if pak.is_symlink() or not pak.is_file() or pak.stat().st_size != metadata["size"]:
            return None
        if metadata["size"] <= 0 or (verify and sha256(pak) != metadata["sha256"]):
            return None
        return metadata
    except (OSError, ValueError, KeyError, TypeError):
        return None


def active_entries(path):
    if path.is_symlink():
        raise ValueError("modlist.txt is a symbolic link")
    old = path.read_text(encoding="utf-8") if path.exists() else ""
    entries = {}
    for line in old.splitlines():
        matched = ACTIVE.fullmatch(line)
        if matched:
            item, folder, name = matched.groups()
            if ITEM_ID.fullmatch(item) and PAK_NAME.fullmatch(name):
                entries[item] = folder
    return old, entries


def download(folder, item, current, login):
    print(f"[MODS]   Downloading Legacy Workshop item {item}", flush=True)
    folder.mkdir(mode=0o700, exist_ok=True)
    pending = Path(tempfile.mkdtemp(prefix="content-", dir=folder))
    try:
        deadline = time.monotonic() + 600
        retry_delay = 2
        for attempt in (1, 2):
            with tempfile.TemporaryFile() as output:
                result = subprocess.run(
                    [DOWNLOADER, "-app", "440900", "-pubfile", item, "-dir", str(pending),
                     "-validate", "-loginid", str(login)], timeout=max(1, deadline - time.monotonic()),
                    stdout=output, stderr=subprocess.STDOUT,
                )
                output.seek(0, os.SEEK_END)
                output.seek(max(0, output.tell() - 65536))
                if result.returncode == 0 and b" from 1 depots" in output.read():
                    break
            reason = (f"DepotDownloader exited with status {result.returncode}" if result.returncode
                      else "Steam did not report one completed Workshop depot")
            if attempt == 2 or time.monotonic() + retry_delay >= deadline:
                raise ValueError(reason)
            print(f"[WARN]   Workshop item {item}: {reason}; retrying once", flush=True)
            shutil.rmtree(pending)
            pending.mkdir(mode=0o700)
            time.sleep(retry_delay)
        paks = [path for path in pending.rglob("*") if path.suffix.lower() == ".pak"
                and ".DepotDownloader" not in path.relative_to(pending).parts]
        if len(paks) != 1 or paks[0].is_symlink() or not PAK_NAME.fullmatch(paks[0].name):
            raise ValueError("Expected one unambiguous PAK with a Windows-safe filename")
        pak = paks[0]
        if pak.stat().st_size <= 0:
            raise ValueError("The Workshop PAK is empty")
        if pak.parent != pending:
            pak = pak.rename(pending / pak.name)
        for entry in pending.iterdir():
            if entry != pak:
                if entry.is_dir() and not entry.is_symlink():
                    shutil.rmtree(entry)
                else:
                    entry.unlink()
        manifest = {"name": pak.name, "updated": current, "size": pak.stat().st_size, "sha256": sha256(pak)}
        with pak.open("rb") as stream:
            os.fsync(stream.fileno())
        write_atomic(pending / ".verified.json", json.dumps(manifest))
        sync_directory(folder)
        print(f"[ OK ]   Workshop item {item} verified", flush=True)
        return pending.name, manifest
    except (OSError, ValueError, subprocess.TimeoutExpired):
        if pending.exists():
            shutil.rmtree(pending)
        raise


def prepare(mods=MODS, saved=SAVED):
    ids = mod_ids(os.environ.get("MODS", ""))
    listing = mods / "modlist.txt"
    old, active = active_entries(listing)
    details = workshop_items(ids)
    chosen = {}

    def prepare_item(login, item):
        folder = mods / item
        if folder.is_symlink():
            raise ValueError(f"Workshop item {item} is a symbolic link")
        previous = active.get(item)
        detail = details.get(item)
        if detail and not detail.legacy:
            raise ValueError(f"Workshop item {item} is not tagged exclusively for Legacy")
        if detail:
            if previous and (existing := installed(folder / previous, expected_update=detail.updated)):
                return previous, existing
            # Reuse a finished staged copy after an interruption or a blocked backup.
            for candidate in sorted(folder.glob("content-*")):
                if candidate.name == previous:
                    continue
                if metadata := installed(candidate, expected_update=detail.updated):
                    return candidate.name, metadata
            try:
                return download(folder, item, detail.updated, login)
            except (OSError, ValueError, subprocess.TimeoutExpired) as error:
                if previous and (existing := installed(folder / previous)):
                    write_atomic(folder / ".failed", str(detail.updated))
                    print(f"[WARN]   Workshop item {item}: download failed; using verified installed copy", flush=True)
                    return previous, existing
                raise ValueError(f"Workshop item {item} has no usable PAK ({error})") from error
        if previous and (existing := installed(folder / previous)):
            return previous, existing
        raise ValueError(f"Workshop item {item} has no verified Legacy metadata or usable cached content")

    if ids:
        mods.mkdir(parents=True, exist_ok=True)
        with ThreadPoolExecutor(max_workers=4) as pool:
            pending = {item: pool.submit(prepare_item, login, item) for login, item in enumerate(ids, 1)}
            for item in ids:
                chosen[item] = pending[item].result()
    new = "".join(f"*{item}\\{folder}\\{info['name']}\n" for item, (folder, info) in chosen.items())

    map_marker = saved / ".hamcult-map"
    target_map = os.environ["MAP"] + "\n"
    if map_marker.is_symlink():
        raise ValueError("Map marker is a symbolic link")
    previous_map = map_marker.read_text() if map_marker.is_file() else ""
    if previous_map != target_map or old != new:
        archive = backup_world(mods.parents[2])
        if archive:
            print(f"[BACKUP] Offline world snapshot verified · backups/{archive}", flush=True)
        if new:
            write_atomic(listing, new)
        elif listing.exists():
            listing.unlink()
            sync_directory(listing.parent)
        write_atomic(map_marker, target_map)
    if not new and listing.exists():
        listing.unlink()
        sync_directory(listing.parent)
    # Exclude active versions from cleanup. Untouched operator-managed downloads and old layouts belong to
    # their operator. The immediately previous runtime generation is retained for an offline rollback.
    for item, (selected, _) in chosen.items():
        keep = {selected, active.get(item)}
        for candidate in (mods / item).glob("content-*"):
            if candidate.name not in keep and candidate.is_dir() and not candidate.is_symlink():
                shutil.rmtree(candidate)
    if ids:
        print(f"[ OK ]   {len(ids)} Legacy Workshop items ready in requested order", flush=True)


if __name__ == "__main__":
    try:
        prepare()
    except (OSError, ValueError, sqlite3.Error) as error:
        print(f"[ERROR]  World stays stopped: {error}", file=sys.stderr)
        raise SystemExit(1) from None
