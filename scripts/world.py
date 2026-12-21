"""Offline Legacy world checks and pre-change archives."""

import contextlib
from datetime import datetime, timezone
import os
from pathlib import Path
import re
import shutil
import sqlite3
import tarfile
from tempfile import NamedTemporaryFile

DATA = Path("/home/steam/server-files")
GAME = DATA / "game"
SAVED = GAME / "ConanSandbox/Saved"
MODS = GAME / "ConanSandbox/Mods"
PAST_COPY = re.compile(r"_(?:backup|build|upgrade)_", re.IGNORECASE)


def active_databases(saved=SAVED):
    return sorted(path for path in saved.glob("*.db") if not PAST_COPY.search(path.name))


def check_world(databases):
    for path in databases:
        if path.is_symlink() or not path.is_file() or path.stat().st_size == 0:
            raise ValueError(f"{path.name}: expected a nonempty regular world database")
        for suffix in ("-wal", "-shm", "-journal"):
            sidecar = path.with_name(path.name + suffix)
            if sidecar.is_symlink():
                raise ValueError(f"{sidecar.name}: world sidecar is a symbolic link")
        with contextlib.closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=3)) as db:
            result = db.execute("PRAGMA quick_check(1)").fetchone()
            if result != ("ok",):
                raise ValueError(f"{path.name}: SQLite quick_check failed")


def sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def write_atomic(path, text):
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, prefix=".writing-", delete=False) as stream:
        pending = Path(stream.name)
        try:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
            stream.close()
            pending.replace(path)
            sync_directory(path.parent)
        finally:
            pending.unlink(missing_ok=True)


def backup_world(data=DATA):
    game = data / "game"
    saved = game / "ConanSandbox/Saved"
    databases = active_databases(saved)
    if not databases:
        return None
    check_world(databases)
    files = list(databases)
    for path in databases:
        for suffix in ("-wal", "-journal"):
            sidecar = path.with_name(path.name + suffix)
            if sidecar.is_file():
                files.append(sidecar)
    files.extend(path for path in (saved / "Config").rglob("*.ini") if path.is_file())
    for path in (game / "ConanSandbox/Mods/modlist.txt", saved / ".hamcult-map"):
        if path.is_file():
            files.append(path)
    if any(path.is_symlink() for path in files):
        raise ValueError("Cannot archive symbolic links in the world or configuration")
    backups = data / "backups"
    backups.mkdir(mode=0o700, exist_ok=True)
    space = shutil.disk_usage(backups)
    required = max(1_048_576, 2 * sum(path.stat().st_size for path in files))
    if space.free < required:
        raise OSError(f"Backup needs {required} free bytes; {space.free} available")
    name = datetime.now(timezone.utc).strftime("world-%Y%m%dT%H%M%S.%fZ.tar.gz")
    with NamedTemporaryFile(dir=backups, prefix=".backup-", delete=False) as stream:
        pending = Path(stream.name)
        try:
            with tarfile.open(fileobj=stream, mode="w:gz", compresslevel=1) as archive:
                for path in files:
                    archive.add(path, arcname=path.relative_to(data), recursive=False)
            stream.flush()
            os.fsync(stream.fileno())
            stream.close()
            with tarfile.open(pending) as archive:
                if sorted(archive.getnames()) != sorted(path.relative_to(data).as_posix() for path in files):
                    raise ValueError("Archive member list differs from the backup source")
            pending.replace(backups / name)
            sync_directory(backups)
        finally:
            pending.unlink(missing_ok=True)
    for old in sorted(backups.glob("world-*.tar.gz"), reverse=True)[3:]:
        old.unlink()
    return name
