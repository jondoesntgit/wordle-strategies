# Second guess after TRACE
## Step 1: which remaining letters are worth testing
Value = bits of uncertainty about that letter (absent / which position) left after the first guess, averaged over feedback patterns. Higher = more worth testing.
- 5,000-word vocabulary: S 1.51, L 1.21, O 1.16, I 1.15, N 1.11, D 0.90, U 0.80, P 0.79, M 0.77, H 0.67, Y 0.66, B 0.63
- original answer list: L 1.22, O 1.11, I 1.10, N 1.07, S 1.01, U 0.85, D 0.79, P 0.76, H 0.69, M 0.69, G 0.65, Y 0.63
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
Counted over the 4371 vocabulary words (as the hidden word) that still have more than 20 fitting words after guess 1 (87% of the vocabulary; the rest go straight to the by-hand step).

| Version | Expected fitting words left after guess 2 |
|---|---|
| (a) one fixed word: LIONS | 9.81 |
| (a*) best single fixed word: LOINS | 9.78 |
| (b) rule set, up to 2 words (depth 1; 2 distinct) | 9.15 |
| (b) rule set, up to 4 words (depth 2; 4 distinct) | 8.37 |
| (b) rule set, up to 8 words (depth 3; 8 distinct) | 8.13 |
| (c) best word for every pattern (not memorizable) | 7.73 |

### Human-model results (5,000 words, handoff 20, by-hand step may guess any vocabulary word)
| Version | Avg guesses (2,309 answers) | Fails | Avg on 50 NYT-added answers |
|---|---|---|---|
| (a) fixed LIONS | 3.7159 | 2 | 3.88 |
| (a*) best fixed word LOINS | 3.7124 | 3 | 3.92 |
| (b) rule set, depth 1 | 3.7120 | 2 | 3.84 |
| (b) rule set, depth 2 | 3.6921 | 2 | 3.86 |
| (b) rule set, depth 3 | 3.6782 | 2 | 3.8 |
| (c) best word for every pattern | 3.6574 | 4 | 3.94 |

### Rule sets, in plain words

Depth 1 (expected words left 9.15):
```
if E hit:
  play SOLID
otherwise:
  play LIONS
```

Depth 2 (expected words left 8.37):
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

Depth 3 (expected words left 8.13):
```
if E hit:
  if A hit:
    if E green:
      play SLING
    otherwise:
      play LANDS
  otherwise:
    if T hit:
      play LINES
    otherwise:
      play SOLID
otherwise:
  if R hit:
    if R green:
      play DINGS
    otherwise:
      play DORIS
  otherwise:
    if C hit:
      play COILS
    otherwise:
      play LIONS
```

## Step 4: consonant pairs and groups of four
Pairs of consonants by joint information (bits left after the first guess; higher = test them together): LS 2.61, NS 2.51, DS 2.31, LN 2.22, MS 2.21, PS 2.20, BS 2.08, HS 2.08, GS 2.07, SY 2.06, DL 2.04, KS 1.96

Best single second words (fixed, same after every first-guess result), with new letters:

| Word | New letters | Expected fitting words left |
|---|---|---|
| LOINS | ILNOS | 9.78 |
| LIONS | ILNOS | 9.81 |
| SOLID | DILOS | 10.37 |
| POLIS | ILOPS | 11.27 |
| IDOLS | DILOS | 11.27 |
| MILOS | ILMOS | 11.32 |
| LIMOS | ILMOS | 11.56 |
| DINOS | DINOS | 11.58 |
| BOILS | BILOS | 11.62 |
| MOLDS | DLMOS | 11.82 |
| SPOIL | ILOPS | 12.18 |
| LONGS | GLNOS | 12.25 |
