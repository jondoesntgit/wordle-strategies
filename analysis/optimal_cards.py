"""Optimal-play flash cards (no common-word limit): candidates are the 2,359 answers, any of the 12,953 allowed
guesses may be played, and every later guess is the max-entropy guess (preferring candidates).
For each opener: per-pattern second guess (the cards), learning curve with a fixed fallback partner."""
import numpy as np, collections, sys, os, pickle, time
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','data')+'/'
rd=lambda f:[x.strip().lower() for x in open(D+f) if x.strip()]
A=rd('answers_all.txt'); G=rd('allowed.txt')
for a in A:
    if a not in G: G.append(a)
gidx={w:i for i,w in enumerate(G)}
cache=D+'../analysis/.pat_allowed_x_answersall.npy'
if os.path.exists(cache): P=np.load(cache)
else:
    W=np.array([[ord(c)-97 for c in w] for w in A],dtype=np.int8); n=len(A)
    P=np.zeros((len(G),n),np.uint8)
    for gi,gw in enumerate(G):
        g=[ord(c)-97 for c in gw]; green=W==np.array(g,dtype=np.int8)
        cnt=np.zeros((n,26),np.int8)
        for i in range(5):
            m=~green[:,i]; np.add.at(cnt,(np.where(m)[0],W[m,i]),1)
        res=np.zeros(n,np.int32)
        for i in range(5):
            col=np.where(green[:,i],2,0); ok=(~green[:,i])&(cnt[:,g[i]]>0)
            col=np.where(ok,1,col); cnt[ok,g[i]]-=1; res+=col*3**i
        P[gi]=res
    np.save(cache,P)
NG=len(G); isans=np.zeros(NG,bool); isans[[gidx[a] for a in A]]=True
ans_g=np.array([gidx[a] for a in A])
memo={}
def best(c):
    key=c.tobytes()
    if key in memo: return memo[key]
    if len(c)<=2: r=ans_g[c[0]]
    else:
        sub=P[:,c].astype(np.int64)
        cnts=np.bincount((np.arange(NG)[:,None]*243+sub).ravel(),minlength=NG*243).reshape(NG,243).astype(np.float64)
        p=cnts/len(c); H=-(np.where(p>0,p*np.log2(np.where(p>0,p,1)),0)).sum(1)
        cand_g=np.zeros(NG,bool); cand_g[ans_g[c]]=True
        H=H+1e-9*cand_g
        r=int(np.argmax(H))
    memo[key]=r; return r
def play(o,t,second):
    c=np.arange(len(A)); g=o; 
    for turn in range(1,15):
        if g==ans_g[t]: return turn
        p=P[g,t]; c=c[P[g,c]==p]
        g=second(p) if turn==1 else best(c)
    return 99

def H1(keys):
    _,cn=np.unique(keys,return_counts=True); p=cn/cn.sum(); return -(p*np.log2(p)).sum()
def partner_for(o):
    single=np.array([H1(P[g]) for g in range(NG)])
    top=np.argsort(-single)[:1500]
    return max(top,key=lambda g:H1(P[o].astype(np.int32)*243+P[g]))
def evaluate(o,ks=(0,20,25,30,40,50,60,80,100,10**9)):
    o=gidx[o]; pa=collections.Counter(P[o]); order=[p for p,_ in pa.most_common()]
    table={}
    for p in order:
        c=np.where(P[o]==p)[0]; table[p]=best(c) if ans_g[c[0]]!=o or len(c)>1 else o
    part=partner_for(o); rows=[]
    for k in ks:
        learned=set(order[:k])
        res=np.array([play(o,t,lambda p:table[p] if p in learned else part) for t in range(len(A))])
        rows.append((min(k,len(order)),res.mean(),int((res>6).sum()),int(res.max())))
    return G[part],order,table,pa,rows
if __name__=='__main__':
    out={}
    for o in sys.argv[1].split(','):
        t0=time.time(); part,order,table,pa,rows=evaluate(o)
        out[o]=(part,order,{p:G[g] for p,g in table.items()},dict(pa),rows)
        print(o.upper(),'fallback',part.upper(),'patterns',len(order),
              ' '.join('k=%d %.4f/%d/%d'%r for r in rows),'(%.0fs)'%(time.time()-t0),flush=True)
    pickle.dump(out,open('/tmp/optimal_%s.pkl'%sys.argv[1].split(',')[0],'wb'))
