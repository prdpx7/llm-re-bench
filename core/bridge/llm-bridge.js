// Runs on the host network. Listens on unix sockets and forwards ONLY inference
// requests to llama server on the host's 127.0.0.1. Model management routes
// (load, download, delete) are refused.
//
// Every model call is also written to /trace/llm-<start>.jsonl. /trace is a host
// folder the sandbox cannot see, so the agent cannot read or change its trace.
// Each record holds only the messages that are new since the previous call of
// the same conversation, the model's reply, token usage and timings.
"use strict";
const crypto = require("crypto");
const fs = require("fs");
const http = require("http");

const ALLOW = new Set([
  "GET /v1/models",
  "POST /v1/chat/completions",
  "POST /v1/completions",
]);

const traceFile = `/trace/llm-${new Date().toISOString().replace(/[:.]/g, "-")}.jsonl`;
let traceOk = true;
function trace(rec) {
  if (!traceOk) return;
  try { fs.appendFileSync(traceFile, JSON.stringify(rec) + "\n"); }
  catch (e) { traceOk = false; console.error(`trace disabled: ${e.message}`); }
}

const sha = (v) => crypto.createHash("sha1").update(JSON.stringify(v)).digest("hex").slice(0, 12);
const threads = new Map();   // thread id -> { calls, hashes: [per-message hash] }
let callSeq = 0;

// Turn the request into a trace record with only what is new in this conversation.
function describeRequest(body) {
  const msgs = Array.isArray(body.messages) ? body.messages : [];
  const thread = sha(msgs.slice(0, 2));          // system prompt + first user message
  const hashes = msgs.map(sha);
  const t = threads.get(thread) || { calls: 0, hashes: [] };
  let same = 0;
  while (same < t.hashes.length && same < hashes.length && t.hashes[same] === hashes[same]) same++;
  const rec = {
    thread, thread_call: ++t.calls, call: ++callSeq,
    model: body.model, messages_total: msgs.length,
    context_rewritten: t.calls > 1 && same < t.hashes.length,
    new_messages: msgs.slice(same),
    params: Object.fromEntries(Object.entries(body).filter(([k]) => !["messages", "tools"].includes(k))),
  };
  if (Array.isArray(body.tools) && (t.calls === 1 || sha(body.tools) !== t.toolsHash)) {
    rec.tools = body.tools;
    t.toolsHash = sha(body.tools);
  }
  t.hashes = hashes;
  threads.set(thread, t);
  return rec;
}

// Rebuild the reply from a streamed (SSE) or plain JSON response.
function describeResponse(text, streamed) {
  const out = { content: "", reasoning: "", tool_calls: [], finish_reason: null };
  const merge = (choice, chunk) => {
    const d = choice.delta || choice.message || {};
    if (d.content) out.content += d.content;
    if (d.reasoning_content) out.reasoning += d.reasoning_content;
    for (const tc of d.tool_calls || []) {
      const i = tc.index ?? out.tool_calls.length;
      const cur = out.tool_calls[i] || (out.tool_calls[i] = { id: "", name: "", arguments: "" });
      if (tc.id) cur.id = tc.id;
      if (tc.function?.name) cur.name += tc.function.name;
      if (tc.function?.arguments) cur.arguments += tc.function.arguments;
    }
    if (choice.finish_reason) out.finish_reason = choice.finish_reason;
    if (chunk.usage) out.usage = chunk.usage;
    if (chunk.timings) out.timings = chunk.timings;
  };
  try {
    if (streamed) {
      for (const line of text.split("\n")) {
        if (!line.startsWith("data:")) continue;
        const data = line.slice(5).trim();
        if (!data || data === "[DONE]") continue;
        const chunk = JSON.parse(data);
        for (const c of chunk.choices || []) merge(c, chunk);
        if (!chunk.choices?.length) merge({}, chunk);
      }
    } else {
      const j = JSON.parse(text);
      for (const c of j.choices || []) merge(c, j);
      if (!j.choices?.length) merge({}, j);
    }
  } catch (e) {
    out.parse_error = e.message;
    out.raw = text.slice(0, 4000);
  }
  out.tool_calls = out.tool_calls.filter(Boolean);
  return out;
}

for (const port of process.env.LLM_PORTS.split(/\s+/).filter(Boolean).map(Number)) {
  const sock = `/bridge/${port}.sock`;
  fs.rmSync(sock, { force: true });
  http.createServer((req, res) => {
    const route = `${req.method} ${req.url.split("?")[0]}`;
    if (!ALLOW.has(route)) return res.writeHead(403).end(`blocked: ${route}\n`);
    const chunks = [];
    req.on("data", (c) => chunks.push(c));
    req.on("end", () => {
      const body = Buffer.concat(chunks);
      let rec = null;
      if (req.method === "POST") {
        try { rec = describeRequest(JSON.parse(body)); }
        catch (e) { rec = { call: ++callSeq, request_parse_error: e.message }; }
        rec.ts = new Date().toISOString();
        rec.route = route;
      }
      const started = Date.now();
      const headers = { ...req.headers, host: `127.0.0.1:${port}`, "content-length": body.length };
      const up = http.request(
        { host: "127.0.0.1", port, method: req.method, path: req.url, headers },
        (r) => {
          res.writeHead(r.statusCode, r.headers);
          const got = [];
          r.on("data", (c) => { got.push(c); res.write(c); });
          r.on("end", () => {
            res.end();
            if (!rec || rec.status) return;
            const text = Buffer.concat(got).toString("utf8");
            const streamed = /event-stream/.test(r.headers["content-type"] || "");
            rec.status = r.statusCode;
            rec.latency_ms = Date.now() - started;
            rec.response = r.statusCode === 200 ? describeResponse(text, streamed) : { error: text.slice(0, 4000) };
            trace(rec);
          });
        });
      up.on("error", (e) => {
        if (rec) { rec.status = 502; rec.response = { error: e.code }; trace(rec); }
        if (res.headersSent) return res.destroy();
        res.writeHead(502).end(`llama server on 127.0.0.1:${port}: ${e.code}\n`);
      });
      res.on("close", () => {
        if (res.writableFinished) return;
        up.destroy();
        if (rec && !rec.status) { rec.status = "client_aborted"; rec.latency_ms = Date.now() - started; trace(rec); }
      });
      up.end(body);
    });
  }).listen(sock, () => console.log(`bridge ${sock} -> 127.0.0.1:${port}, trace ${traceFile}`));
}
