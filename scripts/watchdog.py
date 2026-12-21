"""Decide whether the running Legacy server should restart."""

import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

from mods import MODS, active_entries, installed, mod_ids, workshop_items
from world import write_atomic

CONFIG = Path("/tmp/hamcult-legacy/rcon.yaml")
EMPTY_HEADER = "Idx | Char name | Player name | User ID | Platform ID | Platform Name"


def rcon_command(command):
    try:
        for _ in range(3):
            result = subprocess.run(
                ["rcon", "--config", CONFIG, "--timeout", "5s", command],
                capture_output=True, text=True, timeout=8,
            )
            if result.returncode == 0:
                return result.stdout
            # Legacy occasionally returns a mismatched ID during authentication. The CLI has not
            # sent the command when it reports this exact error, so retrying cannot rebroadcast.
            if "auth: rcon: response for another request" not in result.stderr:
                break
    except (OSError, subprocess.TimeoutExpired, UnicodeError):
        pass
    return None


def server_is_empty(reply):
    return reply is not None and reply.strip() == EMPTY_HEADER


def updates_available(ids):
    _, active = active_entries(MODS / "modlist.txt")
    for item, detail in workshop_items(ids).items():
        folder = MODS / item
        generation = active.get(item)
        cached = installed(folder / generation, verify=False) if generation else None
        try:
            failed = (folder / ".failed").read_text()
        except FileNotFoundError:
            failed = ""
        if detail.legacy and cached and detail.updated > cached["updated"] and str(detail.updated) != failed:
            return True
    return False


def watchdog(parent):
    password = os.environ.get("RCON_PASSWORD")
    interval = int(os.environ["RESTART_INTERVAL_HOURS"]) * 3600
    check_updates = os.environ["MOD_UPDATE_RESTART"] == "true"
    ids = mod_ids(os.environ.get("MODS", "")) if check_updates else []
    if not password:
        if interval or ids:
            print("[WARN]   Automatic restarts require an RCON password", flush=True)
        return
    write_atomic(CONFIG, json.dumps({"default": {
        "address": f"127.0.0.1:{os.environ['RCON_PORT']}", "password": password,
    }}))
    try:
        ready = time.monotonic()
        for _ in range(12):
            if rcon_command("listplayers") is not None:
                print("[ OK ]   Legacy RCON authenticated", flush=True)
                break
            time.sleep(5)
        else:
            print("[WARN]   Legacy RCON could not authenticate; automatic restarts are disabled for this run", flush=True)
            return

        while interval or ids:
            time.sleep(600)
            if ids and updates_available(ids):
                warned = True
                for minute in range(int(os.environ["RESTART_WARNING_MINUTES"]), 0, -1):
                    if rcon_command(f"broadcast Server restarting in {minute} minute(s) for a mod update") is None:
                        warned = False
                        break
                    time.sleep(60)
                if warned and updates_available(ids):
                    print("[RESTART] Workshop update", flush=True)
                    os.kill(parent, signal.SIGUSR1)
                    return
            if interval and time.monotonic() - ready >= interval and server_is_empty(rcon_command("listplayers")):
                print("[RESTART] Scheduled restart; RCON confirms nobody is online", flush=True)
                os.kill(parent, signal.SIGUSR1)
                return
    finally:
        CONFIG.unlink(missing_ok=True)


if __name__ == "__main__":
    try:
        watchdog(int(sys.argv[1]))
    except (OSError, ValueError) as error:
        print(f"[WARN]   Restart checks stopped: {error}", flush=True)
        raise SystemExit(1) from None
