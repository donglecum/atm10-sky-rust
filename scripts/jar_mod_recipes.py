#!/usr/bin/env python3
"""Copy a mod's own recipe types from its jar data, evaluating neoforge conditions.
Usage: jar_mod_recipes.py <mod> <type> [<type>..] [--apply]. Existing files are kept."""
import json,glob,os,re,sys,zipfile
H=os.path.expanduser('~'); T=H+'/.local/share/horizon/instances/atm10-next/'
mod=sys.argv[1]; types=[a for a in sys.argv[2:] if not a.startswith('-')]; apply='--apply' in sys.argv
items=set(json.load(open(max(glob.glob(T+'.horizon-cache/mod-content/*/items.json'),key=os.path.getmtime))))
tags=set()
for p in glob.glob(T+'horizon-*mods/*.hmod')+glob.glob(H+'/horizon/pending/*.hmod'):
    with zipfile.ZipFile(p) as z:
        for n in z.namelist():
            m=re.match(r'data/([^/]+)/tags/item/(.+)\.json$',n)
            if m and json.loads(z.read(n)).get('values'): tags.add(f'{m[1]}:{m[2]}')
            m=re.match(r'data/([^/]+)/horizon/item/(.+)\.json$',n)
            if m: items.add(f'{m[1]}:{m[2]}')
root=f'{H}/hzn/_upstream/{mod}'
for f in glob.glob(root+'/data/*/horizon/item/*.json'): items.add(mod+':'+os.path.basename(f)[:-5])
for f in glob.glob(root+'/data/*/horizon/block/*.json'): items.add(mod+':'+os.path.basename(f)[:-5])
J=f'{H}/hzn/_jars/{mod}'
def cond(c):
    t=c['type']
    if t=='neoforge:not': return not cond(c['value'])
    if t=='neoforge:tag_empty': return c['tag'] not in tags
    if t=='neoforge:item_exists': return c['item'] in items
    if t=='neoforge:mod_loaded': return any(i.startswith(c['modid']+':') for i in items)
    if t in('neoforge:and','neoforge:or'): return (all if t.endswith('and') else any)(cond(v) for v in c['values'])
    if t=='neoforge:true': return True
    return False
def refs(o):
    if isinstance(o,dict):
        for k,v in o.items():
            if k=='tag' and isinstance(v,str): yield v in tags, '#'+v
            elif k in('item','id') and isinstance(v,str): yield v in items, v
            elif k!='components': yield from refs(v)
    elif isinstance(o,list):
        for v in o: yield from refs(v)
add=0; skipped=[]
for f in sorted(glob.glob(J+'/data/*/recipe/**/*.json',recursive=True)):
    d=json.load(open(f))
    if d.get('type') not in types: continue
    rel=f[len(J)+1:]
    if os.path.exists(root+'/'+rel): continue
    if not all(cond(c) for c in d.pop('neoforge:conditions',[])): skipped.append((rel,'condition')); continue
    missing=[n for ok,n in refs(d) if not ok]
    if missing: skipped.append((rel,missing[0])); continue
    add+=1
    if apply:
        p=root+'/'+rel; os.makedirs(os.path.dirname(p),exist_ok=True)
        with open(p,'w') as o: json.dump(d,o,indent=2); o.write('\n')
print(mod,'add',add,'skipped',len(skipped))
for s in skipped: print('  ',s[0].split('/recipe/')[1],s[1])
