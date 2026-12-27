import json,subprocess,os,sys,time
HZ=os.path.expanduser("~/horizon/bin/hz"); env=dict(os.environ,HZ_PIN="4d72ee1")
def hz(*a):
    t=subprocess.run(["timeout","30",HZ,*map(str,a)],capture_output=True,text=True,env=env).stdout
    try: return json.loads(t)
    except ValueError: return {"raw":t[:300]}
def c(s): return " | ".join(hz("command",s).get("chat",[]))
import glob
P="mods-src/skypack/data/skypack/recipe/"
def one(x): 
    x=x[0] if isinstance(x,list) else x
    return x
def test(out):
    f=next((f for f in glob.glob(P+"**/*.json",recursive=True) if json.load(open(f)).get("result",{}) and isinstance(json.load(open(f))["result"],dict) and json.load(open(f))["result"].get("id")==out),None)
    if not f: return print(out,"NO RECIPE FILE")
    d=json.load(open(f)); hz("close"); c("/clear"); c("/setblock 0 120 0 minecraft:air"); c("/setblock 0 120 0 minecraft:crafting_table"); hz("look-at",.5,120.5,.5)
    slots={}; hb=0
    cells=[(y*3+x,d["key"][k]) for y,row in enumerate(d["pattern"]) for x,k in enumerate(row) if k!=" "]
    bad=[]
    for n,(cell,i) in enumerate(cells):
        i=one(i); comp={}
        if isinstance(i,dict): comp=i.get("components",{}); i=i.get("items") or i.get("base") or one(i.get("children"))
        a=i+("["+",".join(f"{k}={json.dumps(v)}" for k,v in comp.items())+"]" if comp else "")
        r=c(f"/item replace entity @s hotbar.{n} with {a}")
        if "eplac" not in r: bad.append((a,r[:120]))
        slots[cell]=n
    hz("interact",0,120,0); time.sleep(.8); s=hz("screen")
    ss=s.get("slots",[])
    return cells,slots,bad,ss
if __name__=="__main__":
    r=test(sys.argv[1]); print(r[2]); pass
    cells,slots,bad,ss=r
    # move each hotbar item into its cell; hotbar has 9 places
    for cell,n in slots.items(): hz("click-slot",n); hz("click-slot",100+cell); 
    time.sleep(.6); s=hz("screen")["slots"]; print("grid",[ (x["slot"],x.get("item")) for x in s if 100<=x["slot"]<=200 and x.get("item")])
    hz("click-slot",200,"shift"); time.sleep(.6); s=hz("screen")["slots"]; print("AFTER",[ (x["slot"],x.get("item"),x.get("count")) for x in s if x.get("item")])
