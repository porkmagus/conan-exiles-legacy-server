"""Check sizes and paths of the immutable files in the pinned Legacy depot."""

from pathlib import Path
import sys


def verify(install, inventory):
    root = install.resolve(strict=True)
    for entry in inventory.read_text(encoding="utf-8").splitlines():
        length, name = entry.split("\t", 1)
        path = root / name
        try:
            valid = path.resolve(strict=True) == path and path.is_file() and path.stat().st_size == int(length)
        except OSError:
            valid = False
        if not valid:
            raise ValueError(f"Missing, redirected or wrong-size Legacy depot file: {name}")


if __name__ == "__main__":
    try:
        verify(Path(sys.argv[1]), Path(__file__).with_name("legacy-depot.files"))
    except (OSError, ValueError) as error:
        sys.exit(str(error))
