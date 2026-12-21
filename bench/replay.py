"""Paced replay of the real Legacy Windows log fixture using the production parser."""

from argparse import ArgumentParser
import ctypes
from ctypes import wintypes
import importlib.util
import os
from pathlib import Path
import tempfile
import time


def rss_kib():
    if os.name != "nt":
        import resource
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss

    class Counters(ctypes.Structure):
        _fields_ = [("size", wintypes.DWORD), ("faults", wintypes.DWORD)] + [
            (name, ctypes.c_size_t) for name in ("peak_working_set", "working_set", "peak_paged", "paged",
                                                "peak_nonpaged", "nonpaged", "pagefile", "peak_pagefile")
        ]

    counters = Counters()
    counters.size = ctypes.sizeof(counters)
    current = ctypes.windll.kernel32.GetCurrentProcess
    current.restype = wintypes.HANDLE
    get_memory = ctypes.windll.psapi.GetProcessMemoryInfo
    get_memory.argtypes = (wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD)
    if not get_memory(current(), ctypes.byref(counters), counters.size):
        raise ctypes.WinError()
    return counters.peak_working_set // 1024


def main():
    root = Path(__file__).resolve().parents[1]
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=int, default=30)
    parser.add_argument("--rate", type=int, default=4000)
    args = parser.parse_args()
    if args.rate <= 0 or args.seconds <= 0:
        parser.error("Rate and duration must be positive")

    spec = importlib.util.spec_from_file_location("gamelog", root / "scripts/gamelog.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    lines = [line for line in (root / ".github/scripts/fixtures/legacy-windows.log").read_bytes().splitlines()
             if b":Error:" in line or b":Warning:" in line and b"LogRcon:" not in line]
    with tempfile.TemporaryDirectory() as directory:
        log = Path(directory) / "game.log"
        ready = log.with_name("ready")
        ready.touch()
        messages = []
        virtual_clock = 1
        reader = module.GameLog(log, messages.extend, ready=ready, now=lambda: virtual_clock)
        reader.poll()
        virtual_clock += module.SETTLE + 1
        reader.poll()
        chunk = (b"\n".join(lines) + b"\n") * (args.rate // len(lines))
        extra = b"".join(line + b"\n" for line in lines[:args.rate % len(lines)])
        with log.open("ab", buffering=0) as stream:
            started = time.monotonic()
            cpu = time.process_time()
            peak_sample = 0
            for second in range(args.seconds):
                stream.write(chunk + extra)
                virtual_clock += 1
                sample = time.process_time()
                reader.poll()
                peak_sample = max(peak_sample, time.process_time() - sample)
                time.sleep(max(0, started + second + 1 - time.monotonic()))
            stream.write(b"LogBench: Fatal: replay sentinel\n")
            reader.poll()
            if not any("replay sentinel" in message for message in messages):
                raise SystemExit("Parser did not catch up to the sentinel")
            reader.file.close()
            elapsed = time.monotonic() - started
            print("lines,elapsed_s,write_and_parse_cpu_pct,peak_poll_ms,peak_rss_kib,message_lines")
            print(f"{args.seconds * args.rate},{elapsed:.3f},{100 * (time.process_time() - cpu) / elapsed:.3f},"
                  f"{peak_sample * 1000:.1f},{rss_kib()},{len(messages)}")


if __name__ == "__main__":
    main()
