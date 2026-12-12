"""Build flash cards for one opener: one card per colour pattern, most common first."""
import os, sys, collections, csv, numpy as np
o=sys.argv[1]; sys.argv=['x',o]
exec(open('flashcard_openers.py').read().split('import pickle')[0])
tab,pa=table_for(o); order=[p for p,_ in pa.most_common() if p in tab]
E=lambda p:''.join('⬜🟨🟩'[(p//3**i)%3] for i in range(5))
W=g['words']; Aset=set(A); Z={}
for l in open('../data/zipf.txt'):
    s=l.split()
    if len(s)>=2: Z[s[0]]=float(s[1])
ks=set(order); res={a:play(o,a,tab,ks) for a in A}
s0=pidx[o]; rows=[]
for rank,p in enumerate(order,1):
    sec=tab[p]; c=vc[P[s0,vc]==p]
    ans=[a for a in A if P[s0,idx[a]]==p]
    after=collections.defaultdict(list)
    for i in c: after[P[pidx[sec],i]].append(W[i])
    sizes=[len(after[P[pidx[sec],idx[a]]]) for a in ans if idx[a] in set(c)] or [0]
    traps=[]
    for grp in after.values():
        if len(grp)>=4:
            for k in range(5):
                rest=collections.Counter(w[:k]+w[k+1:] for w in grp)
                key,n=rest.most_common(1)[0]
                if n>=4:
                    fam=[w for w in grp if w[:k]+w[k+1:]==key]
                    traps.append('_'.join([key[:k],key[k:]]).upper()+': '+' '.join(sorted(fam,key=lambda w:-Z.get(w,0))[:8]))
                    break
    fails=[a.upper() for a in ans if res[a]>6]
    seq=seq_for(o,sec)
    top=sorted(c,key=lambda i:-Z.get(W[i],0))
    rows.append(dict(rank=rank,pattern=E(p),games=len(ans),share='%.1f%%'%(100*len(ans)/len(A)),
        second=sec.upper(),words_after_1=len(c),
        left_low=min(sizes),left_median=int(np.median(sizes)),left_high=max(sizes),
        then=' / '.join(w.upper() for w in seq),avg_guesses='%.2f'%np.mean([res[a] for a in ans]),
        common_examples=' '.join(W[i].upper() for i in top[:6]),traps=' | '.join(traps[:3]),fails=' '.join(fails)))
f=open(f'flashcards_{o}.csv','w',newline=''); w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows); f.close()
# Anki: front = pattern, back = details
with open(f'flashcards_{o}_anki.txt','w') as f:
    f.write('#separator:tab\n#html:true\n')
    for r in rows:
        back=(f"<b>{r['second']}</b><br>{r['words_after_1']} common words fit (e.g. {r['common_examples']})<br>"
              f"after {r['second']}: low {r['left_low']} / median {r['left_median']} / high {r['left_high']} left<br>"
              f"if still score &lt;4: {r['then']}<br>{r['share']} of games, avg {r['avg_guesses']} guesses")
        if r['traps']: back+=f"<br>Traps: {r['traps']}"
        if r['fails']: back+=f"<br>Failed in sim: {r['fails']}"
        f.write(f"#{r['rank']} {o.upper()} {r['pattern']}\t{back}\n")
print(len(rows),'cards; avg %.4f fails %d'%(np.mean(list(res.values())),sum(v>6 for v in res.values())))
for r in rows[:12]: print(r)
