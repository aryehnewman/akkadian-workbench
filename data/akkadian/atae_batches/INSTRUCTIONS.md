# Translating a batch of Neo-Assyrian archival texts (ATAE) — instructions

You are translating Neo-Assyrian legal and administrative tablets (7th century BC): sale contracts, loan notes, witness
lists, census and ration lists, seal captions, letters' date lines. The transliteration follows ORACC conventions
(Akkademia pre-processing): logograms in CAPITALS, syllables in lower case, determinatives in braces ({m} {f} {1} = personal
name, {d} = deity, {URU} = city, {KUR} = land, {LU₂} = profession, {NA₄} = stone, {GIŠ} = wood, {ITI} = month), "—" joins the
elements of compound words/names, "x" = an illegible sign, "..." = a break, "o" = a space/erasure, "0" = a damaged sign.

## Input
A text file of batches of whole texts. Each text starts with `# text P... (n lines)`; each line is `ID<TAB>transliteration`.
Read the WHOLE text first — a line alone is often ambiguous (e.g. `la i-laq-qi` = "he shall not succeed" belongs to the
penalty clause). Then translate line by line.

## Output
Write a UTF-8 TSV file with exactly one row per input line, in the same order, with three tab-separated fields:
`ID<TAB>translation<TAB>flag`
- flag = `ok` (complete line, confident), `damaged` (line contains x / ... / 0 and the translation shows the gap),
  `uncertain` (complete but the reading or the logogram value is doubtful — mark the doubtful word with `(?)`).
- Never skip, merge, or add rows. Never invent content for broken signs: write `...` for a break and keep the
  surrounding words. If a whole line is `x x x`, the translation is `...`.
- No commentary, no headers, no blank lines, no quotation of the source.

## Conventions (SAA / ORACC English style)
- `NA₄.KIŠIB PN` → "Seal of PN"; `ṣu-pur PN` → "Fingernail of PN"; `IGI PN` → "Witness: PN"; `A PN` / `DUMU PN` → "son of PN";
  `PAP n ZI.MEŠ` → "a total of n persons"; `EN MI₂ SUM-ni` → "owner of the woman being sold"; `EN UN-MEŠ SUM-ni` →
  "owner(s) of the people being sold"; `EN E₂ SUM-ni` → "owner of the house being sold"; `u₂-piš-ma PN` → "PN has
  contracted and"; `TA IGI PN` → "from PN"; `il-qe` → "bought"; `kas-pu ga-mur ta-din` → "The money is paid completely";
  `(MI₂/E₂/UN-MEŠ) šu-a-tu zar-pat laq-qe-at` → "That (woman/house/people) is/are purchased and acquired";
  `tu-a-ru de-e-nu DUG₄.DUG₄ la-aš₂-šu₂` → "Any revocation, lawsuit, or litigation is void";
  `man-nu ša ina ur-kiš ina ma-te-ma i-za-qup-an-ni` → "Whoever in the future, at any time, lodges a complaint";
  `kas-pu a-na 10-MEŠ a-na EN-MEŠ-šu₂ GUR` → "he shall return the money tenfold to its owners";
  `ina de-ni-šu₂ DUG₄.DUG₄-ma la i-laq-qi` → "He shall contest in his lawsuit and not succeed";
  `{ITI}-X UD n-KAM lim-mu PN` → "Month X (roman numeral), nth day, eponym year of PN";
  `ina {GIŠ}-BAN₂ ša n qa` → "by the seah of n qa"; `ANŠE A.ŠA₃` → "hectare(s) of field" (n ANŠE = n hectares);
  `SUHUR` → "adjoining"; `E₂ n ANŠE` → "An estate of n hectares"; `ša-E₂-KI.MAH` → "tomb attendant"(?);
  `KU₃.BABBAR` → "silver", `MA.NA` → "mina(s)", `GIN₂` → "shekel(s)", `URUDU` → "copper", `ŠE.PAD.MEŠ` → "barley",
  `UDU.MEŠ` → "sheep", `ANŠE.KUR.RA` → "horse(s)", `{LU₂}` profession titles → the usual SAA English
  ({LU₂}-A.BA scribe, {LU₂}-GAL—ki-ṣir cohort commander, {LU₂}-03-šu₂ "third man", {LU₂}-GAL—URU-MEŠ village manager,
  {LU₂}-EN.NAM governor, {LU₂}-qur-bu-te royal bodyguard, {LU₂}-SAG eunuch, {LU₂}-SANGA priest, {LU₂}-ARAD servant,
  {LU₂}-mu-kil—KUŠ.PA.MEŠ chariot driver, {LU₂}-ša—IGI—E₂.GAL palace superintendent, {LU₂}-NU.GIŠ.KIRI₆ gardener).
- Months: BARAG Nisan (I), GUD Iyyar (II), SIG₄ Sivan (III), ŠU Tammuz (IV), NE Ab (V), KIN Elul (VI), DU₆ Tishri (VII),
  APIN Marchesvan (VIII), GAN Kislev (IX), AB Tebet (X), ZIZ₂ Shebat (XI), ŠE Adar (XII).
- Names: render in normalised Assyriological form with the usual logogram values: PA/AG = Nabû, 15 = Issār, 30 = Sîn,
  U.GUR = Nergal, MAŠ = Ninurta, IM/10 = Adad, EN = Bēl, PAB = aḫu/uṣur (PN—PAB—PAB = PN-aḫu-uṣur, PAB—AŠ = aḫu-iddina),
  AŠ/SUM-na = iddina, MU = šumu, DU₃ = ibni/ēpuš, ZALAG₂ = nūr, KAM-eš = ēreš, SU = erība, DI = šallim/šulmu, GIN = ukīn/kēnu,
  NUMUN = zēru, DINGIR = ilu, KASKAL = Ḫarrān, arba-il₃ = Arbail, MAN = šarru, URU = ālu; keep hyphens between name elements
  (Nabû-šēzib, Mannu-kī-Arbail, Šumma-ilāni). If a logogram value is unknown to you, keep it in capitals (e.g. "Bēl-KAM-eš").
- Keep numbers as digits. Keep "ditto" for `MIN`/`KI.MIN`.
- Fragmentary lines: translate what is there, with `...` where the text breaks.
