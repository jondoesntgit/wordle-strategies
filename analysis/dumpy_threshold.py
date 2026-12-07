import collections, pickle
def pat(g,a):
    r=[0]*5;u=[False]*5
    for i in range(5):
        if g[i]==a[i]: r[i]=2;u[i]=True
    for i in range(5):
        if r[i]==0:
            for j in range(5):
                if not u[j] and a[j]==g[i]: r[i]=1;u[j]=True;break
    return tuple(r)
V=[x.strip().lower() for x in open('data/vocab5000.txt') if x.strip()]
A=[x.strip().lower() for x in open('data/answers_all.txt') if x.strip()]
key=lambda w:(pat('cline',w),pat('roast',w))
grp=collections.defaultdict(list)
for w in V: grp[key(w)].append(w)
ans=collections.Counter(key(w) for w in A)
rows=[]
for k,c in grp.items():
    n=len(c)
    if ans[k]==0: continue
    def left(g):
        d=collections.Counter(pat(g,w) for w in c); return sum(v*v for v in d.values())/n
    d=left('dumpy')
    b=min(left(g) for g in V) if n>=3 else (1.0 if n==2 else 1.0)
    # best candidate-only split (human can list them)
    bc=min(left(g) for g in c)
    rows.append((k,n,ans[k],d,b,bc))
pickle.dump(rows,open('/tmp/dumpy_rows.pkl','wb'))
