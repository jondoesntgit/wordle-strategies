"""SLATE first: for each SLATE colour pattern pick the second guess (from the 5,000 common words) that leaves the
fewest common words on average, then simulate the adopted score rule with the top-k pattern rules memorised."""
import os, collections, numpy as np
A0=[x.strip() for x in open('../data/answers.txt') if x.strip()]
V=[x.strip() for x in open('../data/vocab5000.txt') if x.strip()]
df=collections.Counter(ch for w in A0 for ch in set(w))
follow=lambda t:max((w for w in V if len(set(w))==5),key=lambda w:sum(df[c] for c in set(w)-t))
os.environ['FIXED']='slate,crony,humid,group'
src=open('rule_sim.py').read().split('for mode in sys.argv[1:]:')[0]
g={'__file__':os.path.abspath('rule_sim.py')}; exec(src,g)
P,pidx,idx,known,pool,words,inV,pick=g['P'],g['pidx'],g['idx'],g['known'],g['pool'],g['words'],g['inV'],g['pick']
Vi=np.array([pidx[w] for w in V if w in pidx])
s=pidx['slate']; vc=np.where(inV)[0]
A=g['A']; Ai=np.array([idx[a] for a in A])
pa=collections.Counter(P[s,Ai])
best={}
for p,cnt in pa.items():
    c=vc[P[s,vc]==p]
    if len(c)<=2: continue
    sub=P[Vi][:,c]
    ss=(sub[:,:,None]==sub[:,None,:]).sum((1,2))/len(c)
    j=np.argmin(ss); cr=((P[pidx['crony'],c][:,None]==P[pidx['crony'],c][None,:]).sum())/len(c)
    best[p]=(pool[Vi[j]],ss[j],cr,len(c),cnt)
fol={}
def seq_for(second):
    if second not in fol:
        t=set('slate'+second); w3=follow(t); fol[second]=[w3,follow(t|set(w3))]
    return fol[second]
for w in {b[0] for b in best.values()}|{'crony'}:
    for x in [w]+seq_for(w): pass
need=sorted({x for w in list(best.values()) for x in [w[0]]+seq_for(w[0])}|set(seq_for('crony'))-set(pidx))
if need:  # rebuild pool with extra words
    os.environ['FIXED']=','.join(['slate','crony']+need+seq_for('crony'))
    g={'__file__':os.path.abspath('rule_sim.py')}; exec(src,g)
    P,pidx,idx,known,pick=g['P'],g['pidx'],g['idx'],g['known'],g['pick']
    vc=np.where(g['inV'])[0]
def play(truth,table):
    t=idx[truth]; cand=vc; hist=[]; seq=['slate']
    for turn in range(1,12):
        sw=False
        if hist:
            G_,Y_=known(hist,truth); sw=(2*G_+Y_>=4) and not (len(hist)==1 and G_==2 and Y_==0)
        if len(seq)==1 and hist:
            sec=table.get(hist[0][1],'crony'); seq=seq+[sec]+seq_for(sec)
        k=len(hist)
        if k>=len(seq) or sw or len(cand)<=1:
            if len(cand)==0: return turn+1
            gi=pick(list(cand)); w=g['pool'][gi]
        else:
            w=seq[k]; gi=pidx[w]
        if w==truth: return turn
        p=P[gi,t]; hist.append((w,p)); cand=cand[P[gi,cand]==p]
    return 99
def run(table):
    r=[play(a,table) for a in A]; return np.mean(r),sum(x>6 for x in r)
base=run({}); print('SLATE CRONY (follow-ups %s): avg %.4f fails %d'%(seq_for('crony'),*base))
# per-pattern gain from simulation
E=lambda p:''.join('⬜🟨🟩'[(p//3**i)%3] for i in range(5))
gains=[]
for p,(w,ssb,ssc,n,cnt) in best.items():
    if w=='crony': continue
    m,_=run({p:w}); gains.append((base[0]-m,p,w,n,cnt,ssc,ssb))
gains.sort(reverse=True)
print('\ntop single rules (gain in avg guesses over all games):')
for gn,p,w,n,cnt,ssc,ssb in gains[:15]:
    print(E(p),w.upper(),'gain %.4f'%gn,'games %d'%cnt,'words fit %d'%n,'left CRONY %.1f vs %.1f'%(ssc,ssb))
for k in [1,3,5,10,20,len(gains)]:
    tab={p:w for gn,p,w,*_ in gains[:k] if gn>0}
    print('top %d rules: avg %.4f fails %d'%(k,*run(tab)))
