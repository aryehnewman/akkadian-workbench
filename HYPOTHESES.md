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

## H5 — The CDLI Sumerian benchmark: retrieval is weak at sentence level, blind reading is strong

**Claim.** The sentence-level Sumerian benchmark of Punia et al. 2021 (UrIIICompSents: whole tablets as one sentence) is
less duplicated than line-level data, so a copy baseline should NOT reach the published 33–44 BLEU there, while the
blind model should.

**Test.** `scripts/h05_sumerian_cdli_benchmark.py` on the repository's own splits (`data/sumerian/cdli_nmt_splits/`).
Part B: 25 UrIIICompSents test sentences (8–40 tokens, undamaged, seed 5) translated blind
(`results/h05_model_sux_sentences.txt`) and scored with the dataset's own cleaned-English conventions.

**Result.**
- copy-nearest-neighbour on UrIIICompSents test: **BLEU 21.0 / chrF 44.4** (published supervised 33.45, best 44.14 —
  metric variant not stated in the paper); on allCompSents test 39.0 / 50.4 (published AllComp 42.23).
- Benchmark hygiene: **15.7 %** of UrIIICompSents *test* references and **22.6 %** of UrIIILineByLine test references are
  empty or `xxx`; the `evaluate` set (812 sentences) has none, which suggests it is what the paper scored. The prediction
  CSVs in the repository's `Results/` folder give corpus BLEU 21–85 on `evaluate` and could not be matched to the table.
- 25-sentence blind sample: copy **20.0 / 41.7**, model **47.2 / 68.5**; on the 22 sentences with a real reference,
  copy 20.1 / 42.9, model **54.4 / 71.6**. Per-sentence output is in the script's print-out; the misses are a line with
  an unidentified commodity (*gir*), a damaged line, and sentences whose reference itself is empty.

**Verdict: SUPPORTED, with the sample caveat** (n = 22, filtered to undamaged sentences of 8–40 tokens, no published
system output available on the same sentences, pretraining exposure to CDLI translations not excludable).

---

## H6 — The translated 2.6 % can be turned into templates that translate the rest correctly

**Claim.** A translated line is a fill-in template: put back the numbers (and, for the same shape, the names) and it
translates its untranslated twins. If the templates are right, re-translating the *translated* texts from templates
learned on *other* translated texts reproduces CDLI's own translations.

**Test.** `cw/numerals.py` (ATF numerals → the integers/fractions CDLI writes; 13 conventions checked against CDLI
lines), `cw/names.py` (CDLI-style name rendering + a simplifier for matching), `cw/namecls.py` (is a rare token a name
or a word? alignment evidence first, then a char-n-gram naive Bayes, 5-fold accuracy 77 % on 4,898 labelled tokens
— the labels themselves are ~10 % noisy), `cw/tm.py` (template memory: L0 verbatim, L1 numbers substituted, L2 numbers
and names substituted; sub-line chunk templates mined from multi-item lines whose English splits into the same number
of numbered chunks). `scripts/h06_lookup_translate.py validate`: 5-fold by text — templates, name dictionary and
classifier built from 4/5 of the 1,917 translated texts, applied to the other fifth, compared with CDLI's translation
(exact after stripping case, punctuation and diacritics; chrF).

**Result** (21,176 held-out lines):

| level | share of lines | exact | chrF |
|---|---|---|---|
| L0 verbatim copy | 45.3 % | 68.5 % | 80.3 |
| L1 numbers substituted | 7.8 % | 36.4 % | 68.0 |
| L2 numbers + names substituted | 11.9 % | 34.0 % | 58.2 |
| no whole-line template | 35.1 % | — | — |

L0's 68.5 % is the ceiling set by translator variation ("received;" / "did receive;" / "receive;"), so L1 at 36 %
exact / 68 chrF is template fidelity, not error; the mismatches printed by the script are overwhelmingly wording
("its silver equivalent" vs "its silver", "supervisor" vs "foreman"). L2 is worse where the name rendering differs
("Nūr-Adda" vs "Nur-Iškur") and where a rare word was masked as a name. Support ≥ 3 raises L2 exact from 19 % to 39 %.

**Verdict: SUPPORTED for L0/L1, PARTLY for L2.** The first version masked every rare token (H1's definition) and got L2
exact 22 % / chrF 44; restricting masking to tokens classified as names brought it to 34 % / 58 at the cost of coverage.

---

## H7 — The residue can be read compositionally, and the whole backlog gets a tiered draft

**Claim.** Lines with no whole-line twin are concatenations of short formulae that *do* have twins (or a glossary
entry), so a shortest-path segmentation over memory keys, a hand-written glossary and name/numeral rendering produces
a usable draft; and the two layers together give every untranslated line a translation with a provenance tier.

**Test.** `cw/compose.py` + `data/glossary/*.tsv` (1,550 entries written by the model: 1,200 words, 230 spans with
{N}/{P} slots, 110 tokens forced to be names, 220 marked uncertain); `scripts/h07_translate_residue.py`.

**Result.**
- Held-out validation of the composed layer (the 7,429 lines of H6 with no whole-line template): chrF 41.6; numbers
  all reproduced in 93.9 % of lines; numbers reproduced AND ≥ 50 % of the reference's content words present in 53.0 %;
  33 % of these held-out lines still contain a token outside memory and glossary (the translated texts include royal
  and literary lines the administrative glossary does not cover).
- Full corpus (`results/ur3_draft_translations.tsv.gz`, 1,033,936 rows): L0 37.4 %, L1 8.5 %, L2 15.4 %, composed
  38.6 %, untranslatable 34 lines. Composed lines with a token left in transliteration: 18.4 %. Confidence tiers:
  **A 41.5 %** (verbatim, or template with support ≥ 3 and agreement ≥ 0.5), **B 50.5 %**, **C 8.1 %** (contains an
  uncertain gloss or an unknown token).
- `results/h07_check_sample.tsv`: 400 rows (100 A / 150 B / 150 C) with empty `checker_verdict` / `checker_note`
  columns for a human check; the span-kind string says where each piece came from.

**Verdict: SUPPORTED as a draft, UNPROVEN as a translation.** The numbers are reliable (94 %), the formulae are
reliable where the memory has them, the glossary is the model's own and is flagged where unsure; nobody has checked
the output against the tablets, and the tier-C lines say so themselves.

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

- H6: n-gram fragment restoration on Akkadian (Fetaya et al. 2020 comparison) — not started.
- Human check of `results/h07_check_sample.tsv` (an Assyriologist, or the CDLI translations as they grow); the verdict
  column feeds back into the glossary and the tier thresholds.
- Year names: the ~14 k residue lines beginning `mu` are formulae from a closed list of ~150 Ur III year names; a
  canonical table (CDLI year-name list) would move most of them from tier B/C to A.
- H2/H5 without the pretraining caveat would need texts published after the model's cutoff (new CDLI additions,
  as for the Etruscan watch task).
