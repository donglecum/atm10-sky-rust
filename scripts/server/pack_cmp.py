# cmp.py <regex>: recipes of the running original and of the installed Sky pack whose id or text matches, side by side
import json,glob,os,re,sys,zipfile
H=os.path.expanduser('~'); I=H+'/.local/share/horizon/instances/sky-combined'; r=re.compile(sys.argv[1])
o={}
for f in glob.glob(H+'/horizon/work/sky-combined/final/recipes_*.json'): o.update(json.load(open(f)))
rx=re.compile(r'data/([^/]+)/(recipe|recipe_filter)/(.+)\.json'); have={}; fl={}
ps=[p for d in ('horizon-mods','horizon-native-mods','jars') for p in sorted(glob.glob(f'{I}/{d}/*')) if p.endswith(('.hmod','.jar'))]
def zz(p):
    with zipfile.ZipFile(p) as z: return any('zz_original' in n for n in z.namelist())
ps.sort(key=zz)
for p in ps:
    with zipfile.ZipFile(p) as z:
        for n in z.namelist():
            m=rx.fullmatch(n)
            if not m: continue
            try: d=json.loads(z.read(n))
            except ValueError: continue
            if m[2]=='recipe': have[m[1]+':'+m[3]]=(os.path.basename(p)[:14],d)
            else: fl[m[1]+':'+m[3]]=d.get('filters',[])
gone={f.get('id') for l in fl.values() for f in l}
hit=lambda i,d: r.search(i) or r.search(json.dumps(d))
for i,d in sorted(o.items()):
    if hit(i,d): print('ORIGINAL',i,json.dumps(d)[:420])
for i,(p,d) in sorted(have.items()):
    if hit(i,d): print('OURS    ','(taken out)' if i in gone else '',i,p,json.dumps(d)[:420])
