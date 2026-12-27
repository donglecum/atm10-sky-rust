#!/usr/bin/env python3
"""sub-tree.py <x.folded> <frames> <function part> [min ms] [depth]: what one function spends its time on, ms per frame"""
import sys
N=float(sys.argv[2]); P=sys.argv[3]; M=float(sys.argv[4]) if len(sys.argv)>4 else .01; D=int(sys.argv[5]) if len(sys.argv)>5 else 12
class T(dict): k=0.0
R=T()
for l in open(sys.argv[1]):
    s,_,k=l.rstrip().rpartition(' '); f=s.split(';'); i=next((i for i,x in enumerate(f) if P in x),None)
    if i is None: continue
    d=R; d.k+=float(k); last=None
    for x in f[i:]:
        x=x.split('::{closure')[0]
        if x==last: continue
        last=x; d=d.setdefault(x[-90:],T()); d.k+=float(k)
def show(d,n):
    for f,x in sorted(d.items(),key=lambda q:-q[1].k):
        if x.k/N<M or n>D: break
        print('  '*n+f"{x.k/N:.3f} {f}"); show(x,n+1)
show(R,0)
