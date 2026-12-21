"""Read real UE4 excerpts and inject faults separately."""
from pathlib import Path
import importlib.util
import os
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
MODULE = ROOT / "scripts/gamelog.py"
spec = importlib.util.spec_from_file_location("gamelog", MODULE)
gamelog = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gamelog)
FIXTURE = Path(__file__).with_name("fixtures") / "legacy-windows.log"
CLOCK = b"[2026.12.21-08.42.21:009][  1]"


class GameLogTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "game.log"
        self.ready = self.path.with_name("ready")
        self.output = []
        self.time = 1
        self.log = gamelog.GameLog(self.path, self.output.extend, ["secret-token"], self.ready, lambda: self.time)
        self.addCleanup(self.close_file)

    def close_file(self):
        if self.log.file:
            self.log.file.close()

    def append(self, data):
        with self.path.open("ab") as raw:
            raw.write(data)

    def advance(self):
        self.ready.touch()
        self.log.poll()
        self.time += gamelog.SETTLE + 1
        self.log.poll()

    def test_observed_format_and_raw_preservation(self):
        original = FIXTURE.read_bytes()
        # Use the observed clean shutdown separately from the startup accounting.
        startup = original.split(CLOCK + b"LogExit:", 1)[0].split(b"LogExit: Preparing", 1)[0]
        startup = startup.rsplit(b"\n", 1)[0] + b"\n"
        self.append(startup)
        self.advance()
        self.assertIn(b"pippi", self.log.mods)
        self.assertEqual(self.log.mounts[b"jaarfishing"], {b"3695456926"})
        self.assertTrue(any("While loading" in line for line in self.output))
        self.assertFalse(any("Rcon" in line for line in self.output))
        self.assertEqual(self.path.read_bytes(), startup)

    def test_grouping_attribution_rate_limiting_and_fatal(self):
        self.append(b"LogModManager: Mounting mod pak file: C:/x/Mods/880454836/content-xyz/Pippi.pak\n")
        self.append(CLOCK + b"LogModManager: AddActiveModControllerClass: /Game/Mods/Pippi/test\n")
        self.advance()
        for index in range(100):
            self.append(CLOCK + f"LogAsset:Error: Failed at '/Game/Mods/Pippi/Asset{index}' secret-token\n".encode())
        self.append(CLOCK + b"Other:Warning: Cannot load /Game/Mods/Maybe/asset\n")
        self.append(CLOCK + b"Other:Fatal: fatal \xff evidence\n")
        self.log.poll()
        self.log.sum_up(self.time)
        report = "\n".join(self.output)
        self.assertIn("880454836", report)
        self.assertIn("Cause unconfirmed", report)
        self.assertIn("which no loaded mod registered", report)
        self.assertIn("99×", report)
        self.assertIn("Fatal error:", report)
        self.assertNotIn("secret-token", report)

    def test_rotation_truncation_and_malformed_lines(self):
        self.advance()
        self.append(b"garbage\xff\x00\n" + CLOCK + b"Test:Warning: first line follows\n")
        self.log.poll()
        self.close_file()
        moved = self.path.with_suffix(".old")
        if os.name == "nt":
            # Close the file handle before renaming since Windows forbids renaming the open file.
            self.log.file = None
        self.path.replace(moved)
        self.append(CLOCK + b"Test:Error: rotated input follows\n")
        self.log.poll()
        with self.path.open("wb") as raw:
            raw.write(b"Other:Fatal: end\n")
        self.log.poll()
        report = "\n".join(self.output)
        for value in ("first line", "rotated input", "Fatal error"):
            self.assertIn(value, report)


if __name__ == "__main__":
    unittest.main()
