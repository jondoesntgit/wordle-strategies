"""Partial memory: after the cards, the player knows only the answers from the last N days (games they played),
and treats every older answer like an unused list word."""
exec(open('holdout_split.py').read().split('rows={}')[0])
def later_prior(day,N):
    fp=fit_roll(TEST0)
    w=prior2(day,fp,'recency').copy()
    pl=w[[i for i in range(len(LIST)) if U[i] not in set(hist[:day])]].max()   # weight of an unused list word
    known=set(hist[max(0,day-N):day])
    for n in range(day):
        wd=hist[n]
        if wd not in known and wd in inlist: w[uidx[wd]]=pl                       # forgotten: looks unused
    return w/w.sum()
u,r=np.load('/tmp/holdout_results.npy')
for N in [30,100,365]:
    v=np.array([play_split(hist[d],later_prior(d,N)) for d in range(TEST0,TEST1+1)]); dd=u-v
    print(f'remember last {N} days: avg {v.mean():.3f} fails {(v>6).sum()} gain {dd.mean():.3f} +/- {1.96*dd.std(ddof=1)/np.sqrt(len(dd)):.3f}',flush=True)
