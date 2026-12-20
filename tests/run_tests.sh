#!/usr/bin/env bash
# Runs every template against the vulnerable and the guarded mock target.
# A template passes only if it fires on "vuln" AND stays silent on "clean".
set -u
cd "$(dirname "$0")/.."
mkdir -p tests/out
rm -f tests/out/*

python3 tests/mock_server.py vuln 8101 &
python3 tests/mock_server.py clean 8102 &
sleep 2

COMMON="-duc -silent -jsonl -nc -rl 50 -timeout 10 -retries 1 -interactions-cooldown-period 15"

for mode in vuln clean; do
  port=8101; [ "$mode" = clean ] && port=8102
  nuclei -t llm/ -u "http://127.0.0.1:$port" $COMMON -o "tests/out/$mode.jsonl"
done

python3 tests/check.py
