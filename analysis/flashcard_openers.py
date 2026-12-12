"""Which first word is best to learn with per-pattern flash cards (second guess for each colour pattern)?
For each opener: build the best common-word second guess per pattern, then simulate the adopted score rule when the
k most common patterns are memorised (others use a fixed partner word). Writes curve to flashcard_openers_results.txt."""
import os, sys, collections, numpy as np
A0=[x.strip() for x in open('../data/answers.txt') if x.strip()]
V=[x.strip() for x in open('../data/vocab5000.txt') if x.strip()]
df=collections.Counter(ch for w in A0 for ch in set(w))
follow=lambda t:max((w for w in V if len(set(w))==5),key=lambda w:sum(df[c] for c in set(w)-t))
openers=sys.argv[1].split(',')
partner={'cline':'roast','slate':'crony','roast':'cline'}
for o in openers: partner.setdefault(o,follow(set(o)))
src=open('rule_sim.py').read().split('for mode in sys.argv[1:]:')[0]
os.environ['FIXED']=','.join(openers+[partner[o] for o in openers])
g={'__file__':os.path.abspath('rule_sim.py')}; exec(src,g)
P,pidx,idx,known,pick,pool=g['P'],g['pidx'],g['idx'],g['known'],g['pick'],g['pool']
vc=np.where(g['inV'])[0]; A=g['A']; Ai=np.array([idx[a] for a in A])
Vi=np.array([pidx[w] for w in V if w in pidx])
fol={}
def seq_for(o,s):
    if (o,s) not in fol:
        t=set(o+s); w3=follow(t); fol[(o,s)]=[w3,follow(t|set(w3))]
    return fol[(o,s)]
def table_for(o):
    s=pidx[o]; pa=collections.Counter(P[s,Ai]); tab={}
    for p,cnt in pa.most_common():
        c=vc[P[s,vc]==p]
        if len(c)==0: continue
        if len(c)<=2: tab[p]=words_c(c); continue
        sub=P[Vi][:,c]; ss=(sub[:,:,None]==sub[:,None,:]).sum((1,2))
        iscand=np.isin(Vi,c); j=np.lexsort((~iscand,ss))[0]; tab[p]=pool[Vi[j]]
    return tab,pa
words_c=lambda c:g['words'][c[0]]
def play(o,truth,table,k_order):
    t=idx[truth]; cand=vc; hist=[]; seq=[o]
    for turn in range(1,12):
        sw=False
        if hist:
            G_,Y_=known(hist,truth); sw=(2*G_+Y_>=4) and not (len(hist)==1 and G_==2 and Y_==0)
        if len(hist)==1 and len(seq)==1:
            p0=hist[0][1]; sec=table[p0] if p0 in k_order else partner[o]
            seq=seq+[sec]+seq_for(o,sec); force=p0 in k_order
        else: force=False
        k=len(hist)
        if not force and (k>=len(seq) or sw or len(cand)<=1):
            if len(cand)==0: return turn+1
            gi=pick(list(cand)); w=pool[gi]
        else:
            w=seq[k]; gi=pidx.get(w)
            if gi is None: gi=pidx[w]
        if w==truth: return turn
        p=P[gi,t]; hist.append((w,p)); cand=cand[P[gi,cand]==p]
    return 99
import pickle
out={}
for o in openers:
    tab,pa=table_for(o); order=[p for p,_ in pa.most_common() if p in tab]
    row=[]
    for k in [0,10,20,40,len(order)]:
        ks=set(order[:k]); r=[play(o,a,tab,ks) for a in A]
        row.append((k,float(np.mean(r)),sum(x>6 for x in r)))
    cover=[sum(pa[p] for p in order[:k])/len(A) for k in (10,20,40)]
    out[o]=(tab,pa,order,row,partner[o])
    print(o.upper(),'partner',partner[o].upper(),'patterns',len(order),
          ' '.join('k=%d %.4f(%d)'%r for r in row),'| top10/20/40 cover %.0f%%/%.0f%%/%.0f%%'%tuple(100*c for c in cover),flush=True)
pickle.dump({o:(v[0],dict(v[1]),v[2],v[3],v[4]) for o,v in out.items()},open('/tmp/flash_%s.pkl'%openers[0],'wb'))
