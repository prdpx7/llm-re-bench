#!/usr/bin/env python3
"""Compare saved runs side by side, as markdown.

    scripts/compare.py results/qwen-run results/inkling-run > results/COMPARISON.md
"""
import json
import sys
from pathlib import Path

ROWS = [
    ("Model", lambda m: ", ".join(m["models"])),
    ("Started / ended", lambda m: f'{m["first_call"]} / {m["last_call"]}'),
    ("Model calls (failed)", lambda m: f'{m["model_calls"]} ({m["failed_calls"]})'),
    ("Time in model calls", lambda m: f'{m["minutes_in_model_calls"]} min'),
    ("Output tokens", lambda m: f'{m["output_tokens"]:,}'),
    ("Prompt tokens, summed over calls", lambda m: f'{m["prompt_tokens_sum"]:,}'),
    ("Largest context", lambda m: f'{m["largest_context"]:,}'),
    ("Output speed", lambda m: f'{m["output_tokens_per_s"]} tok/s'),
    ("Tool calls", lambda m: f'{m["tool_calls"]}: ' + ", ".join(f"{k} {v}" for k, v in m["tool_calls_by_name"].items())),
    ("Agent commits", lambda m: m["agent_commits"]),
    ("Uncommitted files at the end", lambda m: m["uncommitted_files"]),
    ("Files saved", lambda m: m["files_saved"]),
] + [(f"`{f}` written", (lambda f: lambda m: "yes" if m["deliverables"].get(f) else "no")(f))
     for f in ("driver.py", "answers.json", "REPORT.md", "NOTES.md")]


def main(dirs):
    if not dirs:
        sys.exit(__doc__)
    metas = [json.loads(Path(d, "meta.json").read_text()) for d in dirs]
    print("| | " + " | ".join(f'[{m["name"]}]({m["name"]}/trace.md)' for m in metas) + " |")
    print("|---" * (len(metas) + 1) + "|")
    for label, fn in ROWS:
        print(f"| {label} | " + " | ".join(str(fn(m)) for m in metas) + " |")
    print("\nSame image for all runs: " + ("yes" if len({m["image"] for m in metas}) == 1 else "**no**"))


if __name__ == "__main__":
    main(sys.argv[1:])
