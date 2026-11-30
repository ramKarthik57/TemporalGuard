#!/usr/bin/env bash
set -euo pipefail

for i in 1 2 3 4 5; do
    echo "=== Running S51 Natural Trial $i ==="
    bash /mnt/c/Users/Ram/Desktop/TemporalGuard/scripts/run_natural_s51_trial.sh "s51_natural_00${i}"
done
