"""missing_looks.py [mod]: every blockstate / item definition -> model -> texture of the Sky profile whose file is not there (the engine's log stops after 100 lines)."""
import json,pathlib,re,sys,zipfile,collections
R=pathlib.Path.home()/".local/share/horizon/instances/atm10-to-the-sky"; V=pathlib.Path.home()/".local/share/horizon-launcher/versions/nightly-2026-12-23-4d72ee1/.local/horizon-client/26.4.1"
A={}; own={}
for z in [p for p in list(R.glob("jars/*.jar"))+list(R.glob("horizon-*mods/*.hmod")) if zipfile.is_zipfile(p)]:
    zf=zipfile.ZipFile(z)
    for n in zf.namelist():
        if n.startswith("assets/"): A[n]=(zf,n)
van={str(p.relative_to(V)) for p in (V/"assets").rglob("*") if p.is_file() or p.is_symlink()} if (V/"assets").exists() else set()
print("files",len(A),"vanilla",len(van))
def J(n):
    if n in A:
        try: return json.loads(A[n][0].read(n))
        except ValueError: return None
    if n in van: return json.load(open(V/n))
def loc(i,kind,ext): ns,_,p=i.rpartition(":"); return f"assets/{ns or 'minecraft'}/{kind}/{p}{ext}"
def there(n): return n in A or n in van
def models(o):
    if isinstance(o,dict):
        for k,v in o.items():
            if k=="model" and isinstance(v,str): yield v
            else: yield from models(v)
    elif isinstance(o,list):
        for v in o: yield from models(v)
bad=collections.defaultdict(set); seen={}
def check(m,owner):
    if m in seen:
        for x in seen[m]: bad[owner].add(x)
        return
    seen[m]=out=[]; n=loc(m,"models",".json"); tx={}; cur=m; hop=0
    if m.startswith("builtin/") or m.startswith("minecraft:builtin/"): return
    first=J(n)
    if first is None: out.append(f"no model {m}")
    while cur and hop<12:
        d=J(loc(cur,"models",".json")); hop+=1
        if not isinstance(d,dict): break
        for k,v in (d.get("textures") or {}).items(): tx.setdefault(k,v)
        for sub in models({k:v for k,v in d.items() if k not in("textures","parent","overrides")}): check(sub,owner)
        cur=d.get("parent")
    for k,v in tx.items():
        if isinstance(v,dict): v=v.get("sprite") or ""
        if isinstance(v,str) and v and not v.startswith("#") and not there(loc(v,"textures",".png")): out.append(f"no texture {v}")
    for x in out: bad[owner].add(x)
only=sys.argv[1:]
for n in list(A):
    p=n.split("/")
    if len(p)>3 and p[2] in("blockstates","items") and n.endswith(".json") and (not only or p[1] in only):
        d=J(n)
        for m in set(models(d)) if d else (): check(m,p[1])
for k,v in sorted(bad.items(),key=lambda e:-len(e[1])): print(len(v),k,sorted(v)[:6 if not only else 400])
