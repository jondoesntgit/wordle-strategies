"""Part 1: letter frequency over three word sets (allowed guesses, original answers, 5,000-word vocabulary).
Document frequency = number of words containing the letter at least once."""
from collections import Counter
read = lambda p: [w.strip() for w in open(p) if w.strip()]
allowed = read("data/allowed.txt"); answers = read("data/answers.txt")
zipf = {l.split()[0]: float(l.split()[1]) for l in open("data/zipf.txt")}
order = sorted(range(len(allowed)), key=lambda i: (-zipf[allowed[i]], i))
vocab = [allowed[i] for i in order[:5000]]
open("data/vocab5000.txt", "w").write("\n".join(vocab) + "\n")
print("vocab cutoff Zipf:", zipf[vocab[-1]], " answers outside vocab:", sum(w not in set(vocab) for w in answers))

V = set("aeiou")
sets = {"allowed (12,953)": allowed, "answers (2,309)": answers, "vocab (5,000 most common)": vocab}
out = ["# Letter rankings (document frequency: share of words containing the letter)\n",
       "Vowels are A E I O U. Y is listed with the consonants (it is a consonant in most five-letter words).\n"]
for name, ws in sets.items():
    df = Counter(c for w in ws for c in set(w))
    n = len(ws)
    cons = sorted((l for l in "abcdefghijklmnopqrstuvwxyz" if l not in V), key=lambda l: -df[l])
    vows = sorted(V, key=lambda l: -df[l])
    out.append(f"\n## {name}\n")
    out.append("Consonants, most to least common: " + ", ".join(f"{l.upper()} {100*df[l]/n:.0f}%" for l in cons) + "\n")
    out.append("\nVowels: " + ", ".join(f"{l.upper()} {100*df[l]/n:.0f}%" for l in vows) + "\n")
    # positional (consonants)
    out.append("\nMost common consonants by position (share of words with that letter there):\n")
    out.append("| Position | Top 8 consonants |\n|---|---|\n")
    for p in range(5):
        pc = Counter(w[p] for w in ws if w[p] not in V)
        out.append(f"| {p+1} | " + ", ".join(f"{l.upper()} {100*c/n:.1f}%" for l, c in pc.most_common(8)) + " |\n")
open("analysis/LETTERS.md", "w").write("".join(out))
print("".join(out)[:3500])
