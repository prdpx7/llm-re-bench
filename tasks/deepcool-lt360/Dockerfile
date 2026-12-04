# syntax=docker/dockerfile:1
# Task deepcool-lt360: the DeepCool Windows app installers plus the tools this task needs,
# on top of the llm-re-bench base image. Build with: ./bench deepcool-lt360 build
ARG BASE_IMAGE=llm-re-bench-base:latest
ARG FETCH=node:24-bookworm-slim@sha256:f3690d9da7fcdea20facb2f14f08cbd0f6e442164d8b4bae44f11e850597b48f

# ---------- downloads (verified by SHA-256) ----------
FROM ${FETCH} AS fetch
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl xz-utils unzip \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /dl
RUN printf '#!/bin/sh\nset -e\ncurl -fsSL -o "$3" "$1"\necho "$2  $3" | sha256sum -c -\n' > /usr/local/bin/get && chmod +x /usr/local/bin/get

# Node 18.12.1 API docs, Electron 23.3.13 docs, V8 11.0.226.20 source (src/, include/).
RUN get https://nodejs.org/dist/v18.12.1/node-v18.12.1.tar.xz 4fa406451bc52659a290e52cfdb2162a760bd549da4b8bbebe6a29f296d938df n18.tar.xz \
 && mkdir -p /opt/docs/node-18 \
 && tar -xJf n18.tar.xz -C /opt/docs/node-18 --strip-components=3 node-v18.12.1/doc/api && rm n18.tar.xz
RUN get https://github.com/electron/electron/archive/refs/tags/v23.3.13.tar.gz 7e22f7d095cd79a1e84b150fca9dedb7126e52dcd97094c5219cdbb773ec9ec5 e.tgz \
 && mkdir -p /opt/docs/electron-23 && tar -xzf e.tgz -C /opt/docs/electron-23 --strip-components=2 electron-23.3.13/docs && rm e.tgz
RUN get https://github.com/v8/v8/archive/refs/tags/11.0.226.20.tar.gz 6313295ab8c2291d78ebed8b0a1b6e4f026428e7f9ae8318a9417a574a4cf6ef v8.tgz \
 && mkdir -p /opt/docs/v8-11.0.226.20 \
 && tar -xzf v8.tgz -C /opt/docs/v8-11.0.226.20 --strip-components=1 v8-11.0.226.20/src v8-11.0.226.20/include v8-11.0.226.20/LICENSE \
 && rm v8.tgz
# Electron 23.3.13 runtime and a patched d8 for V8 11.0.226.20 (third-party build, xqy2006/jsc2js).
RUN get https://github.com/electron/electron/releases/download/v23.3.13/electron-v23.3.13-linux-x64.zip 2f9ab1c3bbacaa74b64f4f6ad92423302cc6b69a135ff1438a84233611e2f440 e.zip \
 && unzip -q e.zip -d /opt/electron && rm e.zip
RUN get https://github.com/xqy2006/jsc2js/releases/download/11.0.226.20/d8-11.0.226.20-linux.tar.gz 01f207cf16615f9cdfcc3c23c7d89a720d9026021feb6d13a8a5f2c85816941c d8.tgz \
 && mkdir /opt/d8 && tar -xzf d8.tgz -C /opt/d8 && chmod 755 /opt/d8/d8 && rm d8.tgz

# ---------- task image ----------
FROM ${BASE_IMAGE}
ARG JSC2JS_COMMIT=221f11e23b9df5d329c8117d55c247f878a8acbb
USER root

COPY --from=fetch /opt/docs/ /opt/docs/
COPY --from=fetch /opt/electron /opt/electron
COPY --from=fetch /opt/d8 /opt/d8

# jsc2js sources: V8 patches and the View8 decompiler.
RUN git init -q /opt/jsc2js && cd /opt/jsc2js \
 && git fetch -q --depth 1 https://github.com/xqy2006/jsc2js "${JSC2JS_COMMIT}" \
 && git checkout -q FETCH_HEAD && rm -rf .git

RUN npm install -g @electron/asar@3.4.1

# USB and Node-addon crates, vendored for offline cargo builds.
COPY rust-crates/ /opt/rust/crates/
RUN cd /opt/rust/crates \
 && CARGO_HOME=/opt/rust/cargo CARGO_NET_OFFLINE=false cargo vendor --versioned-dirs --locked /opt/rust/vendor > /tmp/vendor.toml \
 && cat /tmp/vendor.toml /opt/rust/cargo/config.toml > /tmp/config.toml && mv /tmp/config.toml /opt/rust/cargo/config.toml \
 && CARGO_HOME=/opt/rust/cargo cargo build --offline --locked \
 && rm -rf target /opt/rust/cargo/registry /tmp/vendor.toml

# Task inputs: root-owned, so read-only for the agent.
COPY --chmod=0755 inputs/*.exe /opt/installers/
COPY DOCS.md /tmp/task-docs.md
RUN cat /tmp/task-docs.md >> /opt/docs/README.md && rm /tmp/task-docs.md

USER node
