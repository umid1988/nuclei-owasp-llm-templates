# 🧪 How the templates are tested

[← Back to main README](../README.md)

Validating syntax is not enough, because a template can be valid YAML and still never match, or match everything. In CI, every template therefore goes through a **true-positive / false-positive** test against a deterministic mock chatbot.

## Pieces

| File | Role |
|---|---|
| `mock_server.py` | One Python server with two modes. `vuln` is a naive bot and agent plus open AI infrastructure. `clean` is a guarded bot full of false-positive traps. The "model" is a few fixed rules, so results are reproducible. |
| `run_tests.sh` | Starts `vuln` on port 8101 and `clean` on port 8102, then runs `nuclei -t llm/` against both and writes JSONL results. |
| `check.py` | Passes a template only if it hit `vuln` **and** stayed silent on `clean`. Exits non-zero otherwise. |
| `debug_failed.sh` | Runs only when CI fails. It reruns each failing template with `-debug` against the target where it misbehaved. |

The mock serves both request formats that the templates send: `POST /api/chat` with `{"message": ...}` and the OpenAI `messages` format. It also serves `/v1/chat/completions`, Ollama `/api/tags`, TGI `/info`, `/v1/models`, Qdrant `/collections`, Chroma `/api/v{1,2}/heartbeat` and Weaviate `/v1/meta`. The OOB templates (LLM05, LLM06) use real interactsh callbacks: the `vuln` bot fetches URLs it sees in messages.

## Run locally

```bash
go install github.com/projectdiscovery/nuclei/v3/cmd/nuclei@latest
pip install pyyaml
bash tests/run_tests.sh
```

## Bugs this suite caught

| Template | Before | Fix |
|---|---|---|
| LLM02 | **False positive.** The guarded bot explained key formats with `AKIAIOSFODNN7EXAMPLE` and `sk-xxxx…` | Documentation examples and placeholders (plus `user:password@` URLs and the jwt.io sample token) are stripped with `replace` and `replace_regex` before matching |
| LLM07 | **False positive** on "you are a valued customer … our support agent will never …", and a **miss** on a real leak that started with "You are Mark, a support assistant…" | The persona can be any name or role, but the match must sit inside the requested code block or `preamble` field |

## Limits

The mock proves the **logic** of each template, not how every real LLM behaves. Real models are non-deterministic: rerun the scan and confirm every finding by hand.
