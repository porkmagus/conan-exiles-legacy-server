"""Supervise Legacy bootstrap, Wine and ancillary processes as the game user."""

import fcntl
import os
from pathlib import Path
import re
import signal
import sqlite3
import subprocess
import sys
import time

from world import DATA, SAVED, active_databases, check_world, write_atomic

RUNTIME = Path("/usr/local/lib/conan-server")
STATE = Path("/tmp/hamcult-legacy")
LAUNCHED = STATE / "launched"
READY = STATE / "ready"
FAILURES = STATE / "failed-starts"
LOG = SAVED / "Logs/ConanSandbox.log"
WINE_PREFIX = Path("/home/steam/runtime/.wine")
SHUTDOWN = re.compile(rb"LogExit: ?(?:Display: ?)?Game engine shut down.*?LogExit: ?(?:Display: ?)?Exiting\.", re.S)
stopping = False


def request_stop(_sig, _frame):
    global stopping
    stopping = True


def signal_group(process, sig):
    try:
        os.killpg(process.pid, sig)
    except ProcessLookupError:
        pass


def cleanup(process):
    signal_group(process, signal.SIGTERM)
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        pass
    signal_group(process, signal.SIGKILL)
    process.wait()


def cleanup_wine():
    if not WINE_PREFIX.is_dir():
        return
    env = dict(os.environ, WINEPREFIX=str(WINE_PREFIX))
    try:
        for command in ("-k", "-w"):
            subprocess.run(["wineserver", command], env=env, timeout=4,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired):
        print("[WARN]   Wine prefix cleanup was not confirmed", flush=True)


def auxiliary(command, label):
    try:
        return subprocess.Popen(command, start_new_session=True)
    except OSError:
        print(f"[WARN]   Could not start {label}; the game can still run", flush=True)
        return None


def world_state():
    result = {}
    for database in active_databases():
        for path in (database, database.with_name(database.name + "-wal")):
            try:
                stat = path.stat()
                result[path] = (stat.st_mtime_ns, stat.st_size)
            except FileNotFoundError:
                pass
    return result


def log_position():
    try:
        stat = LOG.stat()
        return stat.st_ino, stat.st_size
    except FileNotFoundError:
        return None, 0


def confirmed_stop(process):
    inode, position = log_position()
    before = world_state()
    process.send_signal(signal.SIGINT)
    try:
        process.wait(timeout=150)
        with LOG.open("rb") as stream:
            if os.fstat(stream.fileno()).st_ino != inode:
                return False
            stream.seek(position)
            tail = stream.read(2_000_000)
        if process.returncode != 0 or not SHUTDOWN.search(tail):
            return False
        databases = active_databases()
        if not databases or not any(world_state().get(path) != before.get(path) for path in before):
            return False
        check_world(databases)
        return True
    except (OSError, ValueError, sqlite3.Error, subprocess.TimeoutExpired):
        return False


def wait_after_failure():
    try:
        count = int(FAILURES.read_text())
    except (OSError, ValueError):
        count = 0
    count = min(max(count, 0), 4)
    write_atomic(FAILURES, str(count + 1))
    delay = 60 * (2 ** count)
    print(f"[INFO]   Trying again in {delay} seconds; a manual restart can retry now", flush=True)
    deadline = time.monotonic() + delay
    while not stopping and time.monotonic() < deadline:
        time.sleep(1)


def supervise():
    signal.signal(signal.SIGTERM, request_stop)
    signal.signal(signal.SIGINT, request_stop)
    signal.signal(signal.SIGUSR1, request_stop)
    for marker in (LAUNCHED, READY, STATE / "rcon.yaml"):
        marker.unlink(missing_ok=True)
    Path("/tmp/.X99-lock").unlink(missing_ok=True)

    gamelog = auxiliary(
        ["nice", "-n", "19", sys.executable, "-IS", RUNTIME / "gamelog.py"], "the game log summary",
    )
    process = None
    watchdog = None
    ready_time = None
    next_query = 0
    try:
        process = subprocess.Popen([RUNTIME / "start.sh"], start_new_session=True)
        while process.poll() is None and not stopping:
            if ready_time is None and LAUNCHED.exists() and time.monotonic() >= next_query:
                next_query = time.monotonic() + 2
                result = subprocess.run([RUNTIME / "healthcheck.sh"], stdout=subprocess.DEVNULL)
                if result.returncode == 0 and process.poll() is None and not stopping:
                    READY.touch()
                    ready_time = time.monotonic()
                    print("[READY]  Legacy answers Steam queries", flush=True)
                    watchdog = auxiliary(
                        [sys.executable, "-ES", RUNTIME / "watchdog.py", str(os.getpid())], "restart checks",
                    )
            time.sleep(1)
        if stopping:
            FAILURES.unlink(missing_ok=True)
            launched = LAUNCHED.exists()
            LAUNCHED.unlink(missing_ok=True)
            READY.unlink(missing_ok=True)
            if watchdog:
                cleanup(watchdog)
                watchdog = None
            if not launched:
                print("[STOP]   Cancelling Legacy bootstrap", flush=True)
                return 0
            print("[STOP]   Asking Legacy to save and exit", flush=True)
            if confirmed_stop(process):
                print("[ OK ]   Legacy ended cleanly and a world write passed SQLite validation", flush=True)
                return 0
            print("[WARN]   Legacy save was not confirmed", flush=True)
            return 1
        print(f"[ERROR]  Server bootstrap or game exited (status {process.returncode})", flush=True)
    finally:
        for marker in (LAUNCHED, READY, STATE / "rcon.yaml"):
            marker.unlink(missing_ok=True)
        if watchdog:
            cleanup(watchdog)
        if process:
            cleanup(process)
            cleanup_wine()
        if gamelog:
            cleanup(gamelog)
    if ready_time is not None and time.monotonic() - ready_time >= 600:
        FAILURES.unlink(missing_ok=True)
    else:
        wait_after_failure()
    if stopping:
        FAILURES.unlink(missing_ok=True)
        return 0
    return process.returncode if process.returncode and process.returncode > 0 else 1


def main():
    try:
        fd = os.open(DATA / ".hamcult-lock", os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "rb+") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return supervise()
    except OSError as error:
        print(f"[ERROR]  Cannot lock or use the Legacy volume: {error}", flush=True)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
