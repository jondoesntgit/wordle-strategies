"""Full optimal-play flash-card deck for one opener (no fails): level-2 cards (second guess per first pattern)
and level-3/4 cards (next guess per pattern pair), ordered by how many games each card affects."""
import sys,collections,csv,numpy as np
o=sys.argv[1]; sys.argv=['x','none']
exec(open('optimal_cards.py').read().split("if __name__=='__main__':")[0])
E=lambda p:''.join('⬜🟨🟩'[(int(p)//3**i)%3] for i in range(5))
og=gidx[o]; cards=[]
Z={l.split()[0]:float(l.split()[1]) for l in open(D+'zipf.txt') if len(l.split())>=2}
res=np.array([play(og,t,lambda p:best(np.where(P[og]==p)[0])) for t in range(len(A))])
def node(c,path):
    """c: candidate answer indices still possible; path: list of (guess, pattern) so far."""
    if len(c)==0: return
    g=best(c) if path else og
    groups=collections.defaultdict(list)
    for t in c:
        if g!=ans_g[t]: groups[int(P[g,t])].append(t)
    traps=[]
    if len(path)==1:
        for p2,v in sorted(groups.items(),key=lambda kv:-len(kv[1])):
            ws=sorted(A[t] for t in v)
            fam=None
            for k in range(5):
                cnt=collections.Counter(w[:k]+w[k+1:] for w in ws); key,n=cnt.most_common(1)[0]
                if n>=4: fam=(key[:k]+'_'+key[k:]).upper(); break
            if len(v)>=8 or fam:
                nxt=G[best(np.array(v))].upper()
                label=f"{fam} rhymes" if fam else f"{len(v)} look-alikes"
                traps.append(f"{G[g].upper()} {E(p2)}: {label} ({' '.join(ws).upper()}) -> play {nxt}, don't guess one at a time")
    if path:
        sizes=[len(v) for v in groups.values()]
        per=[len(groups[int(P[g,t])]) if g!=ans_g[t] else 0 for t in c]
        front=f"{o.upper()} "+' '.join(f"{G[x].upper() if i else ''}{E(p)}".strip() for i,(x,p) in enumerate(path))
        cards.append(dict(level=len(path)+1,games=len(c),front=front,guess=G[g].upper(),
            guess_is_answer='yes' if g in set(ans_g[c]) else 'no',
            answers_left=len(c),answers=' '.join(sorted(A[t].upper() for t in c)) if len(c)<=30 else 'e.g. '+' '.join(sorted((A[t] for t in c),key=lambda w:-Z.get(w,0))[:6]).upper(),
            left_after_low=min(per),left_after_median=int(np.median(per)),left_after_high=max(per),
            worst_finish=int(res[c].max()),avg_finish='%.2f'%res[c].mean(),traps=' | '.join(traps)))
    for p,v in groups.items():
        v=np.array(v)
        if len(v)>=3 or (not path): node(v,path+[(g,p)]) if len(v)>=1 else None
node(np.arange(len(A)),[])
# level-2 cards for 1-2 answer patterns are trivial: keep them but mark
cards.sort(key=lambda r:(r['level'],-r['games']))
for i,r in enumerate(cards,1): r['rank']=i
keys=['rank','level','front','guess','guess_is_answer','games','answers_left','answers','left_after_low','left_after_median','left_after_high','avg_finish','worst_finish','traps']
with open(f'optimal_deck_{o}.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=keys); w.writeheader(); [w.writerow({k:r[k] for k in keys}) for r in cards]
with open(f'optimal_deck_{o}_anki.txt','w') as f:
    f.write('#separator:tab\n#html:true\n#tags column:3\n')
    for r in cards:
        back=(f"<b>{r['guess']}</b>{' (could be the answer)' if r['guess_is_answer']=='yes' else ''}<br>"
              f"{r['answers_left']} answers fit: {r['answers']}<br>"
              f"after {r['guess']}: low {r['left_after_low']} / median {r['left_after_median']} / high {r['left_after_high']} left<br>"
              f"these games finish in {r['avg_finish']} on average, worst {r['worst_finish']}")
        if r['traps']: back+='<br><b>Traps:</b> '+'<br>'.join(r['traps'].split(' | '))
        f.write(f"#{r['rank']} {r['front']}\t{back}\tlevel{r['level']}\n")
lv=collections.Counter(r['level'] for r in cards)
print(o.upper(),'cards by level',dict(lv),'avg %.4f fails %d worst %d'%(res.mean(),(res>6).sum(),res.max()))
for r in cards[:5]: print(r)
