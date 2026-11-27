# Second guess after SOARE
## Step 1: which remaining letters are worth testing
Value = bits of uncertainty about that letter (absent / which position) left after the first guess, averaged over feedback patterns. Higher = more worth testing.
- 5,000-word vocabulary: T 1.20, L 1.15, N 1.08, I 1.05, D 0.87, C 0.84, P 0.76, M 0.76, U 0.70, H 0.70, B 0.62, G 0.61
- original answer list: T 1.21, L 1.18, N 1.07, I 1.03, C 0.89, D 0.80, U 0.77, H 0.74, P 0.73, M 0.67, G 0.66, Y 0.62
- Y is a consonant here. Vowels left: I, O, U.

## Step 2: does the best set of letters depend on what the first guess showed?
Overall top 5: T, L, N, I, D. For each situation, the top 5 letters among the vocabulary words that fit, and how much that list overlaps with the overall top 5 (1.0 = same set).
| Situation | Words fitting | Top 5 letters | Overlap with overall |
|---|---|---|---|
| 3 or more hits | 1239 (25%) | T, D, L, N, P | 0.67 |
| R hit | 1607 (32%) | T, I, D, N, C | 0.67 |
| S hit | 2186 (44%) | T, L, I, N, P | 0.67 |
| exactly 1 hit | 1284 (26%) | I, L, N, T, U | 0.67 |
| no hits at all | 262 (5%) | I, L, T, N, U | 0.67 |
| R not hit | 3393 (68%) | L, T, N, I, D | 1.00 |
| S not hit | 2814 (56%) | L, I, N, T, D | 1.00 |
| exactly 2 hits | 2215 (44%) | L, T, I, N, D | 1.00 |

## Step 3: best second guess, by expected words left
Counted over the 4339 vocabulary words (as the hidden word) that still have more than 20 fitting words after guess 1 (87% of the vocabulary; the rest go straight to the by-hand step).

| Version | Expected fitting words left after guess 2 |
|---|---|
| (a) one fixed word: LIONS | 20.63 |
| (a*) best single fixed word: CLINT | 10.04 |
| (b) rule set, up to 2 words (depth 1; 2 distinct) | 9.41 |
| (b) rule set, up to 4 words (depth 2; 4 distinct) | 9.14 |
| (c) best word for every pattern (not memorizable) | 7.50 |

### Human-model results (5,000 words, handoff 20, by-hand step may guess any vocabulary word)
| Version | Avg guesses (2,309 answers) | Fails | Avg on 50 NYT-added answers |
|---|---|---|---|
| (a) fixed LIONS | 4.0351 | 7 | 4.22 |
| (a*) best fixed word CLINT | 3.7315 | 4 | 3.96 |
| (b) rule set, depth 1 | 3.7523 | 3 | 3.94 |
| (b) rule set, depth 2 | 3.7311 | 3 | 3.92 |
| (c) best word for every pattern | 3.7038 | 1 | 3.86 |

### Rule sets, in plain words

Depth 1 (expected words left 9.41):
```
if E hit:
  play TILED
otherwise:
  play CLINT
```

Depth 2 (expected words left 9.14):
```
if E green:
  if R hit:
    play PUBIC
  otherwise:
    play GLINT
otherwise:
  if E hit:
    play TILED
  otherwise:
    play CLINT
```
