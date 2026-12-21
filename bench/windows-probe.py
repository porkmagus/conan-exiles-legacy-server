"""Start an empty, independently downloaded Legacy depot on a Windows test host."""

import ctypes
import hashlib
import json
import os
from pathlib import Path
import argparse
import re
import secrets
import socket
import subprocess
import tempfile
import sys
import time


def query(port):
    request = b"\xff\xff\xff\xffTSource Engine Query\0"
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as client:
        client.settimeout(2)
        client.connect(("127.0.0.1", port))
        client.send(request)
        reply = client.recv(4096)
        if reply.startswith(b"\xff\xff\xff\xffA") and len(reply) == 9:
            client.send(request + reply[5:])
            reply = client.recv(4096)
        if not reply.startswith(b"\xff\xff\xff\xffI"):
            raise ValueError("unexpected A2S reply")
        name, map_name, folder, game, details = reply[6:].split(b"\0", 4)
        version = details[9:].split(b"\0", 1)[0]
        return [field.decode("utf-8", "replace") for field in (name, map_name, folder, game, version)], details[7]


def rcon(cli, port, password):
    with tempfile.TemporaryDirectory(prefix="legacy-rcon-") as scratch:
        config = Path(scratch) / "rcon.yaml"
        config.write_text(json.dumps({"default": {"address": f"127.0.0.1:{port}", "password": password}}))
        return subprocess.run([cli, "--config", config, "--timeout", "5s", "listplayers"],
                              cwd=scratch, capture_output=True, text=True, timeout=10)


def interrupt(process):
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.FreeConsole()
    if not kernel.AttachConsole(process.pid):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        if not kernel.SetConsoleCtrlHandler(None, True) or not kernel.GenerateConsoleCtrlEvent(0, 0):
            raise ctypes.WinError(ctypes.get_last_error())
        time.sleep(0.3)
    finally:
        kernel.FreeConsole()


def main():
    if os.name != "nt":
        sys.exit("This probe requires Windows.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("clean_depot", type=Path)
    parser.add_argument("base_port", type=int)
    parser.add_argument("rcon_cli", nargs="?", type=Path)
    parser.add_argument("--reuse", action="store_true", help="reuse a previous disposable probe directory")
    parser.add_argument("--hold", type=int, default=0, help="seconds to leave the server ready for a local client")
    args = parser.parse_args()
    game = args.clean_depot.resolve(strict=True)
    base = args.base_port
    if not 49152 <= base <= 65532:
        sys.exit("Choose four consecutive high ports for the isolated probe.")
    exe = game / "ConanSandbox/Binaries/Win64/ConanSandboxServer-Win64-Shipping.exe"
    with exe.open("rb") as binary:
        if hashlib.file_digest(binary, "sha256").hexdigest() != (
            "0974a7b1902d87b0c0d5d1ceff28f4b2aa1f3edf86022f6a1b24ad3580dd1ad6"
        ):
            sys.exit("Expected the pinned Legacy depot.")
    saved = game / "ConanSandbox/Saved"
    config = saved / "Config/WindowsServer"
    marker = game / ".hamcult-windows-probe"
    if args.reuse:
        if not marker.is_file() or marker.read_text() != str(base):
            sys.exit("Reuse requires a previous disposable probe with the same port range.")
        password = re.search(r"(?m)^RconPassword=([0-9a-f]{48})$", (config / "Game.ini").read_text())
        if not password:
            sys.exit("The disposable probe has no generated RCON password.")
        password = password[1]
    else:
        if any(saved.glob("*.db*")) or (saved / "Logs").exists() or (saved / "Config").exists():
            sys.exit("Choose a clean, disposable depot with no configuration, logs or world.")
        config.mkdir(parents=True)
        password = secrets.token_hex(24)
        (config / "Game.ini").write_text(
            f"[RconPlugin]\nRconEnabled=1\nRconPassword={password}\nRconPort={base + 3}\n",
            encoding="ascii",
        )
        join_password = "" if args.hold else secrets.token_hex(24)
        (config / "Engine.ini").write_text(
            f"[OnlineSubsystem]\nServerPassword={join_password}\n", encoding="ascii",
        )
        marker.write_text(str(base))
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = subprocess.SW_HIDE
    env = dict(os.environ, SteamAppId="440900", SteamGameId="440900")
    command = [
        str(exe), "/Game/Maps/ConanSandbox/ConanSandbox", "-server", "-log", "-MULTIHOME=127.0.0.1",
        f"-port={base}", f"-queryport={base + 2}", "-MaxPlayers=4", "-ServerName=HamCult-Legacy-Probe",
    ]
    started = time.monotonic()
    with subprocess.Popen(command, cwd=game, env=env, creationflags=subprocess.CREATE_NEW_CONSOLE,
                          startupinfo=startup) as process:
        try:
            while time.monotonic() - started < 180:
                if process.poll() is not None:
                    raise RuntimeError(f"Server exited during startup ({process.returncode})")
                try:
                    result = query(base + 2)
                except (OSError, ValueError):
                    time.sleep(2)
                    continue
                print(f"A2S after {time.monotonic() - started:.1f}s: {result!r}", flush=True)
                break
            else:
                raise RuntimeError("No A2S readiness within 180 seconds")
            if args.rcon_cli is not None:
                cli = args.rcon_cli.resolve(strict=True)
                for secret in (password, secrets.token_hex(24)):
                    reply = rcon(cli, base + 3, secret)
                    print(f"RCON exit {reply.returncode}: {(reply.stdout + reply.stderr)!r}", flush=True)
            if args.hold:
                print(f"Local client can connect to 127.0.0.1:{base} for {args.hold} seconds", flush=True)
                try:
                    process.wait(timeout=args.hold)
                except subprocess.TimeoutExpired:
                    pass
        finally:
            if process.poll() is None:
                try:
                    interrupt(process)
                    print("Windows console Ctrl-C sent", flush=True)
                    process.wait(60)
                except (OSError, subprocess.TimeoutExpired) as error:
                    print(f"Ctrl-C stop unconfirmed: {error}", flush=True)
                    process.kill()
                    process.wait(10)
            print(f"Windows process exit: {process.returncode}", flush=True)
            print("World files:", sorted(path.name for path in saved.glob("*.db*")), flush=True)


if __name__ == "__main__":
    main()
