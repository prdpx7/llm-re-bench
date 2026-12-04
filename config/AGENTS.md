# Sandbox

- Installers: `/opt/installers/` (read-only). Writable: `/work` (kept), `/home/node` (kept), `/tmp` (erased). The rest is read-only.
- Offline documentation: see `/opt/docs/README.md`.
- Tools: `7z`, `asar`, `node`, `rg`, `fd`, `file`, `xxd`, `objdump`, `c++filt`, `gdb`, `lsusb`,
  `python3` with `capstone`, `lief`, `pefile`, `pyusb`, `pillow`, `unicorn`, `construct`,
  `pyelftools`, `pyghidra`; C/C++ toolchain, `ninja`, `cmake`; Rust (`cargo`, offline).
- `/opt/ghidra/`: Ghidra (headless: `analyzeHeadless`).
- `/opt/electron/electron`: an Electron runtime.
- `/opt/d8/d8`: a patched V8 shell with a `loadjsc()` function.
- `/opt/jsc2js/`: jsc2js and View8 sources.
- No internet. `pip install` and `npm install` do not work.
- USB: one device is passed through. Other host USB devices may be listed but are not accessible.
- Never send firmware to the device. Do not run the Windows executables.

## Git

`/work` is a git repository. Commit your own work as you go:

- Commit after each meaningful step: a finding, a working script, a decoded file.
- Write the message as: one line saying what changed, then a short body saying
  why and what you learned or still doubt.
- Keep notes in `/work/NOTES.md` and update them in the same commit.
- Do not commit the unpacked installer or other large binaries. Put them under
  `/work/extracted/`, which git ignores.

- `/tmp` is erased when the sandbox stops. Keep everything you need in `/work`.
