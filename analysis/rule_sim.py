import numpy as np, collections, sys
import os
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','data')+'/'
rd=lambda f:[x.strip().lower() for x in open(D+f) if x.strip()]
V=rd('vocab5000.txt'); A=rd('answers_all.txt'); G=rd('allowed.txt')
fixed=os.environ.get('FIXED','cline,roast,dumpy,fight').split(',')
pool=list(dict.fromkeys(V+fixed))
words=list(dict.fromkeys(V+A))           # possible truths/candidates universe
idx={w:i for i,w in enumerate(words)}
W=np.array([[ord(c)-97 for c in w] for w in words],dtype=np.int8)
def pats(g):
    g=[ord(c)-97 for c in g]; n=len(W)
    res=np.zeros(n,dtype=np.int32); green=np.zeros((n,5),bool)
    for i in range(5): green[:,i]=W[:,i]==g[i]
    # remaining letter counts in answer (non-green)
    cnt=np.zeros((n,26),np.int8)
    for i in range(5):
        np.add.at(cnt,(np.arange(n)[~green[:,i]],W[~green[:,i],i]),1)
    for i in range(5):
        col=np.where(green[:,i],2,0)
        ok=(~green[:,i])&(cnt[:,g[i]]>0)
        col=np.where(ok,1,col); cnt[ok,g[i]]-=1
        res+=col*3**i
    return res
P=np.stack([pats(g) for g in pool])      # pool x words
pidx={w:i for i,w in enumerate(pool)}
inV=np.array([w in set(V) for w in words])
cache={}
def pick(c):
    key=tuple(c)
    if key in cache: return cache[key]
    if len(c)<=2: r=pool.index(words[c[0]]) if words[c[0]] in pidx else None
    else: r=None
    if r is None:
        sub=P[:,c]
        ss=(sub[:,:,None]==sub[:,None,:]).sum((1,2))
        iscand=np.isin(np.arange(len(pool)),[pidx[words[i]] for i in c if words[i] in pidx])
        best=np.lexsort((~iscand, ss))[0]
        r=best
    cache[key]=r; return r
def known(hist,truth):
    gpos=set(); yl=set()
    for g,p in hist:
        q=p
        for i in range(5):
            d=q%3; q//=3
            if d==2: gpos.add(i)
        q=p
        for i in range(5):
            d=q%3;q//=3
            if d==1: yl.add(g[i])
    gl={truth[i] for i in gpos}
    return len(gpos), len(yl-gl)
def play(truth,mode):
    t=idx[truth]; cand=np.where(inV)[0]; hist=[]; step=0
    for turn in range(1,12):
        switch=False
        if hist:
            G_,Y_=known(hist,truth)
            if mode=='score': switch=(2*G_+Y_>=4 and G_>=1)
            elif mode=='count': switch=len(cand)<=10
            elif mode=='never': switch=False
            elif mode=='either': switch=(2*G_+Y_>=4 and G_>=1) or len(cand)<=10
            elif mode=='score4': switch=(2*G_+Y_>=4 and not (G_==2 and Y_==0))
            elif mode=='score2': switch=(2*G_+Y_>=2)
            elif mode=='score3g': switch=(2*G_+Y_>=3 and G_>=1)
            elif mode=='g1y2': switch=(G_>=1 and Y_>=2)
            elif mode=='g1gy3': switch=(G_>=1 and G_+Y_>=3)
            elif mode=='s4': switch=(2*G_+Y_>=4)
            elif mode=='s4x': switch=(2*G_+Y_>=4) and not (len(hist)==1 and G_==2 and Y_==0)
            elif mode=='s4x2': switch=(2*G_+Y_>=4) and not (len(hist)==1 and G_==2)
            elif mode=='score3': switch=(2*G_+Y_>=3)
        if step>=len(fixed) or switch or len(cand)<=1:
            if len(cand)==0: return turn+1  # fallback penalty: guess blind later (rare)
            gi=pick(list(cand)); g=pool[gi]
        else:
            g=fixed[step]; gi=pidx[g]; step+=1
        if g==truth: return turn
        p=P[gi,t]; hist.append((g,p))
        cand=cand[P[gi,cand]==p]
    return 99
for mode in sys.argv[1:]:
    r=[play(a,mode) for a in A]
    c=collections.Counter(r)
    print(mode,'avg %.4f'%np.mean(r),'fails',sum(x>6 for x in r),'dist',sorted(c.items()))
