"""Variant: refit the prior each test day from everything known so far, with the fresh-word split
(answer list vs off-list) estimated from the trailing 60 days. Opener stays SOARE (tuned on training)."""
import sys
exec(open('holdout.py').read().split("if __name__=='__main__':")[0])
def fit_roll(day,window=60):
    f=fit(day)
    recent=[hist[n] for n in range(day-window,day)]
    seen=set(hist[:day-window])
    fresh=[w for i,w in enumerate(recent) if w not in seen and w not in recent[:i]]
    f['p_list']=sum(w in inlist for w in fresh)/window
    f['p_off']=(sum(w not in inlist for w in fresh)+0.5)/window
    return f
o=gidx['soare']
res=[]
for d in range(TEST0,TEST1+1):
    res.append(play(o,hist[d],prior(d,fit_roll(d),'recency')))
res=np.array(res); u,r=np.load('/tmp/holdout_results.npy')
print('rolling recency (SOARE) holdout avg %.3f fails %d'%(res.mean(),(res>6).sum()))
dd=u-res; print('vs uniform: mean gain %.3f +/- %.3f (95%%)'%(dd.mean(),1.96*dd.std(ddof=1)/np.sqrt(len(dd))))
inl=np.array([hist[x] in inlist for x in range(TEST0,TEST1+1)]); rep=np.array([hist[x] in hist[:x] for x in range(TEST0,TEST1+1)])
for name,m in [('fresh list words',inl&~rep),('repeats',rep),('off-list words',~inl&~rep)]:
    print(f'  {name}: n={m.sum()} uniform {u[m].mean():.2f} fixed-recency {r[m].mean():.2f} rolling {res[m].mean():.2f}')
