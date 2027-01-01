import json,glob,os,re,sys,zipfile
H=os.path.expanduser('~'); T=H+'/.local/share/horizon/instances/atm10-next/'; KJ=os.environ.get('ATM10_REFERENCE_SCRIPTS',H+'/.local/share/horizon/instances/reference-instance/kubejs/server_scripts')
APPLY='--apply' in sys.argv
items=set(json.load(open(max(glob.glob(T+'.horizon-cache/mod-content/*/items.json'),key=os.path.getmtime))))
tags=set()
pk=glob.glob(T+'horizon-*mods/*.hmod')+glob.glob(H+'/horizon/pending/*.hmod')
for p in pk:
    with zipfile.ZipFile(p) as z:
        for n in z.namelist():
            m=re.match(r'data/([^/]+)/tags/item/(.+)\.json$',n)
            if m: tags.add(f'{m[1]}:{m[2]}')
            m=re.match(r'data/([^/]+)/horizon/item/(.+)\.json$',n)
            if m: items.add(f'{m[1]}:{m[2]}')
# vanilla item tags from the game's data, when a mod only uses them
R=H+'/hzn/_upstream/modern_industrialization/data/'
for f in glob.glob(R+'*/horizon/item/*.json'): items.add(f[len(R):].split('/')[0]+':'+f.split('/')[-1][:-5])
for f in glob.glob(R+'*/tags/item/**/*.json',recursive=True): tags.add(f[len(R):].split('/')[0]+':'+f.split('/tags/item/')[1][:-5])
VT='planks logs wool slabs stairs wooden_slabs wooden_stairs saplings leaves coals sand terracotta flowers small_flowers buttons fences wooden_fences signs boats beds banners stone_crafting_materials stone_tool_materials iron_tool_materials'.split()
tags|={'minecraft:'+t for t in VT}
kj=''.join(open(f,errors='ignore').read() for f in glob.glob(KJ+'/**/*.js',recursive=True))
kj=re.sub(r'^\s*//.*$','',kj,flags=re.M)
removed=set(re.findall(r'remove\(\s*\{\s*id\s*:\s*[\'"]([^\'"]+)',kj))
removed_out=set(re.findall(r'remove\(\s*\{\s*output\s*:\s*[\'"]([^\'"#]+)[\'"]\s*\}',kj))
repl={}
for i,a,b in re.findall(r'replaceInput\(\s*\{\s*id\s*:\s*[\'"]([^\'"]+)[\'"]\s*\}\s*,\s*[\'"]([^\'"]+)[\'"]\s*,\s*[\'"]([^\'"]+)',kj): repl.setdefault(i,[]).append((a,b))
def ok_ref(s): return s[1:] in tags if s.startswith('#') else s in items
BAD={}
def ing(x,sw):
    if isinstance(x,list):
        l=[ing(e,sw) for e in x]; l=[e for e in l if e and not e.startswith('#') and ok_ref(e)]
        return l or None
    if isinstance(x,dict):
        if set(x)-{'item','tag'}: return None
        x=x.get('item') or ('#'+x['tag'] if 'tag' in x else None)
    if not x: return None
    x=sw.get(x,x)
    if ':' not in x: x='minecraft:'+x
    if not ok_ref(x): BAD[x]=BAD.get(x,0)+1
    return x if ok_ref(x) else None
def res(r):
    if isinstance(r,str): r={'id':r}
    if not isinstance(r,dict) or set(r)-{'id','item','count'}: return None
    i=r.get('id') or r.get('item')
    if i not in items: return None
    out={'id':i}
    if r.get('count',1)!=1: out['count']=r['count']
    return out
def cond_ok(c):
    t=c.get('type','')
    if t=='neoforge:mod_loaded': return any(i.startswith(c['modid']+':') for i in items)
    if t=='neoforge:not': return not cond_ok(c['value'])
    return False
TYPES={'minecraft:crafting_shaped','minecraft:crafting_shapeless','minecraft:smelting','minecraft:blasting','minecraft:stonecutting'}
for mod in [a for a in sys.argv[1:] if not a.startswith('-')]:
    root=f'{H}/hzn/_upstream/{mod}'
    if not os.path.isdir(root): root=f'{H}/hzn/{mod}'
    J=f'{H}/hzn/_jars/{mod}'
    have=set(); paths=set()
    for f in glob.glob(root+'/data/*/recipe/**/*.json',recursive=True):
        d=json.load(open(f)); r=res(d.get('result')) if 'result' in d else None
        if r: have.add((d['type'],r['id']))
        paths.add(f[len(root)+1:])
    add=0; skip={}
    for f in sorted(glob.glob(J+'/data/*/recipe*/**/*.json',recursive=True)):
        d=json.load(open(f)); t=d.get('type','')
        if not t.startswith(('minecraft:','crafting_')): continue
        if ':' not in t: t='minecraft:'+t
        rel=f[len(J)+1:].replace('/recipes/','/recipe/')
        ns=rel.split('/')[1]; rid=ns+':'+rel.split('/recipe/')[1][:-5]
        def no(why): skip[why]=skip.get(why,0)+1
        if t not in TYPES: no('type'); continue
        if rid in removed: no('kubejs'); continue
        if rel in paths: continue
        if not all(cond_ok(c) for c in d.get('neoforge:conditions',[])): no('condition'); continue
        r=res(d.get('result'))
        if not r: no('result'); continue
        if r['id'] in removed_out: no('kubejs'); continue
        if (t,r['id']) in have: continue
        sw=dict(repl.get(rid,[])); o={'type':t}
        for k in ('category','group','pattern','experience','cookingtime'):
            if k in d: o[k]=d[k]
        if 'key' in d:
            o['key']={k:ing(v,sw) for k,v in d['key'].items()}
            if not all(o['key'].values()): no('ingredient'); continue
        for k in ('ingredient',):
            if k in d:
                o[k]=ing(d[k],sw)
                if not o[k]: no('ingredient')
        if 'ingredients' in d:
            o['ingredients']=[ing(v,sw) for v in d['ingredients']]
            if not all(o['ingredients']): no('ingredient'); continue
        if 'ingredient' in o and not o['ingredient']: continue
        o['result']=r
        add+=1
        if APPLY:
            p=root+'/'+rel; os.makedirs(os.path.dirname(p),exist_ok=True); json.dump(o,open(p,'w'),indent=2); open(p,'a').write('\n')
    print(mod,'add',add,'skipped',skip)
print(sorted(BAD.items(),key=lambda a:-a[1])[:40])
