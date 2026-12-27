"""star-bits.py [name…]: small star steps that only code makes, done as a player would. World open, sky platform at y 119."""
import sys,os,time,importlib,json
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
ct=importlib.import_module("craft-test"); hz,c=ct.hz,ct.c
def inv():
    d=hz("inventory"); return [(s["slot"],s["item"],s.get("count"),s.get("components")) for s in d["hotbar"]+d["main"] if s.get("item")]
def clear(*pos):
    if "dead" in str(hz("use-item")): hz("respawn"); time.sleep(3)
    hz("close"); c("/gamemode creative"); c("/clear"); c("/kill @e[type=!player,distance=..20]")
    c("/fill -1 120 -1 4 123 2 minecraft:air"); c("/fill -1 119 -1 4 119 2 minecraft:stone")
def give(slot,item,n=1): return c(f"/item replace entity @s hotbar.{slot} with {item} {n}")
def craft(*items):
    clear(); c("/setblock 0 120 0 minecraft:crafting_table"); c("/tp @s 0.5 120 -2")
    for i,it in enumerate(items): give(i,it)
    hz("interact",0,120,0); time.sleep(.8)
    for i in range(len(items)): hz("click-slot",i); hz("click-slot",100+i)
    time.sleep(.6); hz("click-slot",200,"shift"); time.sleep(.4); hz("close"); time.sleep(.8); return inv()
def mob(kind,nbt="{NoAI:1b}"):
    print(c(f"/summon {kind} 1.5 120 0.5 {nbt}")[:100]); time.sleep(1.5)
    e=[x for x in hz("entities",8)["entities"] if x["type"]==f"minecraft:{kind}"]; return e[0]["id"] if e else None
def terminal():
    r=craft("ae2:wireless_crafting_terminal","ae2wtlib:wireless_pattern_access_terminal"); print("two terminals ->",r)
    r=craft("ae2:wireless_crafting_terminal","ae2wtlib:wireless_pattern_encoding_terminal"); print("two terminals ->",r)
def pearl():
    clear(); c("/tp @s 1.5 120 -1.5"); give(0,"powah:aerial_pearl",2); hz("select",1); e=mob("zombie","{NoAI:1b,PersistenceRequired:1b}"); hz("look-at","entity",e); time.sleep(.3); print(str(hz("interact-entity",e))[:300]); time.sleep(1); print("pearl on zombie ->",inv(),"zombies left",len([x for x in hz("entities",8)["entities"] if "zombie" in x["type"]]))
def syringe():
    clear(); c("/tp @s 1.5 120 -2"); give(0,"rftoolsutility:syringe"); hz("select",1); e=mob("cow","{NoAI:1b,Health:10000f}")
    for _ in range(11): hz("attack",e); time.sleep(.7)
    time.sleep(.5); print("syringe ->",inv(),[x["type"] for x in hz("entities",8)["entities"]])
def timefluid():
    clear(); c("/tp @s 1.5 120 -2"); print(c("/setblock 1 120 1 justdirethings:polymorphic_fluid_source")); c('/summon item 1.5 121 1.5 {Item:{id:"justdirethings:time_crystal",count:1}}'); time.sleep(4); print("time crystal in fluid ->",hz("block",1,120,1).get("state")); give(0,"minecraft:bucket"); hz("select",1); hz("look-at",1.5,120.5,1.5); time.sleep(.3); hz("use-item"); time.sleep(.8); print(inv())
def chamber():
    clear(); c("/tp @s 0.5 120 -2"); c("/setblock 0 120 0 hostilenetworks:sim_chamber")
    print(c("/item replace block 0 120 0 container.0 with hostilenetworks:data_model[hostilenetworks:data_model=\"hostilenetworks:wither\",hostilenetworks:data=1254]")[:160])
    print(c("/item replace block 0 120 0 container.1 with hostilenetworks:prediction_matrix 64")[:160]); print(c("/data merge block 0 120 0 {energy:2000000}")[:100])
    for _ in range(6): time.sleep(10); print(c("/data get block 0 120 0")[:700])
def data(x,y,z): return c(f"/data get block {x} {y} {z}")
def state(x,y,z): return hz("block",x,y,z).get("state")
def grains():
    clear(); c("/tp @s 3.5 120 -2"); c("/setblock 3 119 0 allthecompressed:obsidian_1x"); give(0,"minecraft:flint_and_steel"); hz("select",1); hz("look-at",3.5,119.95,.5); hz("interact",3,119,0); print("fire",state(3,120,0))
    time.sleep(17); print("after 17 s",state(3,120,0),state(3,119,0),[ (x["type"],x.get("item"),x.get("count")) for x in hz("entities",8)["entities"]],inv())
def goo():
    clear(); c("/tp @s 1.5 122 -3")
    for p in ("0 120 0","2 120 0","1 120 1","1 121 0"): c(f"/setblock {p} minecraft:iron_block")
    c("/setblock 1 120 -1 justdirethings:coalblock_t3"); c("/setblock 1 120 0 justdirethings:gooblock_tier4[alive=true]"); t=time.time()
    for _ in range(10): time.sleep(3); print(round(time.time()-t),state(0,120,0),state(2,120,0),state(1,120,1),state(1,121,0),state(1,120,-1),state(1,120,0))
def crystal():
    clear(); c("/tp @s 1.5 122 -3"); c("/gamerule random_tick_speed 300"); B="justdirethings:time_crystal_budding_block"
    c(f"/setblock 1 121 0 {B}[stage=0]"); time.sleep(4); print("overworld",state(1,121,0)); c(f"/setblock 1 121 0 {B}[stage=1]"); time.sleep(4); print("stage 1 stays",state(1,121,0))
    c(f"/setblock 1 121 0 {B}[stage=3]"); 
    for _ in range(5): time.sleep(4); print(state(1,121,0),[state(*p) for p in ((0,121,0),(2,121,0),(1,121,1),(1,121,-1),(1,122,0),(1,120,0))])
    c("/gamerule random_tick_speed 3")
def crusher():
    clear(); c("/tp @s 0.5 120 -2"); c("/setblock 0 120 0 excessive_utilities:crusher"); print(c("/item replace block 0 120 0 container.0 with minecraft:allium 3")[:90]); c("/data merge block 0 120 0 {energy:9000}"); time.sleep(5); print(data(0,120,0)[:400]); time.sleep(30); print(data(0,120,0)[:400]); hz("interact",0,120,0); time.sleep(1); print(str(hz("screen"))[:300])
def presshopper():
    clear(); c("/tp @s 0.5 120 -3"); c("/setblock 0 120 0 extendedcrafting:compressor"); c("/setblock 0 121 0 minecraft:hopper"); c("/data merge block 0 120 0 {energy:9000000}")
    c("/item replace block 0 121 0 container.0 with minecraft:iron_ingot 64"); c("/item replace block 0 121 0 container.1 with extendedcrafting:ultimate_catalyst 1"); time.sleep(32); print(data(0,120,0)[:500]); print(data(0,121,0)[:300])
def sieve():
    clear(); c("/tp @s 0.5 120 -1.2"); c("/setblock 0 120 0 exdeorum:oak_sieve"); give(0,"exdeorum:flint_mesh"); give(1,"minecraft:gravel",8); hz("select",1); hz("interact",0,120,0); time.sleep(.4); hz("select",2); hz("interact",0,120,0); time.sleep(.4)
    for n in range(1,12): hz("interact",0,120,0); time.sleep(.3); print(n,data(0,120,0)[34:200])
def ultimate():
    import glob
    names=sorted({json.load(open(f)).get("id") or "extendedcrafting:"+os.path.basename(f)[:-5] for f in glob.glob(os.path.expanduser("~/.local/share/horizon/instances/atm10/config/extendedcrafting/singularities/*.json")) if json.load(open(f)).get("enabled",True) and json.load(open(f)).get("inUltimateSingularity",True)})
    print(len(names),names); clear(); c("/tp @s 0.5 120 -2"); c("/setblock 0 120 0 extendedcrafting:ultimate_table")
    for i,n in enumerate(names): r=c(f'/item replace block 0 120 0 container.{i} with extendedcrafting:singularity[extendedcrafting:singularity_id="{n}"]'); "eplaced" in r or print(r[:120])
    time.sleep(1); print("result slot",[x for x in [data(0,120,0)[-300:]]]); hz("interact",0,120,0); time.sleep(1); hz("click-slot",381,"shift"); time.sleep(.5); hz("close"); time.sleep(.5); print(inv())
def kill(kind,item):
    clear(); c("/tp @s 1.5 120 -4"); c("/gamemode survival"); print(c(f"/summon {kind} 1.5 121 6.5 {{NoAI:1b}}")[:120]); time.sleep(2); e=[x for x in hz("entities",60)["entities"] if x["type"]==kind]; print([(x["id"],x.get("health")) for x in e])
    print(c(f"/damage @e[type={kind},limit=1] 100000 minecraft:player_attack by @s")[:120]); time.sleep(14); print([(x.get("item"),[round(v) for v in x["pos"]]) for x in hz("entities",60,"item")["entities"]],inv())
def tribute(): kill("ars_nouveau:wilden_boss","")
def dragon(): kill("minecraft:ender_dragon","")
def precision():
    clear(); c("/tp @s 0.5 120 -3"); c("/setblock 1 120 0 create:depot"); c("/setblock 1 122 0 create:deployer[facing=down,axis_along_first=true]")
    for m in ("0 122 0 create:creative_motor[facing=east]","2 122 0 create:creative_motor[facing=west]"): c("/setblock "+m)
    time.sleep(1); print(data(1,122,0)[:300])
    give(0,"create:golden_sheet"); hz("select",1); hz("interact",1,120,0,"up"); time.sleep(.5); print("depot",data(1,120,0)[:260])
    for n in range(15):
        it=("create:cogwheel","create:large_cogwheel","minecraft:iron_nugget")[n%3]; c(f"/item replace block 1 122 0 container.0 with {it} 8"); time.sleep(3.2)
        if n<4 or n>12: print(n,it,data(1,120,0)[34:420]," | held",data(1,122,0)[34:200])
def polonium():
    clear(); c("/tp @s 0.5 120 -3"); c("/time set noon"); c("/setblock 1 120 0 mekanism:solar_neutron_activator"); time.sleep(1); print(data(1,120,0)[:400])
    print(c('/data merge block 1 120 0 {input_chemical:"mekanism:nuclear_waste",input_amount:5000}')[:80]); time.sleep(6); print(data(1,120,0)[:500])
def around(kind="",r=16): return [(x["type"],x.get("item"),x.get("count"),x.get("health")) for x in hz("entities",r)["entities"] if kind in x["type"]]
def altar():
    "unobtainium seeds on the infusion altar, planted, ripened, harvested"
    clear(); c("/fill -6 120 -6 8 126 8 minecraft:air"); c("/fill -6 119 -6 8 119 8 minecraft:stone"); c("/tp @s 0.5 121 -5"); c("/setblock 0 120 0 mysticalagriculture:infusion_altar")
    for n,(x,z) in enumerate(((3,0),(0,3),(-3,0),(0,-3),(2,2),(2,-2),(-2,2),(-2,-2))):
        c(f"/setblock {x} 120 {z} mysticalagriculture:infusion_pedestal"); c(f"/item replace block {x} 120 {z} container.0 with "+("allthemodium:unobtainium_block" if n<4 else "mysticalagradditions:insanium_essence"))
    c("/item replace block 0 120 0 container.0 with mysticalagriculture:prosperity_seed_base"); c("/setblock 0 121 0 minecraft:redstone_block"); time.sleep(8); print("altar",data(0,120,0)[-300:]); print("pedestal",data(3,120,0)[-120:])
    c("/setblock 0 121 0 minecraft:air"); c("/clear"); hz("interact",0,120,0); time.sleep(.6); print("taken",inv())
    c("/setblock 5 120 5 minecraft:farmland[moisture=7]"); c("/tp @s 5.5 121 3"); give(0,"mysticalagriculture:unobtainium_seeds"); give(1,"mysticalagriculture:mystical_fertilizer",8); hz("select",1); hz("interact",5,120,5,"up"); time.sleep(.5); print("planted",state(5,121,5)); hz("select",2); hz("interact",5,121,5); time.sleep(.6); print("fertilized",state(5,121,5)); c("/gamemode survival"); c("/clear"); hz("break",5,121,5); time.sleep(1.5); hz("collect"); print("harvest",inv())
def witch():
    clear(); c("/tp @s 1.5 122 -3"); c("/fill 0 119 0 2 120 2 minecraft:stone"); c("/setblock 1 120 1 exdeorum:witch_water"); print("pool",state(1,120,1))
    c('/summon minecraft:villager 1.5 120.2 1.5 {VillagerData:{type:"minecraft:plains",profession:"minecraft:cleric",level:2}}'); time.sleep(3); print("cleric ->",around("")); c("/kill @e[type=!player,distance=..20]"); time.sleep(1)
    c("/summon minecraft:skeleton 1.5 120.2 1.5"); time.sleep(3); print("skeleton ->",around("")); c("/kill @e[type=!player,distance=..20]")
    c("/fill 0 120 0 2 120 2 minecraft:air"); c("/fill -1 119 -1 6 119 3 minecraft:stone"); c("/setblock 1 120 1 exdeorum:witch_water"); c("/setblock 4 120 1 minecraft:lava"); time.sleep(8); print("witch water and lava",[state(x,120,1) for x in range(1,5)])
def swapper():
    "time crystal block carried through the dimensions by two advanced swappers"
    clear(); c("/tp @s 1.5 121 -2"); J="justdirethings:blockswappert2"
    c("/forceload add 0 0 16 16"); c("/execute in minecraft:the_nether run forceload add 0 0 16 16"); print(c(f"/setblock 1 120 0 {J}[facing=up]")); print(c(f"/execute in minecraft:the_nether run setblock 1 120 0 {J}[facing=up]")[:200]); print(data(1,120,0)[:500])
def hive():
    clear(); c("/tp @s 1.5 120 -2"); c("/setblock 1 120 0 productivebees:advanced_oak_beehive"); hz("interact",1,120,0); time.sleep(1); print("hive screen",str(hz("screen"))[:400]); hz("screenshot",os.path.expanduser("~/horizon/work/hive.png")); hz("close")
    c('/item replace entity @s hotbar.0 with productivebees:bee_cage'); print(state(1,120,0),data(1,120,0)[:300])
def sievetin():
    "metal pieces out of the sieve (their recipes have tag conditions)"
    clear(); c("/tp @s 0.5 120 -1.2"); c("/setblock 0 120 0 exdeorum:oak_sieve"); give(0,"exdeorum:netherite_mesh"); give(1,"minecraft:gravel",64); hz("select",1); hz("interact",0,120,0); hz("select",2); c("/gamemode survival")
    for n in range(200): hz("interact",0,120,0)
    hz("collect"); time.sleep(1); print(inv()); print(around("item"))
if __name__=="__main__":
    for n in sys.argv[1:] or ["terminal","pearl","syringe","timefluid"]: print("==",n); globals()[n]()
