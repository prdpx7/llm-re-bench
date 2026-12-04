# Offline documentation

There is no internet. Everything below is local.

| Topic | Where | How to read |
|---|---|---|
| Commands, C library, system calls | man pages | `man 7z`, `man 3 printf`, `man -k usb` |
| GNU tools | info pages | `info grep` |
| Any tool | built-in help | `<tool> --help`, `/opt/d8/d8 --help` |
| Python 3.11 library | `/usr/share/doc/python3.11/html/` | `pydoc3 struct`, `pydoc3 -k checksum`, `w3m -dump <file.html>` |
| Installed Python packages (capstone, lief, pefile, pyusb, Pillow, unicorn, construct, pyelftools, pyghidra) | docstrings | `pydoc3 usb.core`, `python3 -c "import lief; help(lief.PE)"` |
| Node.js 24 API (the sandbox `node`) | `/opt/docs/node-24/*.md` | `rg -n 'createCachedData' /opt/docs/node-24` |
| Node.js 18.12.1 API | `/opt/docs/node-18/*.md` | as above |
| Electron 23.3.13 | `/opt/docs/electron-23/` | `rg -n 'asar' /opt/docs/electron-23` |
| V8 11.0.226.20 source (`src/`, `include/`) | `/opt/docs/v8-11.0.226.20/` | for example `src/interpreter/bytecodes.h`, `src/snapshot/` |
| jsc2js and View8 | `/opt/jsc2js/` | `README.md`, `View8/README.md` |
| libusb 1.0 C API | `/usr/share/doc/libusb-1.0-doc/html/` | `w3m -dump <file.html>` |
| Ghidra 12.2 | `/opt/ghidra/docs/` | headless: `/opt/ghidra/support/analyzeHeadless -help`; Python: `pydoc3 pyghidra` |
| Rust std library | `rustup doc --path` gives the HTML root | `w3m -dump <file.html>` |
| Rust crate sources: rusb, libusb1-sys, neon and dependencies | `/opt/rust/vendor/` | `rg -n 'fn write_bulk' /opt/rust/vendor` |
| JavaScript packages | `npm view` does not work offline; read package sources under `/usr/local/lib/node_modules/` | |

`cargo` works offline. New projects can use only the crates in `/opt/rust/vendor/`.
`pip install` and `npm install` do not work.
