#!/usr/bin/env bash
set -euo pipefail

for i in 1 2 3 4 5; do
    echo "=== Running S31 Natural Trial $i ==="
    bash /mnt/c/Users/Ram/Desktop/TemporalGuard/scripts/run_natural_s31_trial.sh "s31_natural_00${i}"
done
