# Second guess after ADIEU
## Step 1: which remaining letters are worth testing
Value = bits of uncertainty about that letter (absent / which position) left after the first guess, averaged over feedback patterns. Higher = more worth testing.
- 5,000-word vocabulary: S 1.60, R 1.45, T 1.29, L 1.26, N 1.14, O 0.99, C 0.89, P 0.82, M 0.80, H 0.76, Y 0.67, B 0.65
- original answer list: R 1.49, T 1.38, L 1.31, N 1.13, S 1.10, O 1.00, C 0.95, P 0.82, H 0.82, M 0.73, G 0.69, Y 0.69
- Y is a consonant here. Vowels left: I, O, U.

## Step 2: does the best set of letters depend on what the first guess showed?
Overall top 5: S, R, T, L, N. For each situation, the top 5 letters among the vocabulary words that fit, and how much that list overlaps with the overall top 5 (1.0 = same set).
| Situation | Words fitting | Top 5 letters | Overlap with overall |
|---|---|---|---|
| D hit | 890 (18%) | R, O, S, N, L | 0.67 |
| D not hit | 4110 (82%) | S, R, T, L, O | 0.67 |
| exactly 1 hit | 2319 (46%) | S, R, O, T, L | 0.67 |
| no hits at all | 400 (8%) | S, R, L, T, O | 0.67 |
| 3 or more hits | 483 (10%) | R, S, L, N, T | 1.00 |
| exactly 2 hits | 1798 (36%) | R, S, L, N, T | 1.00 |

## Step 3: best second guess, by expected words left
Counted over the 4670 vocabulary words (as the hidden word) that still have more than 20 fitting words after guess 1 (93% of the vocabulary; the rest go straight to the by-hand step).

| Version | Expected fitting words left after guess 2 |
|---|---|
| (a) one fixed word: LIONS | 24.78 |
| (a*) best single fixed word: COLTS | 14.08 |
| (b) rule set, up to 2 words (depth 1; 2 distinct) | 12.99 |
| (b) rule set, up to 4 words (depth 2; 4 distinct) | 12.34 |
| (c) best word for every pattern (not memorizable) | 10.87 |

### Human-model results (5,000 words, handoff 20, by-hand step may guess any vocabulary word)
| Version | Avg guesses (2,309 answers) | Fails | Avg on 50 NYT-added answers |
|---|---|---|---|
| (a) fixed LIONS | 4.0862 | 2 | 4.26 |
| (a*) best fixed word COLTS | 3.9155 | 1 | 4.12 |
| (b) rule set, depth 1 | 3.9112 | 2 | 3.98 |
| (b) rule set, depth 2 | 3.8982 | 0 | 4.02 |
| (c) best word for every pattern | 3.8662 | 1 | 4.02 |

### Rule sets, in plain words

Depth 1 (expected words left 12.99):
```
if A hit:
  play RANTS
otherwise:
  play SNORT
```

Depth 2 (expected words left 12.34):
```
if A hit:
  if E hit:
    play CERTS
  otherwise:
    play RANTS
otherwise:
  if E hit:
    play SNORT
  otherwise:
    play COLTS
```
