import collections, numpy as np
def pat(g,a):
    r=[0]*5;u=[False]*5
    for i in range(5):
        if g[i]==a[i]: r[i]=2;u[i]=True
    for i in range(5):
        if r[i]==0:
            for j in range(5):
                if not u[j] and a[j]==g[i]: r[i]=1;u[j]=True;break
    return tuple(r)
E=lambda p:''.join({0:'⬜',1:'🟨',2:'🟩'}[x] for x in p)
V=[x.strip().lower() for x in open('data/vocab5000.txt') if x.strip()]
A=[x.strip().lower() for x in open('data/answers_all.txt') if x.strip()]
cands_by=collections.defaultdict(list)
for w in V: cands_by[pat('cline',w)].append(w)
ans_by=collections.Counter(pat('cline',w) for w in A)
rows=[]
for p,c in cands_by.items():
    n=len(c)
    def left(g):
        d=collections.Counter(pat(g,w) for w in c); return sum(v*v for v in d.values())/n, max(d.values())
    r=left('roast')
    best=min((left(g)+(g,) for g in V), key=lambda x:(x[0],x[1]))
    rows.append((p,n,ans_by[p],r,best))
import pickle; pickle.dump(rows,open('/tmp/cline_rows.pkl','wb'))
