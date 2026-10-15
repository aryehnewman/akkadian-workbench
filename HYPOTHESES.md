# Hypothesis log — cuneiform-workbench

Same discipline as the Etruscan repo: every entry states a claim, a prediction that could fail, the test, the number,
and a verdict. "Model" below means the language model running this workbench, translating from transliteration with no
lookup and no in-context examples ("blind"). It is NOT a guarantee that the public ORACC/CDLI translations were absent from
its pretraining data; that caveat applies to every "model" number here and is repeated in the README.

Metrics: `cw/metrics.py` — corpus BLEU-4 with sacreBLEU's 13a tokeniser (case-sensitive) and chrF2. The implementation is
validated in H4: it reproduces the published fairseq BLEU of Gutherz et al. 2023 to the second decimal from their own log.

---

## H1 — Most of the untranslated Ur III corpus is a lookup problem

**Claim.** Ur III administrative lines are so formulaic that a large share of the 70,907 untranslated texts in the
MTAAC/CDLI Ur III corpus are, line by line, identical (after numeral collapse and personal-name masking) to lines that
already carry a CDLI translation.

**Prediction.** If true, ≥ 50 % of untranslated lines have a translated twin; if the corpus were not formulaic, < 10 %.

**Test.** `scripts/h01_translation_memory_coverage.py`. Memory = all `#tr.en:` lines of the 1,917 translated texts
(placeholder translations `xxx` / `...` excluded — 2,567 such lines, found in H2). Numerals → `NUM`; tokens with
frequency < 20 in the translated lines → `PN` (307 common types kept).

**Result.** 1,033,936 untranslated lines.
- exact line match after numeral collapse: **495,231 (47.9 %)**
- + rare tokens masked as PN: **793,570 (76.8 %)**
- untranslated texts with every line covered: **20,792 / 70,907 (29.3 %)**; ≥ 80 % of lines covered: 34.3 %.
- A third level (template of token classes) was identical to level 2 and is reported only for completeness.
- Commonest uncovered shapes are themselves formulaic (`NUM gesz NUM`, `NUM tug2 PN NUM -kam us2`, `NUM i3 PN`, `PN lu2 kas4`).

**Verdict: SUPPORTED.** Three quarters of the backlog is retrievable from the 2.6 % that is translated; the hard residue
is ~240 k lines, dominated by a few hundred recurring templates.

---

## H2 — A general language model reads Akkadian and Sumerian lines about as well as the best published system

**Claim.** Blind model translation of held-out lines is competitive with (a) a translation-memory copy baseline and
(b) the published neural system of Gutherz et al. 2023 (Akkadian).

**Design.** `scripts/h02_translate_eval.py prepare` draws 40 Akkadian test lines (Akkademia test split; 12–60 tokens,
≤ 2 lacunae, reference ≥ 8 words; seed 11) and 40 Sumerian Ur III lines from translated CDLI texts (2–12 tokens; memory
= all other translated texts). The model's translations are in `results/h02_model_{akk,sux}.txt`, written before the
references were seen. Six Sumerian rows whose reference turned out to be the CDLI placeholder `xxx` were replaced by
fresh lines (`repair`), also translated blind; the replaced rows are listed in `results/h02_sample.json`.

**Result** (`results/h02_translate_eval.json`, `results/h02_akk_three_systems.json`):

| | copy baseline | published NMT | model (blind) |
|---|---|---|---|
| Akkadian, all 40 lines, BLEU / chrF | 50.1 / 60.4 | 49.9 / 58.8 | 42.7 / 62.3 |
| Akkadian, 18 lines with a ≥ 0.5-Jaccard twin in training | 82.1 / 87.7 | 68.3 / 75.0 | 52.3 / 71.4 |
| Akkadian, 22 lines without one | 16.1 / 28.1 | 29.6 / 40.6 | **30.5 / 52.6** |
| Sumerian, 40 lines, BLEU / chrF | 36.4 / 49.3 | — | 31.1 / 55.1 |

Sumerian "errors" are mostly convention (`strong king` vs `mighty king`, `does` vs `female deer`, `supervisor` vs
`overseer`); real misreadings were the personal name *Ninkununa* read as an epithet, *Urkeš* and *Mukiš* not recognised
as toponyms, and *e2-gal* rendered "palace" where the editor wrote "temple".

**Verdict: SUPPORTED on novel lines, NOT on duplicated ones.** Where the test line has a near-twin in training, copying
wins and the trained NMT is second; where it does not, the blind model matches the NMT on BLEU and beats it by 12 chrF.
The split by overlap is the point: a single aggregate number hides it (see H3).

---

## H3 — The Akkademia test set is partly memorised by construction

**Claim.** Royal inscriptions survive in many exemplars and letters share formulae; the paper deduplicated texts, not
sentences, then split sentences at random, so a large share of test lines recur verbatim in training.

**Prediction.** If true, a system that copies the English of the nearest training line scores far above chance and
unevenly across the test set.

**Test.** `scripts/h03_akkadian_test_leakage.py` — nearest training line by token Jaccard (inverted index + exact
Jaccard on the top 300 candidates), copy its translation.

**Result** (test split, 2,870 lines; valid split in `results/h03_akkadian_valid_leakage.json` behaves identically):
- **16.4 %** of test lines occur verbatim in training; another 3.7 % have Jaccard ≥ 0.8; **51.0 %** have no training line
  with Jaccard ≥ 0.5. 11.5 % of test lines carry an English reference identical to a training line's.
- Median test line is **5 tokens**; 1,138 of 2,870 (40 %) are ≤ 3 tokens (`IGI {1}-` "Witness", `a-na` "to").
- copy-nearest-neighbour: **BLEU 42.6 / chrF 52.4** on the full test set; 89.1 on the duplicated fifth, 65.5 on the
  partial-overlap third, 20.7 on the novel half.
- the published NMT output (from the repository's own fairseq log, H4): **BLEU 38.5 / chrF 50.1** overall; 71.3 on the
  duplicated fifth, 54.4 on the partial third, **22.7 / 36.7 on the novel half**.

**Verdict: SUPPORTED.** A copy baseline beats the published model on its own test set, and the model's advantage over
copying is confined to the novel half, where it is 2 BLEU / 4 chrF.

---

## H4 — The paper's two headline numbers were computed with different metrics

**Claim.** Gutherz et al. 2023 report NMT BLEU4 37.47 vs translation-memory baseline 23.51 (gap 13.96) for
transliteration→English, without stating how either was computed. The repository shows the NMT number is fairseq's
corpus BLEU on SentencePiece tokens and the baseline number is the mean of unsmoothed NLTK sentence-level BLEU
(`akkadian/translation_memory.py`).

**Test.** `scripts/h04_published_metric_audit.py` recomputes both from the repository files, then scores both systems
under each metric and under word-level 13a BLEU / chrF against the raw references.

**Result** (`results/h04_published_metric_audit.json`):
- reproduced: `BLEU4 = 37.47, 59.7/43.3/36.4/32.1 (syslen=56569, reflen=62609)` — exact; TM baseline 23.51 — exact.
- same metric for both: corpus BLEU on SentencePiece tokens — NMT **37.47**, TM **42.61**; mean sentence BLEU — NMT
  **27.00**, TM **23.51**; word-level 13a BLEU / chrF — NMT **38.47 / 50.1**, TM **42.65 / 54.9**.

**Verdict: SUPPORTED.** Under the paper's own primary metric its translation-memory baseline outscores its NMT model by
5.1 BLEU; under the baseline's metric the NMT leads by 3.5, not 13.96. The paper's text does not document the mismatch
(checked 2026-10-15 against the published article); this is a correction, not an accusation — the code that produced both
numbers is public and the recomputation is in this repo.

---

## H5 — The CDLI Sumerian benchmark: retrieval is weak at sentence level, blind reading is strong

**Claim.** The sentence-level Sumerian benchmark of Punia et al. 2021 (UrIIICompSents: whole tablets as one sentence) is
less duplicated than line-level data, so a copy baseline should NOT reach the published 33–44 BLEU there, while the
blind model should.

**Test.** `scripts/h05_sumerian_cdli_benchmark.py` on the repository's own splits (`data/sumerian/cdli_nmt_splits/`).
Part B: 25 UrIIICompSents test sentences (8–40 tokens, undamaged, seed 5) translated blind
(`results/h05_model_sux_sentences.txt`) and scored with the dataset's own cleaned-English conventions.

**Result.**
- copy-nearest-neighbour on UrIIICompSents test: **BLEU 20.7 / chrF 44.4** (published supervised 33.45, best 44.14 —
  metric variant not stated in the paper); on allCompSents test 39.1 / 50.8 (published AllComp 42.23).
- Benchmark hygiene: **15.7 %** of UrIIICompSents *test* references and **22.6 %** of UrIIILineByLine test references are
  empty or `xxx`; the `evaluate` set (812 sentences) has none, which suggests it is what the paper scored. The prediction
  CSVs in the repository's `Results/` folder give corpus BLEU 21–85 on `evaluate` and could not be matched to the table.
- 25-sentence blind sample: copy **20.0 / 41.6**, model **47.2 / 68.5**; on the 22 sentences with a real reference,
  copy 20.1 / 42.9, model **54.4 / 71.6**. Per-sentence output is in the script's print-out; the misses are a line with
  an unidentified commodity (*gir*), a damaged line, and sentences whose reference itself is empty.

**Verdict: SUPPORTED, with the sample caveat** (n = 22, filtered to undamaged sentences of 8–40 tokens, no published
system output available on the same sentences, pretraining exposure to CDLI translations not excludable).

---

## Open / next

- H6: n-gram fragment restoration on Akkadian (Fetaya et al. 2020 comparison) — not started.
- H7: generate full-corpus translations for the Ur III residue (the 23 % not covered by lookup) template by template,
  with a human-checkable sample per template — the practical payoff of H1.
- H2/H5 without the pretraining caveat would need texts published after the model's cutoff (new CDLI additions,
  as for the Etruscan watch task).
