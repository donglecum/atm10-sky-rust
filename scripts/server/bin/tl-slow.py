#!/usr/bin/env python3
"""tl-slow.py <perfetto.json>: ordinary frame, frames with a tick, and the frames over 3.33 ms without the recorder's own pauses."""
import json,collections,sys
d=json.load(open(sys.argv[1])); E=d['traceEvents'] if isinstance(d,dict) else d
tid=next(e['tid'] for e in E if e.get('ph')=='M' and e['name']=='thread_name' and e['args']['name']=='main')
X=sorted((e for e in E if e.get('ph')=='X' and e['tid']==tid),key=lambda e:(e['ts'],-e['dur'])); t0=X[0]['ts']
st=[i for i,e in enumerate(X) if e['name']=='world_entry']; F=[]
for a,b in zip(st,st[1:]):
    s=collections.Counter()
    for e in X[a:b]: s[e['name']]+=e['dur']/1000
    s['GAP_END']=(X[b]['ts']-max(e['ts']+e['dur'] for e in X[a:b]))/1000; F.append(((X[b]['ts']-X[a]['ts'])/1000,(X[a]['ts']-t0)/1e6,s))
real=[f for f in F if f[2]['GAP_END']<2 and f[2]['perf_memory']<1]; tick=[f for f in real if 'tick' in f[2]]; o=[f for f in real if 'tick' not in f[2]]; slow=[f for f in real if f[0]>3.33]
def avg(L):
    c=collections.Counter()
    for f in L:
        c['WALL']+=f[0]
        for k,v in f[2].items(): c[k]+=v
    return {k:v/max(1,len(L)) for k,v in c.items()}
A,T,S=avg(o),avg(tick),avg(slow); print(len(real),'frames',len(tick),'with tick, over 3.33 ms:',len(slow),'of them with tick',sum('tick' in f[2] for f in slow))
print(f"{'':20}{'plain':>7}{'tick':>7}{'slow':>7}")
for k in sorted(set(A)|set(S),key=lambda k:-max(A.get(k,0),S.get(k,0)))[:36]: print(f"{k:20}{A.get(k,0):7.3f}{T.get(k,0):7.3f}{S.get(k,0):7.3f}")
for f in sorted(slow,key=lambda f:-f[0])[:8]: print(round(f[1],2),round(f[0],2),[(k,round(v-A.get(k,0),2)) for k,v in f[2].most_common(80) if v-A.get(k,0)>.25][:8])
