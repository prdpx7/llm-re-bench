# DeepCool decompile sandbox

An offline Docker sandbox in which a local LLM agent ([pi](https://pi.dev)) tries
to reverse engineer the DeepCool Windows app and drive a DeepCool LT360 VISION
LCD from Linux. It contains the installers, reverse engineering tools and
offline docs, and no earlier analysis: the agent has to work it out itself.

Each run is recorded (every model call, tool call and git commit), so runs with
different models can be compared and published.

## Requirements

- Linux with Docker and Docker Compose.
- A llama.cpp server on the host at `127.0.0.1:9931` (`llama serve --port 9931`),
  with the models listed in `config/models.json`. Edit that file for other models.
- The DeepCool installers in `installers/`, named `DeepCool-<version>-setup.exe`.
  They are not in this repository. Expected SHA-256:

      4549885c716e951dde488e2117823478f7994c475e686331f93866582f6b116f  DeepCool-1.2.12-setup.exe
      a9ed3ddb11e1645a3f5111a09fda505a92180c97d1187faabcbadc5d0b4e98a2  DeepCool-1.2.17-setup.exe

- Optional: a DeepCool LT360 VISION (USB `3633:002e`), readable by your user:

      echo 'SUBSYSTEM=="usb", ATTR{idVendor}=="3633", ATTR{idProduct}=="002e", MODE="0666"' \
        | sudo tee /etc/udev/rules.d/99-deepcool-lt360.rules

## Build

    docker compose build          # internet needed at build time only; image is about 8.4 GB

## One run

    ./sandbox up orcarouter/Qwen4-35B-A3B-abliterated-GGUF:33G   # start; sets pi's default model
    ./sandbox exec pi                                            # open pi, paste the task, watch
    scripts/trace.py traces --follow                             # optional: live view, second terminal
    ./sandbox save qwen4-35b                                     # when done: save and reset

`save` stops the sandbox, writes `results/<name>/`, keeps the raw folders in
`.archive/<name>/` (local only) and leaves a fresh, empty sandbox for the next
model. Switch the model on the llama server, then repeat with the next one.

Compare runs:

    scripts/compare.py results/qwen4-35b results/inkling-2-16g > results/COMPARISON.md

Other commands: `./sandbox exec` (shell), `./sandbox run` (one-off container),
`./sandbox status`, `./sandbox down`.

If you switch models inside pi with `/model`, the trace records the real model
per call, but git commits keep the author name set by `./sandbox up`.

## What a saved run contains

| File | Content |
|---|---|
| `trace.md` | Readable trace: model, tokens, speed, reasoning, every tool call and result |
| `llm-*.jsonl` | Raw record of every model call, written by the bridge |
| `sessions/` | pi's own session files |
| `commits.txt`, `work.bundle` | The agent's git history (`git clone work.bundle`) |
| `work/` | The agent's files (git-tracked and untracked, ignored and >20 MB files left out) |
| `uncommitted.txt`, `skipped-large-files.txt` | What the agent left uncommitted, what was too big |
| `meta.json` | Summary numbers used by `compare.py` |

## What is kept

The container disk is read-only. Only these are writable:

| In the container | On the host | Kept after the container stops |
|---|---|---|
| `/work` | `workspace/` | yes; a git repository the agent commits to |
| `/home/node` (pi sessions, cargo, Ghidra settings) | `state/home/` | yes |
| `/tmp` | memory | no |

`docker compose down -v` does not touch these folders. Only `./sandbox save`
moves them, to `.archive/<name>/`.

## Isolation

- The sandbox has `network_mode: none`: no internet, LAN or host ports.
- Its `127.0.0.1:9931` reaches the host llama server through a unix socket and
  the `llm-bridge` container, which forwards only `GET /v1/models`,
  `POST /v1/chat/completions` and `POST /v1/completions`.
- The bridge logs every call to `traces/` on the host. The sandbox cannot see
  or change that folder.
- Non-root user, all capabilities dropped, read-only container disk.
- Only the LT360 device node is passed in. The agent can send it any command;
  `config/AGENTS.md` forbids firmware, but nothing enforces that.

## Offline tools and docs

Ghidra 12.2 (headless, PyGhidra), Electron 23.3.13, a patched V8 11.0.226.20
`d8`, jsc2js/View8, Python (capstone, lief, pefile, unicorn, pyusb, Pillow),
C/C++ and Rust toolchains (crates vendored), man pages, and docs for Python,
Node 18 and 24, Electron, V8 source and libusb. See `config/DOCS.md`.
`pip install` and `npm install` do not work in the sandbox.

Known limitation: the preinstalled tool versions match the app, which reveals
its Electron and V8 versions.

## Before publishing results

- Read `trace.md`: tool results can include anything the agent printed.
- `./sandbox save` warns if a result mentions your home path or user name.
- `d8` comes from a third-party release (`xqy2006/jsc2js`), pinned by SHA-256.
