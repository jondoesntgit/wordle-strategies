"""Where does the recency gain come from? Guesses 1-2 use the recency prior (memorisable cards: opener + one second
guess per pattern, built once at the start of the holdout); from guess 3 on the player is 'naive' (no memory of which
words were used). Compare with full recency play and full uniform play on the 100-day holdout."""
exec(open('holdout_lemma.py').read().split('res={}')[0])
o=gidx['slate']
pr_cards=prior2(TEST0,fit_roll(TEST0),'recency')          # cards frozen at the start of the holdout
naive_list=prior(TEST0,None,'uniform')                     # every list word equal, off-list only as last resort
nv=np.zeros(NU); nv[:len(LIST)]=1.0; nv[offidx]=0.3*len(LIST)/len(offidx); nv=np.maximum(nv,1e-9); naive_rule=nv/nv.sum()
card={}
def second(pat):
    if pat not in card:
        c=np.where(P[o]==pat)[0]; card[pat]=best(c,pr_cards[c])
    return card[pat]
def play_split(truth,later):
    t=uidx[truth]; c=np.arange(NU); g=o
    for turn in range(1,20):
        if G[g]==truth: return turn
        pat=P[g,t]; c=c[P[g,c]==pat]
        g=second(pat) if turn==1 else best(c,later[c])
    return 99
rows={}
rows['cards (recency, frozen) then naive: list words equal']=np.array([play_split(hist[d],naive_list) for d in range(TEST0,TEST1+1)])
rows['cards (recency, frozen) then naive: list + addition rule, no history']=np.array([play_split(hist[d],naive_rule) for d in range(TEST0,TEST1+1)])
rows['cards (recency, frozen) then recency (knows used words)']=np.array([play_split(hist[d],pr_cards) for d in range(TEST0,TEST1+1)])
u,r=np.load('/tmp/holdout_results.npy')
inl=np.array([hist[x] in inlist for x in range(TEST0,TEST1+1)]); rep=np.array([hist[x] in hist[:x] for x in range(TEST0,TEST1+1)])
print('uniform throughout (SLATE): %.3f'%u.mean())
for k,v in rows.items():
    dd=u-v
    print(f'{k}: avg {v.mean():.3f} fails {(v>6).sum()} gain {dd.mean():.3f} +/- {1.96*dd.std(ddof=1)/np.sqrt(len(dd)):.3f} | '
          f'unused list {v[inl&~rep].mean():.2f} repeats {v[rep].mean():.2f} off-list {v[~inl&~rep].mean():.2f}',flush=True)
