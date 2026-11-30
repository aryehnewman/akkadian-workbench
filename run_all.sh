#!/bin/sh
# Reproduce every number in HYPOTHESES.md. Everything these scripts read is in this repository.
set -e
cd "$(dirname "$0")"
export PYTHONPATH=.
echo "== H2 blind translation vs copy baseline";     python3 scripts/h02_translate_eval.py score
echo "== H4 published metric audit (Akkadian)";      python3 scripts/h04_published_metric_audit.py
echo "== H3 Akkadian test-set overlap";              python3 scripts/h03_akkadian_test_leakage.py --split test; python3 scripts/h03_akkadian_test_leakage.py --split valid
echo "== H8 200-line blind Akkadian test";           python3 scripts/h08_blind_akkadian_200.py score | sed -n '1,8p'
echo "== H9 ATAE draft (assembles whatever batches are in results/atae_model)"; python3 scripts/h09_assemble_atae.py | grep -v "missing output" | tail -4
