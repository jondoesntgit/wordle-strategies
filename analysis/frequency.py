"""Part A: do Wordle answers skew toward common words?

Zipf frequency (log10 occurrences per billion words) from the `wordfreq` package.
Also writes data/zipf.txt (word zipf) for all allowed guesses, used by the Rust solver in Part B.
"""
import json
import numpy as np
from scipy.stats import mannwhitneyu
from lemminflect import getAllLemmas
from wordfreq import zipf_frequency
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

read = lambda p: [w.strip() for w in open(p) if w.strip()]
answers = read("data/answers.txt")
allowed = read("data/allowed.txt")
aset = set(answers)
others = [w for w in allowed if w not in aset]
added = """guano snafu balsa kazoo laser pious beaut mommy primp uvula atlas squid indie spate suede grift taupe
atria nervy loris tizzy gofer kefir knell matte gizmo tinge colic muggy sitar oomph mooch shred hydra gunky
oasis carom cubit toady divot emoji maven pshaw shill aloha clunk geode aspic runny capon""".split()
assert len(added) == 50

z = {w: zipf_frequency(w, "en") for w in allowed}
with open("data/zipf.txt", "w") as f:
    for w in allowed:
        f.write(f"{w} {z[w]:.2f}\n")

def lemma_zipf(w):
    """Zipf of the word or its most common lemma (so TRIED isn't penalised for being a form of TRY)."""
    best = z[w]
    for ls in getAllLemmas(w).values():
        for l in ls:
            best = max(best, zipf_frequency(l, "en"))
    return best

def inflected(w):
    return any(l != w for ls in getAllLemmas(w).values() for l in ls)

def regular_inflection(w):
    """Regular plural / -ED / -ING forms (the kinds the answer list filters out)."""
    if not (w.endswith("s") or w.endswith("ed") or w.endswith("ing")):
        return False
    return inflected(w)

def stats(name, vals):
    v = np.array(vals)
    q = np.percentile(v, [25, 50, 75])
    print(f"  {name:28} n={len(v):5}  mean={v.mean():.2f}  median={q[1]:.2f}  IQR=[{q[0]:.2f}, {q[2]:.2f}]  unseen(zipf=0)={int((v == 0).sum())}")
    return dict(n=len(v), mean=round(float(v.mean()), 3), median=round(float(q[1]), 3),
                q25=round(float(q[0]), 3), q75=round(float(q[2]), 3), unseen=int((v == 0).sum()))

def compare(label, a_vals, o_vals):
    a, o = np.array(a_vals), np.array(o_vals)
    u, p = mannwhitneyu(a, o, alternative="two-sided")
    auc = u / (len(a) * len(o))  # P(random answer more frequent than random non-answer), ties half
    print(f"  [{label}] Mann-Whitney p={p:.2e}  AUC={auc:.3f}  rank-biserial={2*auc-1:.3f}")
    return dict(p=float(p), auc=round(float(auc), 4), rank_biserial=round(float(2 * auc - 1), 4))

out = {}
print("== Step 1-3: distributions and test (raw word frequency)")
out["answers"] = stats("original answers", [z[w] for w in answers])
out["others"] = stats("non-answer guesses", [z[w] for w in others])
out["added"] = stats("NYT-added answers", [z[w] for w in added])
out["raw_test"] = compare("answers vs all non-answers", [z[w] for w in answers], [z[w] for w in others])

print("\n== Step 4: rank view (all 12,953 guesses sorted by frequency)")
ranked = sorted(allowed, key=lambda w: -z[w])
k = len(answers)
topk = ranked[:k]
prec = sum(w in aset for w in topk) / k
print(f"  top {k} most frequent guesses: {100*prec:.1f}% are answers (chance = {100*k/len(allowed):.1f}%)")
out["precision_at_k"] = round(prec, 4)
out["chance"] = round(k / len(allowed), 4)
for frac, name in [(0.1, "top 10%"), (0.25, "top 25%")]:
    n = int(len(ranked) * frac)
    out[f"answer_share_{name}"] = round(sum(w in aset for w in ranked[:n]) / n, 4)
    print(f"  {name} ({n} words): {100*out[f'answer_share_{name}']:.1f}% answers")
# Where do answers sit? median rank
rank = {w: i for i, w in enumerate(ranked)}
print(f"  median rank of an answer: {int(np.median([rank[w] for w in answers]))} of {len(allowed)}")

print("\n== Step 5: control for the inflection filter (answers vs root-form non-answers)")
regular = {w for w in others if regular_inflection(w)}
others_root = [w for w in others if w not in regular]
print(f"  removed {len(regular)} regular plural/-ED/-ING non-answers, {len(others_root)} left")
out["others_root"] = stats("non-answer root forms", [z[w] for w in others_root])
out["root_test"] = compare("answers vs root-form non-answers", [z[w] for w in answers], [z[w] for w in others_root])
topk_root = sorted(others_root + answers, key=lambda w: -z[w])[:k]
prec_root = sum(w in aset for w in topk_root) / k
print(f"  precision@{k} in the root-form pool: {100*prec_root:.1f}% (chance = {100*k/(len(others_root)+k):.1f}%)")
out["precision_at_k_root"] = round(prec_root, 4)
out["chance_root"] = round(k / (len(others_root) + k), 4)
# Same, using lemma-aware frequency for everything
lz = {w: lemma_zipf(w) for w in answers + others}
out["lemma_test_all"] = compare("lemma-aware, answers vs all non-answers", [lz[w] for w in answers], [lz[w] for w in others])
out["lemma_test_root"] = compare("lemma-aware, answers vs root non-answers", [lz[w] for w in answers], [lz[w] for w in others_root])

print("\n== Step 6: NYT-added answers vs original answers")
out["added_vs_orig"] = compare("added vs original answers", [z[w] for w in added], [z[w] for w in answers])
print("  added answers by frequency (rarest first):", ", ".join(f"{w.upper()} {z[w]:.1f}" for w in sorted(added, key=lambda w: z[w])[:12]))

# Rarest and commonest answers, and common non-answers (what the filter rejected)
print("\n  rarest answers:", ", ".join(f"{w.upper()} {z[w]:.1f}" for w in sorted(answers, key=lambda w: z[w])[:12]))
print("  commonest root-form non-answers:", ", ".join(f"{w.upper()} {z[w]:.1f}" for w in sorted(others_root, key=lambda w: -z[w])[:20]))
out["commonest_root_nonanswers"] = [w for w in sorted(others_root, key=lambda w: -z[w])[:20]]


print("\n== Extra control: only non-answers that wordfreq has actually seen (zipf > 0), root forms")
seen_root = [w for w in others_root if z[w] > 0]
out["seen_root"] = stats("seen root-form non-answers", [z[w] for w in seen_root])
out["seen_root_test"] = compare("answers vs seen root non-answers", [z[w] for w in answers], [z[w] for w in seen_root])
pool = sorted(seen_root + answers, key=lambda w: -z[w])[:k]
out["precision_at_k_seen_root"] = round(sum(w in aset for w in pool) / k, 4)
print(f"  precision@{k} in that pool: {100*out['precision_at_k_seen_root']:.1f}% (chance = {100*k/(len(seen_root)+k):.1f}%)")
out["chance_seen_root"] = round(k / (len(seen_root) + k), 4)

# Histogram
bins = np.arange(0, 8.01, 0.25)
fig, ax = plt.subplots(figsize=(8, 4.5))
ax.hist([z[w] for w in others], bins=bins, alpha=0.6, density=True, label=f"non-answer guesses (n={len(others)})")
ax.hist([z[w] for w in answers], bins=bins, alpha=0.6, density=True, label=f"original answers (n={len(answers)})")
ax.hist([z[w] for w in added], bins=bins, alpha=0.8, density=True, histtype="step", linewidth=2, label="NYT-added answers (n=50)")
ax.set_xlabel("Zipf frequency (log10 occurrences per billion words)")
ax.set_ylabel("density")
ax.set_title("Word frequency: Wordle answers vs other valid guesses")
ax.legend()
fig.tight_layout()
fig.savefig("analysis/frequency_hist.png", dpi=130)

json.dump(out, open("analysis/frequency_partA.json", "w"), indent=1)
