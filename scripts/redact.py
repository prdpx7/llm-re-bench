#!/usr/bin/env python3
"""Replace your home path and user name in a run folder before it is published.

    scripts/redact.py <run dir>

Edits text files in place: $HOME -> "~", your user name -> "user", and any other home
folder path (/home/<name>, /Users/<name>, C:\\Users\\<name>, e.g. vendor build paths printed from a
binary) -> <user>. The sandbox user /home/node is kept. Binary files are left alone
(gitleaks still checks everything before upload).
"""
import getpass
import os
import re
import sys
from pathlib import Path


def main(run):
    home, user = os.path.expanduser("~"), getpass.getuser()
    pairs = [(home, "~"), (user, "user")] if user not in ("user", "node", "root") else [(home, "~")]
    changed = 0
    for f in Path(run).rglob("*"):
        if not f.is_file() or f.is_symlink():
            continue
        try:
            text = f.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        new = text
        for a, b in pairs:
            new = new.replace(a, b)
        new = re.sub(r"/home/(?!node\b)[A-Za-z0-9._-]+", "/home/<user>", new)
        new = re.sub(r"/Users/[A-Za-z0-9._-]+", "/Users/<user>", new)
        new = re.sub(r"([A-Za-z]:)(\\+|/)Users(\\+|/)[A-Za-z0-9._-]+", r"\1\2Users\3<user>", new)
        if new != text:
            f.write_text(new, encoding="utf-8")
            changed += 1
    print(f"redacted {changed} file(s) in {run}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
