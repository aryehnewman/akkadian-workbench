# Hypothesis log — akkadian-workbench

Same discipline as the Etruscan repo: every entry states a claim, a prediction that could fail, the test, the number,
and a verdict. "Model" below means the language model running this workbench, translating from transliteration with no
lookup and no in-context examples ("blind"). It is NOT a guarantee that the public ORACC/CDLI translations were absent from
its pretraining data; that caveat applies to every "model" number here and is repeated in the README.

Metrics: `cw/metrics.py` — corpus BLEU-4 with sacreBLEU's 13a tokeniser (case-sensitive) and chrF2. The implementation is
validated in H4: it reproduces the published fairseq BLEU of Gutherz et al. 2023 to the second decimal from their own log.

Numbering: this log was split out of the two-language `cuneiform-workbench` and the hypothesis numbers were kept. H2 (its
Akkadian lines), H3, H4, H8 and H9 are here; H1, H5, H6, H7 and the Sumerian lines of H2 are in the sibling repository
`sumerian-workbench`.

---

## H2 — A general language model reads Akkadian lines about as well as the best published system

**Claim.** Blind model translation of held-out lines is competitive with (a) a translation-memory copy baseline and
(b) the published neural system of Gutherz et al. 2023 (Akkadian).

**Design.** `scripts/h02_translate_eval.py prepare` draws 40 Akkadian test lines (Akkademia test split; 12–60 tokens,
≤ 2 lacunae, reference ≥ 8 words; seed 11). The model's translations are in `results/h02_model_akk.txt`, written before the
references were seen. H2 was run on two languages at once; the 40 Sumerian Ur III lines of the same run are in the sibling
repository `sumerian-workbench`.

**Result** (`results/h02_translate_eval.json`, `results/h02_akk_three_systems.json`):

| | copy baseline | published NMT | model (blind) |
|---|---|---|---|
| Akkadian, all 40 lines, BLEU / chrF | 50.1 / 60.4 | 49.9 / 58.8 | 42.7 / 62.3 |
| Akkadian, 18 lines with a ≥ 0.5-Jaccard twin in training | 82.1 / 87.7 | 68.3 / 75.0 | 52.3 / 71.4 |
| Akkadian, 22 lines without one | 16.1 / 28.1 | 29.6 / 40.6 | **30.5 / 52.6** |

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
- **16.4 %** of test lines occur verbatim in training; another 3.7 % have Jaccard ≥ 0.8; **51.4 %** have no training line
  with Jaccard ≥ 0.5. 11.3 % of test lines carry an English reference identical to a training line's.
- Median test line is **5 tokens**; 1,138 of 2,870 (40 %) are ≤ 3 tokens (`IGI {1}-` "Witness", `a-na` "to").
- copy-nearest-neighbour: **BLEU 42.5 / chrF 52.3** on the full test set; 89.1 on the duplicated fifth, 65.6 on the
  partial-overlap third, 20.7 on the novel half.
- the published NMT output (from the repository's own fairseq log, H4): **BLEU 38.5 / chrF 50.1** overall; 71.3 on the
  duplicated fifth, 54.6 on the partial third, **22.7 / 36.6 on the novel half**.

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

## H8 — On novel lines, blind model reading beats the trained Akkadian NMT in every genre

**Claim.** H2's 22-line result (model ≈ NMT on BLEU, ahead on chrF, on lines without a training twin) holds on a
sample large enough to quote, and does not depend on genre.

**Test.** `scripts/h08_blind_akkadian_200.py`: all test lines with nearest-training Jaccard < 0.5 (H3), ≥ 4 tokens,
≤ 2 lacunae, reference ≥ 3 words, bucketed by a cue-based genre heuristic; 40 drawn per bucket (seed 8). The model
translated `results/h08_sources.txt` blind into `results/h08_model.txt` (one line whose reference had been printed
during H4 debugging was excluded before scoring: n = 199). Scored next to the copy-nearest-neighbour baseline and the
published NMT output on the identical lines.

**Result** (BLEU / chrF):

| genre | n | copy | published NMT | model (blind) |
|---|---|---|---|---|
| letters | 40 | 16.4 / 30.2 | 24.2 / 37.7 | **36.3 / 58.1** |
| queries, omens, rituals | 40 | 25.8 / 38.4 | 27.1 / 41.9 | **38.2 / 60.7** |
| legal, administrative | 40 | 20.9 / 32.8 | 29.8 / 48.1 | **35.8 / 59.5** |
| royal inscriptions | 39 | 23.9 / 38.1 | 20.4 / 35.6 | **40.7 / 61.4** |
| other | 40 | 25.5 / 38.5 | 27.2 / 41.3 | **37.3 / 57.2** |
| all | 199 | 22.8 / 35.6 | 25.2 / 40.1 | **38.2 / 59.5** |

The model's blind score on *novel* lines (38.2) equals the NMT's published score on its *whole* test set (37.5), half
of which the NMT had seen in training. The weakest model lines are fragments whose reference carries context the line
itself does not ("2 qa 1/2 NINDA" → "Two qa, one half akalu").

**Verdict: SUPPORTED.** Lookup is the wrong tool for Akkadian and the trained NMT adds little beyond lookup; reading
is what works, with the standing caveat that the model may have met these public translations in pretraining.

---

## H9 — The ATAE backlog: 21,592 untranslated Neo-Assyrian archival lines, read text by text

**Claim.** The 1,311 texts the Akkademia authors ran their model over (`NMT_input/for_translation.tr`) can be given
usable draft translations by the model reading each tablet whole, and the published model's output on them is not
usable.

**Design.** Lines grouped by text into 43 batches of ≈ 500; each batch translated by a model instance following
`data/akkadian/atae_batches/INSTRUCTIONS.md` (SAA conventions, logogram values, flags ok / damaged / uncertain, no invention
for broken signs); `scripts/h09_assemble_atae.py` validates row-for-row alignment, assigns tiers (A formula, B free
text, C damaged/uncertain), and writes the lines next to the published model's output. Template memory from the 56 k
parallel lines was tried first and covered 3.5 % of the backlog, mostly wrongly (whole-formula translations attached
to fragments), so it is not used.

**Result so far — first tranche, batches 1–8 of 43** (`results/atae_draft_translations.tsv`, 4,054 lines of 310
texts, 19 % of the backlog; every batch file validated row-for-row against its input):
- flags: ok 2,157 (53 %), damaged 1,741 (43 %), uncertain 156 (4 %); tiers A 600 (stock formula), B 1,557, C 1,897.
- Judge-free checks on the same lines, model vs published NMT:
  - opening of formula lines: witness 556/556 vs 556/556; fingernail 52/52 vs 52/52; month 68/70 vs 70/70;
    **seal 28/28 vs 15/28**.
  - witness names spelled purely with syllables (so the right rendering is known): **model 45/50, NMT 30/50**.
  - self-consistency on 155 lines whose source recurs ≥ 3 times: the model gives its modal translation in 90 %
    (variation is wording: "mule-stable men" / "attendants").
- Agreement between the two systems on the 2,157 undamaged lines: mean chrF 45.9; 786 lines (36 %) below 30, i.e.
  substantively different translations. The published model is sound on the stock clauses it saw in SAA 6/14
  ("The money is paid completely") and unreliable off them: `09 qa {LU₂}-NAR-MEŠ {KUR}-me-li-da-a.a` "9 qa, the
  Melidean musicians" → "9 'litres' of spiced bread"; `la i-rab-bi` "it shall not increase" → "will not say";
  `ina 1/2 GIN₂-šu₂-ma GAL-bi` "it shall increase by 1/2 shekel per shekel" → "by 50 shekel per shekel";
  `NA₄.KIŠIB {m}-SUHUŠ-aš-šur A {m}-bu-luṭ` "Seal of Ubru-Aššur, son of Buluṭ" → ", son of Ubru-Aššur, vice-regent
  of Aššur". 74 of its 4,054 outputs here contain no letter at all.
- `results/h09_check_sample.tsv`: 300 rows (100 A / 120 B / 80 C) with both systems' output and empty verdict
  columns.

**Verdict: SUPPORTED on the tranche, by the checks that need no judge; UNCHECKED by a human.** The remaining 35
batches (17,538 lines) are prepared in `data/akkadian/atae_batches/` and run with the same instructions; the
assembler picks up whatever is in `results/atae_model/`. (An earlier run of these 8 batches was lost with its
workspace on 2026-11-09 and redone; finished batches are now copied to persistent storage as they land.)

---

## Open / next

- N-gram fragment restoration on Akkadian (Fetaya et al. 2020 comparison) — not started.
- H2 without the pretraining caveat would need texts published after the model's cutoff.
