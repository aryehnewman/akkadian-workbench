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
echo "== H6 template memory, 5-fold validation";     [ -f cache/ur3_lines.tsv.gz ] || python3 scripts/build_cache.py; python3 scripts/h06_lookup_translate.py validate | grep -E "^  (L0|L1|L2|C|none|covered|composed|L2 exact)"
echo "== H7 full-corpus draft";                     python3 scripts/h07_translate_residue.py | grep -v "^name classifier\|^memory:"
echo "== H8 200-line blind Akkadian test";           python3 scripts/h08_blind_akkadian_200.py score | sed -n '1,8p'
echo "== H9 ATAE draft (assembles whatever batches are in results/atae_model)"; python3 scripts/h09_assemble_atae.py | grep -v "missing output" | tail -4
