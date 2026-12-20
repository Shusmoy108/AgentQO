#!/usr/bin/env python3
"""Stop with an error unless TARGET has free space >= 2x the bytes to copy (fairness log 212).

Usage: space_guard.py TARGET --paths LABEL < local files or folders, one per line
       space_guard.py TARGET --sizes LABEL < file sizes in bytes, one per line (e.g. from the node)
Each file counts as its size rounded up to TARGET's allocation block (128 KB on the exFAT SSK) plus one more block,
for the ._ AppleDouble file macOS writes next to it on exFAT (65,107 of them took 8.5 GB in 20261219T170731).
"""
import os
import sys


def need(lines, mode, block):
    up = lambda n: -(-n // block) * block + block
    if mode == "--sizes":
        return sum(up(int(x)) for x in lines if x.strip())
    total = 0
    for p in (x.rstrip("\n") for x in lines):
        if os.path.isfile(p):
            total += up(os.path.getsize(p))
        elif os.path.isdir(p):
            for d, _, fs in os.walk(p):
                total += sum(up(os.path.getsize(os.path.join(d, f))) for f in fs if not os.path.islink(os.path.join(d, f)))
    return total


def check(target, n):
    s = os.statvfs(target)
    free = s.f_bavail * s.f_frsize
    return free >= 2 * n, free


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        assert need(["1", "131073", ""], "--sizes", 131072) == 5 * 131072
        assert check("/", 0)[0] and not check("/", 10**18)[0]
        sys.exit(print("selftest ok"))
    target, mode, label = sys.argv[1:4]
    n = need(sys.stdin, mode, os.statvfs(target).f_frsize)
    ok, free = check(target, n)
    msg = f"{label}: to copy {n / 1e9:.2f} GB, free on {target} {free / 1e9:.2f} GB (needs 2x)"
    print(("space ok: " if ok else "SPACE ERROR, stopping: ") + msg, file=sys.stderr if not ok else sys.stdout)
    sys.exit(0 if ok else 1)
