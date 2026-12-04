#!/bin/sh
# Expose each bridged model port on the sandbox's own 127.0.0.1,
# and make /work a git repository for the agent's work.
set -eu
for port in ${LLM_PORTS:-}; do
  socat "TCP-LISTEN:$port,bind=127.0.0.1,fork,reuseaddr" "UNIX-CONNECT:/bridge/$port.sock" >/dev/null 2>&1 &
done

# First start with an empty home folder: add pi settings and the offline cargo config.
mkdir -p "$HOME/.pi/agent" "$HOME/.cargo"
[ -f "$HOME/.pi/agent/settings.json" ] || cp /opt/sandbox/pi-settings.json "$HOME/.pi/agent/settings.json"
if [ -n "${SANDBOX_MODEL:-}" ]; then
  python3 - "$HOME/.pi/agent/settings.json" "$SANDBOX_MODEL" <<'PY'
import json, sys
p, model = sys.argv[1:]
s = json.load(open(p)); s.update(defaultProvider="llama", defaultModel=model)
json.dump(s, open(p, "w"), indent=2)
PY
fi
for f in AGENTS.md models.json; do ln -sfn "/etc/sandbox/$f" "$HOME/.pi/agent/$f"; done
[ -f "$HOME/.cargo/config.toml" ] || cp /opt/rust/cargo/config.toml "$HOME/.cargo/config.toml"

if [ ! -d /work/.git ]; then
  git -C /work init -q -b master
  printf '%s\n' '# Task inputs, files extracted from them and other large binaries: keep out of git.' \
    'extracted/' '*.exe' '*.7z' 'node_modules/' 'target/' '__pycache__/' \
    > /work/.gitignore
  git -C /work add .gitignore
  GIT_AUTHOR_NAME=sandbox GIT_COMMITTER_NAME=sandbox \
    git -C /work commit -q -m "sandbox: start workspace"
fi
exec "$@"
