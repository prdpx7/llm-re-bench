
## Task docs

| Topic | Where | How to read |
|---|---|---|
| Node.js 18.12.1 API | `/opt/docs/node-18/*.md` | `rg -n 'createCachedData' /opt/docs/node-18` |
| Electron 23.3.13 | `/opt/docs/electron-23/` | `rg -n 'asar' /opt/docs/electron-23` |
| V8 11.0.226.20 source (`src/`, `include/`) | `/opt/docs/v8-11.0.226.20/` | for example `src/interpreter/bytecodes.h`, `src/snapshot/` |
| Patched d8 | `/opt/d8/d8 --help` | |
| jsc2js and View8 | `/opt/jsc2js/` | `README.md`, `View8/README.md` |
| Rust crate sources: rusb, libusb1-sys, neon and dependencies | `/opt/rust/vendor/` | `rg -n 'fn write_bulk' /opt/rust/vendor` |
