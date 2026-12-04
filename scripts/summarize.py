#!/usr/bin/env python3
"""Draft the summary of a run that goes into git.

    scripts/summarize.py <task> <name>

Reads the full run in .runs/<task>/results/<name>/ and writes
tasks/<task>/results/<name>/README.md (a draft to edit by hand) and meta.json.
The full run (trace, raw logs, sessions, agent files) is published to Hugging Face
with ./bench <task> publish <name>; the README links to it.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from trace import records  # noqa: E402


def env(name, default=""):
    for line in (ROOT / "core" / "config" / "bench.env").read_text().splitlines():
        if line.startswith(name + "="):
            return line.split("=", 1)[1].strip().strip('"')
    return default


def text_of(content):
    if isinstance(content, str):
        return content
    return " ".join(c.get("text", "") for c in content or [] if isinstance(c, dict))


def human_messages(recs):
    """Messages typed by the person driving pi (not the task prompt pi was started with,
    not compaction summaries pi injects)."""
    seen, out = set(), []
    for r in recs:
        for m in r.get("new_messages") or []:
            if m.get("role") != "user":
                continue
            t = text_of(m.get("content")).strip()
            if not t or t in seen or t.startswith(("<conversation>", "# Conversation", "The conversation history")):
                continue
            seen.add(t)
            out.append((r.get("ts", "")[11:16], t))
    return out


def main(task, name):
    run = ROOT / ".runs" / task / "results" / name
    out = ROOT / "tasks" / task / "results" / name
    meta = json.loads((run / "meta.json").read_text())
    recs = list(records(run))
    msgs = human_messages(recs)
    final = next((text_of((r.get("response") or {}).get("content")) for r in reversed(recs)
                  if (r.get("response") or {}).get("content")), "")
    commits = (run / "commits.txt").read_text().splitlines() if (run / "commits.txt").exists() else []
    hf = env("HF_RUNS_REPO")
    link = f"https://huggingface.co/datasets/{hf}/tree/main/{task}/{name}" if hf else "(not published yet)"
    model = ", ".join(meta["models"])
    lines = [
        f"# {name}",
        "",
        "> Draft written by `scripts/summarize.py`. Edit it: say what happened and what mattered.",
        "",
        f"**Model:** {model}  ",
        f"**When:** {meta['first_call']} to {meta['last_call']}  ",
        f"**Full run (trace, raw logs, agent files):** {link}",
        "",
        "## Outcome",
        "",
        "TODO: did it solve the task? What did it end up with?",
        "",
        "## How it went",
        "",
        "TODO: the key moments, in order.",
        "",
        "## Help it got",
        "",
        f"The person driving it sent {len(msgs) - 1 if msgs else 0} message(s) after the task prompt:",
        "",
    ]
    lines += [f"- {ts} UTC: {t[:300].replace(chr(10), ' ')}" for ts, t in msgs[1:]] or ["- none"]
    lines += [
        "",
        "## Numbers",
        "",
        "| | |",
        "|---|---|",
        f"| Model calls | {meta['model_calls']} ({meta['failed_calls']} failed), {meta['conversations']} conversation(s) |",
        f"| Time in model calls | {meta['minutes_in_model_calls']} min |",
        f"| Output tokens | {meta['output_tokens']:,} at {meta['output_tokens_per_s']} tok/s |",
        f"| Largest context | {meta['largest_context']:,} tokens |",
        f"| Tool calls | {meta['tool_calls']}: " + ", ".join(f"{k} {v}" for k, v in meta["tool_calls_by_name"].items()) + " |",
        f"| Agent commits | {meta['agent_commits']} |",
        "",
        "## Agent's commits",
        "",
    ]
    lines += [f"- {c}" for c in commits] or ["- none"]
    if final:
        lines += ["", "## Agent's last message", "", "```", final.strip()[:3000], "```"]
    out.mkdir(parents=True, exist_ok=True)
    (out / "README.md").write_text("\n".join(lines) + "\n")
    (out / "meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"wrote {out.relative_to(ROOT)}/README.md (draft) and meta.json")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
