# syntax=docker/dockerfile:1
# Offline reverse engineering sandbox: DeepCool installers, tools and docs.
# The internet is used at build time only. No earlier analysis is included.
ARG BASE=node:24-bookworm-slim@sha256:f3690d9da7fcdea20facb2f14f08cbd0f6e442164d8b4bae44f11e850597b48f

# ---------- downloads (verified by SHA-256) ----------
FROM ${BASE} AS fetch
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl xz-utils unzip \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /dl
# get <url> <sha256> <file>
RUN printf '#!/bin/sh\nset -e\ncurl -fsSL -o "$3" "$1"\necho "$2  $3" | sha256sum -c -\n' > /usr/local/bin/get && chmod +x /usr/local/bin/get

# Node API docs: the sandbox's Node 24 and Electron 23's Node 18.12.1.
RUN get https://nodejs.org/dist/v24.23.0/node-v24.23.0.tar.xz 762120ef4b869f99a4225f6b5c469a6f62e103569b4888ae0f56da82e14b404e n24.tar.xz \
 && get https://nodejs.org/dist/v18.12.1/node-v18.12.1.tar.xz 4fa406451bc52659a290e52cfdb2162a760bd549da4b8bbebe6a29f296d938df n18.tar.xz \
 && mkdir -p /opt/docs/node-24 /opt/docs/node-18 \
 && tar -xJf n24.tar.xz -C /opt/docs/node-24 --strip-components=3 node-v24.23.0/doc/api \
 && tar -xJf n18.tar.xz -C /opt/docs/node-18 --strip-components=3 node-v18.12.1/doc/api \
 && rm n24.tar.xz n18.tar.xz

# Electron 23.3.13 docs.
RUN get https://github.com/electron/electron/archive/refs/tags/v23.3.13.tar.gz 7e22f7d095cd79a1e84b150fca9dedb7126e52dcd97094c5219cdbb773ec9ec5 e.tgz \
 && mkdir -p /opt/docs/electron-23 && tar -xzf e.tgz -C /opt/docs/electron-23 --strip-components=2 electron-23.3.13/docs && rm e.tgz

# V8 11.0.226.20 source (src/ and include/ only), for reading.
RUN get https://github.com/v8/v8/archive/refs/tags/11.0.226.20.tar.gz 6313295ab8c2291d78ebed8b0a1b6e4f026428e7f9ae8318a9417a574a4cf6ef v8.tgz \
 && mkdir -p /opt/docs/v8-11.0.226.20 \
 && tar -xzf v8.tgz -C /opt/docs/v8-11.0.226.20 --strip-components=1 v8-11.0.226.20/src v8-11.0.226.20/include v8-11.0.226.20/LICENSE \
 && rm v8.tgz

# Electron 23.3.13 runtime (Node + V8).
RUN get https://github.com/electron/electron/releases/download/v23.3.13/electron-v23.3.13-linux-x64.zip 2f9ab1c3bbacaa74b64f4f6ad92423302cc6b69a135ff1438a84233611e2f440 e.zip \
 && unzip -q e.zip -d /opt/electron && rm e.zip

# Patched d8 for V8 11.0.226.20 (third-party build, xqy2006/jsc2js).
RUN get https://github.com/xqy2006/jsc2js/releases/download/11.0.226.20/d8-11.0.226.20-linux.tar.gz 01f207cf16615f9cdfcc3c23c7d89a720d9026021feb6d13a8a5f2c85816941c d8.tgz \
 && mkdir /opt/d8 && tar -xzf d8.tgz -C /opt/d8 && chmod 755 /opt/d8/d8 && rm d8.tgz

# JDK 25 (Temurin; Ghidra 12.2 needs 25) and Ghidra 12.2.
RUN get "https://github.com/adoptium/temurin25-binaries/releases/download/jdk-25.0.5.1%2B2/OpenJDK25U-jdk_x64_linux_hotspot_25.0.5.1_2.tar.gz" 760f91b22c3efc9bd1b64ff950598231be82928cc807e30691a0e7a2995a62c0 jdk.tgz \
 && mkdir /opt/jdk && tar -xzf jdk.tgz -C /opt/jdk --strip-components=1 && rm jdk.tgz
RUN get https://github.com/NationalSecurityAgency/ghidra/releases/download/Ghidra_12.2_build/ghidra_12.2_PUBLIC_20261016.zip 2c2cd776db3c1f6a097ba418922378ac3649cadd5e844a6f5f088ae628a7be67 g.zip \
 && unzip -q g.zip && mv ghidra_12.2_PUBLIC /opt/ghidra && rm g.zip

# Rust installer.
RUN get https://static.rust-lang.org/rustup/archive/1.28.2/x86_64-unknown-linux-gnu/rustup-init 20a06e644b0d9bd2fbdbfd52d42540bdde820ea7df86e92e533c073da0cdd43c /opt/rustup-init \
 && chmod +x /opt/rustup-init

# ---------- sandbox ----------
FROM ${BASE}
ARG JSC2JS_COMMIT=221f11e23b9df5d329c8117d55c247f878a8acbb
ARG PI_VERSION=1.8.0
ARG RUST_VERSION=1.100.1

# Keep man pages and package docs, which the slim base image strips.
RUN sed -i -e '\|path-exclude /usr/share/man/\*|d' -e '\|path-exclude /usr/share/doc/\*$|d' \
      -e '\|path-exclude /usr/share/info/\*|d' /etc/dpkg/dpkg.cfg.d/docker

RUN apt-get update && apt-get install -y --no-install-recommends \
      ca-certificates curl wget unzip xz-utils p7zip-full git jq less nano procps file xxd binutils \
      ripgrep fd-find python3 python3-venv python3-dev python3.11-doc \
      build-essential gdb ninja-build cmake pkg-config lsb-release \
      socat usbutils libusb-1.0-0 libusb-1.0-0-dev libusb-1.0-doc \
      man-db manpages manpages-dev info w3m \
      libglib2.0-0 libnss3 libnspr4 libatk1.0-0 libatk-bridge2.0-0 libcups2 \
      libdrm2 libgtk-3-0 libgbm1 libasound2 libxkbcommon0 libxcomposite1 \
      libxdamage1 libxfixes3 libxrandr2 libpango-1.0-0 libcairo2 libatspi2.0-0 \
 && apt-get install -y --no-install-recommends --reinstall \
      coreutils findutils grep sed tar gzip diffutils util-linux bash dpkg \
 && ln -s /usr/bin/fdfind /usr/local/bin/fd \
 && mandb -q \
 && rm -rf /var/lib/apt/lists/*

COPY --from=fetch /opt/docs /opt/docs
COPY --from=fetch /opt/electron /opt/electron
COPY --from=fetch /opt/d8 /opt/d8
COPY --from=fetch /opt/jdk /opt/jdk
COPY --from=fetch /opt/ghidra /opt/ghidra

# jsc2js sources: V8 patches and the View8 decompiler.
RUN git init -q /opt/jsc2js && cd /opt/jsc2js \
 && git fetch -q --depth 1 https://github.com/xqy2006/jsc2js "${JSC2JS_COMMIT}" \
 && git checkout -q FETCH_HEAD && rm -rf .git

ENV JAVA_HOME=/opt/jdk GHIDRA_INSTALL_DIR=/opt/ghidra \
    RUSTUP_HOME=/opt/rust/rustup CARGO_HOME=/opt/rust/cargo

# Python tools, including PyGhidra from the Ghidra release.
RUN python3 -m venv /opt/venv \
 && /opt/venv/bin/pip install --no-cache-dir \
      capstone==5.0.9 lief==1.0.0 pefile==2024.8.26 pyusb==1.3.1 pillow==13.0.0 \
      unicorn==2.1.4 construct==2.10.70 pyelftools==0.33 \
 && /opt/venv/bin/pip install --no-cache-dir --find-links /opt/ghidra/Ghidra/Features/PyGhidra/pypkg/dist pyghidra

# Rust, with std docs and the USB / Node addon crates available offline.
COPY --from=fetch /opt/rustup-init /tmp/rustup-init
COPY config/rust-crates/ /opt/rust/crates/
RUN /tmp/rustup-init -y --no-modify-path --profile minimal \
      --default-toolchain "${RUST_VERSION}" --component rust-docs,rust-src \
 && rm /tmp/rustup-init \
 && cd /opt/rust/crates \
 && /opt/rust/cargo/bin/cargo vendor --versioned-dirs --locked /opt/rust/vendor > /opt/rust/cargo/config.toml \
 && printf '\n[net]\noffline = true\n' >> /opt/rust/cargo/config.toml \
 && /opt/rust/cargo/bin/cargo build --offline --locked \
 && rm -rf target /opt/rust/cargo/registry

RUN npm install -g @electron/asar@3.4.1 "@earendil-works/pi-coding-agent@${PI_VERSION}"

# root-owned, so read-only for the node user
COPY --chmod=0755 installers/*.exe /opt/installers/
COPY config/settings.json /opt/sandbox/pi-settings.json
COPY config/DOCS.md /opt/docs/README.md
COPY --chmod=0755 bridge/entrypoint.sh /usr/local/bin/sandbox-entrypoint
COPY --chmod=0644 bridge/llm-bridge.js /usr/local/lib/llm-bridge.js

RUN mkdir -p /work /bridge && chown node:node /work /bridge

# Tools stay read-only in /opt; per-user state (cargo cache, Ghidra settings, pi) goes to /home/node.
ENV PATH=/opt/venv/bin:/opt/rust/cargo/bin:/opt/jdk/bin:/opt/ghidra/support:$PATH \
    CARGO_HOME=/home/node/.cargo PYTHONDONTWRITEBYTECODE=1 \
    PI_OFFLINE=1 PI_TELEMETRY=0
USER node
WORKDIR /work
ENTRYPOINT ["sandbox-entrypoint"]
CMD ["bash"]
