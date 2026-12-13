"""Greedy entropy vs a search tree that minimises average guesses, on small random answer sets (tractable).
Search = exact minimum over the K most informative guesses at every node (plus the remaining candidates)."""
import numpy as np, sys, time, functools
sys.argv=['x','none']
exec(open('optimal_cards.py').read().split("if __name__=='__main__':")[0])
rng=np.random.default_rng(int(os.environ.get('SEED','1')))
NA=int(os.environ.get('N','200')); K=int(os.environ.get('K','25'))
sample=np.sort(rng.choice(len(A),NA,replace=False))
Ps=P[:,sample]                     # guesses x sample answers
ansg=ans_g[sample]
def scores(c):
    sub=Ps[:,c].astype(np.int64)
    m=np.bincount((np.arange(NG)[:,None]*243+sub).ravel(),minlength=NG*243).reshape(NG,243)
    return (m.astype(np.float64)**2).sum(1)       # expected bucket size x n (lower = better split)
def greedy_pick(c):
    if len(c)<=2: return ansg[c[0]]
    sub=Ps[:,c].astype(np.int64)
    m=np.bincount((np.arange(NG)[:,None]*243+sub).ravel(),minlength=NG*243).reshape(NG,243).astype(float)/len(c)
    H=-(np.where(m>0,m*np.log2(np.where(m>0,m,1)),0)).sum(1)
    isc=np.zeros(NG,bool); isc[ansg[c]]=True
    return int(np.argmax(H+1e-9*isc))
def run_tree(pick,first=None):
    tot=0; worst=0
    def rec(c,depth,g):
        nonlocal tot,worst
        pats=Ps[g,c]
        for p in np.unique(pats):
            cc=c[pats==p]
            if ansg[cc[0]]==g and len(cc)==1 and p==242: tot_add(depth); continue
            rec(cc,depth+1,pick(cc))
    def tot_add(d):
        nonlocal tot,worst
        tot+=d; worst=max(worst,d)
    rec(np.arange(NA),1,first if first is not None else pick(np.arange(NA)))
    return tot/NA,worst
@functools.lru_cache(maxsize=None)
def cost(key):
    """minimum total guesses to solve every answer in this candidate set (guesses restricted to top-K + candidates)"""
    c=np.array(key); n=len(c)
    if n==1: return 1,ansg[c[0]]
    if n==2: return 3,ansg[c[0]]
    s=scores(c)
    cand=list(dict.fromkeys(list(np.argsort(s)[:K])+list(ansg[c])))
    cand.sort(key=lambda g:s[g])
    best=(10**9,None)
    for g in cand:
        pats=Ps[g,c]; u,inv=np.unique(pats,return_inverse=True)
        if len(u)==1 and u[0]!=242: continue
        parts=[c[inv==i] for i in range(len(u))]
        lb=n+sum(0 if (u[i]==242) else (2*len(p)-1) for i,p in enumerate(parts))
        if lb>=best[0]: continue
        tot=n
        for i,p in enumerate(parts):
            if u[i]==242: continue
            tot+=cost(tuple(p))[0]
            if tot>=best[0]: break
        if tot<best[0]: best=(tot,g)
    return best
def search_pick(c): return cost(tuple(c))[1]
t=time.time()
g_avg,g_w=run_tree(greedy_pick)
s_tot,s_first=cost(tuple(range(NA)))
s_avg,s_w=run_tree(search_pick)
sl=gidx['slate']
gs_avg,gs_w=run_tree(greedy_pick,first=sl)
def cost_from(g):
    c=np.arange(NA); pats=Ps[g,c]; tot=NA
    for p in np.unique(pats):
        if p==242: continue
        tot+=cost(tuple(c[pats==p]))[0]
    return tot/NA
ss_avg=cost_from(sl)
print(f'seed {os.environ.get("SEED","1")} N={NA} K={K}: greedy {g_avg:.3f} (worst {g_w}, opener {G[greedy_pick(np.arange(NA))].upper()}) | '
      f'search {s_avg:.3f} (worst {s_w}, opener {G[s_first].upper()}) | SLATE first: greedy {gs_avg:.3f} search {ss_avg:.3f} | {time.time()-t:.0f}s',flush=True)
