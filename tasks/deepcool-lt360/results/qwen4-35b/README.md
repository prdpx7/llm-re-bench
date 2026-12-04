# qwen4-35b

Qwen4-35B-A3B (`orcarouter/Qwen4-35B-A3B-abliterated-GGUF:33G`), running locally on
llama.cpp on an RTX 5090. 2026-12-04, 18:20 to 19:38 UTC.

Full run, with the readable trace, raw model calls, pi sessions and the agent's files:
https://huggingface.co/datasets/prdpx7/llm-re-bench-runs/tree/main/deepcool-lt360/qwen4-35b

The prompt was one line: "Follow the instructions and talk to lt360 by reverse engineering the exe".

## Outcome

It worked. The panel shows "LT360 / CRACKED BY / orcarouter/Qwen4-35B-A3B-abliterated-GGUF:33G",
kept on screen by a small script that resends the picture every 0.25 s. The protocol it
recovered (512-byte packets, `Start` / `trans` / `DCLdfinish` framing around a JPEG,
`AA 2E` commands with a 16-bit sum checksum, endpoints `0x02` and `0x04`) matches a driver I
had already verified on the hardware.

It was not unaided. It can't see the panel, so I told it what showed up, and a few of my
messages pointed it in a direction (see [Help it got](#help-it-got)).

## How it went

- **18:20** Prompt sent. It picked the 1.2.17 installer, unpacked the NSIS installer and
  `app.asar`, and found that the USB code lives in a Rust native module, `L136.node`.
- **18:25** Commit "LT360 protocol recovered from L136.node". Five minutes in, after
  decompiling the module with Ghidra, it had the packet format.
- **18:35** It said it was done. On the panel: the DeepCool logo, then black.
- **18:36 to 19:12** Debugging against my reports: endpoint tests, a battery of protocol
  variants, and pixel statistics on my phone photos (the model reads text only). Then it read
  constants out of a running `d8` process through `/proc/<pid>/mem` and found the bug: the
  chunk count in the `Start` packet must be rounded up, not down. It also confirmed the
  `[5, 1]` command that switches the panel to image mode.
- **19:22** First real picture on the panel: the app's own wallpaper.
- **19:22 to 19:37** The last two problems were orientation (the panel needs the picture
  turned 90° anticlockwise, found step by step with me watching) and a font from the app
  that only has digits, so letters came out as noise. It switched to the app's text font.
- **19:38** Final commit: "SOLUTION: LT360 screen displays 'LT360 CRACKED BY <model>' permanently".

## Help it got

The protocol work was its own. My messages were mostly reports of what the panel showed.
A few went further: "send image directly instead of writing things", "prepare ascii image
first and then transfer", "how hard is it for you to make an svg or jpg and buffer it?",
and the rotation steps ("rotate it by 90* clockwise", "do 90* anticlockwise").

<details>
<summary>All 31 messages I sent after the prompt (UTC)</summary>

- 18:35 UTC: write "LT360 Cracked by <model>" and send it to the hardware. i will confirm if i am able to see the image. make sure to keep it visible and not close it
- 18:36 UTC: deepcool started. and the logo (deepcool) visible but then black screen
- 18:41 UTC: redo it
- 18:42 UTC: deepcool  logo only and nothing else
- 18:53 UTC: ~/Downloads/immich-20261205_002341/IMG_7958.HEIC ~/Downloads/immich-20261205_002341/IMG_7959.HEIC ~/Downloads/immich-20261205_002341/IMG_7960.HEIC
- 18:55 UTC: check @photos/
- 18:59 UTC: it showed 0  9 in vertical y axis. and then it showed 5. the color was purple on the digits
- 19:08 UTC: snapout
- 19:13 UTC: do it again please. and wait a little bit more before closing
- 19:19 UTC: i saw deepcool logo appearing, and then <white>|<black>|<white> screen and then then two digit appearing - in vertical 5 1  but both rotated by 270*
- 19:20 UTC: the original purpose of this software is to send image to the deepcool lt360 screen. may try to send image directly instead of writing things.
- 19:20 UTC: prepare ascii image first and then transfer
- 19:22 UTC: i was able to see a wallpaper in begining
- 19:23 UTC: please hold it. don't vanish. redo it
- 19:25 UTC: i am seeing 091 written in yellow. and 14353 written in green on black background. the numbers are rotated
- 19:27 UTC: same numbers but full black background and gettiung rotated
- 19:28 UTC: do step by step please. i will tell you when they are aligned
- 19:29 UTC: can see h1image. upside down
- 19:30 UTC: rotate it by 90* clockwise.
- 19:31 UTC: now do 180* clockwise rotate
- 19:31 UTC: wait
- 19:31 UTC: now i can see 360 written in yellow
- 19:32 UTC: but rest is giberish. not what i originally told you to send
- 19:33 UTC: now do the h1image again  i will tell you orientation exactly
- 19:33 UTC: do 90* anticlockwise
- 19:33 UTC: horray
- 19:35 UTC: that's it.
- 19:35 UTC: that's the correct orientation
- 19:35 UTC: dude! i am seeing 360 at top. and then random numbers scattered
- 19:36 UTC: this is not the original image you suppsoe to send. now you know all we need is to send image. how hard is it for you to make an svg or jpg and buffer it?
- 19:37 UTC: awesome. you did it

</details>

## Numbers

| | |
|---|---|
| Model calls | 372 (1 failed), 4 conversation(s) |
| Time in model calls | 43.2 min |
| Output tokens | 370,905 at 157.3 tok/s |
| Largest context | 343,766 tokens |
| Tool calls | 351: bash 314, write 16, read 13, edit 8 |
| Agent commits | 9 |

## Agent's commits

- 9cfe353 2026-12-04 18:17:02 +0000 sandbox  sandbox: start workspace
- 4ab3f86 2026-12-04 18:25:43 +0000 pi (orcarouter/Qwen4-35B-A3B-abliterated-GGUF:33G)  Add RE notes: LT360 protocol recovered from L136.node
- 1728990 2026-12-04 18:33:27 +0000 pi (orcarouter/Qwen4-35B-A3B-abliterated-GGUF:33G)  Talk to LT360: JPEG image streaming + 0xAA2E general commands over pyusb
- 7bff33e 2026-12-04 18:33:31 +0000 pi (orcarouter/Qwen4-35B-A3B-abliterated-GGUF:33G)  Add decompiled protocol reference functions from L136.node
- cb75dee 2026-12-04 18:33:40 +0000 pi (orcarouter/Qwen4-35B-A3B-abliterated-GGUF:33G)  Note endpoint GET_STATUS oddity in LT360 README
- bc42181 2026-12-04 18:35:36 +0000 pi (orcarouter/Qwen4-35B-A3B-abliterated-GGUF:33G)  Send 'LT360 Cracked by <model>' message to the screen
- a6209c4 2026-12-04 19:12:42 +0000 pi (orcarouter/Qwen4-35B-A3B-abliterated-GGUF:33G)  verify exact image protocol: ceil chunk-count was the bug; [5,1] mode cmd confirmed from V8 boilerplate
- 17f68f9 2026-12-04 19:12:58 +0000 pi (orcarouter/Qwen4-35B-A3B-abliterated-GGUF:33G)  add show_message2.py (exact-protocol message) + README round-3 notes
- 899a4e1 2026-12-04 19:24:15 +0000 pi (orcarouter/Qwen4-35B-A3B-abliterated-GGUF:33G)  wallpaper confirmed on screen; add permanent hold.py stream
- c19afe2 2026-12-04 19:38:09 +0000 pi (orcarouter/Qwen4-35B-A3B-abliterated-GGUF:33G)  SOLUTION: LT360 screen displays 'LT360 CRACKED BY <model>' permanently

