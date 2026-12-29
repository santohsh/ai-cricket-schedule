#!/usr/bin/env bash
# Packaging addition: runs the scheduler on every sample and edge-case config and
# writes the schedules and console logs to examples/outputs/. Not part of the original skill.
set -u
cd "$(dirname "$0")"
S=skill/cricket-league-scheduler/scripts/build_schedule.py
OUT=examples/outputs
mkdir -p "$OUT"
for cfg in examples/configs/*.json examples/edge_cases/*.json; do
  name=$(basename "$cfg" .json)
  echo "== $name"
  start=$(python3 -c 'import time; print(time.time())')
  python3 "$S" "$cfg" --out "$OUT/$name.xlsx" --json "$OUT/$name.json" --tries 300 \
    > "$OUT/$name.log" 2>&1
  code=$?
  end=$(python3 -c 'import time; print(time.time())')
  printf 'exit code %s, %.1f s\n' "$code" "$(python3 -c "print($end - $start)")" | tee -a "$OUT/$name.log"
  tail -n +1 "$OUT/$name.log" | grep -E "Season|FAIL|WARN|ERROR" || true
done
