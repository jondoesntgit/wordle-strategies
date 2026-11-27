# Second guess after CRATE
## Step 1: which remaining letters are worth testing
Value = bits of uncertainty about that letter (absent / which position) left after the first guess, averaged over feedback patterns. Higher = more worth testing.
- 5,000-word vocabulary: S 1.49, L 1.20, O 1.15, I 1.14, N 1.11, D 0.90, P 0.79, U 0.79, M 0.77, H 0.68, Y 0.66, B 0.63
- original answer list: L 1.21, O 1.12, I 1.11, N 1.08, S 1.00, U 0.85, D 0.79, P 0.76, M 0.69, H 0.69, G 0.65, Y 0.61
- Y is a consonant here. Vowels left: I, O, U.

## Step 2: does the best set of letters depend on what the first guess showed?
Overall top 5: S, L, O, I, N. For each situation, the top 5 letters among the vocabulary words that fit, and how much that list overlaps with the overall top 5 (1.0 = same set).
| Situation | Words fitting | Top 5 letters | Overlap with overall |
|---|---|---|---|
| both A and E hit | 756 (15%) | S, L, D, N, M | 0.43 |
| 3 or more hits | 826 (17%) | S, L, I, D, O | 0.67 |
| C hit | 862 (17%) | O, S, I, H, L | 0.67 |
| R hit | 1607 (32%) | S, O, I, D, N | 0.67 |
| neither A nor E | 1471 (29%) | S, O, I, L, U | 0.67 |
| A hit, E not | 1257 (25%) | S, L, N, O, I | 1.00 |
| C not hit | 4138 (83%) | S, L, O, I, N | 1.00 |
| E hit, A not | 1516 (30%) | S, O, I, L, N | 1.00 |
| R not hit | 3393 (68%) | S, L, N, I, O | 1.00 |
| T hit | 1280 (26%) | S, I, O, N, L | 1.00 |
| T not hit | 3720 (74%) | S, L, O, I, N | 1.00 |
| exactly 1 hit | 1759 (35%) | S, L, O, I, N | 1.00 |
| exactly 2 hits | 1847 (37%) | S, O, L, I, N | 1.00 |
| no hits at all | 568 (11%) | S, L, O, I, N | 1.00 |

## Step 3: best second guess, by expected words left
Counted over the 4317 vocabulary words (as the hidden word) that still have more than 20 fitting words after guess 1 (86% of the vocabulary; the rest go straight to the by-hand step).

| Version | Expected fitting words left after guess 2 |
|---|---|
| (a) one fixed word: LIONS | 9.79 |
| (a*) best single fixed word: LOINS | 9.77 |
| (b) rule set, up to 2 words (depth 1; 2 distinct) | 9.13 |
| (b) rule set, up to 4 words (depth 2; 4 distinct) | 8.36 |
| (c) best word for every pattern (not memorizable) | 7.70 |

### Human-model results (5,000 words, handoff 20, by-hand step may guess any vocabulary word)
| Version | Avg guesses (2,309 answers) | Fails | Avg on 50 NYT-added answers |
|---|---|---|---|
| (a) fixed LIONS | 3.7185 | 2 | 3.84 |
| (a*) best fixed word LOINS | 3.7172 | 3 | 3.88 |
| (b) rule set, depth 1 | 3.7168 | 2 | 3.82 |
| (b) rule set, depth 2 | 3.6990 | 2 | 3.84 |
| (c) best word for every pattern | 3.6600 | 3 | 3.92 |

### Rule sets, in plain words

Depth 1 (expected words left 9.13):
```
if E hit:
  play SOLID
otherwise:
  play LIONS
```

Depth 2 (expected words left 8.36):
```
if E hit:
  if A hit:
    play LANDS
  otherwise:
    play SOLID
otherwise:
  if R hit:
    play DORIS
  otherwise:
    play LIONS
```
