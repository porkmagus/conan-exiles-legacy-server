"""Transactional Legacy state tests with a synthetic SQLite world and workshop."""
from collections import namedtuple
from contextlib import closing
from pathlib import Path
import os
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import mods
import watchdog
import world


class StateTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.data = Path(scratch.name)
        self.saved = self.data / "game/ConanSandbox/Saved"
        self.moddir = self.saved.with_name("Mods")
        self.saved.mkdir(parents=True)
        config = self.saved / "Config/WindowsServer"
        config.mkdir(parents=True)
        (config / "Game.ini").write_text("[Custom]\nKeepMe=true\n")
        self.database = self.saved / "game.db"
        with closing(sqlite3.connect(self.database)) as connection, connection:
            connection.execute("CREATE TABLE characters (value text)")
            connection.execute("INSERT INTO characters VALUES ('isolated test')")
        env = patch.dict(os.environ, {"MAP": "/Game/Maps/ConanSandbox/ConanSandbox", "MODS": "11,22,11"})
        env.start()
        self.addCleanup(env.stop)
        if os.name == "nt":
            restart_signal = patch.object(watchdog.signal, "SIGUSR1", 10, create=True)
            restart_signal.start()
            self.addCleanup(restart_signal.stop)
            fsync = patch.object(world, "sync_directory")
            fsync.start()
            self.addCleanup(fsync.stop)
            fsync = patch.object(mods, "sync_directory")
            fsync.start()
            self.addCleanup(fsync.stop)
        self.listing = self.moddir / "modlist.txt"
        self.versions = {"11": mods.WorkshopItem(10, True), "22": mods.WorkshopItem(20, True)}
        self.fetched = []

    def download(self, folder, item, current, _login):
        self.fetched.append(item)
        name = f"content-{current}"
        path = folder / name
        path.mkdir(parents=True, exist_ok=True)
        pak = path / f"item{item}.pak"
        pak.write_bytes(b"fixture only" + bytes([current]))
        info = {"name": pak.name, "updated": current, "size": pak.stat().st_size, "sha256": mods.sha256(pak)}
        import json
        (path / ".verified.json").write_text(json.dumps(info))
        return name, info

    def prepare(self, download=None):
        with patch.object(mods, "workshop_items", return_value=self.versions):
            with patch.object(mods, "download", side_effect=download or self.download):
                mods.prepare(self.moddir, self.saved)

    def archives(self):
        return sorted((self.data / "backups").glob("world-*.tar.gz"))

    def test_order_cache_update_removal_and_restore(self):
        self.prepare()
        self.assertEqual(self.listing.read_text().splitlines(), [r"*11\content-10\item11.pak", r"*22\content-20\item22.pak"])
        self.assertCountEqual(self.fetched, ["11", "22"])
        self.fetched.clear()
        self.prepare()
        self.assertEqual(self.fetched, [])
        self.assertEqual(len(self.archives()), 1)
        self.versions["22"] = mods.WorkshopItem(21, True)
        old_pak = self.moddir / "22/content-20/item22.pak"
        with patch.object(mods, "sha256", wraps=mods.sha256) as digest:
            self.prepare()
        hashed = [call.args[0] for call in digest.call_args_list]
        self.assertNotIn(old_pak, hashed)
        self.assertIn(self.moddir / "22/content-21/item22.pak", hashed)
        self.assertEqual(self.fetched, ["22"])
        self.assertEqual(len(self.archives()), 2)
        os.environ["MODS"] = ""
        self.prepare()
        self.assertFalse(self.listing.exists())
        self.assertEqual(len(self.archives()), 3)
        restored = self.data / "restored"
        with tarfile.open(self.archives()[0]) as archive:
            archive.extractall(restored, filter="data")
        with closing(sqlite3.connect(restored / self.database.relative_to(self.data))) as database:
            self.assertEqual(database.execute("SELECT value FROM characters").fetchone(), ("isolated test",))

    def test_failed_or_damaged_download_keeps_the_prior_list(self):
        self.prepare()
        original = self.listing.read_bytes()
        self.versions["11"] = mods.WorkshopItem(12, True)

        def broken(*_args):
            raise OSError("fake network loss")

        self.prepare(broken)
        self.assertEqual(self.listing.read_bytes(), original)
        self.assertEqual((self.moddir / "11/.failed").read_text(), "12")
        active_pak = self.moddir / "11/content-10/item11.pak"
        active_pak.write_bytes(b"x" * active_pak.stat().st_size)
        with self.assertRaisesRegex(ValueError, "no usable PAK"):
            self.prepare(broken)
        self.assertEqual(self.listing.read_bytes(), original)
        self.assertEqual(len(self.archives()), 1)

    def test_workshop_download_retries_with_clean_staging(self):
        self.moddir.mkdir()
        if os.name == "nt":
            fsync = patch.object(mods.os, "fsync")
            fsync.start()
            self.addCleanup(fsync.stop)
        attempts = []

        def run(command, *, stdout, **_kwargs):
            stage = Path(command[command.index("-dir") + 1])
            self.assertEqual(list(stage.iterdir()), [])
            attempts.append(stage)
            if len(attempts) == 1:
                (stage / "partial.pak").write_bytes(b"incomplete download")
            else:
                (stage / "test.pak").write_bytes(b"verified download")
                stdout.write(b"Total downloaded: 17 bytes from 1 depots\n")
            return subprocess.CompletedProcess(command, 0)

        folder = self.moddir / "11"
        with patch.object(mods.subprocess, "run", side_effect=run), patch.object(mods.time, "sleep") as sleep:
            generation, metadata = mods.download(folder, "11", 10, 1)
        sleep.assert_called_once_with(2)
        stage = folder / generation
        self.assertEqual(attempts, [stage, stage])
        self.assertEqual(mods.installed(stage), metadata)

    def test_workshop_download_fails_closed_after_retry(self):
        self.moddir.mkdir()
        folder = self.moddir / "11"
        incomplete = subprocess.CompletedProcess([], 0)
        with patch.object(mods.subprocess, "run", return_value=incomplete) as run, patch.object(mods.time, "sleep"):
            with self.assertRaisesRegex(ValueError, "Steam did not report one completed Workshop depot"):
                mods.download(folder, "11", 10, 1)
        self.assertEqual(run.call_count, 2)
        self.assertEqual(list(folder.iterdir()), [])

    def test_invalid_workshop_payload_is_refused_without_retry(self):
        self.moddir.mkdir()

        def run(command, *, stdout, **_kwargs):
            stage = Path(command[command.index("-dir") + 1])
            (stage / "empty.pak").touch()
            stdout.write(b"Total downloaded: 0 bytes from 1 depots\n")
            return subprocess.CompletedProcess(command, 0)

        folder = self.moddir / "11"
        with patch.object(mods.subprocess, "run", side_effect=run) as command:
            with self.assertRaisesRegex(ValueError, "Workshop PAK is empty"):
                mods.download(folder, "11", 10, 1)
        command.assert_called_once()
        self.assertEqual(list(folder.iterdir()), [])

    def test_corrupt_world_and_space_failure_block_mod_commit(self):
        self.prepare()
        original = self.listing.read_bytes()
        os.environ["MODS"] = "22"
        space = namedtuple("Space", "free")
        with patch.object(world.shutil, "disk_usage", return_value=space(1)):
            with self.assertRaisesRegex(OSError, "free bytes"):
                self.prepare()
        self.database.write_bytes(b"Not an SQLite database")
        with self.assertRaises(sqlite3.DatabaseError):
            self.prepare()
        self.assertEqual(len(self.archives()), 1)
        self.assertEqual(self.listing.read_bytes(), original)

    def test_reject_wrong_edition_without_modifying_active_list(self):
        self.prepare()
        original = self.listing.read_bytes()
        self.versions["11"] = mods.WorkshopItem(11, False)
        with self.assertRaisesRegex(ValueError, "exclusively for Legacy"):
            self.prepare()
        self.assertEqual(self.listing.read_bytes(), original)

    def test_rcon_requires_a_positive_empty_reply(self):
        header = watchdog.EMPTY_HEADER
        self.assertTrue(watchdog.server_is_empty(header + "\r\n"))
        for response in (None, "", "permission denied", "Idx", header + "\n0 | someone", header + "\nmalformed"):
            self.assertFalse(watchdog.server_is_empty(response))

    def test_rcon_retries_only_pre_command_auth_mismatch(self):
        retry = subprocess.CompletedProcess([], 1, "", "cli: execute: auth: rcon: response for another request")
        success = subprocess.CompletedProcess([], 0, "reply", "")
        with patch.object(watchdog.subprocess, "run", side_effect=[retry, success]) as run:
            self.assertEqual(watchdog.rcon_command("broadcast test"), "reply")
            self.assertEqual(run.call_count, 2)
        denied = subprocess.CompletedProcess([], 1, "", "authentication failed")
        with patch.object(watchdog.subprocess, "run", return_value=denied) as run:
            self.assertIsNone(watchdog.rcon_command("listplayers"))
            self.assertEqual(run.call_count, 1)

    def test_scheduled_restart_waits_for_uptime_and_empty_server(self):
        header = watchdog.EMPTY_HEADER
        with patch.dict(os.environ, {"RESTART_INTERVAL_HOURS": "1", "MOD_UPDATE_RESTART": "false",
                                     "RCON_PASSWORD": "test-password", "RCON_PORT": "25575"}):
            with patch.object(watchdog, "CONFIG", self.data / "rcon.yaml"), \
                    patch.object(watchdog.time, "monotonic", side_effect=[1, 100, 3700, 4300, 4900]), \
                    patch.object(watchdog.time, "sleep") as waits, patch.object(watchdog.os, "kill") as restart, \
                    patch.object(watchdog, "rcon_command", side_effect=[header, header + "\n0 | someone", None, header]):
                watchdog.watchdog(4711)
                restart.assert_called_once_with(4711, watchdog.signal.SIGUSR1)
                self.assertEqual(waits.call_count, 4)

    def test_mod_restart_warning_timing(self):
        header = watchdog.EMPTY_HEADER
        with patch.dict(os.environ, {"RESTART_INTERVAL_HOURS": "0", "MOD_UPDATE_RESTART": "true",
                                     "RESTART_WARNING_MINUTES": "2", "RCON_PASSWORD": "test-password",
                                     "RCON_PORT": "25575"}):
            with patch.object(watchdog, "CONFIG", self.data / "rcon.yaml"), \
                    patch.object(watchdog.time, "sleep") as waits, patch.object(watchdog.os, "kill") as restart, \
                    patch.object(watchdog, "updates_available", return_value=True), \
                    patch.object(watchdog, "rcon_command", side_effect=[header, None, "", ""]) as rcon:
                watchdog.watchdog(4711)
                restart.assert_called_once_with(4711, watchdog.signal.SIGUSR1)
                self.assertEqual([call.args[0] for call in waits.call_args_list], [600, 600, 60, 60])
                self.assertEqual([call.args[0] for call in rcon.call_args_list], [
                    "listplayers", "broadcast Server restarting in 2 minute(s) for a mod update",
                    "broadcast Server restarting in 2 minute(s) for a mod update",
                    "broadcast Server restarting in 1 minute(s) for a mod update",
                ])


if __name__ == "__main__":
    unittest.main()
