"""SLATE deck that minimises expected guesses: at every decision, try the most promising guesses (best splitters
plus the likeliest answers), score each by 1 + sum over its colour results of P(result) x expected guesses when
playing on greedily from there, and keep the cheapest. Branches that could run past LIMIT are then made safe."""
import os, functools
exec(open('slate_robust.py').read().split('_gw={}')[0])
K=int(os.environ.get('K','12'))
_gcost={}
def gcost(c):
    """expected further guesses (including the next) to solve c playing greedily"""
    k=c.tobytes()
    if k in _gcost: return _gcost[k]
    p=pr[c]/pr[c].sum()
    if len(c)==1: v=1.0
    else:
        g=_greedy(c,pr[c]); pats=P[g,c]; v=1.0
        for pt in np.unique(pats):
            if pt==242: continue
            m=pats==pt; v+=p[m].sum()*gcost(c[m])
    _gcost[k]=v; return v
_look={}
def look(c):
    k=c.tobytes()
    if k in _look: return _look[k]
    p=pr[c]/pr[c].sum()
    if len(c)==1 or p.max()>=0.5: r=int(u2g[c[np.argmax(p)]])
    else:
        sub=P[:,c].astype(np.int64)
        m=np.bincount((np.arange(NG)[:,None]*243+sub).ravel(),weights=np.tile(p,NG),minlength=NG*243).reshape(NG,243)
        H=-(np.where(m>0,m*np.log2(np.where(m>0,m,1)),0)).sum(1)
        win=np.zeros(NG); win[u2g[c]]=p
        dup=_dupG & (win<0.01)
        score=np.where(dup,-1e9,H+win*1.0)
        cands=list(np.argsort(-score)[:K])+[int(u2g[c[j]]) for j in np.argsort(-p)[:5]]
        best_g=None; best_v=1e9
        for g in dict.fromkeys(cands):
            pats=P[g,c]; v=1.0
            if len(np.unique(pats))==1 and U[c[0]]!=G[g]: continue
            for pt in np.unique(pats):
                if pt==242: continue
                mm=pats==pt; v+=p[mm].sum()*gcost(c[mm])
                if v>=best_v: break
            if v<best_v: best_v,best_g=v,g
        r=int(best_g)
    _look[k]=r; return r
_lw={}
def lworst(c,depth):
    k=(c.tobytes(),depth)
    if k in _lw: return _lw[k]
    g=look(c); pats=P[g,c]; w=0
    for pt in np.unique(pats):
        sub=c[pats==pt]
        if pt==242: w=max(w,depth+1); continue
        w=max(w,99 if depth+1>=12 else lworst(sub,depth+1))
    _lw[k]=w; return w
FIXES=[]
def choose(c,depth):
    g=look(c)
    if lworst(c,depth)<=LIMIT: return g
    r=robust(tuple(c),LIMIT-depth)
    if r is None: FIXES.append(('IMPOSSIBLE',depth,len(c))); return g
    FIXES.append((G[g],G[r],depth,len(c))); return r
src=open('slate_deck.py').read().split('cards=[]',1)[1]
src='cards=[]'+src.replace("g=o if not path else best(c,wt)","g=o if not path else choose(c,depth)")
src=src.replace("os.environ.get('OUT','slate_deck')","os.environ.get('OUT','slate_deck_look')")
exec(src)
print('safety swaps',len(FIXES),[f for f in FIXES if f[0]=='IMPOSSIBLE'][:3])
