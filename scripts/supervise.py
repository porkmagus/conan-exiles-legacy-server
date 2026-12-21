"""Run the Legacy bootstrap and Wine in a dedicated process group."""

import os
from pathlib import Path
import signal
import subprocess
import time
import fcntl

RUNTIME = Path("/usr/local/lib/conan-server")
STATE = Path("/tmp/hamcult-legacy")
LAUNCHED = STATE / "launched"
READY = STATE / "ready"
stopping = False


def request_stop(_sig, _frame):
    global stopping
    stopping = True


def signal_group(process, sig):
    try:
        os.killpg(process.pid, sig)
    except ProcessLookupError:
        pass


def supervise():
    signal.signal(signal.SIGTERM, request_stop)
    signal.signal(signal.SIGINT, request_stop)
    for marker in (LAUNCHED, READY):
        marker.unlink(missing_ok=True)
    Path("/tmp/.X99-lock").unlink(missing_ok=True)

    process = subprocess.Popen([RUNTIME / "start.sh"], start_new_session=True)
    try:
        while process.poll() is None and not stopping:
            if LAUNCHED.exists() and not READY.exists():
                result = subprocess.run([RUNTIME / "healthcheck.sh"], stdout=subprocess.DEVNULL)
                if result.returncode == 0 and process.poll() is None and not stopping:
                    READY.touch()
                    print("[READY]  Legacy answers Steam queries", flush=True)
            time.sleep(1)
        if not stopping:
            print(f"[ERROR]  Server bootstrap or game exited (status {process.returncode})", flush=True)
            return process.returncode if process.returncode and process.returncode > 0 else 1
        if not LAUNCHED.exists():
            print("[STOP]   Cancelling Legacy bootstrap", flush=True)
            return 0
        # A standalone Windows run confirmed console Ctrl-C exits the UE4 process.
        # Confirming the actual Wine save is a separate lifecycle check.
        process.send_signal(signal.SIGINT)
        try:
            process.wait(timeout=150)
        except subprocess.TimeoutExpired:
            pass
        print("[WARN]   Legacy save has not been confirmed", flush=True)
        return 1
    finally:
        for marker in (LAUNCHED, READY):
            marker.unlink(missing_ok=True)
        signal_group(process, signal.SIGTERM)
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            pass
        signal_group(process, signal.SIGKILL)
        process.wait()


def main():
    mount = Path("/home/steam/server-files")
    try:
        fd = os.open(mount / ".hamcult-lock", os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "rb+") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return supervise()
    except OSError as error:
        print(f"[ERROR]  Cannot lock or use the Legacy volume: {error}", flush=True)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
