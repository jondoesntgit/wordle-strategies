# Opening pairs under the human model (all 9,312 pairs)

Pairs of allowed words that jointly cover 10 of the 12 most common answer letters (E A R O T L I S N C U Y).
Two five-letter words cannot cover more than 10 distinct letters, so the 10-12 range is exactly 10.
Each pair is played as: guess A; guess B while more than 10 candidates remain; then by-hand entropy over the
5,000-word vocabulary. All 2,309 answers. Full ranking: `pairs_human_all.txt`
(`wordle pairs --model human --keep 9312 --show 9312`).

| Rank | Pair | Avg | Fails |
|---|---|---|---|
| 1 | CRANE TOILS | 3.7588 | 3 |
| 2 | CRONE TAILS | 3.7596 | 2 |
| 3 | CARTE LOINS | 3.7640 | 1 |
| 4 | CARET LIONS | 3.7644 | 1 |
| 6 | CARTE LIONS | 3.7648 | 0 |
| 23 | TRACE LIONS | 3.7765 | 2 |
| worst | ESTRO INULA | 4.1936 | 7 |

Top-20 gaps (~0.02) are near noise. TRACE LIONS scores 3.777 here vs 3.716 in the earlier human run;
that configuration difference is not yet reconciled, so compare only within this table.
After any of these pairs the untried letters, by weight, are U D Y P M H G B.

## Where S goes

Answer list (2,309): S at position 1: 365, 2: 16, 3: 80, 4: 171, 5: 36. S first is the most common
start of any letter in the list (next: B 173, C 198 for C; T 149). Few answers end in S because plurals are
excluded, but the allowed-guess list does contain S-final words.

Best pair by where its S sits: S last (CRANE TOILS) 3.759; S first (CLINT SOARE) 3.775;
S fourth (CLINE ROAST) 3.778; S third 3.820; no S 3.854; S second 3.874.
Of the top 100 pairs, S is last in 86 occurrences, first in 7, fourth in 7.
So S-first is not bad (about 0.016 behind, within noise); S-second and no-S are clearly worse.
Why S-last wins is not tested; a likely reason is that C R A N E style words use the
best positions for the other letters and S-final guess words are plentiful.

## Recommended: CLINE then ROAST (S not last)

Human model 3.7783, 3 fails, worst 7. Ties TRACE LIONS (3.7765); trails CRANE TOILS (3.7588) by ~0.02.
CLINE: every letter in its most common position. ROAST: O2 A3 T5 most common, S4 second most common, R1 weak.
Two-guess information on the 2,309 answers: 9.61 bits, 4.4 answers left on average, 91.7% down to <=10
(TRACE LIONS 4.7 and 89.0%; CRANE TOILS 4.4 and 92.4%). Handoff to by-hand entropy: after guess 2 in 76.8%, after guess 3 in 97.1%.
Held fixed on letter set, S-last was better than S-elsewhere in only 45% of 55 sets (mean -0.002).
`wordle pairs --detail CLINE,ROAST` prints these numbers.

## Can CLINE then ROAST never fail? (2,359 words = 2,309 answers + 50 NYT-added, data/answers_all.txt)

Fail = more than 6 guesses. Command: `wordle pairs --detail CLINE,ROAST [--threshold N --endpool vocab|all|cands --vocab N] --answers data/answers_all.txt`.

| Variant after CLINE, ROAST | Avg | Fails |
|---|---|---|
| As built (handoff at 10 words, vocab pool) | 3.780 | 3: FOLLY, PARER, WOOER |
| Handoff at 20 words | 3.731 | 4: FOLLY, GAZER, PARER, WOOER |
| Handoff at 30 words | 3.722 | 3: GAZER, PARER, WOOER |
| Handoff at 10, splitter may be any allowed word | 3.780 | 2: PARER, WOOER |
| Handoff at 20, splitter any allowed word | 3.727 | 2: PARER, WOOER |
| Pure entropy over all 12,953 words after the two fixed guesses | 3.875 | 0 (worst 6) |

Failures are rhyme-family traps (-OLLY, -AGER/-APER/-AVER, -OOER/-OKER/-OFER) with double letters. PARER, WOOER and
GAZER are outside the 5,000-word vocabulary, so the human model never lists them. Bigger vocabularies (8,000+) create
more failures (BERRY, FERRY, WAFER, WAVER). A rule that widens the candidate list to all allowed words after a guess with
4 greens fixed PARER but caused BERRY, HOBBY, JELLY and SEVER to fail, so it was worse.
