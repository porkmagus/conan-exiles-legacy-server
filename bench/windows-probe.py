"""Start an empty, independently downloaded Legacy depot on a Windows test host."""

import ctypes
import hashlib
import os
from pathlib import Path
import secrets
import socket
import struct
import subprocess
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
        return [field.decode("utf-8", "replace") for field in (name, map_name, folder, game, version)]


def rcon(port, password):
    def send(request_id, kind, message):
        body = struct.pack("<ii", request_id, kind) + message.encode() + b"\0\0"
        client.sendall(struct.pack("<i", len(body)) + body)

    def receive():
        size = struct.unpack("<i", stream.read(4))[0]
        if not 10 <= size <= 4096:
            raise ValueError("invalid RCON packet size")
        data = stream.read(size)
        request_id, kind = struct.unpack("<ii", data[:8])
        return request_id, kind, data[8:-2].decode("utf-8", "replace")

    with socket.create_connection(("127.0.0.1", port), timeout=3) as client, client.makefile("rb") as stream:
        send(1, 3, password)
        auth = receive()
        if auth[:2] == (1, 0):
            auth = receive()
        if auth[:2] != (1, 2):
            raise ValueError("RCON authentication failed")
        send(2, 2, "listplayers")
        reply = receive()
        if reply[:2] != (2, 0):
            raise ValueError("unexpected RCON response")
        return reply[2]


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
    if os.name != "nt" or len(sys.argv) != 3:
        sys.exit("Usage on Windows: python bench/windows-probe.py CLEAN_DEPOT BASE_PORT")
    game = Path(sys.argv[1]).resolve(strict=True)
    base = int(sys.argv[2])
    if not 49152 <= base <= 65532:
        sys.exit("Choose four consecutive high ports for the isolated probe.")
    exe = game / "ConanSandbox/Binaries/Win64/ConanSandboxServer-Win64-Shipping.exe"
    with exe.open("rb") as binary:
        if hashlib.file_digest(binary, "sha256").hexdigest() != (
            "0974a7b1902d87b0c0d5d1ceff28f4b2aa1f3edf86022f6a1b24ad3580dd1ad6"
        ):
            sys.exit("Expected the pinned Legacy depot.")
    saved = game / "ConanSandbox/Saved"
    if any(saved.glob("*.db*")) or (saved / "Logs").exists() or (saved / "Config").exists():
        sys.exit("Choose a clean, disposable depot with no configuration, logs or world.")
    config = saved / "Config/WindowsServer"
    config.mkdir(parents=True)
    password = secrets.token_hex(24)
    (config / "Game.ini").write_text(
        f"[RconPlugin]\nRconEnabled=1\nRconPassword={password}\nRconPort={base + 3}\n",
        encoding="ascii",
    )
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
            try:
                print(f"RCON listplayers: {rcon(base + 3, password)!r}", flush=True)
            except (OSError, ValueError, struct.error) as error:
                print(f"RCON unavailable: {error}", flush=True)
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
