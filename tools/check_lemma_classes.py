"""Brute-force check of Lemma lem:residual (lem:classes up to v2.3) on small random instances.

Not part of the frozen snapshot: this check was written after the frozen tests
(see docs/correspondence.md).  Run:  python tools/check_lemma_classes.py 2000
(needs numpy and scipy; about a minute).  Expected output for 2000 trials:
2000 instances, 6320 flows, 695 instances with 1 < k0 < |H|, no assertion error.

Setting: a DAG (H, A) (arc (i,j): j is a predecessor of i), b in Q^H with
b = div(alpha0) for a random sparse flow alpha0 >= 0, so that Q_H is nonempty,
b(H) = 0 and b(L) <= 0 on every relatively closed L.  Checks, comparing partitions:
  (1) inseparability classes of the tight subsets (enumerated) == strongly
      connected components of R_alpha, for alpha0 and for further points of Q_H
      obtained by LPs with random objectives (part (b), without the order);
  (2) E_0 == arcs joining different classes (part (c));
  (3) weakly connected components of H_0 = (H, A minus E_0) == classes (part (d));
  (4) dim Q_H (computed by LPs) == sum over classes K of (|A(K)| - |K| + 1).
"""
import itertools, random, sys
from fractions import Fraction
import numpy as np
from scipy.optimize import linprog

def closed_sets(n, arcs):
    for mask in range(1 << n):
        if all(not ((mask >> i) & 1) or ((mask >> j) & 1) for i, j in arcs):
            yield mask

def classes_of(n, fam):
    key = [tuple((L >> i) & 1 for L in fam) for i in range(n)]
    part = {}
    for i in range(n): part.setdefault(key[i], set()).add(i)
    return sorted(map(frozenset, part.values()), key=min)

def sccs(n, adj):
    reach = [set() for _ in range(n)]
    for s in range(n):
        st=[s]; seen={s}
        while st:
            u=st.pop()
            for v in adj[u]:
                if v not in seen: seen.add(v); st.append(v)
        reach[s]=seen
    comp=[]; done=set()
    for s in range(n):
        if s in done: continue
        c={t for t in reach[s] if s in reach[t]}
        comp.append(frozenset(c)); done|=c
    return sorted(comp, key=min)

def weak_components(n, arcs):
    parent=list(range(n))
    def f(x):
        while parent[x]!=x: parent[x]=parent[parent[x]]; x=parent[x]
        return x
    for i,j in arcs: parent[f(i)]=f(j)
    comp={}
    for i in range(n): comp.setdefault(f(i),set()).add(i)
    return sorted(map(frozenset, comp.values()), key=min)

def residual_sccs(n, arcs, alpha, tol=1e-9):
    adj=[[] for _ in range(n)]
    for (i,j),a in zip(arcs,alpha):
        adj[i].append(j)               # forward arc, uncapacitated
        if a>tol: adj[j].append(i)     # reverse arc if flow is positive
    return sccs(n, adj)

def div_matrix(n, arcs):
    D=np.zeros((n,len(arcs)))
    for k,(i,j) in enumerate(arcs): D[i,k]+=1; D[j,k]-=1
    return D

def dim_QH(n, arcs, b):
    """dimension = #arcs - rank of implicit equalities (node eqs + arcs fixed at 0)."""
    m=len(arcs); D=div_matrix(n,arcs)
    if m==0: return 0
    zero=[]
    for k in range(m):
        c=np.zeros(m); c[k]=-1
        r=linprog(c, A_eq=D, b_eq=b, bounds=[(0,None)]*m, method="highs")
        if r.status==3 or (r.status==0 and -r.fun>1e-7): continue  # unbounded or positive
        zero.append(k)
    rows=[D]+[np.eye(m)[k:k+1] for k in zero]
    return m-np.linalg.matrix_rank(np.vstack(rows), tol=1e-8)

def random_instance(rng, n, p_arc, p_flow):
    order=list(range(n)); rng.shuffle(order); pos={v:k for k,v in enumerate(order)}
    arcs=[(i,j) for i in range(n) for j in range(n) if i!=j and pos[i]>pos[j] and rng.random()<p_arc]
    alpha=[rng.randint(1,4) if rng.random()<p_flow else 0 for _ in arcs]
    b=[0]*n
    for (i,j),a in zip(arcs,alpha): b[i]+=a; b[j]-=a
    return arcs, alpha, b

def main(trials=3000, seed=1):
    rng=random.Random(seed); stats=dict(inst=0, flows=0, k0_hist={}, nontrivial=0)
    for t in range(trials):
        n=rng.randint(1,7)
        arcs,alpha0,b=random_instance(rng,n,rng.choice([.2,.4,.7]),rng.choice([.2,.5,.9]))
        fam=[L for L in closed_sets(n,arcs) if sum(b[i] for i in range(n) if (L>>i)&1)==0]
        cls=classes_of(n,fam); k0=len(cls)
        stats['k0_hist'][k0]=stats['k0_hist'].get(k0,0)+1
        if 1<k0<n: stats['nontrivial']+=1
        cid={i:c for c,K in enumerate(cls) for i in K}
        # (2) E0 by definition vs arcs between classes
        E0={(i,j) for (i,j) in arcs if any(((L>>j)&1) and not ((L>>i)&1) for L in fam)}
        assert E0=={(i,j) for (i,j) in arcs if cid[i]!=cid[j]}, (t,'E0')
        # (3) weak components of H0
        assert weak_components(n,[a for a in arcs if a not in E0])==cls, (t,'H0')
        # (1) SCCs of residual graphs for several flows in Q_H
        flows=[alpha0]
        D=div_matrix(n,arcs)
        for _ in range(3):
            if not arcs: break
            c=np.array([rng.uniform(-1,1) for _ in arcs])
            r=linprog(c,A_eq=D,b_eq=b,bounds=[(0,10*len(arcs)+10)]*len(arcs),method="highs")
            assert r.status==0
            flows.append(list(r.x))
        for a in flows:
            assert residual_sccs(n,arcs,a)==cls, (t,'SCC')
            stats['flows']+=1
        # (4) dimension per class
        per_class=sum(sum(1 for (i,j) in arcs if i in K and j in K)-len(K)+1 for K in cls)
        assert dim_QH(n,arcs,np.array(b,float))==per_class, (t,'dim')
        stats['inst']+=1
    print(stats)

if __name__=="__main__":
    main(int(sys.argv[1]) if len(sys.argv)>1 else 3000)
