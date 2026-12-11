"""Simulate pairs of answer words with every letter in its most common position (plus a few near-misses
and CLINE/ROAST), under the adopted score rule; also report how often score >= 4 is reached after guess 1 and 2."""
import os, collections, numpy as np
A0=[x.strip() for x in open('../data/answers.txt') if x.strip()]
Aall=set(x.strip() for x in open('../data/answers_all.txt') if x.strip())
V=[x.strip() for x in open('../data/vocab5000.txt') if x.strip()]
pos=collections.Counter((w[i],i) for w in A0 for i in range(5))
modal={c:max(range(5),key=lambda i:pos[(c,i)]) for c in 'abcdefghijklmnopqrstuvwxyz'}
perfect=[w for w in sorted(Aall) if len(set(w))==5 and all(modal[c]==i for i,c in enumerate(w))]
pairs=[(a,b) for a in perfect for b in perfect if a!=b and not set(a)&set(b)]
pairs+= [('crony','slate'),('slate','crony'),('coast','urine'),('urine','coast'),('corny','suite'),('cline','roast'),('roast','cline'),('trice','salon')]
df=collections.Counter(ch for w in A0 for ch in set(w))
follow=lambda t:max((w for w in V if len(set(w))==5),key=lambda w:sum(df[c] for c in set(w)-t))
plan={}
for a,b in pairs:
    if (a,b) in {('cline','roast')}: plan[(a,b)]=('dumpy','fight'); continue
    t=set(a+b); w3=follow(t); plan[(a,b)]=(w3,follow(t|set(w3)))
os.environ['FIXED']=','.join(sorted({w for k,v in plan.items() for w in k+v}))
src=open('rule_sim.py').read().split('for mode in sys.argv[1:]:')[0]
g={'__file__':os.path.abspath('rule_sim.py')}; exec(src,g)
P,pidx,idx,known=g['P'],g['pidx'],g['idx'],g['known']
def fast(seq):
    s1=s2=0
    for a in g['A']:
        t=idx[a]; h=[]
        for k,w in enumerate(seq[:2]):
            h.append((w,P[pidx[w],t])); G_,Y_=known(h,a); sc=2*G_+Y_
            if sc>=4 or w==a:
                if k==0: s1+=1
                s2+=1; break
    n=len(g['A']); return s1/n, s2/n
res=[]
for (a,b),(w3,w4) in plan.items():
    g['fixed']=[a,b,w3,w4]; r=[g['play'](x,'s4x') for x in g['A']]
    f1,f2=fast([a,b])
    vow=len(set(a+b)&set('aeiou'))
    res.append((np.mean(r),sum(x>6 for x in r),f1,f2,a,b,w3,w4,vow))
res.sort()
print(len(perfect),'all-in-place answer words;',len(pairs),'ordered pairs simulated (rule s4x, 2,359 answers)')
print('rank pair follow-ups avg fails score4+after1 score4+after2 vowels')
for i,(m,f,f1,f2,a,b,w3,w4,v) in enumerate(res):
    tag=' <-- ' if (a,b) in [('cline','roast'),('roast','cline'),('crony','slate'),('coast','urine'),('trice','salon')] else ''
    if i<20 or tag: print(i+1,a.upper(),b.upper(),w3.upper(),w4.upper(),'%.4f'%m,f,'%.0f%%'%(100*f1),'%.0f%%'%(100*f2),v,tag)
