"""Hold out the last 100 Wordle answers (#1902-#2001); fit recency-weighted answer probabilities on #0-#1901;
compare a uniform-prior solver against a recency-prior solver, each with its own tuned opener."""
import numpy as np, os, collections, sys, time
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','data')+'/'
rd=lambda f:[x.strip().lower() for x in open(D+f) if x.strip()]
LIST=rd('answers_all.txt'); G=rd('allowed.txt')
hist=[l.split('\t')[1] for l in open(D+'history.tsv').read().split('\n')[1:] if l]
Z={}
for l in open(D+'zipf.txt'):
    s=l.split()
    if len(s)>=2: Z[s[0]]=float(s[1])
for w in LIST+hist:
    if w not in G: G.append(w)
gidx={w:i for i,w in enumerate(G)}; NG=len(G)
TEST0=1902; TEST1=2001
# candidate universe: answer list + off-list allowed words with some frequency (pool NYT has been drawing from)
inlist=set(LIST)
offpool=[w for w in G if w not in inlist and Z.get(w,0)>=1.5]
U=list(dict.fromkeys(LIST+offpool+hist)); uidx={w:i for i,w in enumerate(U)}; NU=len(U)
cache=D+'../analysis/.pat_allowed_x_universe.npy'
if os.path.exists(cache) and np.load(cache,mmap_mode='r').shape==(NG,NU): P=np.load(cache)
else:
    W=np.array([[ord(c)-97 for c in w] for w in U],dtype=np.int8); n=NU
    P=np.zeros((NG,n),np.uint8)
    for gi,gw in enumerate(G):
        g=np.array([ord(c)-97 for c in gw],dtype=np.int8); green=W==g
        cnt=np.zeros((n,26),np.int8)
        for i in range(5):
            m=~green[:,i]; np.add.at(cnt,(np.where(m)[0],W[m,i]),1)
        res=np.zeros(n,np.int32)
        for i in range(5):
            col=np.where(green[:,i],2,0); ok=(~green[:,i])&(cnt[:,g[i]]>0)
            col=np.where(ok,1,col); cnt[ok,g[i]]-=1; res+=col*3**i
        P[gi]=res
    np.save(cache,P)
u2g=np.array([gidx[w] for w in U])
print('universe',NU,'(list',len(LIST),'+ off-list',NU-len(LIST),')',flush=True)

# ---------- fit the prior on training data (#0-#1901) ----------
GAPBINS=[0,365,1000,1500,10**6]
def state(day):
    """last-use day per word from history before `day`"""
    last={}
    for n in range(day):
        last[hist[n]]=n
    return last
def fit(train_end):
    # repeat rate by gap bin: repeats / word-days exposed, over the repeat era (from #1689)
    last={}; exp=np.zeros(len(GAPBINS)-1); rep=np.zeros(len(GAPBINS)-1)
    fresh_list=fresh_off=0; days=0
    for n in range(train_end):
        w=hist[n]
        if n>=1689:
            days+=1
            gaps=np.array([n-d for d in last.values()])
            exp+=np.histogram(gaps,GAPBINS)[0]
            if w in last: rep[np.searchsorted(GAPBINS,n-last[w],side='right')-1]+=1
            elif w in inlist: fresh_list+=1
            else: fresh_off+=1
        last[w]=n
    return dict(rate=(rep+0.5)/(exp+1), p_list=fresh_list/days, p_off=(fresh_off+0.5)/days, rep=rep, exp=exp, days=days)
def prior(day,fitp,kind):
    w=np.zeros(NU)
    if kind=='uniform':
        w[:len(LIST)]=1.0; w[len(LIST):]=1e-6
        return w/w.sum()
    last=state(day)
    unused_list=[i for i in range(len(LIST)) if U[i] not in last]
    off_unused=[i for i in range(len(LIST),NU) if U[i] not in last]
    w[unused_list]=fitp['p_list']/len(unused_list)
    zw=np.array([10**Z.get(U[i],0) for i in off_unused]); w[off_unused]=fitp['p_off']*zw/zw.sum()
    for word,d in last.items():
        b=np.searchsorted(GAPBINS,day-d,side='right')-1
        w[uidx[word]]=fitp['rate'][b]
    w=np.maximum(w,1e-9)
    return w/w.sum()
# ---------- solver: weighted entropy, guess the top candidate if it holds >= half the mass ----------
def best(c,wt):
    p=wt/wt.sum()
    if len(c)==1 or p.max()>=0.5: return u2g[c[np.argmax(p)]]
    sub=P[:,c].astype(np.int64)
    m=np.bincount((np.arange(NG)[:,None]*243+sub).ravel(),weights=np.tile(p,NG),minlength=NG*243).reshape(NG,243)
    H=-(np.where(m>0,m*np.log2(np.where(m>0,m,1)),0)).sum(1)
    win=np.zeros(NG); win[u2g[c]]=p
    return int(np.argmax(H+win*0.5))   # small credit for the chance of winning outright
def play(opener,truth,pr):
    t=uidx[truth]; c=np.arange(NU); wt=pr.copy(); g=opener
    for turn in range(1,20):
        if G[g]==truth: return turn
        pat=P[g,t]; keep=P[g,c]==pat; c=c[keep]; wt=wt[keep]
        g=best(c,wt)
    return 99
def opener_for(pr,top=40):
    sub=P.astype(np.int64)
    H=np.zeros(NG)
    for gi in range(NG):
        m=np.bincount(sub[gi],weights=pr,minlength=243); m=m[m>0]; H[gi]=-(m*np.log2(m)).sum()
    return list(np.argsort(-H)[:top]),H

if __name__=='__main__':
    t0=time.time()
    fitp=fit(TEST0)
    TUNE=range(1802,1902)                      # last 100 training days, used to pick each opener
    out={}
    for kind in ['uniform','recency']:
        pr0=prior(TUNE[0],fitp,kind)
        cands,H=opener_for(pr0,top=8)
        pri={d:prior(d,fitp,kind) for d in list(TUNE)+list(range(TEST0,TEST1+1))}
        scores=[]
        for o in cands:
            r=[play(o,hist[d],pri[d]) for d in TUNE]
            scores.append((np.mean(r),G[o]))
        scores.sort(); best_o=gidx[scores[0][1]]
        test=[play(best_o,hist[d],pri[d]) for d in range(TEST0,TEST1+1)]
        out[kind]=(scores,test)
        print(kind,'openers on tuning days:',[(w.upper(),round(s,3)) for s,w in scores],flush=True)
        print(kind,'opener',G[best_o].upper(),'holdout avg %.3f fails %d dist'%(np.mean(test),sum(x>6 for x in test)),
              sorted(collections.Counter(test).items()),'(%.0fs)'%(time.time()-t0),flush=True)
    u=np.array(out['uniform'][1]); r=np.array(out['recency'][1]); d=u-r
    inlist=np.array([hist[x] in set(LIST) for x in range(TEST0,TEST1+1)])
    rep=np.array([hist[x] in hist[:x] for x in range(TEST0,TEST1+1)])
    print('paired difference uniform - recency: mean %.3f, 95%% CI +/- %.3f'%(d.mean(),1.96*d.std(ddof=1)/np.sqrt(len(d))))
    for name,m in [('fresh list words',inlist&~rep),('repeats',rep),('off-list words',~inlist&~rep)]:
        print(f'  {name}: n={m.sum()} uniform {u[m].mean():.2f} recency {r[m].mean():.2f}')
    np.save('/tmp/holdout_results.npy',np.vstack([u,r]))
