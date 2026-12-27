"""gallery.py <name> <block>...: places blocks in the running game, photographs each and its window; one sheet ~/horizon/shots/gallery_<name>.png and what the engine said."""
import sys,os,time,importlib
from PIL import Image,ImageDraw
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
ct=importlib.import_module("craft-test"); hz,c=ct.hz,ct.c
S=os.path.expanduser("~/horizon/shots/"); os.makedirs(S,exist_ok=True)
name,blocks=sys.argv[1],sys.argv[2:]; W,H=400,250; N=4; tiles=[]
hz("close"); c("/gamemode creative"); c("/time set noon"); c("/weather clear"); c("/gamerule advance_time false")
for f in ("/fill -6 120 -6 8 126 8 minecraft:air","/fill -9 119 -9 9 119 9 minecraft:smooth_stone","/clear","/kill @e[type=!player,distance=..30]"): c(f)
for b in blocks:
    b,_,face=b.partition("@"); c("/setblock 0 120 0 minecraft:air"); r=c(f"/setblock 0 120 0 {b}"); c("/tp @s 2.4 120 -1.9 40 25"); hz("look",40,25); time.sleep(1); hz("screenshot",S+"_w.png")
    hz("interact",0,120,0); time.sleep(.8); s=hz("screen"); hz("mouse-move",0,0); hz("screenshot",S+"_m.png"); slots=[x for x in s.get("slots",[]) if x["slot"]>=300 and x["slot"] not in range(560,565)]
    print(b,"|",r[:60],"| screen",s.get("screen"),"slots",len(slots),[x.get("label") for x in s.get("buttons",[])][:6]); hz("close"); time.sleep(.2)
    w=Image.open(S+"_w.png").convert("RGB"); tiles.append((b,w.crop((w.width//2-240,w.height//2-150,w.width//2+240,w.height//2+150))))
    if s.get("screen") not in ("playing",None): m=Image.open(S+"_m.png").convert("RGB"); tiles.append((b+" window",m.crop((m.width//2-240,m.height//2-190,m.width//2+320,m.height//2+190))))
out=Image.new("RGB",(N*W,((len(tiles)+N-1)//N)*(H+14))); d=ImageDraw.Draw(out)
for i,(t,im) in enumerate(tiles): x,y=i%N*W,i//N*(H+14); im.thumbnail((W,H)); out.paste(im,(x,y+13)); d.text((x+3,y+1),t)
out.save(S+f"gallery_{name}.png"); print(S+f"gallery_{name}.png",out.size)
