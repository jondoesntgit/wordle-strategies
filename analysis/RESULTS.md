# Are Wordle answers root forms only? Results (2026-11-27)

Data: `data/answers.txt` (2,309 original answers) vs the 10,644 allowed guesses that are not answers.
Scripts: `inflection.py` (passes 1-5), `added_answers.py` (pass 6). Lemmatizer: `lemminflect` (heuristic, so exception lists were reviewed by hand).

## Verdict

Yes. The original answer list almost entirely excludes regular inflected forms, while the guess list is full of them.

| Form | Answers (of 2,309) | Other guesses (of 10,644) |
|---|---|---|
| Ends in -S | 36 (1.6%), **0 true plurals or 3rd-person verbs** | 3,914 (36.8%) |
| Ends in -ES | 0 | 724 (6.8%) |
| Ends in -ED | 23 (1.0%), **12 real past tense** (0.5%) | 506 (4.8%) |
| Lemmatizer flags inflected (rough) | 144 (6.2%) | 1,677 (15.8%) |

## Pass details

1. **Trailing S.** All 36 are singular words that happen to end in S (ABYSS, BONUS, CHAOS, FETUS, VIRUS, GUESS...). No regular plurals at all. Simple verbs like BLESS, PRESS, GUESS are base forms.
2. **Trailing ED.** 12 genuine past tense or participle forms: BUSED, CLUED, CRIED, DRIED, FREED, FRIED, KNEED, PLIED, PRIED, SHIED, SPIED, TRIED. Mostly -IED forms. The rest are roots (BLEED, BREED, CREED, GREED, SPEED, STEED, TWEED, EMBED) or adjectives (ABLED, UNFED, UNWED). So regular past tense is not strictly banned, but it is rare (0.5% vs 2.3% of other guesses flagged).
3. **Irregular plurals.** ALGAE, CACTI, FUNGI, GEESE, RADII, TEETH, WOMEN, plus MEDIA and PENCE. About 9 words.
4. **Other inflections.**
   - Irregular past tense and participles are heavily over-represented: roughly 65 (AROSE, BEGAN, BROKE, BUILT, CHOSE, FOUND, FROZE, SLEPT, SPOKE, STOLE, WROTE...), about 3% of answers vs. almost none among other guesses. They are distinct words, not "root + suffix".
   - -ING: 15, but all are short stems (BEING, DOING, GOING, AGING, USING, DYING...). No regular long -ING words.
   - Comparatives: 24 -ER (OLDER, WIDER, LATER...), 0 -EST. Some are superlative-like roots (WORST, LEAST).
   - About 14 lemmatizer false positives: ABODE, LASSO, OPERA, MIGHT, COULD, WOULD, LEAST, LOGIN, RESET, SCALY, CLOVE, STOVE, STAID...
5. **Lemma comparison.** Inflected share is 6.2% of answers vs 15.8% of other guesses by the lemmatizer, and the gap is almost entirely regular -S/-ES plurals (0 vs 12.8%) and regular -ED (0.5% vs 2.3%). What's left in answers is irregular forms.

## Pass 6: answers outside the original list

- 50 answers so far are not in Wardle's original 2,315 list (source: logicloftgames, updated 2026-09-24; wordletools "Added solutions" for dates of the first 25).
- **All 50 are in `data/allowed.txt`**: they were valid guesses that got promoted to answers. None were completely new words.
- **First:** GUANO, 2023-03-27 (game #646). That is 419 days after the NYT bought the game (about Feb 2022) and about 4.5 months after the editor (Tracy Bennett) was named in Nov 2022. Nothing was added before then; the NYT only removed words (AGORA, FIBRE, LYNCH, PUPAL, SLAVE, WENCH) and reordered.
- **Pace:** 4 in 2023 (all by June), then a gap until April 2024, then 6 in 2024, 19 in 2025, 21 so far in 2026. The rate is accelerating, which fits the editor saying she has a pool of a few dozen words to add.
- **Rule check on the 50:** 49 are root forms. The one exception is **ATRIA** (2025-07-06), the plural of ATRIUM, though it is a Latin plural of the same kind as FUNGI or CACTI. No regular -S plural or -ED past has been added. The root-form rule has held after the rule change.

## Caveats

- Lemmatizer is rule + dictionary based, so counts of "inflected" are approximate. The S and ED passes are exact (hand-reviewed).
- The added-answer list and dates come from web pages, not the NYT API (the workspace can't reach nytimes.com). Dates for 25 of the 50 are exact; the other 25 are known only by year.
- Not verified: whether any original-list words that the NYT played are missing from the 3b1b copy (checked MULCH and PLUCK: both present).

## Possible next steps

- Fetch the NYT daily JSON from a machine with open internet access to get exact dates for the other 25 added words.
- Add the 50 new answers to the solver's answer list and rerun the entropy baseline.
- Test a solver prior that down-weights inflected words, to see how much that helps average guesses.
