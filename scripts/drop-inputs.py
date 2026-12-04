#!/usr/bin/env python3
"""Remove task inputs from a saved result, so results never republish them.

    scripts/drop-inputs.py <task> <result dir>

Hashes every file inside the task's inputs (installers are unpacked recursively:
7z/NSIS/zip archives and Electron .asar files) and deletes any file under
<result dir>/work with the same SHA-256. The hash list is built once, offline,
inside the task's own container, and cached in .runs/<task>/input-hashes.txt.
"""
import hashlib
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Runs inside the task container (no network): unpack /opt/installers recursively, print hashes.
UNPACK = r'''
import hashlib, os, subprocess, sys
from pathlib import Path
out = Path("/tmp/unpack"); out.mkdir()
queue = [Path(p) for p in Path("/opt/installers").iterdir() if p.is_file()]
seen = set()
while queue:
    f = queue.pop()
    h = hashlib.sha256()
    with open(f, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    if h.hexdigest() in seen:
        continue
    seen.add(h.hexdigest()); print(h.hexdigest(), flush=True)
    dest = out / f"x{len(seen)}"
    name = f.name.lower()
    if name.endswith(".asar"):
        ok = subprocess.run(["asar", "extract", str(f), str(dest)], capture_output=True).returncode == 0
    elif name.endswith((".exe", ".7z", ".zip")):
        ok = subprocess.run(["7z", "x", "-y", "-bd", f"-o{dest}", str(f)], capture_output=True).returncode == 0
    else:
        continue
    if ok and dest.exists():
        queue += [p for p in dest.rglob("*") if p.is_file()]
'''


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def input_hashes(task):
    cache = ROOT / ".runs" / task / "input-hashes.txt"
    if not cache.exists():
        print(f"hashing the inputs of {task} (once, unpacks the installers offline)...", flush=True)
        r = subprocess.run(["docker", "run", "--rm", "--network", "none", "--cap-drop", "ALL",
                            "--security-opt", "no-new-privileges:true", "--tmpfs", "/tmp:size=16g",
                            "--entrypoint", "python3", f"llm-re-bench-{task}:latest", "-c", UNPACK],
                           capture_output=True, text=True)
        if r.returncode != 0:
            sys.exit(f"hashing inputs failed:\n{r.stderr[-2000:]}")
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(r.stdout)
    return set(cache.read_text().split())


def main(task, result):
    work = Path(result) / "work"
    if not work.is_dir():
        return
    known = input_hashes(task)
    dropped = []
    for f in sorted(work.rglob("*")):
        # empty files match empty files inside the inputs but carry nothing: keep them
        if f.is_file() and not f.is_symlink() and f.stat().st_size > 0 and sha(f) in known:
            dropped.append(str(f.relative_to(work)))
            f.unlink()
    note = Path(result) / "skipped-files.txt"
    with open(note, "a") as fh:
        fh.writelines(f"{d}  (task input, not republished)\n" for d in dropped)
    print(f"left out {len(dropped)} task input file(s)" + (f": {', '.join(dropped[:5])}" if dropped else ""))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
