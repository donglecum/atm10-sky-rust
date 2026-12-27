"""find_sprite.py: finds frames of bars and tanks (cut from a mod's gui picture) in the original's menu screenshots, exact to the pixel; written for Actually Additions, change B, S and the top heights for another mod."""
from PIL import Image, ImageChops, ImageStat
import pathlib,re
B="mods-src/_upstream/actuallyadditions/"; G=Image.open(B+"assets/actuallyadditions/textures/gui/gui_inventory.png").convert("RGB")
S={"fluid":(1,172,17,255),"energy":(19,172,35,255)}; T={k:G.crop(v) for k,v in S.items()}
src=open(B+"src/gui.rs").read(); top={}
for m in re.finditer(r'((?:"\w+"(?: \| )?)+) => Layout \{\s*texture: "\w+", top: ([\d.]+)',src):
    for n in re.findall(r'"(\w+)"',m[1]): top[n]=float(m[2])
for f in sorted(pathlib.Path("tracker/java/shots/actuallyadditions").glob("*.menu.png")):
    n=f.name[:-9]
    if n not in top: continue
    im=Image.open(f).convert("RGB"); W,H=im.size; g=im.resize((W//2,H//2),0); gw,gh=g.size
    ox=(gw-176)//2; o=[]
    for k,t in T.items():
        t1=t.crop((0,20,16,40))
        for x in range(ox,ox+161):
            for y in range(gh//2-100,gh//2-60):
                p=g.crop((x,y+20,x+16,y+40))
                if max(ImageStat.Stat(ImageChops.difference(p,t1)).mean)<2.5:
                    d=max(ImageStat.Stat(ImageChops.difference(g.crop((x,y,x+16,y+83)),t)).mean); o.append((round(d,1),k,x-ox-1,y-(gh-int(top[n])-86)//2-1))
    o.sort(); print(n,top[n],g.size,[v for i,v in enumerate(o) if v[0]<2.5 and not any(abs(v[2]-w[2])<4 and w[0]<=v[0] for w in o[:i])])
