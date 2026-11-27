"""Pass 6: NYT-added answers (not in Wardle's original list) vs the repo's word lists, with dates where known.

Source for the word list: logicloftgames.com 'Capon? Where Wordle's Rarest Answers Really Come From'
(updated 2026-09-24; diffs against Wardle's original 2,315 list). Dates for the first 25: wordletools
'Added solutions' table (game number = days since 2021-06-19).
"""
from lemminflect import getAllLemmas
import datetime as dt

answers = {w.strip() for w in open("data/answers.txt") if w.strip()}
allowed = {w.strip() for w in open("data/allowed.txt") if w.strip()}

dated = """GUANO 2023-03-27 646
SNAFU 2023-04-09 659
BALSA 2023-06-09 720
KAZOO 2023-06-19 730
LASER 2024-04-22 1038
PIOUS 2024-05-08 1054
BEAUT 2024-09-17 1186
MOMMY 2024-10-09 1208
PRIMP 2024-11-13 1243
UVULA 2024-11-14 1244
ATLAS 2025-01-07 1298
SQUID 2025-01-20 1311
INDIE 2025-02-18 1340
SPATE 2025-04-21 1402
SUEDE 2025-05-24 1435
GRIFT 2025-05-25 1436
TAUPE 2025-06-20 1462
ATRIA 2025-07-06 1478
NERVY 2025-07-16 1488
LORIS 2025-07-18 1490
TIZZY 2025-07-21 1493
GOFER 2025-07-25 1497
KEFIR 2025-08-13 1516
KNELL 2025-08-14 1517
MATTE 2025-08-16 1519"""
rows = [l.split() for l in dated.splitlines()]
undated = {
 "2025": "GIZMO TINGE COLIC MUGGY",
 "2026": "SITAR OOMPH MOOCH SHRED HYDRA GUNKY OASIS CAROM CUBIT TOADY DIVOT EMOJI MAVEN PSHAW SHILL ALOHA CLUNK GEODE ASPIC RUNNY CAPON",
}
for y, ws in undated.items():
    for w in ws.split(): rows.append([w, y, ""])

def infl(w):
    return any(l != w for ls in getAllLemmas(w).values() for l in ls)

print(f"{'word':6} {'date':10} {'#':>5}  in_answers in_allowed inflected?")
n_all = n_ans = n_inf = 0
for w, d, n in rows:
    lw = w.lower()
    ia, il = lw in answers, lw in allowed
    inf = infl(lw)
    n_all += il; n_ans += ia; n_inf += inf
    print(f"{w:6} {d:10} {n:>5}  {str(ia):10} {str(il):10} {inf}")
print(f"\n{len(rows)} added answers: {n_ans} in 3b1b answers, {n_all} in allowed guesses (i.e. valid guess before promotion), {len(rows)-n_all} not in guess list at all, {n_inf} flagged inflected")

# Timeline: first out-of-list answer vs. editor era
nyt_bought = dt.date(2022, 2, 1)
first = dt.date(2023, 3, 27)
print(f"\nFirst added answer GUANO: {first} = {(first - dt.date(2021,6,19)).days} days after launch (game #646), {(first-nyt_bought).days} days after NYT purchase (~2022-02-01)")
# Gaps: added words per 6 months
from collections import Counter
c = Counter()
for w, d, n in rows:
    if n: c[d[:4] + ("H1" if int(d[5:7]) <= 6 else "H2")] += 1
print("dated additions by half-year:", dict(sorted(c.items())))
# the two oddities from the cfreshman gist: played but not in the alphabetised original list
for w in ["mulch", "pluck", "toady"]:
    print(w, "in answers:", w in answers, "in allowed:", w in allowed)
