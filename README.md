# akkadian-workbench

Reading Akkadian at scale, with the same claim → prediction → test → verdict loop as the Etruscan repo.
Standard library only (Python ≥ 3.10); no model training — the point is to measure what *lookup* already gives, what the
published neural systems add, and what a general language model reads blind.

This is the Akkadian half of the two-language `cuneiform-workbench`; the Sumerian half is the sibling repository
`sumerian-workbench`. The hypothesis numbers are shared between the two and were kept: H2 (its Akkadian lines), H3, H4,
H8 and H9 are here; H1, H5, H6, H7 and the Sumerian lines of H2 are there.

## Headline results (all reproducible from `run_all.sh`)

1. **The published Akkadian NMT benchmark (Gutherz et al. 2023, PNAS Nexus) is beaten by copying the nearest training
   line.** Copy-NN 42.5 BLEU vs the model's 38.5 on the identical test set and metric; 16 % of test lines occur verbatim
   in training; on the novel half of the test set the model leads copying by only 2 BLEU (H3).
2. **The paper's 13.96-BLEU margin over its own translation-memory baseline comes from scoring the two systems with
   different metrics.** Both published numbers (37.47, 23.51) are reproduced exactly from the repository's files; under
   one metric the baseline wins by 5.1 or the model wins by 3.5 (H4).
3. **Blind model translation matches the trained NMT on novel Akkadian lines (BLEU 30.5 vs 29.6; chrF 52.6 vs 40.6)**
   (H2; small sample, see caveats).
4. **On Akkadian lines with no twin in training, blind model reading beats the trained NMT in every genre**: 199
   lines, BLEU/chrF 38.2 / 59.5 vs 25.2 / 40.1 (copy baseline 22.8 / 35.6); letters, omens, legal, royal and other
   each show a 6–20 BLEU lead (H8).
5. **The untranslated Neo-Assyrian archive (ATAE, 21,592 lines) is being read tablet by tablet**; the first 4,054
   lines are in `results/atae_draft_translations.tsv` next to the published model's output. Where the right answer
   is mechanical, the model renders 45/50 syllabically spelled witness names faithfully against the NMT's 30/50, and
   28/28 seal captions against 15/28 (H9).

## Caveats that apply throughout

- "Blind" = the model translated from transliteration with no lookup, no examples, and before seeing the references.
  It does not mean the public ORACC/CDLI translations were absent from the model's pretraining; they are public, so
  they may well have been. A clean test needs texts published after the model's cutoff.
- Samples for the model are small (40 lines in H2) and filtered to undamaged lines of moderate length;
  the copy and published-NMT numbers on full test sets are not.

## Layout

```
cw/metrics.py    corpus BLEU-4 (sacreBLEU 13a tokeniser, case-sensitive) and chrF2, stdlib
cw/tm_akk.py     template memory for the ATAE backlog, built from the Akkademia parallel lines (tried for H9, not used)
scripts/h02_translate_eval.py                H2  40 blind lines vs copy baseline (prepare / score)
scripts/h03_akkadian_test_leakage.py         H3  Akkademia test-set overlap, copy-NN and published NMT by subset
scripts/h04_published_metric_audit.py        H4  reproduces 37.47 and 23.51, rescored on one metric
scripts/h08_blind_akkadian_200.py            H8  200 novel Akkadian lines, genre-stratified: copy vs NMT vs model
scripts/h09_assemble_atae.py                 H9  validate + assemble the ATAE draft, judge-free checks, check sample
data/akkadian/atae_batches/                  the 21,592 untranslated ATAE lines in 43 batches + translator instructions
results/         JSON outputs, the sampled source lines, the model's blind translations, the published NMT test output
data/akkadian/   Akkademia parallel corpus (train/valid/test .tr/.en), published fairseq log and TM output (CC BY-SA 3.0)
HYPOTHESES.md    the log: claim, prediction, test, numbers, verdict for H2-H4, H8 and H9
```

## Data provenance and licences

- **Akkadian**: `gaigutherz/Akkademia` (Gutherz, Gordin, Sáenz, Levy, Berant 2023, *PNAS Nexus* 2(5) pgad096):
  `NMT_input/{train,valid,test}.{tr,en}` (50,478 / 2,812 / 2,870 line pairs, ORACC royal inscriptions + SAAo letters),
  `best_run_test_data_translated.txt` (fairseq generate log with every test hypothesis), and
  `NMT_input/tokenization/{test.en,t2e_translation_memory.en}`.
- **ATAE backlog (H9)**: `NMT_input/for_translation.tr` from the same repository (the 21,592 untranslated lines of ORACC's
  *Archival Texts of the Assyrian Empire*), and the published model's output on those lines, extracted from the
  repository's fairseq log `atae_translated_detokenized.txt`. Based on data prepared by the LMU-Munich- and
  Humboldt-Foundation-funded ATAE Project.
- **Licence of the data: CC BY-SA 3.0.** The underlying texts are ORACC editions released under CC BY-SA 3.0, and
  Akkademia's README releases its code and datasets under the same licence (its `LICENSE` file, kept here as
  `data/akkadian/LICENSE_akkademia`, is an MIT text). The files copied from Akkademia are unchanged;
  `atae_nmt_output.txt` and `atae_batches/` are derived from its files. `LICENSE-DATA.md` has the file-by-file list
  and the attribution.

## Licence

- Code (`cw/`, `scripts/`, `run_all.sh`): MIT, see `LICENSE`.
- Everything else (`data/`, `results/`, and the text of this README and of `HYPOTHESES.md`): CC BY-SA 3.0, see
  `LICENSE-DATA.md`. The model's translations in `results/` are adaptations of the ORACC texts, so they carry the
  same licence.

## Run

```
sh run_all.sh           # H2, H4, H3, H8, H9; everything the scripts read is in this repository
```

`h02_translate_eval.py prepare` re-draws the sample and must NOT be re-run if you want to keep the blind
translations in `results/h02_model_akk.txt` aligned; `score` alone is safe.

## Sources

- Gutherz G., Gordin S., Sáenz L., Levy O., Berant J. 2023. Translating Akkadian to English with neural machine
  translation. *PNAS Nexus* 2(5): pgad096. https://doi.org/10.1093/pnasnexus/pgad096 — code and data:
  https://github.com/gaigutherz/Akkademia
- Popović M. 2015. chrF: character n-gram F-score for automatic MT evaluation. WMT.
- Post M. 2018. A Call for Clarity in Reporting BLEU Scores. WMT (sacreBLEU, 13a tokeniser).
