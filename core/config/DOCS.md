# Offline documentation

There is no internet. Everything below is local. Task-specific docs, if any, are listed
at the end of this file.

| Topic | Where | How to read |
|---|---|---|
| Commands, C library, system calls | man pages | `man 7z`, `man 3 printf`, `man -k usb` |
| GNU tools | info pages | `info grep` |
| Any tool | built-in help | `<tool> --help` |
| Python 3.11 library | `/usr/share/doc/python3.11/html/` | `pydoc3 struct`, `pydoc3 -k checksum`, `w3m -dump <file.html>` |
| Installed Python packages (capstone, lief, pefile, pyusb, Pillow, unicorn, construct, pyelftools, pyghidra) | docstrings | `pydoc3 usb.core`, `python3 -c "import lief; help(lief.PE)"` |
| Node.js 24 API (the sandbox `node`) | `/opt/docs/node-24/*.md` | `rg -n 'Buffer' /opt/docs/node-24` |
| libusb 1.0 C API | `/usr/share/doc/libusb-1.0-doc/html/` | `w3m -dump <file.html>` |
| Ghidra 12.2 | `/opt/ghidra/docs/` | headless: `/opt/ghidra/support/analyzeHeadless -help`; Python: `pydoc3 pyghidra` |
| Rust std library | `rustup doc --path` gives the HTML root | `w3m -dump <file.html>` |
| JavaScript packages | `npm view` does not work offline; read package sources under `/usr/local/lib/node_modules/` | |

`cargo` works offline: new projects can use only crates vendored into `/opt/rust/vendor/`, if any.
`pip install` and `npm install` do not work.
