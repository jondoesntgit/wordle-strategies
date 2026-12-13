"""Lemma-based off-list rule (NYT: no regular plurals or inflections; irregular forms allowed) fitted on training evidence only (the 50 earlier NYT additions + 3 off-list answers before #1902):
candidate = allowed word not on the list, not a plural (-S but not -SS), not past tense (-ED), Zipf >= 1.4;
weight by Zipf band as the training additions were spread. Re-run the holdout (daily refit) with that off-list prior."""
exec(open('holdout_rolling.py').read().split('o=gidx')[0])
ADD=set(rd('added.txt'))
train_off=list(ADD)+[w for w in hist[:TEST0] if w not in inlist]
from lemminflect import getAllLemmas
def infl(w):
    """True if w is only a regular inflection (plural, 3rd person -s, -ed, -ing) and never a base form."""
    L=getAllLemmas(w)
    if not L: return w.endswith('s') and not w.endswith('ss')
    if any(w in v for v in L.values()): return False
    return w.endswith('s') or w.endswith('ed') or w.endswith('ing')
def rule(w): return not infl(w) and Z.get(w,0)>=1.4
bands=[1.4,2.0,2.5,3.0,3.5,10]
offidx=[i for i in range(len(LIST),NU) if rule(U[i])]
tz=np.histogram([Z.get(w,0) for w in train_off if rule(w)],bands)[0]+0.5
pz=np.histogram([Z.get(U[i],0) for i in offidx],bands)[0]
band_w=tz/np.maximum(pz,1)                       # relative chance per word in each Zipf band
print('rule pool',len(offidx),'words; train additions covered',sum(rule(w) for w in train_off),'/',len(train_off))
test_off=[hist[d] for d in range(TEST0,TEST1+1) if hist[d] not in inlist and hist[d] not in hist[:d]]
print('test off-list covered by rule',sum(rule(w) for w in test_off),'/',len(test_off))
base_prior=prior
def prior2(day,fitp,kind):
    w=base_prior(day,fitp,kind)*0+0
    last=state(day)
    unused=[i for i in range(len(LIST)) if U[i] not in last]
    w[unused]=fitp['p_list']/len(unused)
    off=[i for i in offidx if U[i] not in last]
    ow=np.array([band_w[min(np.searchsorted(bands,Z.get(U[i],0),side='right')-1,len(band_w)-1)] for i in off])
    w[off]=fitp['p_off']*ow/ow.sum()
    for word,d in last.items():
        b=np.searchsorted(GAPBINS,day-d,side='right')-1; w[uidx[word]]=fitp['rate'][b]
    w=np.maximum(w,1e-9); return w/w.sum()
res={}
for op in ['slate','soare']:
    o=gidx[op]
    res[op]=np.array([play(o,hist[d],prior2(d,fit_roll(d),'recency')) for d in range(TEST0,TEST1+1)])
    print(op.upper(),'holdout avg %.3f fails %d'%(res[op].mean(),(res[op]>6).sum()),flush=True)
u,r=np.load('/tmp/holdout_results.npy')
inl=np.array([hist[x] in inlist for x in range(TEST0,TEST1+1)]); rep=np.array([hist[x] in hist[:x] for x in range(TEST0,TEST1+1)])
for op,x in res.items():
    dd=u-x; print(op.upper(),'vs uniform: gain %.3f +/- %.3f'%(dd.mean(),1.96*dd.std(ddof=1)/np.sqrt(len(dd))))
    for name,m in [('unused list words',inl&~rep),('repeats',rep),('off-list words',~inl&~rep)]:
        print(f'   {name}: n={m.sum()} uniform {u[m].mean():.2f} this {x[m].mean():.2f}')
