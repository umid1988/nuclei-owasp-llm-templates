#!/usr/bin/env bash
# Runs only when CI fails: reruns each failing template with -debug against the target
# where it misbehaved (vuln for a miss, clean for a false positive).
cd "$(dirname "$0")/.."
python3 tests/mock_server.py vuln 8101 &
python3 tests/mock_server.py clean 8102 &
sleep 2
while IFS=' ' read -r id kind; do
  [ -z "$id" ] && continue
  f=$(grep -l "^id: $id$" llm/*.yaml)
  port=8101; [ "$kind" = fp ] && port=8102
  echo "################ $id ($kind) $f"
  timeout 120 nuclei -duc -t "$f" -u "http://127.0.0.1:$port" -debug -nc 2>&1 | grep -v "nuclei-ignore" | head -120
done < tests/out/failed.txt
