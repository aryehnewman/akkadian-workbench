# cuneiform-workbench

Reading Akkadian and Sumerian at scale, with the same claim → prediction → test → verdict loop as the Etruscan repo.
Standard library only (Python ≥ 3.10); no model training — the point is to measure what *lookup* already gives, what the
published neural systems add, and what a general language model reads blind.

## Headline results (all reproducible from `run_all.sh`)

1. **76.8 % of the 1.03 M untranslated Ur III lines are already translated** — they are identical, after collapsing
   numerals and masking names, to a line in the 2.6 % of texts CDLI has translated; 47.9 % are identical outright;
   29.3 % of untranslated texts are covered line for line (H1).
2. **The published Akkadian NMT benchmark (Gutherz et al. 2023, PNAS Nexus) is beaten by copying the nearest training
   line.** Copy-NN 42.6 BLEU vs the model's 38.5 on the identical test set and metric; 16 % of test lines occur verbatim
   in training; on the novel half of the test set the model leads copying by only 2 BLEU (H3).
3. **The paper's 13.96-BLEU margin over its own translation-memory baseline comes from scoring the two systems with
   different metrics.** Both published numbers (37.47, 23.51) are reproduced exactly from the repository's files; under
   one metric the baseline wins by 5.1 or the model wins by 3.5 (H4).
4. **Blind model translation matches the trained NMT on novel Akkadian lines (BLEU 30.5 vs 29.6; chrF 52.6 vs 40.6)
   and, on whole-tablet Sumerian sentences from the CDLI benchmark, scores 54 BLEU / 72 chrF where copying gets 20 / 43**
   (H2, H5; small samples, see caveats).
5. **Benchmark hygiene:** 2,567 CDLI `#tr.en: xxx` placeholders had to be excluded from the Ur III memory; 15.7 % of
   the CDLI Sumerian benchmark's `test` references and 22.6 % of its line-by-line `test` references are empty or `xxx`
   (H2, H5).

## Caveats that apply throughout

- "Blind" = the model translated from transliteration with no lookup, no examples, and before seeing the references.
  It does not mean the public ORACC/CDLI translations were absent from the model's pretraining; they are public, so
  they may well have been. A clean test needs texts published after the model's cutoff.
- Samples for the model are small (40 + 40 lines, 25 sentences) and filtered to undamaged lines of moderate length;
  the copy and published-NMT numbers on full test sets are not.
- The Sumerian benchmark paper does not state its BLEU variant; its numbers are quoted, not recomputed.

## Layout

```
cw/atf.py        CDLI ATF reader (#tr.en lines, placeholder-aware), normalisation (numerals -> NUM)
cw/metrics.py    corpus BLEU-4 (sacreBLEU 13a tokeniser, case-sensitive) and chrF2, stdlib
scripts/h01_translation_memory_coverage.py   H1  Ur III lookup coverage
scripts/h02_translate_eval.py                H2  40+40 blind lines vs copy baseline (prepare / repair / score)
scripts/h03_akkadian_test_leakage.py         H3  Akkademia test-set overlap, copy-NN and published NMT by subset
scripts/h04_published_metric_audit.py        H4  reproduces 37.47 and 23.51, rescored on one metric
scripts/h05_sumerian_cdli_benchmark.py       H5  CDLI Sumerian splits: overlap, copy-NN, 25 blind sentences
results/         JSON outputs, the sampled source lines, the model's blind translations, the published NMT test output
data/akkadian/   Akkademia parallel corpus (train/valid/test .tr/.en), published fairseq log and TM output (MIT)
data/sumerian/cdli_nmt_splits/   CDLI Sumerian-English NMT splits (MIT) + the published results table
HYPOTHESES.md    the log: claim, prediction, test, numbers, verdict for H1-H5
```

## Data provenance and licences

- **Akkadian**: `gaigutherz/Akkademia` (MIT; Gutherz, Gordin, Sáenz, Levy, Berant 2023, *PNAS Nexus* 2(5) pgad096):
  `NMT_input/{train,valid,test}.{tr,en}` (50,478 / 2,812 / 2,870 line pairs, ORACC royal inscriptions + SAAo letters),
  `best_run_test_data_translated.txt` (fairseq generate log with every test hypothesis), and
  `NMT_input/tokenization/{test.en,t2e_translation_memory.en}`. Underlying texts are ORACC (CC BY-SA 3.0).
- **Sumerian, Ur III corpus**: `cdli-gh/mtaac_cdli_ur3_corpus` (CDLI, CC0), 72,877 ATF files; **not in this repo**
  (291 MB). Clone it and point `UR3_ATF` at `ur3_corpus_data/atf` (default path is where `run_all.sh` expects it):
  `GIT_LFS_SKIP_SMUDGE=1 git clone --depth 1 https://github.com/cdli-gh/mtaac_cdli_ur3_corpus`.
- **Sumerian benchmark**: `cdli-gh/Semi-Supervised-NMT-for-Sumerian-English` (MIT; Punia, Chhabra, Sharma et al.
  2021, arXiv 2105.14515): `dataset/dataToUse/{UrIIICompSents,allCompSents,UrIIILineByLine}` and `nmt_results.png`.

## Run

```
sh run_all.sh           # H1, H3, H4, H5 and the H2 scoring (~2 min; H1 needs the Ur III clone)
```

`h02_translate_eval.py prepare` and `repair` re-draw samples and must NOT be re-run if you want to keep the blind
translations in `results/h02_model_*.txt` aligned; `score` alone is safe.

## Sources

- Gutherz G., Gordin S., Sáenz L., Levy O., Berant J. 2023. Translating Akkadian to English with neural machine
  translation. *PNAS Nexus* 2(5): pgad096. https://doi.org/10.1093/pnasnexus/pgad096 — code and data:
  https://github.com/gaigutherz/Akkademia
- Punia R., Chhabra et al. 2021. How Low is Too Low? A Computational Perspective on Extremely Low-Resource Languages.
  https://arxiv.org/abs/2105.14515 — code and data: https://github.com/cdli-gh/Semi-Supervised-NMT-for-Sumerian-English
- CDLI / MTAAC Ur III corpus: https://github.com/cdli-gh/mtaac_cdli_ur3_corpus
- Popović M. 2015. chrF: character n-gram F-score for automatic MT evaluation. WMT.
- Post M. 2018. A Call for Clarity in Reporting BLEU Scores. WMT (sacreBLEU, 13a tokeniser).
