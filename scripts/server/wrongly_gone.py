# recipes the pack's filters remove although the running original has them, and which no other recipe of ours replaces. Exit 1 when there are any.
import json,glob,os,re,sys,zipfile,collections,pathlib
P=str(pathlib.Path(__file__).resolve().parents[1]); sys.path[:0]=[P,P+'/server']
import machine_shape as ms, recipe_compare as rc
H=os.path.expanduser('~'); I=sys.argv[1]
q=lambda t: t if ':' in t else 'minecraft:'+t
orig={}
for f in glob.glob(H+'/horizon/work/sky-combined/final/recipes_*.json'): orig.update(json.load(open(f)))
have={}; filt={}
rx=re.compile(r'data/([^/]+)/(recipe|recipe_filter)/(.+)\.json')
def zzlast(p):
    with zipfile.ZipFile(p) as z: return any('zz_original' in n for n in z.namelist())
paths=[p for d in ('horizon-mods','horizon-native-mods','jars') for p in sorted(glob.glob(f'{I}/{d}/*')) if p.endswith(('.hmod','.jar'))]
paths.sort(key=lambda p: zzlast(p))
for p in paths:
    with zipfile.ZipFile(p) as z:
        for n in z.namelist():
            m=rx.fullmatch(n)
            if not m: continue
            try: d=json.loads(z.read(n))
            except ValueError: continue
            if m[2]=='recipe': have[f'{m[1]}:{m[3]}']=d
            else: filt[f'{m[1]}:{m[3]}']=d.get('filters',[])
gone={f['id']:k for k,l in filt.items() for f in l if set(f)=={'id','remove'}}
def outs(d):
    t=q(d.get('type',''))
    try: s=set(ms.outs(d))
    except Exception: s=set()
    r=d.get('result') or d.get('output')
    if isinstance(r,dict): s|={r.get('id') or r.get('item')}
    elif isinstance(r,str): s|={r}
    return s-{None}
def canon(d):
    try: return json.dumps(ms.canon(d),sort_keys=True)
    except Exception: return json.dumps(d,sort_keys=True)
left={i:d for i,d in have.items() if i not in gone}
made=collections.defaultdict(set)
for i,d in left.items():
    for o in outs(d): made[o].add(q(d.get('type','')))
bodies={canon(d) for d in left.values()}
w=[i for i in gone if i in orig]; bad=[]; other=[]
for i in w:
    o=orig[i]
    if canon(o) in bodies or i in have and canon(have[i]) in bodies: continue
    lost=[x for x in outs(o) if x not in made]
    (bad if lost or i not in left and not (outs(o)&set(made)) else other).append((i,gone[i],i in have,sorted(outs(o))))
print('filters',{k:len(v) for k,v in filt.items()})
print('filtered though in the original',len(w),'| same recipe stays under another name',len(w)-len(bad)-len(other),'| made by another recipe',len(other),'| NOT MADE AT ALL',len(bad))
for r in bad: print('LOST',*r)
for r in other: print('other',*r)
sys.exit(bool(bad))
