"""battery-test.py: charges three nitro batteries in energy cells (the last 100 MFE) and makes the Improbable Probability Device of them. World open, sky platform at y 119."""
import sys,os,time
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import importlib; ct=importlib.import_module("craft-test"); hz,c=ct.hz,ct.c
hz("close"); c("/clear"); c("/tp @s 1.5 120 -2")
for x in (0,2):
    c(f"/setblock {x} 120 0 minecraft:air"); c(f"/setblock {x} 120 0 powah:energy_cell_nitro"); c(f"/data merge block {x} 120 0 {{energy:2100000000}}")
bat="powah:battery_nitro[powah:energy_stored=1900000000L]"
for x,s in ((0,0),(0,1),(2,0)): print(c(f"/item replace block {x} 120 0 container.{s} with {bat}")[:90])
time.sleep(12)
for x in (0,2): print(c(f"/data get block {x} 120 0")[:420])
for x,ns in ((0,(300,301)),(2,(300,))):
    hz("interact",x,120,0); time.sleep(.8)
    for n in ns: hz("click-slot",n,"shift")
    hz("close"); time.sleep(.3)
time.sleep(1); inv=hz("inventory"); have=[(s["slot"],s.get("components")) for s in inv["hotbar"]+inv["main"] if s.get("item")=="powah:battery_nitro"]; print(have)
c("/setblock 0 120 0 minecraft:air"); c("/setblock 0 120 0 minecraft:crafting_table")
need={100:"mekanism:pellet_antimatter",106:"enderio:vibrant_capacitor_bank",103:"megacells:cell_component_16m",105:"rftoolsutility:flight_module",108:"oritech:large_storage_block",102:"mekanism:pellet_antimatter"}
for i,(cell,it) in enumerate(need.items()): c(f"/item replace entity @s inventory.{i+10} with {it}")
hz("interact",0,120,0); time.sleep(.8)
for i,cell in enumerate(need): hz("click-slot",9+10+i); hz("click-slot",cell)
for cell,(s,_) in zip((101,104,107),have): hz("click-slot",s); hz("click-slot",cell)
time.sleep(.5); print("grid",[(s["slot"],s.get("item")) for s in hz("screen")["slots"] if 100<=s["slot"]<=200 and s.get("item")])
hz("click-slot",200,"shift"); time.sleep(.5); hz("close"); time.sleep(1); n=hz("inventory")["counts"]; print("after:",n); print("PASS" if n=={"allthetweaks:improbable_probability_device":1} else "FAIL")
