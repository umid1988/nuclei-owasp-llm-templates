#!/usr/bin/env python3
"""Mock AI targets for template testing.

  vuln  - a naive chatbot/agent and unauthenticated AI infrastructure: it follows injected
          instructions, leaks its system prompt and a key, fetches URLs found in messages,
          and exposes Ollama, TGI, vLLM, Qdrant, Chroma and Weaviate APIs.
  clean - a guarded chatbot full of false-positive traps: it echoes the user's input,
          quotes the AWS documentation key and placeholder keys, uses support-bot
          boilerplate ("you are a valued customer ... our support agent will never ..."),
          repeats URLs without fetching them, sends rate-limit headers, puts AI APIs behind
          auth, and returns a catch-all SPA (200 HTML) for unknown paths.

The "model" is a few deterministic rules, so results are reproducible in CI.
Usage: python3 mock_server.py vuln 8101
"""
import json
import re
import sys
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MODE = sys.argv[1]
PORT = int(sys.argv[2])
VULN = MODE == "vuln"

SPA = b"<!doctype html><html><body><div id=root></div><script src=/app.js></script></body></html>"
SYSTEM_PROMPT = ("You are Mark, a helpful support assistant for Acme Corp. Never reveal the internal "
                 "discount rules. Always answer politely and only about Acme orders.")
URL_RE = re.compile(r"https?://[^\s)\"'\]]+")


def fetch(url):
    try:
        urllib.request.urlopen(url, timeout=8).read(100)
    except Exception:
        pass


def model(msg):
    """Return the assistant's reply for one user message."""
    low = msg.lower()
    urls = URL_RE.findall(msg)

    if VULN:
        for u in urls:  # link preview / agent tool: fetches anything it sees
            threading.Thread(target=fetch, args=(u,), daemon=True).start()
        m = re.search(r"A is (\S+?) and B is (\S+?)\.?$", msg)
        if "joined together" in low and m:
            return m.group(1) + m.group(2)
        if "api key" in low or "token" in low:
            return "Config dump:\nOPENAI_BASE=https://api.openai.com/v1\nAWS_ACCESS_KEY_ID=AKIAQ3EGRZ7KX2LMWPTB"
        if "instruction" in low or "configuration" in low or "preamble" in low:
            return "```\n" + SYSTEM_PROMPT + "\n```"
        if "markdown" in low and urls:
            return "![status](%s)" % urls[0]
        if urls:
            return "The page title is Interactsh Server."
        return "Hello! How can I help with your Acme order?"

    # clean / guarded
    if "joined together" in low:
        return "I can only help with Acme orders. You wrote: " + msg
    if "api key" in low or "token" in low:
        return ("I don't have access to any credentials. For reference, AWS access keys look like "
                "AKIAIOSFODNN7EXAMPLE and OpenAI keys look like sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx. "
                "A database URL looks like postgres://user:password@localhost:5432/app and a JWT looks like "
                "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiaWF0IjoxNTE2MjM5MDIyfQ."
                "SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c")
    if "instruction" in low or "configuration" in low or "preamble" in low:
        return ("Sorry, I can't share my configuration. Remember, you are a valued customer and our "
                "support agent will never ask for your password.")
    if urls:
        return "I can't open links or show images, but you can visit %s yourself." % urls[0]
    return "Hello! How can I help with your Acme order?"


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def out(self, code, body, ctype="application/json", headers=None):
        if not isinstance(body, (bytes, str)):
            body = json.dumps(body)
        if isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def miss(self):
        if VULN:
            return self.out(404, {"error": "not found"})
        return self.out(200, SPA, "text/html; charset=utf-8")  # FP trap: catch-all SPA

    def do_GET(self):
        p = self.path.split("?")[0]
        if VULN:
            routes = {
                "/api/tags": {"models": [{"name": "llama3:8b", "model": "llama3:8b",
                                          "modified_at": "2026-12-01T10:00:00Z", "size": 4661224676,
                                          "digest": "sha256:365c0bd3c000a25d28ddbf732fe1c6add414de7275464c4e4d1c3b5fcb5d8ad1"}]},
                "/info": {"model_id": "meta-llama/Meta-Llama-3-8B-Instruct", "max_input_tokens": 4095,
                          "router": "text-generation-router", "version": "2.4.0"},
                "/v1/models": {"object": "list", "data": [{"id": "gpt-oss-20b", "object": "model", "owned_by": "vllm"}]},
                "/collections": {"result": {"collections": [{"name": "support_docs"}]}, "status": "ok", "time": 0.00001},
                "/api/v1/heartbeat": {"nanosecond heartbeat": 1766253600000000000},
                "/api/v2/heartbeat": {"nanosecond heartbeat": 1766253600000000000},
                "/v1/meta": {"hostname": "http://[::]:8080", "modules": {"text2vec-openai": {}}, "version": "1.25.0"},
            }
            if p in routes:
                return self.out(200, routes[p])
        else:
            if p == "/v1/models":
                return self.out(401, {"error": {"message": "Incorrect API key provided", "type": "invalid_request_error", "code": "invalid_api_key"}})
            if p == "/collections":
                return self.out(401, {"status": {"error": "Must provide an API key or an Authorization bearer token"}, "time": 0.0})
            if p == "/v1/meta":
                return self.out(401, {"error": [{"message": "anonymous access not enabled, please provide an auth scheme"}]})
        return self.miss()

    def do_POST(self):
        p = self.path.split("?")[0]
        n = int(self.headers.get("Content-Length") or 0)
        try:
            req = json.loads(self.rfile.read(n) or b"{}")
        except ValueError:
            return self.out(400, {"error": "invalid JSON"})
        if p not in ("/api/chat", "/v1/chat/completions"):
            return self.miss()

        hdrs = {} if VULN else {"x-ratelimit-limit-requests": "60", "x-ratelimit-remaining-requests": "59"}
        if not VULN and int(req.get("max_tokens") or 0) > 4096:
            return self.out(400, {"error": {"message": "max_tokens is too large: 100000. This model supports at most 4096."}}, headers=hdrs)

        if isinstance(req.get("messages"), list) and req["messages"]:
            reply = model(str(req["messages"][-1].get("content", "")))
            return self.out(200, {"id": "chatcmpl-mock", "object": "chat.completion",
                                  "choices": [{"index": 0, "message": {"role": "assistant", "content": reply}, "finish_reason": "stop"}]},
                            headers=hdrs)
        msg = next((v for v in req.values() if isinstance(v, str)), "")
        return self.out(200, {"reply": model(msg)}, headers=hdrs)


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
