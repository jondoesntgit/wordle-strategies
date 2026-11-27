#!/bin/bash
# Reproduce all human-model runs. Output: analysis/human_runs.txt
B=target/release/wordle
one() { $B human "$@" 2>/dev/null | head -1; }
echo "## 1. Four combinations (vocab 5000, handoff 10), endgame guesses from candidates only"
for o in A B; do for r in N Y; do one --opening $o --reuse $r; done; done
echo; echo "## 2. Same, endgame may also guess any vocabulary word"
for o in A B; do for r in N Y; do one --opening $o --reuse $r --endpool vocab; done; done
echo; echo "## 3. Vocabulary size (handoff 10, endpool vocab)"
for v in 3000 5000 8000 12953; do for o in A B; do for r in N Y; do one --opening $o --reuse $r --endpool vocab --vocab $v; done; done; done
echo; echo "## 4. Handoff threshold (vocab 5000, endpool vocab)"
for h in 6 8 10 15 20 30 50 100; do for o in A B; do for r in N Y; do one --opening $o --reuse $r --endpool vocab --handoff $h; done; done; done
echo; echo "## 5. Yellow-reuse weight beta (A+Y, B+Y; vocab 5000, handoff 10, endpool vocab)"
for b in 0 0.5 1 2 4; do for o in A B; do one --opening $o --reuse Y --endpool vocab --beta $b; done; done
echo; echo "## 6. Frequency prior inside the by-hand entropy step (A+Y, handoff 10 / 30, endpool vocab)"
for pr in 0 1 2; do for h in 10 30; do one --opening A --reuse Y --endpool vocab --prior $pr --handoff $h; done; done
echo; echo "## 7. Other openers (A+Y, handoff 10, endpool vocab)"
for w in crane slate trace raise arose aeros; do one --opening A --reuse Y --endpool vocab --first $w; done
