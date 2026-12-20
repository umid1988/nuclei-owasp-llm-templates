#!/usr/bin/env python3
"""Every template id must appear for vuln and never for clean."""
import glob
import json
import sys

import yaml

ids = sorted(yaml.safe_load(open(f))["id"] for f in glob.glob("llm/*.yaml"))


def hits(mode):
    found = {}
    try:
        for line in open(f"tests/out/{mode}.jsonl"):
            if line.strip():
                r = json.loads(line)
                found.setdefault(r["template-id"], set()).add(r.get("matcher-name") or "-")
    except FileNotFoundError:
        pass
    return found


vuln, clean = hits("vuln"), hits("clean")
failed = []
print(f"{'template':42} {'vuln':6} {'clean':6} result")
for i in ids:
    tp, fp = i in vuln, i in clean
    if tp and not fp:
        res = "PASS"
    elif fp:
        res = "FAIL FALSE POSITIVE"
        failed.append(f"{i} fp")
    else:
        res = "FAIL MISSED"
        failed.append(f"{i} miss")
    print(f"{i:42} {'hit' if tp else '-':6} {'hit' if fp else '-':6} {res}")
print(f"\n{len(ids) - len(failed)}/{len(ids)} templates passed")
open("tests/out/failed.txt", "w").write("\n".join(failed) + "\n")
sys.exit(1 if failed else 0)
