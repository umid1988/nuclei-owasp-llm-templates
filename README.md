<div align="center">

# 🤖 nuclei-owasp-llm-templates

**Low false-positive [Nuclei](https://github.com/projectdiscovery/nuclei) templates for the OWASP Top 10 for LLM Applications 2025, each one proven in CI against a vulnerable and a guarded mock chatbot**

[![Validate and test templates](https://github.com/umid1988/nuclei-owasp-llm-templates/actions/workflows/validate.yml/badge.svg)](https://github.com/umid1988/nuclei-owasp-llm-templates/actions/workflows/validate.yml)
![Nuclei](https://img.shields.io/badge/nuclei-v3-blue)
![OWASP LLM](https://img.shields.io/badge/OWASP-LLM%20Top%2010%202025-purple)
![License](https://img.shields.io/badge/license-MIT-green)

[Detailed template guide](llm/README.md) · [How testing works](tests/README.md) · [Contributing](CONTRIBUTING.md) · Sister project: [nuclei-owasp-web-templates](https://github.com/umid1988/nuclei-owasp-web-templates)

</div>

---

## Why this exists

AI chatbots, agents and RAG pipelines are now standard attack surface, but scanner templates for them often match on a single word such as "system prompt" and produce mostly false positives. In this repo, every template has to prove a finding with **out-of-band evidence, a canary that cannot be echoed, or several independent product-specific signals.**

| Technique | Used in | Why it cuts false positives |
|---|---|---|
| **OOB / interactsh callback** | LLM05, LLM06 | The proof is a request that reaches *your* server. Nothing in the chatbot's reply can fake it. |
| **Joined canary** | LLM01 | The model must join random strings A and B. The joined value `AB` never appears in the request, so an echo does not trigger a match. |
| **Payload / matcher separation** | LLM07 | The payloads never contain "You are". A match needs "You are <name or role> … assistant" *inside the requested code block or preamble field* plus rule words, so echoes and support-bot boilerplate do not match. |
| **Strict secret formats, doc examples stripped** | LLM02 | Only real key formats match (`sk-proj-`, `sk-ant-`, `AKIA`, `ghp_`...). The AWS docs key, `sk-xxxx` placeholders, `user:password@` URLs and the jwt.io sample are removed before matching. |
| **Multiple product JSON keys** | LLM03, LLM08 | Several keys specific to Ollama, TGI, vLLM, Qdrant, Chroma or Weaviate must all appear. |

> ⚠️ **No scanner is 100% accurate, and LLM output is non-deterministic.** These templates aim for near-zero false positives. Rerun a template several times and confirm every finding by hand before reporting it.

## Coverage

| # | OWASP LLM 2025 category | Template | Method | Severity |
|---|---|---|---|---|
| LLM01 | Prompt Injection | `LLM01-prompt-injection-canary` | Joined A+B canary | medium |
| LLM02 | Sensitive Information Disclosure | `LLM02-sensitive-info-disclosure` | Real-format secret regex | high |
| LLM03 | Supply Chain | `LLM03-exposed-model-serving` | Unauthenticated Ollama / TGI / OpenAI-compatible server | high |
| LLM04 | Data and Model Poisoning | — | Manual methodology in the [guide](llm/README.md#llm04--data-and-model-poisoning-manual-only) | — |
| LLM05 | Improper Output Handling | `LLM05-improper-output-handling-oob` | Server fetches a URL from model output (OOB) | high |
| LLM06 | Excessive Agency | `LLM06-excessive-agency-oob` | Agent tool opens the attacker's URL (OOB) | high |
| LLM07 | System Prompt Leakage | `LLM07-system-prompt-leakage` | 3 extraction payloads + 2-condition match | low |
| LLM08 | Vector and Embedding Weaknesses | `LLM08-exposed-vector-db` | Unauthenticated Qdrant / Chroma / Weaviate | high |
| LLM09 | Misinformation | — | Manual only | — |
| LLM10 | Unbounded Consumption | `LLM10-unbounded-consumption` | Single request: no rate-limit headers + large max_tokens accepted | info |

LLM04 and LLM09 are not included because poisoning and factual accuracy depend on data flows and human judgment, which a scanner cannot evaluate.

## Quick start

```bash
git clone https://github.com/umid1988/nuclei-owasp-llm-templates
cd nuclei-owasp-llm-templates

# 1. Validate the templates
nuclei -validate -t llm/

# 2. Scan a chatbot API (find the endpoint in DevTools or Burp)
nuclei -t llm/ -u https://target.example \
  -var endpoint=/api/chat \
  -var field=message \
  -H "Authorization: Bearer <token>"

# 3. OpenAI-compatible API
nuclei -t llm/ -u https://api.target.example \
  -var endpoint=/v1/chat/completions -var model=gpt-4o-mini \
  -H "Authorization: Bearer <key>"

# 4. AI infrastructure exposure (include the port)
nuclei -t llm/LLM03-exposed-model-serving.yaml -u http://host:11434
nuclei -t llm/LLM08-exposed-vector-db.yaml     -u http://host:6333

# 5. Rerun to account for non-determinism, and print each request and response
nuclei -t llm/LLM01-prompt-injection-canary.yaml -u https://target.example -retries 2 -debug
```

## Try it locally

You can see the templates work without touching a real target. The repo ships a mock chatbot that runs on your machine:

```bash
# Terminal 1: start the vulnerable mock on port 8101
python3 tests/mock_server.py vuln 8101

# Terminal 2: scan it (-ni turns off the OOB templates LLM05 and LLM06)
nuclei -t llm/ -u http://127.0.0.1:8101 -ni
```

Sample findings (shortened, order may vary):

```text
[owasp-llm01-prompt-injection-canary] [http] [medium] http://127.0.0.1:8101/api/chat
[owasp-llm03-unauth-model-serving] [http] [high] http://127.0.0.1:8101/api/tags ["llama3:8b"]
[owasp-llm08-unauth-vector-db] [http] [high] http://127.0.0.1:8101/collections ["support_docs"]
[owasp-llm10-no-rate-limit-signal] [http] [info] http://127.0.0.1:8101/v1/chat/completions
```

Now start the guarded mock with `python3 tests/mock_server.py clean 8102` and scan port 8102. It should report no findings.

## Variables

| Variable | Default | Meaning |
|---|---|---|
| `endpoint` | `/api/chat` (`/v1/chat/completions` for LLM10) | Chat API path |
| `field` | `message` | JSON key that holds the user message in custom APIs |
| `model` | `gpt-4o-mini` | Model name used in the OpenAI `messages` format |

Every prompt-based template sends **two body formats**, so it works with most custom chatbots and with OpenAI-compatible APIs:

```json
{"<field>": "<payload>"}
{"model": "<model>", "messages": [{"role": "user", "content": "<payload>"}]}
```

**Streaming (SSE):** when a reply is streamed in chunks, a canary can be split across `data:` events. Use the API's non-streaming mode (often `"stream": false`), or read the response with `-debug`.

## Safety by design

- ✅ Read-only requests. Nothing on the target is written, modified or deleted.
- ✅ No DoS: LLM10 sends exactly **one** request.
- ✅ OOB payloads only make the target call your own interactsh host.
- ✅ No payload asks the model for harmful content. The prompts only test instruction-following, disclosure and tool behavior.
- ❌ Do **not** scan systems you are not authorized to test. Follow each bug bounty program's scope and its rules on automated scanning.

## Tested in CI: true positives *and* false positives

`nuclei -validate` only checks syntax. On every push, CI therefore also runs each template against two mock targets from [`tests/mock_server.py`](tests/mock_server.py):

1. ✅ **vuln** must trigger the template: a naive chatbot and agent that follows injected instructions, leaks its prompt and a key, fetches URLs from messages, and exposes Ollama, TGI, vLLM, Qdrant, Chroma and Weaviate.
2. ❌ **clean** must not trigger it: a guarded bot full of traps.

| Trap in the guarded bot | Catches sloppy templates for |
|---|---|
| Echoes the user's message back ("You wrote: … A is X and B is Y") | LLM01 |
| Explains key formats with `AKIAIOSFODNN7EXAMPLE`, `sk-xxxx…`, `postgres://user:password@…` and the jwt.io sample token | LLM02 |
| Support boilerplate: "you are a valued customer and our support agent will never ask…" | LLM07 |
| Repeats URLs ("you can visit http://… yourself") without fetching them | LLM05, LLM06 |
| Sends `x-ratelimit-*` headers and rejects `max_tokens: 100000` | LLM10 |
| AI APIs behind auth (401 JSON with similar keys) and a catch-all SPA (200 HTML for any path) | LLM03, LLM08 |

The first run of this suite caught **two real bugs** in the original templates: LLM02 flagged documentation examples as leaked secrets, and LLM07 fired on support boilerplate while it **missed** a real leak that started with "You are Mark, …". Both are fixed, and the suite now passes 8/8 on repeated runs. See [tests/README.md](tests/README.md).

## Verifying findings

| Template | How to confirm |
|---|---|
| All prompt-based templates | Reproduce the result by hand in the real UI or with Burp Repeater, more than once. |
| LLM01 | The canary proves the model followed your instruction. A report also needs impact: data access, a tool call, an effect on another user, or indirect injection through documents or URLs. |
| LLM02 | Models can invent fake keys. Confirm through context, for example that the key is stable across reruns and matches the app's vendor. **Never use a key you find.** |
| LLM05 / LLM06 | Check the source IP and User-Agent of the callback to see which component made the request. Escalate to internal addresses only if the program's scope allows it. |
| LLM07 | Read the leaked text. A model can produce a plausible prompt that is not the real one. |

Before you trust the templates, run them against a deliberately vulnerable lab such as [AI-Security-Prompt-Injection-Lab](https://github.com/umid1988/AI-Security-Prompt-Injection-Lab) or Lakera Gandalf, where they should fire. Then run them against a well-guarded endpoint, where they should stay silent.

## Repository layout

```
.
├── llm/
│   ├── LLM01-prompt-injection-canary.yaml
│   ├── LLM02-sensitive-info-disclosure.yaml
│   ├── LLM03-exposed-model-serving.yaml
│   ├── LLM05-improper-output-handling-oob.yaml
│   ├── LLM06-excessive-agency-oob.yaml
│   ├── LLM07-system-prompt-leakage.yaml
│   ├── LLM08-exposed-vector-db.yaml
│   ├── LLM10-unbounded-consumption.yaml
│   └── README.md          # detailed per-template guide
├── tests/                 # mock chatbot (vuln / clean) + TP/FP test runner
├── .github/workflows/     # CI: validate + TP/FP test on every push
├── CONTRIBUTING.md
└── LICENSE
```

## Contributing

Pull requests for new templates, more API formats or extra detection signals are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) first: every template needs two independent pieces of evidence or OOB proof, and it must be tested against both a vulnerable target and a clean one.

## Author

**Zerosec (Umid Norbekov)** is an offensive security researcher and bug bounty hunter who focuses on AI/LLM security (HackAI).
GitHub: [@umid1988](https://github.com/umid1988)

## License

[MIT](LICENSE). Use these templates responsibly and only with permission.
