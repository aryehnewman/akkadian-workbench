# Data licence and attribution

The code in this repository (`cw/`, `scripts/`, `run_all.sh`) is under the MIT licence in `LICENSE`.

Everything else — all of `data/` and `results/`, and the text of `README.md`, `HYPOTHESES.md` and this file — is under
the Creative Commons Attribution-ShareAlike 3.0 Unported licence (CC BY-SA 3.0):
https://creativecommons.org/licenses/by-sa/3.0/legalcode

If you redistribute or build on these files, credit the sources below, say what you changed, and release your version
under the same licence.

## Why share-alike

The Akkadian transliterations and their English translations are ORACC editions. ORACC's default licence is CC BY-SA,
and the projects concerned each state CC BY-SA 3.0 on their own pages (RINAP, RIAo, RIBo, SAAo and ATAE, checked
2026-11-30). They reached this repository through `gaigutherz/Akkademia`, whose README says: "This repository is made
freely available under the Attribution-ShareAlike 3.0 Unported (CC BY-SA 3.0) license." The `LICENSE` file of that
repository is an MIT text; it is kept as `data/akkadian/LICENSE_akkademia`. This repository follows the README and the
ORACC projects and treats all of the data as CC BY-SA 3.0.

## Sources to credit

- **Akkademia**: Gutherz G., Gordin S., Sáenz L., Levy O., Berant J. 2023. Translating Akkadian to English with neural
  machine translation. *PNAS Nexus* 2(5): pgad096. https://doi.org/10.1093/pnasnexus/pgad096 — code and data:
  https://github.com/gaigutherz/Akkademia
- **ORACC projects** named by the Akkademia README as its sources:
  RINAP, Royal Inscriptions of the Neo-Assyrian Period (http://oracc.org/rinap/);
  RIAo, Royal Inscriptions of Assyria online (http://oracc.museum.upenn.edu/riao/);
  RIBo, Royal Inscriptions of Babylonia online (http://oracc.museum.upenn.edu/ribo/);
  SAAo, State Archives of Assyria online (http://oracc.museum.upenn.edu/saao/);
  Suhu, The Inscriptions of Suhu online (http://oracc.museum.upenn.edu/suhu/).
- **ATAE**, Archival Texts of the Assyrian Empire (http://oracc.museum.upenn.edu/atae/): the untranslated lines used in
  H9. Based on data prepared by the LMU-Munich- and Humboldt-Foundation-funded ATAE Project.

## What is copied unchanged

These files are byte-for-byte copies of files in `gaigutherz/Akkademia` (branch `master`, compared 2026-11-30). Some were
renamed.

| File here | File in Akkademia |
|---|---|
| `data/akkadian/{train,valid,test}.{tr,en}` | `NMT_input/{train,valid,test}.{tr,en}` |
| `data/akkadian/test.ak` | `NMT_input/test.ak` |
| `data/akkadian/published/atae_for_translation.tr` | `NMT_input/for_translation.tr` |
| `data/akkadian/published/test.spm.en` | `NMT_input/tokenization/test.en` |
| `data/akkadian/published/t2e_translation_memory.spm.en` | `NMT_input/tokenization/t2e_translation_memory.en` |
| `data/akkadian/published/fairseq_generate_log_best_run.txt` | `best_run_test_data_translated.txt` |
| `data/akkadian/LICENSE_akkademia` | `LICENSE` |

## What was changed or added

- `data/akkadian/published/atae_nmt_output.txt`: the 21,592 hypotheses of the published model, taken in input order from
  Akkademia's fairseq log `atae_translated_detokenized.txt`, with the leftover SentencePiece markers (`▁`) turned into
  spaces and repeated spaces collapsed.
- `data/akkadian/atae_batches/batch_*.txt`: the lines of `atae_for_translation.tr` regrouped by text into 43 batches,
  with the line ID separated from the transliteration by a tab. `INSTRUCTIONS.md` in the same folder is new.
- `results/`: new files. They contain sampled source lines and reference translations from the files above, the
  published model's output on the test set (`h04_published_nmt_test_output.txt`, extracted from the fairseq log), copy
  baselines, scores, and English translations made by a language model (`h02_model_akk.txt`, `h08_model.txt`,
  `atae_model/`, `atae_draft_translations.tsv`, the check samples). The translations are adaptations of the ORACC texts.
