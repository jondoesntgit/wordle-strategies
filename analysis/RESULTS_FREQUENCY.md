# Do Wordle answers favor common words? (2026-11-27)

Frequency = Zipf score from the `wordfreq` Python package (log10 of occurrences per billion words; 3.0 = 1,000 per billion, 5.0 = 100,000 per billion).
Scripts: `frequency.py` (Part A, also writes `data/zipf.txt`), Rust solver `src/` (Part B). Raw output: `endgame_output.txt`, `frequency_partA.json`, `frequency_hist.png`.

## Short answer

1. **Yes, strongly.** Answers are far more common words than the other valid guesses, and this is not just the plural filter.
2. **The endgame rule works, but only for a human who doesn't know the answer list.** Guessing the most common word that fits the clues beats a random fit by a wide margin. If you restrict candidates to the original answer list, it does nothing, by construction (see the note at the end of Part B).

## Part A: answers vs other guesses

| Group | n | mean Zipf | median | words wordle-freq never saw |
|---|---|---|---|---|
| Original answers | 2,309 | **3.60** | 3.52 | 0 |
| Non-answer guesses | 10,644 | 1.35 | 1.39 | 4,043 (38%) |
| NYT-added answers | 50 | 2.64 | 2.54 | 0 |

- **Effect size:** if you pick a random answer and a random non-answer guess, the answer is the more common word 92% of the time (AUC 0.92; rank-biserial 0.84). p is effectively 0, but with 12,000 words that means little; the effect size is the story.
- **Rank view:** of the 2,309 most common guess words, 63% are answers (chance would be 18%). The median answer ranks 1,754th of 12,953 by frequency.
- **Controlling for the inflection filter:** remove 1,612 regular plurals, -ED and -ING forms from the non-answers and the result gets stronger, not weaker: AUC 0.965 and precision at 2,309 of 79% (chance 20%). Restricting to words the corpus has actually seen (so obscure junk isn't padding the comparison): AUC 0.936, precision 79% vs 31% chance. Using the frequency of the root word instead of the word itself changes little (AUC 0.964).
- **What the filter rejected:** the most common non-answers that remain are proper nouns and slang: GONNA, JAMES, INDIA, WANNA, JESUS, GOTTA, JAPAN, TEXAS, PETER, PARIS. So the answer list is roughly "common dictionary words", not "common strings".
- **Rarest answers:** GAYLY, WOOER, ELATE, OUTGO, VAUNT, PARER, ABASE, CORER, UNFED (Zipf 1.2 to 1.6). So the list is skewed to common words but not exclusively.
- **NYT-added answers are rarer:** mean 2.64 vs 3.60. A random added answer is rarer than a random original answer 81% of the time (AUC 0.19). Rarest: GUNKY (1.4), PRIMP, GOFER, PSHAW, CAROM, UVULA.
- **Likely cause:** Josh Wardle has said his partner trimmed the ~12,000 word list to about 2,500 words she knew. That would create exactly this familiarity skew. I did not verify this beyond a news report.

## Part B: does "guess the most common candidate" work?

### Direct test: at the first point with 2 to 6 candidates left, how often is the true answer the most common candidate?

| Candidates left | Pool = original answers only | Pool = all words, Zipf ≥ 2 | Pool = all words | Chance |
|---|---|---|---|---|
| 2 | 50.0% | 62.6% | 83.1% | 50.0% |
| 3 | 33.3% | 46.1% | 66.5% | 33.3% |
| 4 | 25.0% | 35.4% | 61.3% | 25.0% |
| 5 | 20.0% | 30.1% | 50.8% | 20.0% |
| 6 | 16.7% | 23.1% | 46.3% | 16.7% |

- The "Zipf ≥ 2" column (words with at least 100 occurrences per billion) is the realistic one for a human: it excludes the obscure strings in the allowed list. There the most common candidate is right 13 points above chance with 2 left and about 6 points above chance with 6 left. With every allowed word as a candidate, the edge is much larger, but that overstates it, because most of those words are things no human would think of.
- **Note on the "answer list only" column:** it equals chance exactly, and that is not a bug. Across all games, every word in a candidate set is the true answer in exactly one game, so no ordering rule can beat chance when all answers are equally likely. Frequency only helps when the candidate pool includes words that are never answers.
- **Rhyme families (_ATCH, _OUND...):** with answer-list candidates, 344 of the 1,333 games had a family set and the rule did exactly chance on them, as above. I did not run the family breakdown for the larger pools.

### Solver comparison (2,309 games each; the pool variants use opener CRANE and never use the answer list)

| Solver | Avg guesses | Fails (>6) | Worst |
|---|---|---|---|
| Entropy (baseline, knows answer list) | 3.464 | 0 | 6 |
| Entropy, then random candidate when ≤6 left (8 seeds) | 3.519 ± 0.004 | ~0.3% | 8 |
| Entropy, then most common candidate when ≤6 left | 3.525 | 0.30% | 8 |
| **Human-style, always most common consistent word** | **3.986** | 2.17% | 10 |
| Human-style, random consistent word with Zipf ≥ 2 (8 seeds) | 4.226 ± 0.024 | 3.5% | 10 |
| Human-style, random consistent word, any allowed word (8 seeds) | 4.689 ± 0.024 | 8.8% | 12 |

- With the answer list known, "most common" and "random" in the endgame tie (3.525 vs 3.519). Consistent with the note above.
- Without the answer list, "most common" beats random by 0.24 guesses (vs. random restricted to Zipf ≥ 2) and cuts failures from 3.5% to 2.2%. Against random over all allowed words, it saves 0.70 guesses and cuts failures from 8.8% to 2.2%.
- Even so, the entropy solver with the answer list is 0.5 guesses better than the best no-answer-list player, which is the value of knowing which words are even possible.
- `poolcommon0` and `poolcommon2` are identical because the most common consistent word is always above Zipf 2.

## Caveats

- Frequency is from one package. Zipf scores for proper nouns, contractions and slang (GONNA, JAMES) can mislead.
- The human-style player is a simplification: it always makes a consistent guess (hard-mode style) and uses a fixed opener. Real humans use informative non-answer guesses sometimes, which would help.
- "Most common" only means common in the corpus. A person's gut sense of familiarity is different, and the NYT-added words show the skew weakening.
- Frequency is a model of how Wardle's list was chosen, not proof.

## Human rule that falls out of this

Once you have narrowed to a handful of candidates, guess the one that feels most familiar as an everyday word. It is worth roughly 0.2 to 0.7 guesses per game, depending on how obscure your alternative would be. If the clues leave a rhyming family where a wrong guess costs several turns, spend a guess to split them instead. That second half is not yet tested; I'd test it next.
