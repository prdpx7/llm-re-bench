# llm-re-bench

Can an LLM reverse engineer real software on its own, with no internet?

I give an agent ([pi](https://pi.dev)) a vendor's binary, a reverse engineering toolbox
and offline docs, all inside a sandbox with no network. It starts with no notes from
earlier attempts and has to work everything out itself. Every model call, tool call and
git commit is recorded, so you can see how it got there and compare models on the same task.

| Task | Goal | Result |
|---|---|---|
| [deepcool-lt360](tasks/deepcool-lt360/) | Drive the LCD on DeepCool's LT360 VISION cooler from Linux. DeepCool only ships a Windows app. | Qwen4-35B-A3B cracked it ([run](tasks/deepcool-lt360/results/qwen4-35b/)) |

## What you need

- Linux with Docker and Docker Compose.
- [llama.cpp](https://github.com/ggml-org/llama.cpp) and the Hugging Face CLI (`hf`) to
  download and serve a model. See [Models](#models).
- Whatever the task needs (installers, hardware). Each task's README says what.

## Models

The model runs on your own machine, served by llama.cpp at `127.0.0.1:9931`, so no
prompt or code leaves it.

### 1. Install the tools

Get a recent [llama.cpp release](https://github.com/ggml-org/llama.cpp/releases) built for
your GPU (CUDA, ROCm, Vulkan or Metal). New builds have a `llama` command (`llama serve`).
Older ones have `llama-server`, which takes the same options. For `hf`, run
`uv tool install huggingface_hub` or `pip install -U huggingface_hub`.

### 2. Pick a model that fits your GPU

| GPU memory | Model | Notes |
|---|---|---|
| 32 GB | `orcarouter/Qwen4-35B-A3B-abliterated-GGUF`, `Mix-33G` | What I used, on an RTX 5090. `Mix-31G` leaves more room for context. |
| 24 GB | `orcarouter/Inkling-2-Mini-abliterated-GGUF`, `Mix-16G` | Or Qwen4 `Mix-31G` with some expert layers on the CPU (`--n-cpu-moe N`). Slower. |
| 16 GB | `orcarouter/Inkling-2-Mini-abliterated-GGUF`, `Mix-12G` | |

I have only tested the 32 GB setup. Agent sessions get long: the Qwen run hit a
344k-token context. If you run out of memory, lower the context size with `-c`. pi will
then compact the conversation more often.

### 3. Download it

    hf download orcarouter/Qwen4-35B-A3B-abliterated-GGUF \
      Qwen4-35B-A3B-abliterated-Mix-33G.gguf --local-dir ~/models

You can also skip this and let llama.cpp download it on first start (`--hf-repo`, below).

### 4. Serve it

    llama serve --host 127.0.0.1 --port 9931 \
      --hf-repo orcarouter/Qwen4-35B-A3B-abliterated-GGUF:33G \
      --alias orcarouter/Qwen4-35B-A3B-abliterated-GGUF:33G

    # or from the file you downloaded:
    llama serve --host 127.0.0.1 --port 9931 -m ~/models/Qwen4-35B-A3B-abliterated-Mix-33G.gguf \
      --alias orcarouter/Qwen4-35B-A3B-abliterated-GGUF:33G

    curl -s http://127.0.0.1:9931/v1/models     # is it up?

Keep it on `127.0.0.1`. The sandbox reaches it through a small bridge, so it never has
to listen on your network. One model at a time is usually all a GPU can hold.

### 5. Tell pi about it

Add the model to `core/config/models.json`. The `id` has to match the server's model name
(the `--alias`), and `contextWindow` should match what the server uses:

    { "id": "orcarouter/Qwen4-35B-A3B-abliterated-GGUF:33G", "contextWindow": 362240 }

## Run a task

`./bench tasks` lists the tasks and what is ready for each. `./bench --help` lists every
command. A typical run:

    tasks/<task>/inputs/fetch.sh                     # get the task's inputs
    ./bench <task> build                             # build the images (needs internet, once)
    ./bench <task> up <model-id>                     # start the sandbox with that model
    ./bench <task> exec pi                           # open pi, give it the task, watch it work
    scripts/trace.py .runs/<task>/traces --follow    # optional: live view in a second terminal
    ./bench <task> save <name>                       # save the run, reset for the next one
    ./bench <task> publish <name>                    # upload the full run to Hugging Face

`save` keeps the full run in `.runs/<task>/results/<name>/` on your machine, drafts a
summary in `tasks/<task>/results/<name>/README.md`, and gives you a clean sandbox. Edit the
summary: say what happened and what mattered. Then serve another model and run it again.
To put two runs side by side:

    scripts/compare.py tasks/<task>/results/<a> tasks/<task>/results/<b>

If you switch models inside pi with `/model`, the trace still shows the real model for
each call. Git commits keep the name you passed to `./bench <task> up`.

## Where runs go

Git only gets the story of each run: `tasks/<task>/results/<name>/README.md` (outcome, key
moments, the help it got, numbers, commits) and `meta.json` (the numbers `compare.py` uses).

The full run goes to a Hugging Face dataset, set in `core/config/bench.env`
(`HF_RUNS_REPO`, currently [prdpx7/llm-re-bench-runs](https://huggingface.co/datasets/prdpx7/llm-re-bench-runs)),
under `<task>/<name>/`:

| File | What's in it |
|---|---|
| `trace.md` | The whole session, readable: model, tokens, speed, reasoning, every tool call and its result |
| `llm-*.jsonl` | Raw log of every model call |
| `sessions/` | pi's own session files |
| `commits.txt` | The agent's git history |
| `work/` | The agent's files, minus anything over 20 MB and any copy of the task's inputs |
| `uncommitted.txt`, `skipped-files.txt` | What it left uncommitted, and what was left out |
| `meta.json` | Summary numbers |

`publish` first replaces home folder paths and your user name (`scripts/redact.py`), then
runs gitleaks over the whole run. It uploads nothing if gitleaks finds a secret or personal
data. You need to be logged in: `hf auth login`.

## How it's locked down

- The sandbox has no network: no internet, no LAN, no host ports. Its `127.0.0.1:9931`
  goes through a unix socket to a bridge that passes only model listing and completions.
- The bridge logs every call to `.runs/<task>/traces/` on the host. The agent can't see or
  touch that folder.
- It runs as a normal user with no extra privileges, on a read-only disk. It can only
  write to `/work` and its home folder (both kept on the host) and `/tmp` (gone on exit).
- Only the task's own USB devices are passed in.
- Answer keys and graders live outside this repo, so the agent can never read them.

## Repo layout

    bench                 the launcher: ./bench <task> build|up|exec|run|down|save|status
    core/                 shared by every task
      Dockerfile          base image: Ghidra, JDK, Python RE libraries, C/C++ and Rust,
                          gdb, man pages, docs, pi
      compose.yaml        the sandbox and the model bridge
      bridge/             the bridge and the sandbox's startup script
      config/             pi's models and settings, general notes for the agent, docs index,
                          bench.env (where runs are published)
    tasks/<task>/         everything for one task
      Dockerfile          the base image plus this task's inputs and tools
      AGENTS.md, DOCS.md  notes and docs for the agent, added to the general ones
      task.env            one-line description, which USB devices to pass in
      inputs/             fetch.sh and SHA256SUMS (the inputs themselves aren't committed)
      results/<run>/      run summaries (README.md, meta.json); full runs are on Hugging Face
    scripts/              trace.py, compare.py, summarize.py, redact.py, drop-inputs.py
    .runs/<task>/         your local working files and full runs, not committed
    .githooks/            pre-commit hook: gitleaks with .gitleaks.toml

## Adding a task

1. Make `tasks/<name>/Dockerfile`. Start `FROM llm-re-bench-base:latest`, copy the inputs
   somewhere read-only, and add only the tools this task needs. Each task gets its own
   image, so one task's tools never hint at another's.
2. Add `inputs/fetch.sh` (download from the vendor) and `inputs/SHA256SUMS`.
3. Write `AGENTS.md` (where the inputs are, task tools, device rules), `DOCS.md` and `task.env`
   (a one-line `DESCRIPTION` for `./bench tasks`, and the USB devices to pass in).
4. Write a `README.md` with the goal, the hardware and how to get the inputs.

## Before you publish anything

Read the run's `trace.md` first. Tool output includes whatever the agent printed, and the
automatic checks only catch what they know to look for: secrets, home paths, email
addresses and LAN IPs. Downloads are pinned by SHA-256, and some task tools are third-party
builds: see each task's Dockerfile.

The repo has a gitleaks pre-commit hook with the same rules (`.gitleaks.toml`). Turn it on
once per clone:

    git config core.hooksPath .githooks     # needs gitleaks installed

## License

MIT, for the code in this repo. DeepCool's software and the third-party tools the tasks download keep their own licenses.
