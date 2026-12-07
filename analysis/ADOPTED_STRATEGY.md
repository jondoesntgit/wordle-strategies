# Adopted strategy (2026-12-07)

1. Guess CLINE.
2. Score what you know: 2 x greens + yellows (count distinct green positions and distinct yellow letters across all guesses so far).
3. If the score is 4 or more, stop the fixed list: list the common words that fit and guess the one that splits them best (a likely answer when it splits as well).
   Exception: if CLINE alone shows exactly 2 greens and no yellows (~33 words fit), play ROAST anyway.
4. Otherwise play the next fixed word: ROAST, then DUMPY, then FIGHT, re-scoring after each.

Simulation (`analysis/rule_sim.py`, 2,359 answers = 2,309 + 50 NYT-added, 5,000-word vocabulary, by-hand split picks the
guess from the vocabulary that minimises expected words left, preferring candidates):

| Rule | Avg | Fails (>6) |
|---|---|---|
| Never switch (CLINE ROAST DUMPY FIGHT, then split) | 4.354 | 10 |
| Score >= 4 and >= 1 green | 3.965 | 7 |
| Score >= 4 | 3.889 | 7 |
| **Adopted: score >= 4, ROAST after CLINE 2 greens + 0 yellows** | **3.902** | **7** |
| 10 or fewer common words fit | 3.814 | 8 |
| Score >= 3 | 3.761 | 6 |
| Score >= 2 | 3.727 | 5 |

Lower thresholds score better only because the simulation lists every fitting common word perfectly;
at score 0-3 typically 30+ words fit after CLINE, which is impractical by hand. Score >= 4 was chosen as listable.
