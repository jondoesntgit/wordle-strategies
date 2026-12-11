"""Sample opener pairs whose 10 letters come from the vowels plus the 7 most common consonants
(R T L S N C Y), with at least 4 of A E I O U, favouring answer-list words and letters in their
most common positions. Each pair is played with the adopted score rule (rule_sim.py mode s4x)."""
import collections, os, sys, time
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','data')+'/'
rd=lambda f:[x.strip().lower() for x in open(D+f) if x.strip()]
A0=rd('answers.txt'); Aall=set(rd('answers_all.txt')); G=rd('allowed.txt'); V=rd('vocab5000.txt')
letset=set('aeiou')|set('rtlsncy')
pos=collections.Counter((w[i],i) for w in A0 for i in range(5))
tot=collections.Counter(ch for w in A0 for ch in w)
fit=lambda w:sum(pos[(c,i)]/tot[c] for i,c in enumerate(w))
ok=[w for w in G if len(set(w))==5 and set(w)<=letset]
pairs=[]
for i,a in enumerate(ok):
    sa=set(a)
    for b in ok[i+1:]:
        if sa & set(b): continue
        u=sa|set(b)
        if len(u & set('aeiou'))<4: continue
        na=(a in Aall)+(b in Aall)
        if na==0: continue
        for x,y in ((a,b),(b,a)):
            if x not in Aall: continue          # answer word goes first (lucky guess on 1)
            pairs.append((na, fit(x)+fit(y), x, y))
pairs.sort(key=lambda p:(-p[0],-p[1]))
N=int(sys.argv[1]) if len(sys.argv)>1 else 80
sample=pairs[:N]
print(len(ok),'words qualify;',len(pairs),'ordered pairs with an answer word first; sampling',len(sample))
# follow-up words: greedy max answer-frequency of untried letters among common words
df=collections.Counter(ch for w in A0 for ch in set(w))
def follow(tried):
    best=max((w for w in V if len(set(w))==5), key=lambda w:sum(df[c] for c in set(w)-tried))
    return best
plan={}
for na,f,x,y in sample:
    t=set(x+y); w3=follow(t); w4=follow(t|set(w3)); plan[(x,y)]=(w3,w4)
allfixed=sorted({w for k,v in plan.items() for w in k+v}|{'cline','roast','dumpy','fight'})
os.environ['FIXED']=','.join(allfixed)
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'rule_sim.py')).read().split('for mode in sys.argv[1:]:')[0]
g={'__file__':os.path.join(os.path.dirname(os.path.abspath(__file__)),'rule_sim.py')}; exec(src,g)
import numpy as np
def run(seq):
    g['fixed']=list(seq)
    r=[g['play'](a,'s4x') for a in g['A']]
    return np.mean(r), sum(x>6 for x in r)
res=[]
base=run(['cline','roast','dumpy','fight']); print('baseline CLINE ROAST DUMPY FIGHT: %.4f fails %d'%base, flush=True)
bw=plan.get(('cline','roast'))
for na,f,x,y in sample:
    w3,w4=plan[(x,y)]
    m,fl=run([x,y,w3,w4]); res.append((m,fl,x,y,w3,w4,na,f))
res.sort()
print('\npair (answer-first)  follow-ups   avg    fails  #answers  posfit')
for m,fl,x,y,w3,w4,na,f in res:
    print(f'{x.upper()} {y.upper()}  {w3.upper()} {w4.upper()}  {m:.4f}  {fl}  {na}  {f:.2f}')
