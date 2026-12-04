#!/usr/bin/env python3
"""Turn the bridge's model-call log into a readable trace.

    scripts/trace.py traces --follow     print one line per model call as it happens
    scripts/trace.py DIR                 write DIR/trace.md (DIR holds llm-*.jsonl)
    scripts/trace.py DIR --stdout        print the markdown instead of writing it

DIR is ./traces (live) or a saved run in results/<name>.
"""
import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

CLIP = 3000


def clip(text, n=CLIP):
    text = text if isinstance(text, str) else json.dumps(text, ensure_ascii=False)
    return text if len(text) <= n else text[:n] + f"\n… [{len(text) - n} more characters in the jsonl]"


def content_text(content):
    if isinstance(content, str):
        return content
    parts = []
    for c in content or []:
        if isinstance(c, dict):
            parts.append(c.get("text") or f"[{c.get('type')}]")
    return "\n".join(parts)


def records(directory):
    for f in sorted(Path(directory).glob("llm-*.jsonl")):
        for line in open(f, errors="replace"):
            if line.strip():
                try:
                    yield json.loads(line)
                except ValueError:
                    pass


def tok(r):
    u = (r.get("response") or {}).get("usage") or {}
    return u.get("prompt_tokens") or 0, u.get("completion_tokens") or 0


def speed(r):
    t = (r.get("response") or {}).get("timings") or {}
    return t.get("prompt_per_second"), t.get("predicted_per_second")


def one_line(r):
    resp = r.get("response") or {}
    calls = ", ".join(f"{t['name']}({clip(t['arguments'], 70)})" for t in resp.get("tool_calls") or [])
    text = clip((resp.get("content") or "").replace("\n", " "), 90)
    p, c = tok(r)
    return (f"{r.get('ts', '')[11:19]} #{r.get('call')} [{r.get('thread')}] "
            f"{(r.get('latency_ms') or 0) / 1000:.0f}s ctx={p} out={c} "
            f"{'→ ' + calls if calls else ''}{' | ' + text if text else ''}")


def stats(recs):
    """Numbers used by trace.md, meta.json and compare.py."""
    tools = Counter(t["name"] for r in recs for t in (r.get("response") or {}).get("tool_calls") or [])
    gen = [s for r in recs if (s := speed(r)[1])]
    return {
        "models": dict(Counter(r.get("model") for r in recs)),
        "conversations": len({r.get("thread") for r in recs}),
        "model_calls": len(recs),
        "failed_calls": sum(1 for r in recs if r.get("status") != 200),
        "first_call": recs[0].get("ts") if recs else None,
        "last_call": recs[-1].get("ts") if recs else None,
        "minutes_in_model_calls": round(sum((r.get("latency_ms") or 0) for r in recs) / 60000, 1),
        "prompt_tokens_sum": sum(tok(r)[0] for r in recs),
        "output_tokens": sum(tok(r)[1] for r in recs),
        "largest_context": max((tok(r)[0] for r in recs), default=0),
        "output_tokens_per_s": round(sum(gen) / len(gen), 1) if gen else None,
        "tool_calls": sum(tools.values()),
        "tool_calls_by_name": dict(tools.most_common()),
    }


def markdown(recs):
    out = []
    if not recs:
        return "No model calls recorded.\n"
    models = Counter(r.get("model") for r in recs)
    tools = Counter(t["name"] for r in recs for t in (r.get("response") or {}).get("tool_calls") or [])
    threads = Counter(r.get("thread") for r in recs)
    prompt = sum(tok(r)[0] for r in recs)
    completion = sum(tok(r)[1] for r in recs)
    gen = [s for r in recs if (s := speed(r)[1])]
    busy = sum((r.get("latency_ms") or 0) for r in recs) / 1000
    errors = [r for r in recs if r.get("status") != 200]
    out += ["# Session trace", "",
            "| | |", "|---|---|",
            f"| Model(s) | {', '.join(f'`{m}` ({n})' for m, n in models.items())} |",
            f"| Conversations | {len(threads)} ({', '.join(f'`{t}`: {n} calls' for t, n in threads.items())}) |",
            f"| Model calls | {len(recs)}, failed {len(errors)} |",
            f"| From / to | {recs[0].get('ts')} / {recs[-1].get('ts')} |",
            f"| Time in model calls | {busy / 60:.1f} min |",
            f"| Tokens | prompt {prompt:,} (sum over calls), output {completion:,} |",
            f"| Largest context | {max(tok(r)[0] for r in recs):,} tokens |",
            f"| Output speed | {sum(gen) / len(gen):.1f} tokens/s average |" if gen else "| Output speed | n/a |",
            f"| Tool calls | {sum(tools.values())}: {', '.join(f'{k} {v}' for k, v in tools.most_common())} |",
            ""]
    for r in recs:
        resp = r.get("response") or {}
        p, c = tok(r)
        ps, gs = speed(r)
        out.append(f"## Call {r.get('call')} · conversation `{r.get('thread')}` #{r.get('thread_call')} · {r.get('ts')}")
        out.append(f"`{r.get('model')}` · {(r.get('latency_ms') or 0) / 1000:.1f}s · context {p:,} tokens"
                   f" ({r.get('messages_total')} messages) · output {c:,}"
                   + (f" · {gs:.1f} tok/s" if gs else "")
                   + (f" · status {r.get('status')}" if r.get('status') != 200 else ""))
        if r.get("context_rewritten"):
            out.append("\n> Context was rewritten (compaction or edit). All current messages are listed.")
        if r.get("tools"):
            out.append(f"\nTools offered: {', '.join(t.get('function', {}).get('name', '?') for t in r['tools'])}")
        for m in r.get("new_messages") or []:
            role = m.get("role")
            if role == "assistant":
                continue  # shown as the previous call's reply
            label = {"system": "System prompt", "user": "User", "tool": "Tool result"}.get(role, role)
            if role == "tool":
                label += f" `{m.get('name') or m.get('tool_call_id', '')}`"
            out += [f"\n**{label}**", "", "```", clip(content_text(m.get("content"))), "```"]
        if resp.get("reasoning"):
            out += ["\n**Reasoning**", "", "```", clip(resp["reasoning"]), "```"]
        if resp.get("content"):
            out += ["\n**Reply**", "", clip(resp["content"])]
        for t in resp.get("tool_calls") or []:
            args = t.get("arguments") or ""
            try:
                args = json.dumps(json.loads(args), indent=2, ensure_ascii=False)
            except ValueError:
                pass
            out += [f"\n**Tool call** `{t.get('name')}`", "", "```json", clip(args), "```"]
        if resp.get("error"):
            out += ["\n**Error**", "", "```", clip(resp["error"]), "```"]
        out.append("")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--follow", action="store_true")
    ap.add_argument("--stdout", action="store_true")
    ap.add_argument("--meta", nargs=2, metavar=("NAME", "IMAGE"), help="also write DIR/meta.json")
    a = ap.parse_args()
    if a.follow:
        seen = 0
        while True:
            recs = list(records(a.dir))
            for r in recs[seen:]:
                print(one_line(r), flush=True)
            seen = len(recs)
            time.sleep(2)
    md = markdown(list(records(a.dir)))
    if a.stdout:
        sys.stdout.write(md)
    else:
        Path(a.dir, "trace.md").write_text(md)
        print(f"wrote {Path(a.dir, 'trace.md')}")
    if a.meta:
        d = Path(a.dir)
        lines = lambda f: (d / f).read_text().splitlines() if (d / f).exists() else []
        commits = lines("commits.txt")
        meta = {"name": a.meta[0], "image": a.meta[1],
                "saved_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                **stats(list(records(d))),
                "commits": len(commits),
                "agent_commits": sum(1 for c in commits if "  " in c and " pi (" in c.split("  ")[0]),
                "uncommitted_files": len(lines("uncommitted.txt")),
                "files_saved": sum(1 for f in (d / "work").rglob("*") if f.is_file()),
                "deliverables": {f: (d / "work" / f).exists() for f in ("driver.py", "answers.json", "REPORT.md", "NOTES.md")}}
        (d / "meta.json").write_text(json.dumps(meta, indent=2))
        print(f"wrote {d / 'meta.json'}")


if __name__ == "__main__":
    main()
