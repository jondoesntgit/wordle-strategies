# A human Wordle strategy: results (2026-11-27)

Model: a player who does **not** know the answer list and only thinks of the N most common words (N = 5,000 unless stated; "common" = Zipf score from `wordfreq`). Memorized exploration guesses first; once at most H vocabulary words still fit the clues, switch to a by-hand entropy step over those few candidates. All numbers are averages over the 2,309 original answers. The 50 NYT-added answers are reported separately.
Code: `src/human.rs`. Re-run everything with `analysis/run_human.sh`; raw output in `analysis/human_runs.txt`, `human_runs_best.txt`, `first_word_search.txt`, `human_best_examples.txt`. Letter tables: `analysis/LETTERS.md`.

## Bottom line

| | Avg guesses | Fails (>6) |
|---|---|---|
| Entropy solver that knows the answer list (SOARE opener; a fixed CRATE opener gets 3.431) | 3.464 | 0 |
| **Best human-feasible strategy found** (TRACE, then LIONS, switch at ≤20 fits, 5,000 words) | **3.716** | 0.09% (2 games) |
| Same with a 3,000-word vocabulary | 3.679 | 0.09% (but 4.28 on NYT-added words, see below) |
| Starting point: SOARE, switch at ≤10 fits | 3.92 | 0.65% |
| Starting point: THANK, switch at ≤10 fits | 4.02 | 0.09% |
| Always guess the most common fitting word (CRANE) | 3.99 | 2.2% |
| You today (self-reported) | about 4.0 | |

So the model closes about 45% of the gap between the SOARE/THANK starting points and the entropy solver, and what's left (about 0.25 guesses) is mostly the cost of not knowing which words can be answers.

## What mattered, biggest first

1. **Opener choice, not vowel pacing.** Screening 300 first words for each strategy, the best were common-letter words: CARET, CRONE, CARTE, CRATE, TRACE (all about 3.76 to 3.78 at handoff 10), vs SOARE 3.92 to 3.96 and THANK 4.02. SOARE is the greedy entropy pick (3.464 for the entropy solver), though fixed CRATE or TRACE openers do slightly better there (3.43). SOARE scored worse in the human model mostly because of its memorized follow-up (UNTIL); with a better second guess, CLINT, it reaches 3.73, close to TRACE then LIONS at 3.72 (see `RESULTS_SECOND_GUESS.md`). Full table in `first_word_search.txt` (the 462-game screening scores are noisy; the top 10 were re-run on all 2,309).
2. **Switch to by-hand entropy earlier.** Raising the handoff from 10 to 20 fits left saves about 0.08 to 0.1 guesses (SOARE: 3.92 to 3.84; TRACE: 3.78 to 3.72). Going to 100 fits saves about 0.18 (SOARE 3.74) but that's not doable on paper.
3. **Letting the by-hand step use any common word, not just fitting ones.** Cuts failures (mostly from about 1.3% to 0.3% with SOARE) and saves up to 0.02 guesses. For example A+N: 3.971 to 3.955; fails 29 to 6.
4. **Vocabulary size.** A smaller vocabulary helps because answers are common words: 3,000 words 3.88, 5,000 3.96, 8,000 4.12, all 12,953 4.30 (SOARE, A+N, handoff 10). But a 3,000-word vocabulary misses more answers (the 50 NYT-added words average 4.28 vs 3.88 with 5,000), so 5,000 is the safer choice.
5. **Pacing vowels (strategy B) did not help.** THANK-first was never better than SOARE-first (4.02 vs 3.92 to 3.96), and no one-vowel-per-guess opener beat the common-letter openers. One surprise: for B, SOARE as the first guess followed by one-vowel words scored best of that group (3.77), which is really a hybrid of A and B.
6. **Reusing yellow letters did not matter.** Rule Y vs N differ by at most 0.03 either way: Y was a little better with SOARE (3.92 vs 3.96) and a hair worse with TRACE (3.72 vs 3.72). Weighting yellow reuse more or less (beta 0 to 4) changed nothing consistent. Y also had more failures. The simple "reward reusing yellows" rule may not capture how a human uses placement information, so this is "no evidence of a benefit", not proof of none.
7. **Frequency prior in the by-hand step did nothing.** Weighting candidates by how common they are changed the average by about 0.01 at most, in either direction.

## The four combinations (5,000 words, handoff 10)

By-hand step guessing only fitting words / any common word:

| Strategy | Avg (fitting only) | Fails | Avg (any common word) | Fails |
|---|---|---|---|---|
| A+N: SOARE, never reuse letters | 3.971 | 29 | 3.955 | 6 |
| A+Y: SOARE, reuse yellows | 3.947 | 42 | 3.923 | 15 |
| B+N: THANK, one vowel per guess | 4.012 | 7 | 4.016 | 2 |
| B+Y: THANK, reuse yellows | 4.013 | 13 | 4.015 | 1 |

## Recommended human strategy (memorize this)

**Guess 1: TRACE.**
After TRACE, count how many common words you can think of that fit the colors.

- **20 or fewer: go to step 3 now.**
- **More than 20: guess 2 is LIONS** (always, whatever colors you got). It tries the next five most useful letters: L, I, O, N, S.
- Count again. If still more than 20, guess 3 is **DUMPY**, then guess 4 is **BURGH** (rarely needed). After LIONS, the letters you've tried are T R A C E L I O N S, so every guess here tests only new letters.

**Step 3, by-hand entropy (20 or fewer words fit).** Write the fitting words in a list. Pick a guess (any common word, not necessarily on the list) and for each word on the list work out what colors that guess would give. You want the guess that gives the most different color patterns, ideally every list word a different one, so no group is bigger than two or three. If one guess puts every word in its own group, play it. If a list word does nearly as well, play the list word, because it can also win outright. With 1 word left, just guess it.

Typical game: 3.7 guesses. Under 1% of games take 6 or more guesses (19 of 2,309 in the simulation).

## What it looks like on paper (10 worked examples, 3,000-word vocabulary version)

Full output in `human_best_examples.txt`. Example:

```
answer INLET
  1. TRACE 🟨⬛⬛⬛🟨  fit now:   78  [opener]
  2. LIONS 🟨🟨⬛🟨⬛  fit now:    2  [explore]
  3. INTEL 🟩🟩🟨🟩🟨  fit now:    1  [by-hand entropy]
  4. INLET 🟩🟩🟩🟩🟩
answer MOVER
  1. TRACE ⬛🟨⬛⬛🟨  fit now:  152  [opener]
  2. LIONS ⬛⬛🟨⬛⬛  fit now:   22  [explore]
  3. BUMPY ⬛⬛🟨⬛⬛  fit now:    2  [explore]
  4. MOVER 🟩🟩🟩🟩🟩
```

## Where it breaks

- **Words outside your vocabulary.** About 3% of answers (71 of 2,309) are not among the 5,000 most common words. Then no fitting candidate exists and you have to improvise. Example (3,000-word version): ASKEW took 4 guesses and DOWDY 5.
- **NYT-added answers are harder.** They average 3.88 guesses with a 5,000-word vocabulary (1 of 50 fails), but 4.28 with 3,000 (3 of 50 fail). Most of the 50 are rarer words.
- **The by-hand step is idealized.** The simulation checks every word in the vocabulary as a possible guess and counts patterns exactly. A person on paper will be slower and less exact. I haven't tested a simplified paper version, such as "pick the guess that uses letters appearing in about half the list". That is the natural next experiment.
- Scores in the first-word screening are noisy (462 games). The top handful (CARET, CRONE, CRATE, TRACE) are statistically indistinguishable; TRACE and CRATE were picked because they are easy to remember and the 3.7 results held up on all 2,309 games.

## Not done

- No test of a human-style by-hand step with limited effort (see above).
- The consonant-ranking idea from the plan was done (`LETTERS.md`), but the exploration sequence I chose was by the weights from the allowed-list letter frequencies, not from the answers-only or vocabulary-only rankings.
- First-word search covered 300 screened words per strategy (not all 12,953).
