"""Passes 1-5: are Wordle answers root forms only?

Compares inflected-form rates in the answer list vs. allowed-but-not-answer guesses.
A word is 'inflected' if lemminflect gives a lemma different from the word for some
part of speech (plural noun, 3rd-person/past/-ing verb, comparative/superlative).
Heuristic, so every exception list is written out for review.
"""
import json, sys
from collections import defaultdict
from lemminflect import getAllLemmas

D = "data/"
answers = [w.strip() for w in open(D + "answers.txt") if w.strip()]
allowed = [w.strip() for w in open(D + "allowed.txt") if w.strip()]
aset = set(answers)
others = [w for w in allowed if w not in aset]

def lemmas(w):
    out = set()
    for pos, ls in getAllLemmas(w).items():
        for l in ls:
            if l != w:
                out.add((pos, l))
    return out

def kind(w):
    """Coarse suffix category for a word flagged inflected."""
    if w.endswith("ed"): return "ED"
    if w.endswith("ing"): return "ING"
    if w.endswith("s"): return "S/ES"
    if w.endswith("est"): return "EST"
    if w.endswith("er"): return "ER"
    return "irregular/other"

def analyze(words):
    flagged = {}
    for w in words:
        ls = lemmas(w)
        if ls:
            flagged[w] = sorted(ls)
    return flagged

fa, fo = analyze(answers), analyze(others)

def summarize(name, words, flagged):
    n = len(words)
    by = defaultdict(list)
    for w in flagged: by[kind(w)].append(w)
    print(f"\n== {name}: {n} words, {len(flagged)} flagged inflected ({100*len(flagged)/n:.1f}%)")
    for k in ["S/ES","ED","ING","ER","EST","irregular/other"]:
        print(f"   {k:16} {len(by[k]):5}  ({100*len(by[k])/n:.1f}%)")
    return by

ba = summarize("answers", answers, fa)
bo = summarize("allowed-not-answer", others, fo)

# Raw suffix counts (no lemmatizer): the crude version of passes 1-2
def raw(words, suf): return sum(w.endswith(suf) for w in words)
print("\nRaw suffix share (answers vs others):")
for suf in ["s","es","ed","ing","er","est"]:
    a, o = raw(answers, suf), raw(others, suf)
    print(f"   ends -{suf:3} {a:4} ({100*a/len(answers):4.1f}%)   {o:5} ({100*o/len(others):4.1f}%)")

# Irregular-plural shapes (pass 3)
shapes = {"EN": lambda w: w.endswith("en"), "I": lambda w: w.endswith("i"),
          "AE": lambda w: w.endswith("ae"), "oddballs": lambda w: w in {"geese","teeth","mice","feet","lice","women","men","oxen","dice","cacti","fungi","nuclei","radii","loci"}}
print("\nIrregular-plural shapes in answers (pass 3):")
for k, f in shapes.items():
    print("  ", k, [w for w in answers if f(w)])

json.dump({"answers": fa, "others_sample": dict(list(fo.items())[:0])}, open("analysis/answers_flagged.json", "w"), indent=1)
with open("analysis/answers_flagged.txt", "w") as f:
    for k, ws in ba.items():
        f.write(f"## {k} ({len(ws)})\n" + " ".join(sorted(ws)) + "\n\n")
with open("analysis/others_flagged_counts.txt", "w") as f:
    for k, ws in bo.items():
        f.write(f"{k}: {len(ws)}\n")
