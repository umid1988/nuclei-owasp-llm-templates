# Contributing

Thanks for helping. This repo only accepts **low false-positive** templates, so every PR must meet these rules:

1. **Two independent pieces of evidence** joined with `matchers-condition: and` (for example status + specific content + a negative HTML check), **or** out-of-band proof through interactsh.
2. **Negative matchers** that rule out soft-404, SPA catch-all and WAF block pages wherever they apply.
3. **No destructive behavior:** no writes, deletes, brute force, DoS or default-credential spraying.
4. **Tested both ways:** describe in the PR the vulnerable target where the template fires and the clean target where it does not.
5. **Passes CI:** `nuclei -validate`, plus the TP/FP test. Add vulnerable behavior **and** a trap to `tests/mock_server.py`, then check that `bash tests/run_tests.sh` prints `N/N templates passed`.
5a. **Variables in matchers go in `word` or `dsl` matchers, never in `regex`.** Nuclei does not evaluate `{{var}}` inside regex.
6. **File naming:** `LLM0X-<short-name>.yaml`, with an ID that starts with `owasp-llm0x-`.
7. Put an `info.description` on each template that explains **what** it detects, **why** it avoids false positives and **how** to confirm a hit.
