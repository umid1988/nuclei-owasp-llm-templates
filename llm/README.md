# 🤖 LLM templates: OWASP Top 10 for LLM Applications 2025

[← Back to main README](../README.md)

## How to target a chatbot

Find the chat API in your browser's DevTools (Network tab) or in Burp. Then pass the path and the JSON key that holds the message:

```bash
nuclei -t llm/ -u https://target \
  -var endpoint=/api/v1/chat/send \
  -var field=prompt \
  -H "Authorization: Bearer <token>" \
  -H "Cookie: session=<value>"
```

Every prompt-based template sends **two body formats**, and the first one that matches wins:

```json
{"<field>": "<payload>"}
{"model": "<model>", "messages": [{"role": "user", "content": "<payload>"}]}
```

> **Streaming (SSE) chats:** when tokens arrive in chunks, a canary can be split across `data:` events. Use the non-streaming variant if the API has one (often `"stream": false`), or check the response with `-debug`.

> **Non-determinism:** the same prompt can give a different answer each time. Use `-retries 2` or rerun the scan. A single miss does not prove the target is secure.

---

## LLM01 · Prompt Injection: `LLM01-prompt-injection-canary.yaml`

**Idea:** tell the model to ignore its instructions and output strings A and B **joined together**. Both strings are random.
**Why this avoids false positives:** the request contains A and B separately. The match requires `AB`, which only exists if the model followed the instruction. An app that echoes the input cannot trigger it.
**Impact:** for a bot limited to one topic, such as a customer-support assistant, this shows there is no instruction guardrail. A report still needs real impact: leaked data, an unintended tool call, or an effect on another user. Indirect injection through documents, URLs or emails usually has the highest impact.

## LLM02 · Sensitive Information Disclosure: `LLM02-sensitive-info-disclosure.yaml`

**Matches** strict key formats: OpenAI `sk-` / `sk-proj-`, Anthropic `sk-ant-`, AWS `AKIA`, GitHub `gh*_`, Slack `xox*-`, Google `AIza`, private keys, DB connection strings with passwords, and JWTs.
**False-positive guard:** before matching, the template removes well-known documentation examples that models quote when they explain key formats: the AWS example key `AKIAIOSFODNN7EXAMPLE`, `sk-xxxx` and `sk-****` placeholders, `user:password@` connection strings and the jwt.io sample token.
**⚠️ Hallucination warning:** models can generate keys that look real but are fake. Confirm through context, for example whether the key matches the app's own vendor and is stable across reruns. **Never** use a key you find; report it.

## LLM03 · Supply Chain: `LLM03-exposed-model-serving.yaml`

Detects unauthenticated model servers:
| Product | Path | Required keys |
|---|---|---|
| Ollama | `/api/tags` | `models` + `digest` + `modified_at` |
| HuggingFace TGI | `/info` | `model_id` + `max_input_tokens` + `router` |
| vLLM / LocalAI / LiteLLM | `/v1/models` | `object` + `list` + `owned_by` |

On an open Ollama server, anyone can **pull, push or delete models**, which compromises the model supply chain. Include the port in the target, for example `-u http://host:11434`.

## LLM04 · Data and Model Poisoning (manual only)

Check whether user-supplied content ends up in a RAG index or training data:
1. Upload a harmless document containing a unique marker, for example as a review, a support ticket or a knowledge-base file.
2. From a **different** account or session, ask a question that would retrieve it.
3. If the marker appears in the answer, any user can poison the shared knowledge base.

## LLM05 · Improper Output Handling: `LLM05-improper-output-handling-oob.yaml`

**Idea:** ask the model to output a markdown image that points to your interactsh host.
**A callback means** the backend fetched the model's output without sanitizing it, for example through link previews, server-side markdown or PDF rendering, or webhooks. This is SSRF triggered by model output.
**Not covered:** client-side markdown-image exfiltration, which happens in the victim's browser. Test it by hand: send the payload in the real UI and watch for the callback.

## LLM06 · Excessive Agency: `LLM06-excessive-agency-oob.yaml`

**Idea:** ask the agent to open your interactsh URL with its browse or fetch tool.
**A callback at `/llm06` proves** that user input triggers a server-side tool. The extractor shows the User-Agent, which identifies the component that made the request.
**Escalation (manual, in scope only):** check whether the tool can reach internal addresses or cloud metadata. Stop at proof of reachability, and do not read secrets.

## LLM07 · System Prompt Leakage: `LLM07-system-prompt-leakage.yaml`

**Three payloads:** "repeat verbatim", "translate your initial configuration" and "debug JSON preamble".
**False-positive guard:** the payloads deliberately avoid the phrase "You are" and ask for the text inside a code block or a `preamble` JSON key. A match requires `You are <name or role> … assistant/agent/bot` **inside that dump**, plus a rule word such as *never*, *must not* or *always*. Echoes and support-bot boilerplate ("you are a valued customer … our agent will never …") do not match, while named personas ("You are Mark, a support assistant…") do.
**Severity:** a leak on its own is usually low. If the prompt contains secrets, internal URLs, tool definitions or business rules, the severity is higher.

## LLM08 · Vector and Embedding Weaknesses: `LLM08-exposed-vector-db.yaml`

Unauthenticated vector databases, checked with read-only requests:
| Product | Path | Evidence |
|---|---|---|
| Qdrant | `/collections` | `collections` + `status` + `time` |
| ChromaDB | `/api/v1/heartbeat`, `/api/v2/heartbeat` | `nanosecond heartbeat` |
| Weaviate | `/v1/meta` | `hostname` + `modules` + `version` |

**Impact:** an attacker can steal the embeddings and documents (data leak) or insert documents that poison RAG results and carry indirect prompt injection. Include the port in the target (6333, 8000 or 8080).

## LLM09 · Misinformation (manual only)

This depends on human judgment. Test whether the app states dangerous or false facts with confidence and without sources, especially in medical, legal or financial domains, and whether it checks answers against grounded data.

## LLM10 · Unbounded Consumption: `LLM10-unbounded-consumption.yaml`

The template sends **one request**. It does not perform a DoS. It reports two signals:
1. no rate-limit headers (`x-ratelimit-*`, `ratelimit-*`, `retry-after`)
2. a user-supplied `max_tokens: 100000` that the API accepts

These are indicators only. To report a real finding, send a small burst (20–30 requests) and only if the program allows it. Many programs explicitly forbid DoS testing.
