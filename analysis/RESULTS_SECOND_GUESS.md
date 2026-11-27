# ADIEU, and what to play second after TRACE (2026-11-27)

Same human model as `RESULTS_HUMAN.md`: 5,000 most common words as your vocabulary, no answer list, switch to the by-hand entropy step once 20 or fewer common words fit (by-hand step may guess any vocabulary word), rule N (second and later guesses use new letters). All averages are over the 2,309 original answers.
Code: `src/human.rs`, `src/main.rs` (`opener-stats`, `rank-openers`, `second-guess`), `analysis/second_guess.py`. Raw: `opener_rank.txt`, `adieu_human_runs.txt`, `second_guess_*.md/csv`, `tables/`.

## Short answers

1. **ADIEU is a poor opener.** It ranks 8,012th of 12,953 first words in the human-model screen and averages 3.92 guesses (TRACE: 3.72). With the answer list known to the entropy solver it is 3.62, about 0.2 behind TRACE (3.43).
2. **After TRACE, the best second-guess letters are S, L, O, I, N** (then D, U, P, M, H). That is why LIONS works. The best letters barely change with what TRACE showed, so no short rule beats LIONS by much: a four-word rule gains about 0.02 guesses, an eight-word rule about 0.04. If you want to keep one thing in your head, keep LIONS.

## Task 1: ADIEU

### Human model (5,000 words, by-hand step guesses any vocabulary word)

| First guess | Handoff 10 | Handoff 15 | Handoff 20 | Fails at 20 | Worst | NYT-added (h20) |
|---|---|---|---|---|---|---|
| TRACE, rule N | 3.777 | 3.730 | **3.716** | 2 | 7 | 3.88 |
| SOARE, rule N | 3.955 | 3.884 | 3.846 | 3 | 7 | 3.8200 |
| ADIEU, rule N | 3.968 | 3.939 | 3.918 | 3 | 7 | 3.96 |
| ADIEU, rule Y (reuse yellows) | 4.014 | 3.974 | 3.949 | 6 | 7 | 4.00 |

ADIEU distribution at handoff 20, rule N: 2: 20 games, 3: 587, 4: 1,300, 5: 369, 6: 30, 7: 3.

### Where it ranks as a first word

- **Screen of all 12,953 allowed words** (human model, handoff 20, 5,000 words, rule N, by-hand step guessing fitting words only, on every 10th answer = 231 games): ADIEU 8,012th (screen avg 4.05), AUDIO 6,939th, AROSE 5,930th, SALET 4,326th, SOARE 3,524th, THANK 2,721st, LIONS 820th, TRACE 97th, CRATE 159th.
- **Full re-run on all 2,309 answers** of the top 50 from the screen plus the named words (59 words): TRACE 3.716 is first, CRATE 3.719, DRENT 3.732, TREND 3.737... LIONS 3.779, SALET 3.799, SOARE 3.846, THANK 3.848, AROSE 3.890, **ADIEU 3.918 (58th of 59)**, AUDIO 3.957 (last). Full list in `opener_rank.txt`.
- **Caution:** the 231-game screen is noisy. Its top words (CROST, MIRED...) were worse on all 2,309 games, so only the second stage numbers should be trusted. TRACE and CRATE are the best words seen, but I only re-ran 59 words on all games, so a better word may exist among the other 12,894.

### First-guess numbers

| First guess | Bits | Answers left (average, worst) | Vocabulary words left (average, worst) | Entropy solver, this opener fixed |
|---|---|---|---|---|
| ADIEU | 4.88 | 123.4, 284 | 270.7, 676 | 3.624 |
| AUDIO | 4.59 | 183.2, 434 | 406.9, 950 | 3.645 |
| AROSE | 5.77 | 65.8, 182 | 138.7, 277 | 3.474 |
| SOARE | 5.89 | 62.1, 182 | 111.0, 264 | 3.464 |
| TRACE | 5.83 | 73.9, 246 | 201.4, 568 | 3.434 |
| CRATE | 5.84 | 72.8, 246 | 197.7, 568 | 3.431 |
| SALET | 5.84 | 70.9, 221 | 121.2, 362 | 3.433 |
| LIONS | 5.04 | 129.5, 374 | 211.0, 643 | 3.511 |
| THANK | 4.59 | 203.5, 536 | 496.1, 1,247 | 3.596 |

"Entropy solver" columns are the answer-list-aware solver playing the stated opener, then its usual best guesses. Note the baseline "3.464 with SOARE" was not the best fixed opener: CRATE, SALET and TRACE all do slightly better (about 3.43).

### Why ADIEU lands there

Four vowels are letters that almost every word has, so the colors it returns probably vary less: ADIEU gives 4.9 bits against 5.8 for TRACE, and leaves about 123 answers on average (74 after TRACE), or about 271 vocabulary words (201). It also uses up four of the five vowels, so every later guess is all consonants, and the best follow-up I found (COLTS) only reaches 3.92 on its own. TRACE gives the same information with two vowels and three of the most common consonants (R, T, C), and leaves room for LIONS to test the next five letters.

## Task 2: second guess after TRACE

### Which letters to test

Value is the bits of uncertainty about a letter (absent, or which position) that remain after TRACE, averaged over what TRACE showed. Higher means more worth testing.

- Vocabulary: **S 1.51, L 1.21, O 1.16, I 1.15, N 1.11**, D 0.90, U 0.80, P 0.79, M 0.77, H 0.67, Y 0.66, B 0.63
- Original answers: L 1.22, O 1.11, I 1.10, N 1.07, S 1.01, U 0.85, D 0.79, P 0.76, H 0.69, M 0.69, G 0.65, Y 0.63

S is probably high in the vocabulary because many common words are plurals; among actual answers (which almost never end in S) it drops to fifth. LIONS is made of exactly the top five letters.

### Does it depend on what TRACE showed?

Only a little. In 9 of the 14 situations I checked, the top five letters are exactly S, L, O, I, N. The ones that differ:

| TRACE showed | Top 5 letters among fitting vocabulary words | Share of words |
|---|---|---|
| Both A and E hit | S, L, D, N, M (O and I drop out) | 15% |
| 3 or more hits | S, L, I, D, O | 17% |
| C hit | O, S, I, H, L (H climbs: CH words) | 17% |
| R hit | S, O, I, D, N | 32% |
| Neither A nor E | S, O, I, L, U (N drops, U rises) | 29% |

The pattern: when both vowels A and E are found, the other vowels matter less and D and M move up; when C is found, H becomes valuable.

### Rule sets versus LIONS (human model)

Best second word for each of the 243 possible TRACE results, scored by how many vocabulary words still fit, and compact rule sets found by trying every if-then split on "was X hit?" and "was X green?":

| Version | Words left after guess 2 | Avg guesses | Gain vs LIONS (95% range) | NYT-added |
|---|---|---|---|---|
| (a) always LIONS | 9.81 | 3.716 | | 3.88 |
| (a*) best single word, LOINS | 9.78 | 3.712 | 0.003 | 3.92 |
| (b) one rule, 2 words | 9.15 | 3.712 | 0.004 | 3.84 |
| (b) 3 rules, 4 words | 8.37 | 3.692 | 0.024 ± 0.018 | 3.86 |
| (b) 7 rules, 8 words | 8.13 | 3.678 | 0.038 ± 0.019 | 3.80 |
| (c) best word for every pattern | 7.73 | 3.657 | 0.059 ± 0.022 | 3.94 |

Gains are paired across the same 2,309 games. Failures stay at 2 to 4 in every version.

**The four-word rule, in words:**
- After TRACE, if the **E** lit up (yellow or green):
  - if the **A** also lit up, play **LANDS**
  - otherwise play **SOLID**
- If the E didn't light up:
  - if the **R** lit up, play **DORIS**
  - otherwise play **LIONS**

**Verdict:** this rule is nearly free to remember (four words, two questions), but it only gains about 0.02 guesses and the margin is just outside noise. The eight-word version gains 0.04, which is real but small for the memory cost. Even the unmemorizable perfect table gains 0.06. If you want the one-line version: **TRACE, then LIONS; use the four-word rule only if you enjoy it.**

### Consonant pairs and groups of four

Pairs of consonants with the most joint information left after TRACE: **L+S 2.61 bits**, N+S 2.51, D+S 2.31, L+N 2.22, M+S 2.21, P+S 2.20, B+S 2.08, H+S 2.08, G+S 2.07, S+Y 2.06, D+L 2.04, K+S 1.96. S pairs with everything; L+N is the best pair without S.

Best single second words, same after every result, with their new letters: **LOINS** (I L N O S, 9.78 words left), **LIONS** (9.81), SOLID (D I L O S, 10.37), POLIS, IDOLS (both 11.27), MILOS (11.32), LIMOS, DINOS, BOILS, MOLDS (D L M O S, 11.82), SPOIL, LONGS. The best groups are the same five letters (I L N O S) in a different order, then swaps of N for D or M.

### Other openers

| Opener | Best letters for guess 2 | Fixed LIONS | Best single word | 4-word rules | Per-pattern best |
|---|---|---|---|---|---|
| TRACE | S, L, O, I, N | 3.716 | LOINS 3.712 | 3.692 | 3.657 |
| CRATE | S, L, O, I, N | 3.719 | LOINS 3.717 | 3.699 | 3.660 |
| SOARE | T, L, N, I, D, C | 4.035 (LIONS repeats O, S, I) | **CLINT 3.732** | 3.731 | 3.704 |
| ADIEU | S, R, T, L, N | 4.086 | **COLTS 3.916** | 3.898 | 3.866 |

- CRATE gives essentially the same answers as TRACE.
- SOARE and ADIEU can't use LIONS (it repeats their letters), so those are poor baselines; their summary rules are "play CLINT after SOARE" and "play COLTS after ADIEU". This changes the earlier conclusion: **SOARE then CLINT averages 3.73, close to TRACE then LIONS at 3.72.** The earlier gap (SOARE 3.85) came from the memorized follow-up UNTIL, not from SOARE itself.
- ADIEU stays about 0.2 behind whatever second guess is used.

## Caveats

- Everything here assumes a 5,000-word vocabulary and a flawless by-hand step; real play will lose some of the gains, and the 0.02 to 0.04 rule-set gains are the first thing to disappear.
- Rule sets were tuned on the same 2,309 answers they are scored on (the tuning itself used vocabulary words, not the answer list, so overfitting should be small, but it isn't zero).
- The first-word ranking covers all 12,953 words only in the noisy screen; the careful comparison covers 59.
- Y is treated as a consonant. Letter values use first-occurrence position only.
