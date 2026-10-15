#!/bin/sh
# Reproduce every number in HYPOTHESES.md. H1 needs the Ur III ATF corpus (see README: UR3_ATF).
set -e
cd "$(dirname "$0")"
export PYTHONPATH=.
export UR3_ATF="${UR3_ATF:-/home/claude/cdli-gh/mtaac_cdli_ur3_corpus/ur3_corpus_data/atf}"
echo "== H1 Ur III translation-memory coverage";      python3 scripts/h01_translation_memory_coverage.py
echo "== H2 blind translation vs copy baseline";     python3 scripts/h02_translate_eval.py score
echo "== H4 published metric audit (Akkadian)";      python3 scripts/h04_published_metric_audit.py
echo "== H3 Akkadian test-set overlap";              python3 scripts/h03_akkadian_test_leakage.py --split test; python3 scripts/h03_akkadian_test_leakage.py --split valid
echo "== H5 CDLI Sumerian benchmark";                python3 scripts/h05_sumerian_cdli_benchmark.py | sed -n '1,14p'
