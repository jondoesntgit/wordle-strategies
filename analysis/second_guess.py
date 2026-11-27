"""Task 2: what should the second guess be, given the first guess's feedback?

Needs `wordle second-guess --first W` to have been run (writes /tmp/sg_W_{Q,H}.bin and /tmp/sg_vocab.txt).
Q[p][w] = sum over feedback patterns of (number of fitting vocabulary words giving that pattern)^2, i.e.
(expected words left) x (number of words that fit pattern p), for second guess w. Smaller is better.
"""
import itertools, subprocess, sys, os, re
from collections import Counter
from functools import lru_cache
import numpy as np

first = sys.argv[1] if len(sys.argv) > 1 else "trace"
depth_max = int(sys.argv[2]) if len(sys.argv) > 2 else 3
full = (len(sys.argv) <= 3)            # full report only for the main opener
HANDOFF = 20
os.makedirs("analysis/tables", exist_ok=True)

vocab = [w.strip() for w in open("/tmp/sg_vocab.txt")]
nv = len(vocab)
Q = np.fromfile(f"/tmp/sg_{first}_Q.bin", dtype="<f4").reshape(243, nv)
H = np.fromfile(f"/tmp/sg_{first}_H.bin", dtype="<f4").reshape(243, nv)
answers = [w.strip() for w in open("data/answers.txt")]

def pattern(g, a):
    marks = [0] * 5
    rem = Counter()
    for i in range(5):
        if g[i] == a[i]:
            marks[i] = 2
        else:
            rem[a[i]] += 1
    for i in range(5):
        if marks[i] == 0 and rem[g[i]] > 0:
            marks[i] = 1
            rem[g[i]] -= 1
    return sum(m * 3**i for i, m in enumerate(marks))

def marks_of(p):
    return [(p // 3**i) % 3 for i in range(5)]

pat_v = np.array([pattern(first, w) for w in vocab])
n_p = np.bincount(pat_v, minlength=243)
pat_a = np.array([pattern(first, w) for w in answers])
used = set(first)
letters = [c for c in "abcdefghijklmnopqrstuvwxyz" if c not in used]
VOW = set("aeiou")
N = nv

# ---------- Step 1: value of each remaining letter (information left to gain) ----------
def status(w, l):
    return 0 if l not in w else w.index(l) + 1  # 0 absent, else position of first occurrence

def entropy(counts):
    c = np.array([x for x in counts if x > 0], float)
    q = c / c.sum()
    return float(-(q * np.log2(q)).sum())

def letter_values(words, pats):
    """For each letter: expected bits about its status (absent / position) left after the first guess."""
    out = {}
    for l in letters:
        tot = 0.0
        for p in np.unique(pats):
            idx = np.where(pats == p)[0]
            tot += len(idx) / len(words) * entropy(Counter(status(words[i], l) for i in idx).values())
        share = sum(l in w for w in words) / len(words)
        out[l] = (tot, share)
    return out

def show_rank(vals, k=12):
    order = sorted(vals, key=lambda l: -vals[l][0])
    return ", ".join(f"{l.upper()} {vals[l][0]:.2f}" for l in order[:k]), order

lv_v = letter_values(vocab, pat_v)
lv_a = letter_values(answers, pat_a)
txt_v, order_v = show_rank(lv_v)
txt_a, order_a = show_rank(lv_a)
report = [f"# Second guess after {first.upper()}\n"]
report.append("## Step 1: which remaining letters are worth testing\n")
report.append("Value = bits of uncertainty about that letter (absent / which position) left after the first guess, averaged over feedback patterns. Higher = more worth testing.\n")
report.append(f"- 5,000-word vocabulary: {txt_v}\n- original answer list: {txt_a}\n")
report.append(f"- Y is a consonant here. Vowels left: I, O, U.\n")

# ---------- Step 2: does it depend on the feedback? ----------
tl = list(first)
def feats(p):
    m = marks_of(p)
    hit = [x > 0 for x in m]
    d = {"hits": sum(hit)}
    for i, ch in enumerate(tl):
        d[f"{ch}_hit"] = hit[i]
        d[f"{ch}_green"] = m[i] == 2
    return d

groups = {}
def add(name, cond):
    groups[name] = [p for p in range(243) if n_p[p] > 0 and cond(feats(p))]
add("no hits at all", lambda f: f["hits"] == 0)
add("exactly 1 hit", lambda f: f["hits"] == 1)
add("exactly 2 hits", lambda f: f["hits"] == 2)
add("3 or more hits", lambda f: f["hits"] >= 3)
vows = [c for c in tl if c in VOW]
if len(vows) == 2:
    a, e = vows
    add(f"{a.upper()} hit, {e.upper()} not", lambda f: f[f"{a}_hit"] and not f[f"{e}_hit"])
    add(f"{e.upper()} hit, {a.upper()} not", lambda f: f[f"{e}_hit"] and not f[f"{a}_hit"])
    add(f"both {a.upper()} and {e.upper()} hit", lambda f: f[f"{a}_hit"] and f[f"{e}_hit"])
    add(f"neither {a.upper()} nor {e.upper()}", lambda f: not f[f"{a}_hit"] and not f[f"{e}_hit"])
for c in tl:
    if c not in VOW:
        add(f"{c.upper()} hit", lambda f, c=c: f[f"{c}_hit"])
        add(f"{c.upper()} not hit", lambda f, c=c: not f[f"{c}_hit"])

def group_letters(ps):
    idx = np.where(np.isin(pat_v, ps))[0]
    ws = [vocab[i] for i in idx]
    vals = {}
    for l in letters:
        vals[l] = (entropy(Counter(status(w, l) for w in ws).values()), 0)
    return len(ws), sorted(vals, key=lambda l: -vals[l][0]), vals

overall_top = order_v[:5]
rows = []
for name, ps in groups.items():
    if not ps:
        continue
    n, order, vals = group_letters(ps)
    top = order[:5]
    jac = len(set(top) & set(overall_top)) / len(set(top) | set(overall_top))
    rows.append((jac, name, n, top))
report.append("\n## Step 2: does the best set of letters depend on what the first guess showed?\n")
report.append(f"Overall top 5: {', '.join(l.upper() for l in overall_top)}. For each situation, the top 5 letters among the vocabulary words that fit, and how much that list overlaps with the overall top 5 (1.0 = same set).\n")
report.append("| Situation | Words fitting | Top 5 letters | Overlap with overall |\n|---|---|---|---|\n")
for jac, name, n, top in sorted(rows):
    report.append(f"| {name} | {n} ({100*n/N:.0f}%) | {', '.join(l.upper() for l in top)} | {jac:.2f} |\n")

# ---------- Step 3: best word per pattern and compact rule sets ----------
big = [p for p in range(243) if n_p[p] > HANDOFF]        # patterns where the by-hand step has not started yet
mass = n_p[big].sum()
Qb = Q[big]
def cost_fixed(w):               # total sum of squares if one fixed word w is played after any pattern in `big`
    return float(Qb[:, w].sum())
best_fixed = int(np.argmin(Qb.sum(0)))
lions = vocab.index("lions") if "lions" in vocab else None
exp_rem = lambda c: c / mass     # expected fitting words left, over the games that reach the second guess
cost_c = float(Qb.min(1).sum())  # (c) best word for every pattern
report.append("\n## Step 3: best second guess, by expected words left\n")
report.append(f"Counted over the {mass} vocabulary words (as the hidden word) that still have more than {HANDOFF} fitting words after guess 1 ({100*mass/N:.0f}% of the vocabulary; the rest go straight to the by-hand step).\n\n")
report.append("| Version | Expected fitting words left after guess 2 |\n|---|---|\n")
if lions is not None:
    report.append(f"| (a) one fixed word: LIONS | {exp_rem(cost_fixed(lions)):.2f} |\n")
report.append(f"| (a*) best single fixed word: {vocab[best_fixed].upper()} | {exp_rem(cost_fixed(best_fixed)):.2f} |\n")

# features for the tree
feat_defs = {}
for i, ch in enumerate(tl):
    feat_defs[f"{ch.upper()} hit"] = lambda p, i=i: marks_of(p)[i] > 0
    feat_defs[f"{ch.upper()} green"] = lambda p, i=i: marks_of(p)[i] == 2
feat_defs["2+ hits"] = lambda p: sum(x > 0 for x in marks_of(p)) >= 2
feat_defs["1+ greens"] = lambda p: any(x == 2 for x in marks_of(p))
feat_defs["no hits"] = lambda p: sum(x > 0 for x in marks_of(p)) == 0
fvals = {name: np.array([f(p) for p in big]) for name, f in feat_defs.items()}
bigidx = np.arange(len(big))

@lru_cache(maxsize=None)
def best_tree(mask_bytes, depth):
    mask = np.frombuffer(mask_bytes, dtype=bool)
    sums = Qb[mask].sum(0)
    w = int(np.argmin(sums))
    leaf = (float(sums[w]), ("leaf", w))
    if depth == 0:
        return leaf
    best = leaf
    for name, fv in fvals.items():
        m1, m0 = mask & fv, mask & ~fv
        if not m1.any() or not m0.any():
            continue
        c1, t1 = best_tree(m1.tobytes(), depth - 1)
        c0, t0 = best_tree(m0.tobytes(), depth - 1)
        if c1 + c0 < best[0] - 1e-6:
            best = (c1 + c0, ("split", name, t1, t0))
    return best

def tree_words(t, acc):
    if t[0] == "leaf":
        acc.append(t[1])
    else:
        tree_words(t[2], acc); tree_words(t[3], acc)
    return acc

def tree_pick(t, p):
    while t[0] == "split":
        t = t[2] if feat_defs[t[1]](p) else t[3]
    return t[1]

def render(t, ind=0):
    pad = "  " * ind
    if t[0] == "leaf":
        return f"{pad}play {vocab[t[1]].upper()}\n"
    return f"{pad}if {t[1]}:\n" + render(t[2], ind + 1) + f"{pad}otherwise:\n" + render(t[3], ind + 1)

allmask = np.ones(len(big), bool).tobytes()
trees = {}
for d in range(1, depth_max + 1):
    c, t = best_tree(allmask, d)
    trees[d] = (c, t)
    n_leaves = len(set(tree_words(t, [])))
    report.append(f"| (b) rule set, up to {2**d} words (depth {d}; {n_leaves} distinct) | {exp_rem(c):.2f} |\n")
report.append(f"| (c) best word for every pattern (not memorizable) | {exp_rem(cost_c):.2f} |\n")

def write_table(path, picker):
    with open(path, "w") as f:
        f.write("pattern,word\n")
        for p in range(243):
            if n_p[p] > 0:
                f.write(f"{p},{vocab[picker(p)].upper()}\n")

tabs = {}
if lions is not None:
    tabs["a_lions"] = lambda p: lions
tabs["a_best_fixed"] = lambda p: best_fixed
for d in trees:
    tabs[f"b_depth{d}"] = (lambda p, d=d: tree_pick(trees[d][1], p))
best_per = {p: int(np.argmin(Q[p])) for p in range(243) if n_p[p] > 0}
tabs["c_per_pattern"] = lambda p: best_per[p]
res = {}
for name, picker in tabs.items():
    path = f"analysis/tables/second_{first}_{name}.csv"
    write_table(path, picker)
    out = subprocess.run(["target/release/wordle", "human", "--opening", "A", "--reuse", "N", "--first", first,
                          "--handoff", str(HANDOFF), "--vocab", "5000", "--endpool", "vocab", "--second-table", path],
                         capture_output=True, text=True).stdout.splitlines()
    m = re.search(r"avg ([\d.]+)\s+fails\s+(\d+)", out[0])
    nyt = re.search(r"avg ([\d.]+)", out[2]) if len(out) > 2 else None
    res[name] = (float(m.group(1)), int(m.group(2)), float(nyt.group(1)) if nyt else None)

report.append("\n### Human-model results (5,000 words, handoff 20, by-hand step may guess any vocabulary word)\n")
report.append("| Version | Avg guesses (2,309 answers) | Fails | Avg on 50 NYT-added answers |\n|---|---|---|---|\n")
label = {"a_lions": "(a) fixed LIONS", "a_best_fixed": f"(a*) best fixed word {vocab[best_fixed].upper()}",
         "c_per_pattern": "(c) best word for every pattern"}
for d in trees:
    label[f"b_depth{d}"] = f"(b) rule set, depth {d}"
for name, (avg, fails, nyt) in res.items():
    report.append(f"| {label[name]} | {avg:.4f} | {fails} | {nyt} |\n")

report.append("\n### Rule sets, in plain words\n")
for d, (c, t) in trees.items():
    report.append(f"\nDepth {d} (expected words left {exp_rem(c):.2f}):\n```\n{render(t)}```\n")

# ---------- Step 4: pairings and groups of four ----------
if full:
    pair_rows = []
    cons = [l for l in letters if l not in VOW]
    for l1, l2 in itertools.combinations(cons, 2):
        tot = 0.0
        for p in np.unique(pat_v):
            idx = np.where(pat_v == p)[0]
            tot += len(idx) / N * entropy(Counter((status(vocab[i], l1), status(vocab[i], l2)) for i in idx).values())
        pair_rows.append((tot, l1, l2))
    pair_rows.sort(reverse=True)
    report.append("\n## Step 4: consonant pairs and groups of four\n")
    report.append("Pairs of consonants by joint information (bits left after the first guess; higher = test them together): " +
                  ", ".join(f"{a.upper()}{b.upper()} {t:.2f}" for t, a, b in pair_rows[:12]) + "\n")
    # words with >=4 new letters ranked by fixed-guess cost
    cost_w = Qb.sum(0)
    order = np.argsort(cost_w)
    report.append("\nBest single second words (fixed, same after every first-guess result), with new letters:\n\n| Word | New letters | Expected fitting words left |\n|---|---|---|\n")
    shown = 0
    for wi in order:
        w = vocab[wi]
        new = set(w) - used
        if len(new) >= 4:
            report.append(f"| {w.upper()} | {''.join(sorted(x.upper() for x in new))} | {exp_rem(cost_w[wi]):.2f} |\n")
            shown += 1
        if shown >= 12:
            break

open(f"analysis/second_guess_{first}.md", "w").write("".join(report))
print("".join(report))
