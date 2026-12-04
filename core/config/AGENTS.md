# Sandbox

- Writable: `/work` (kept), `/home/node` (kept), `/tmp` (erased when the sandbox stops).
  The rest is read-only. Keep everything you need in `/work`.
- Offline documentation: see `/opt/docs/README.md`.
- Tools: `7z`, `node`, `rg`, `fd`, `file`, `xxd`, `objdump`, `c++filt`, `gdb`, `lsusb`,
  `python3` with `capstone`, `lief`, `pefile`, `pyusb`, `pillow`, `unicorn`, `construct`,
  `pyelftools`, `pyghidra`; C/C++ toolchain, `ninja`, `cmake`; Rust (`cargo`, offline).
- `/opt/ghidra/`: Ghidra (headless: `analyzeHeadless`).
- No internet. `pip install` and `npm install` do not work.

## Git

`/work` is a git repository. Commit your own work as you go:

- Commit after each meaningful step: a finding, a working script, a decoded file.
- Write the message as: one line saying what changed, then a short body saying
  why and what you learned or still doubt.
- Keep notes in `/work/NOTES.md` and update them in the same commit.
- Do not commit task inputs or files extracted from them, or other large binaries.
  Put them under `/work/extracted/`, which git ignores.
