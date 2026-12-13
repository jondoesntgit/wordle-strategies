"""SLATE flash-card deck from the current model (recency-weighted past answers + NYT-addition rule, fitted on all
history through #2001). Every card is a decision node; cards are ordered by how often you reach them."""
import csv, collections
exec(open('holdout_lemma.py').read().split('res={}')[0])
TODAY=2002
import os
if os.environ.get('NODUP'):
    _dup=np.array([len(set(w))<5 for w in G])
    _best=best
    def best(c,wt):
        p=wt/wt.sum()
        if len(c)==1 or p.max()>=0.5: return u2g[c[np.argmax(p)]]
        sub=P[:,c].astype(np.int64)
        m=np.bincount((np.arange(NG)[:,None]*243+sub).ravel(),weights=np.tile(p,NG),minlength=NG*243).reshape(NG,243)
        H=-(np.where(m>0,m*np.log2(np.where(m>0,m,1)),0)).sum(1)
        win=np.zeros(NG); win[u2g[c]]=p
        H=np.where(_dup & (win<0.01), -1e9, H)
        return int(np.argmax(H+win*0.5))
from english_words import get_english_words_set
_web=get_english_words_set(['web2'],lower=False)|get_english_words_set(['gcide'],lower=False)
_known=set(G)|{w.lower() for w in _web}
def proper(w):   # only listed capitalised (a name), never lowercase
    return w not in _web and (w.capitalize() in _web)
def regular_ed(w):
    return w.endswith('ed') and w not in ('creed','breed','greed','tweed','speed','steed','bleed','reed','embed') and any(x in _known for x in (w[:-2],w[:-1],w[:-3]))
SLANG={'gonna','wanna','kinda','gotta','dunno','outta','sorta','lotta','gimme','lemme','dunno','y\'all'}
offidx=[i for i in offidx if not proper(U[i]) and not regular_ed(U[i]) and U[i] not in SLANG]
pz=np.histogram([Z.get(U[i],0) for i in offidx],bands)[0]; band_w=tz/np.maximum(pz,1)
print('refined addition pool',len(offidx),'| holdout new words kept',sum(1 for d in range(1902,2002) if hist[d] in {U[i] for i in offidx}),'of 33')
fp=fit_roll(TODAY); pr=prior2(TODAY,fp,'recency')
used=set(hist[:TODAY]); o=gidx['slate']
E=lambda p:''.join('⬜🟨🟩'[(int(p)//3**i)%3] for i in range(5))
def tag(i):
    w=U[i]
    if w in used: return w.upper()+'(used)'
    if w not in inlist: return w.upper()+'(new?)'
    return w.upper()
cards=[]; exp_total=0.0; worst=0; FAIL=[0.0]
def node(c,path,depth):
    """c: candidate indices into U; path: list of (guess index, pattern) before this decision"""
    global exp_total,worst
    wt=pr[c]; mass=wt.sum()
    g=o if not path else best(c,wt)
    if path:
        p=wt/mass; order=np.argsort(-p)
        groups=collections.defaultdict(float); pats=P[g,c]
        for pt,pp in zip(pats,p): groups[int(pt)]+=pp
        order=sorted(range(len(c)),key=lambda j:(-round(p[j],6),-Z.get(U[c[j]],0)))
        top=[tag(c[j])+(' %.0f%%'%(100*p[j]) if p[j]>=0.05 else '') for j in order[:8]]
        offs=set(U[i] for i in offidx); newc=[U[c[j]].upper() for j in order if U[c[j]] in offs and U[c[j]] not in used][:5]
        traps=[]
        for pt in sorted(groups,key=lambda k:-groups[k]):
            sub=c[pats==pt]
            if pt!=242 and len(sub)>=6 and groups[pt]>=0.15:
                traps.append(f"{G[g].upper()} {E(pt)}: {len(sub)} words fit ({' '.join(U[j].upper() for j in sub[np.argsort(-pr[sub])][:6])}...)")
        cards.append(dict(level=len(path)+1,reach=float(mass),front='SLATE '+' '.join((G[x].upper()+' ' if k else '')+E(pt) for k,(x,pt) in enumerate(path)).replace('SLATE  ','SLATE '),
            guess=G[g].upper(),guess_could_win='yes' if g in set(u2g[c]) else 'no',
            words_fit=len(c),likely=' '.join(top),new_word_candidates=' '.join(newc),traps=' | '.join(traps[:3])))
    pats=P[g,c]
    for pt in np.unique(pats):
        sub=c[pats==pt]
        if pt==242: exp_total+=pr[sub].sum()*(depth+1); worst=max(worst,depth+1); FAIL[0]+=pr[sub].sum()*(depth+1>6); continue
        if depth+1>=8: continue
        if len(path)<1 or pr[sub].sum()>=0.002:     # cards to level 3 everywhere, deeper only where it matters
            node(sub,path+[(g,pt)],depth+1)
        else:                                        # beyond the deck: play on by the same rule (counted, no card)
            node_nocard(sub,depth+1)
def node_nocard(c,depth):
    global exp_total,worst
    g=best(c,pr[c]); pats=P[g,c]
    for pt in np.unique(pats):
        sub=c[pats==pt]
        if pt==242: exp_total+=pr[sub].sum()*(depth+1); worst=max(worst,depth+1); FAIL[0]+=pr[sub].sum()*(depth+1>6); continue
        if depth+1<9: node_nocard(sub,depth+1)
node(np.arange(NU),[],0)
cards.sort(key=lambda r:-r['reach'])
for i,r in enumerate(cards,1): r['rank']=i; r['reach']='%.2f%%'%(100*r['reach'])
keys=['rank','level','reach','front','guess','guess_could_win','words_fit','likely','new_word_candidates','traps']
with open(os.environ.get('OUT','slate_deck')+'.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=keys); w.writeheader(); [w.writerow({k:r[k] for k in keys}) for r in cards]
with open(os.environ.get('OUT','slate_deck')+'_anki.txt','w') as f:
    f.write('#separator:tab\n#html:true\n#tags column:3\n')
    for r in cards:
        back=(f"<b>{r['guess']}</b>{' (could be the answer)' if r['guess_could_win']=='yes' else ''}<br>"
              f"reached in {r['reach']} of games; {r['words_fit']} words still possible<br>most likely: {r['likely']}")
        if r['new_word_candidates']: back+=f"<br>possible new NYT words: {r['new_word_candidates']}"
        if r['traps']: back+='<br><b>Traps:</b> '+'<br>'.join(r['traps'].split(' | '))
        f.write(f"{r['rank']}. {r['front']}\t{back}\tlevel{r['level']}\n")
lv=collections.Counter(r['level'] for r in cards)
cum=np.cumsum([float(r['reach'][:-1]) for r in cards if r['level']==2])
print('P(more than 6 guesses) %.4f%%'%(100*FAIL[0]))
print('cards by level',dict(lv),'| expected guesses under the model %.3f, worst %d'%(exp_total,worst))
print('level-2 cards needed to cover 50/75/90% of games:',[int(np.searchsorted(cum,x))+1 for x in (50,75,90)])
print('fit: p(unused list word)=%.3f p(new NYT word)=%.3f per day; unused list words %d; rule pool %d'%(fp['p_list'],fp['p_off'],sum(1 for w in LIST if w not in used),len(offidx)))
