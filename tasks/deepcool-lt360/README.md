# deepcool-lt360

The DeepCool LT360 VISION is a liquid CPU cooler with a 4.5" 854x480 screen on the pump.
DeepCool only supports it through their Windows app (now called DeepCreative). There's no
Linux driver and no public protocol.

The task is to start from DeepCool's installer, work out how the app talks to the
screen, and then show a picture on it from Linux.

## Get the inputs

The agent gets DeepCool's installers, versions 1.2.12 and 1.2.17. They come straight from
DeepCool's [download page](https://www.deepcool.com/downloadpage/):

    inputs/fetch.sh     # about 945 MB from deepcool.io, checked against SHA256SUMS

Or download them by hand: [1.2.12](https://deepcool.io/downloads/DeepCool-1.2.12-setup.exe),
[1.2.17](https://deepcool.io/downloads/DeepCool-1.2.17-setup.exe).

## Hardware

You need the cooler itself (USB `3633:002e`), and your user needs access to it:

    echo 'SUBSYSTEM=="usb", ATTR{idVendor}=="3633", ATTR{idProduct}=="002e", MODE="0666"' \
      | sudo tee /etc/udev/rules.d/99-deepcool-lt360.rules

The sandbox gets only this one device, and the agent can send it anything. Its notes tell
it never to send firmware, but nothing technically stops it, so keep an eye on runs.

## Extra tools in this task

On top of the base image: Electron 23.3.13, a patched V8 11.0.226.20 `d8` (a third-party
build from `xqy2006/jsc2js`), jsc2js and View8, `asar`, docs for Node 18 and Electron, the
V8 source, and the `rusb` and `neon` Rust crates for offline builds.

These versions match the ones inside the app, so the tools give away which Electron and
V8 the app uses.

## Results

| Run | Model | What happened |
|---|---|---|
| [qwen4-35b](results/qwen4-35b/) | Qwen4-35B-A3B, local on llama.cpp | The agent worked out the protocol itself. It can't see the screen, so I told it what showed up. The screen now reads "LT360 CRACKED BY Qwen4-35B-A3B". |
