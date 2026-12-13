"""Opener comparison under the current model (recency + lemma addition rule, refit daily), on the 100-day holdout
and on the 100 days before it (200 real games), full play with knowledge of past answers."""
exec(open('holdout_lemma.py').read().split('res={}')[0])
days=list(range(1802,2002))
pri={d:prior2(d,fit_roll(d),'recency') for d in days}
out={}
for op in sys.argv[1].split(','):
    o=gidx[op]; out[op]=np.array([play(o,hist[d],pri[d]) for d in days])
    v=out[op]; print(f'{op.upper()}: tuning-window {v[:100].mean():.3f} holdout {v[100:].mean():.3f} all 200 {v.mean():.3f} fails {(v>6).sum()} worst {v.max()}',flush=True)
np.save('/tmp/openers_%s.npy'%sys.argv[1].replace(',','_'),np.vstack([out[o] for o in sys.argv[1].split(',')]))
