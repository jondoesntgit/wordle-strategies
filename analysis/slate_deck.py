"""SLATE flash-card deck from the current model (recency-weighted past answers + NYT-addition rule, fitted on all
history through #2001). Every card is a decision node; cards are ordered by how often you reach them."""
import csv, collections, os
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
used=set(hist[:TODAY]); o=gidx[os.environ.get('OPENER','slate')]
E=lambda p:''.join('⬜🟨🟩'[(int(p)//3**i)%3] for i in range(5))
def tag(i):
    w=U[i]
    if w in used: return w.upper()+'(used)'
    if w not in inlist: return w.upper()+'(new?)'
    return w.upper()
cards=[]
def wmed(vals,wts):
    o=np.argsort(vals); v=np.array(vals)[o]; w=np.array(wts)[o]; c=np.cumsum(w)/w.sum(); return int(v[np.searchsorted(c,0.5)])
def family(words):
    """rhyme / look-alike family: 4+ words sharing four letters in place"""
    for k in range(5):
        cnt=collections.Counter(w[:k]+w[k+1:] for w in words); key,n=cnt.most_common(1)[0]
        if n>=4: return (key[:k]+'_'+key[k:]).upper()
    return None
def node(c,path,depth,card=True):
    """returns list of (probability, total guesses) for every answer in c; makes a card if card=True"""
    wt=pr[c]; mass=wt.sum()
    g=o if not path else best(c,wt)
    pats=P[g,c]; leaves=[]; kids=[]; buckets=[]
    for pt in np.unique(pats):
        sub=c[pats==pt]
        if pt==242: leaves.append((pr[sub].sum(),depth+1)); continue
        buckets.append((pt,sub))
        if depth+1>=9: continue
        child_card=card and (len(path)<1 or pr[sub].sum()>=0.002)
        cl=node(sub,path+[(g,pt)],depth+1,child_card)
        leaves+=cl[0]
        if cl[1] is not None: kids.append(cl[1])
    me=None
    if path and card:
        p=wt/mass
        order=sorted(range(len(c)),key=lambda j:(-round(p[j],6),-Z.get(U[c[j]],0)))
        top=[tag(c[j])+(' %.0f%%'%(100*p[j]) if p[j]>=0.05 else '') for j in order[:8]]
        offs=set(U[i] for i in offidx); newc=[U[c[j]].upper() for j in order if U[c[j]] in offs and U[c[j]] not in used][:5]
        # words left after this guess (weighted over answers), excluding the win
        left=[(pr[sub].sum(),len(sub)) for pt,sub in buckets]
        traps=[]
        for pt,sub in sorted(buckets,key=lambda b:-pr[b[1]].sum()):
            ws=[U[j] for j in sub[np.argsort(-pr[sub])]]
            likely_ws=[U[j] for j in sub if pr[j]/mass>=0.01]
            fam=family(likely_ws) if len(likely_ws)>=4 else None
            if (len(sub)>=6 and pr[sub].sum()/mass>=0.10) or fam:
                traps.append(f"{G[g].upper()} {E(pt)}: {fam+' rhymes, ' if fam else ''}{len(sub)} words ({' '.join(w.upper() for w in ws[:6])}{'...' if len(ws)>6 else ''})")
        fin=[(pp,d) for pp,d in leaves]
        slow=sum(pp for pp,d in fin if d>=5)
        me=dict(level=len(path)+1,reach=float(mass),
            front='SLATE '+' '.join((G[x].upper()+' ' if k else '')+E(pt) for k,(x,pt) in enumerate(path)).replace('SLATE  ','SLATE '),
            guess=G[g].upper(),guess_could_win='yes' if g in set(u2g[c]) else 'no',
            left_median=wmed([n for _,n in left],[q for q,_ in left]) if left else 0,left_worst=max([n for _,n in left],default=0),
            finish_median=wmed([d for _,d in fin],[q for q,_ in fin]),finish_worst=max(d for _,d in fin),
            slow=float(slow),likely=' '.join(top),new_word_candidates=' '.join(newc),traps=' | '.join(traps[:3]))
        me['priority']=me['reach']+3*me['slow']           # common cards first, boosted where games run long
        me['eff']=max([me['priority']]+[k['eff'] for k in kids])
        cards.append(me)
    elif kids: me=dict(eff=max(k['eff'] for k in kids))
    return leaves,me
leaves,_=node(np.arange(NU),[],0)
exp_total=sum(p*d for p,d in leaves); worst=max(d for _,d in leaves); FAIL=[sum(p for p,d in leaves if d>6)]
cards.sort(key=lambda r:(-r['eff'],r['level'],-r['priority']))
for i,r in enumerate(cards,1): r['rank']=i; r['reach']='%.2f%%'%(100*r['reach']); r['slow']='%.2f%%'%(100*r['slow'])
keys=['rank','level','reach','front','guess','guess_could_win','left_median','left_worst','finish_median','finish_worst','slow','likely','new_word_candidates','traps']
with open(os.environ.get('OUT','slate_deck')+'.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=keys); w.writeheader(); [w.writerow({k:r[k] for k in keys}) for r in cards]
with open(os.environ.get('OUT','slate_deck')+'_anki.txt','w') as f:
    f.write('#separator:tab\n#html:true\n#tags column:3\n')
    for r in cards:
        back=(f"<b>{r['guess']}</b>{' (could be the answer)' if r['guess_could_win']=='yes' else ''}<br>"
              f"after {r['guess']}: median {r['left_median']}, worst {r['left_worst']} words left<br>"
              f"finish: median guess {r['finish_median']}, worst {r['finish_worst']} | reached in {r['reach']} of games"
              +("<br>" if r['level']>2 else "")
              +(f"most likely: {r['likely']}" if r['level']>2 else ''))
        if r['new_word_candidates']: back+=f"<br>possible new NYT words: {r['new_word_candidates']}"
        if r['traps']: back+='<br><b>Traps:</b> '+'<br>'.join(r['traps'].split(' | '))
        f.write(f"{r['rank']}. {r['front']}\t{back}\tlevel{r['level']}\n")
lv=collections.Counter(r['level'] for r in cards)
print('P(more than 6 guesses) %.4f%%'%(100*FAIL[0]))
print('cards by level',dict(lv),'| expected guesses under the model %.3f, worst %d'%(exp_total,worst))
print('fit: p(unused list word)=%.3f p(new NYT word)=%.3f per day; unused list words %d; rule pool %d'%(fp['p_list'],fp['p_off'],sum(1 for w in LIST if w not in used),len(offidx)))
