"""Make the SLATE deck never need more than LIMIT guesses: keep the greedy (entropy) choice wherever its branch
already finishes in time; where it doesn't, search for a guess whose every branch can still be finished in time."""
import os, functools
LIMIT=int(os.environ.get('LIMIT','6'))
exec(open('slate_deck.py').read().split('cards=[]')[0])
NODES=[0]
_dupG=np.array([len(set(w))<5 for w in G])
def maxbucket_all(c):
    sub=P[:,c].astype(np.int64)
    m=np.bincount((np.arange(NG)[:,None]*243+sub).ravel(),minlength=NG*243).reshape(NG,243)
    return m.max(1),m
@functools.lru_cache(maxsize=None)
def robust(key,r):
    """a guess that solves every word in key within r guesses (counting this one), or None"""
    NODES[0]+=1
    c=np.array(key); n=len(c)
    if n==1: return int(u2g[c[0]])
    if r<=1: return None
    mb,m=maxbucket_all(c)
    isc=np.zeros(NG,bool); isc[u2g[c]]=True
    _pp=pr[c]/pr[c].sum(); likely=np.zeros(NG,bool); likely[u2g[c][_pp>=0.01]]=True
    if r==2:   # every bucket must be a single word (a guess that is itself a candidate may also win)
        ok=np.where((mb<=1) & (~_dupG | likely if os.environ.get('NODUP') else True))[0]
        if len(ok): return int(ok[np.argmax(isc[ok])])
        return None
    wt=pr[c]; p=wt/wt.sum()
    mm=np.bincount((np.arange(NG)[:,None]*243+P[:,c].astype(np.int64)).ravel(),weights=np.tile(p,NG),minlength=NG*243).reshape(NG,243)
    H=-(np.where(mm>0,mm*np.log2(np.where(mm>0,mm,1)),0)).sum(1)
    if os.environ.get('NODUP'): H=np.where(_dupG & ~likely, -1e9, H)
    order=list(np.argsort(-H))[:40]
    for g in order:
        if mb[g]>=n: continue
        pats=P[g,c]; good=True
        for pt in sorted(np.unique(pats),key=lambda q:-(pats==q).sum()):
            if pt==242: continue
            if robust(tuple(c[pats==pt]),r-1) is None: good=False; break
        if good: return int(g)
    return None
def greedy_worst(c,depth):
    """worst total guesses if we play greedily from here (depth guesses already made)"""
    g=best(c,pr[c]); pats=P[g,c]; w=0
    for pt in np.unique(pats):
        sub=c[pats==pt]
        if pt==242: w=max(w,depth+1); continue
        if depth+1>=12: return 99
        w=max(w,greedy_worst(sub,depth+1))
    return w
_greedy=best
def best(c,wt,_depth=[None]):
    return _greedy(c,wt)
_gw={}
def gworst(c,depth):
    k=(c.tobytes(),depth)
    if k not in _gw: _gw[k]=greedy_worst(c,depth)
    return _gw[k]
FIXES=[]
def choose(c,depth):
    g=_greedy(c,pr[c])
    if gworst(c,depth)<=LIMIT: return g
    r=robust(tuple(c),LIMIT-depth)
    if r is None:
        FIXES.append(('IMPOSSIBLE',depth,len(c))); return g
    FIXES.append((G[g],G[r],depth,len(c))); return r
src=open('slate_deck.py').read().split('cards=[]',1)[1]
src='cards=[]'+src.replace("g=o if not path else best(c,wt)","g=o if not path else choose(c,depth)")
src=src.replace("os.environ.get('OUT','slate_deck')","os.environ.get('OUT','slate_deck_robust')")
exec(src)
print('changed guesses (greedy -> safe, depth, words):',FIXES[:30],'... total',len(FIXES),'| search nodes',NODES[0])
