#!/usr/bin/env python3
"""references.py [folder with the pack's jars ...]: where to read how each mod of mods.lock.json behaves -> tracker/REFERENCES.md.
Project page and wiki link come from Modrinth by checksum; guide books are found inside the jars (assets/ and data/ only).
Source code links are left out on purpose: nobody reads the original code."""
import collections, glob, json, os, re, sys, urllib.parse, urllib.request, zipfile
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); mods = json.load(open(R + "/mods.lock.json"))["mods"]
def ask(u, body=None):
    q = urllib.request.Request(u, data=json.dumps(body).encode() if body else None, headers={"User-Agent": "references.py", "Content-Type": "application/json"}); return json.load(urllib.request.urlopen(q, timeout=60))
sha = [m["sha1"] for m in mods if m["sha1"]]; ver = {}
for i in range(0, len(sha), 100): ver |= ask("https://api.modrinth.com/v2/version_files", {"hashes": sha[i:i+100], "algorithm": "sha1"})
ids = sorted({v["project_id"] for v in ver.values()}); pro = {}
for i in range(0, len(ids), 80): pro |= {p["id"]: p for p in ask("https://api.modrinth.com/v2/projects?ids=" + urllib.parse.quote(json.dumps(ids[i:i+80])))}
jars = {os.path.basename(p): p for d in sys.argv[1:] for p in glob.glob(d + "/*.jar")}
byid = {}
for f, p in jars.items():  # another build of the same mod has the same book
    try: byid.setdefault(re.search(r'(?m)^\s*modId\s*=\s*"([^"]+)"', zipfile.ZipFile(p).read("META-INF/neoforge.mods.toml").decode("utf-8", "ignore"))[1], p)
    except (KeyError, TypeError, zipfile.BadZipFile): pass
KIND = {"patchouli_books": "Patchouli book", "modonomicon": "Modonomicon book", "ae2guide": "GuideME", "guides": "GuideME", "guide": "guide pages", "guidebook": "guide pages", "books": "Oracle book", "ponder": "Ponder scenes", "manual": "manual", "docs": "docs", "wiki": "wiki pages"}
out = []; n = collections.Counter()
for m in mods:
    if not m["id"] or m["id"] in ("neoforge",): continue
    p = pro.get(ver.get(m["sha1"], {}).get("project_id"), {}); wiki = p.get("wiki_url") or ""; page = f"https://modrinth.com/mod/{p['slug']}" if p else ""
    if re.search(r"github\.com/[^/]+/[^/]+/?($|tree|blob)", wiki): wiki = ""
    g = collections.Counter()
    if m["file"] in jars or m["id"] in byid:
        with zipfile.ZipFile(jars.get(m["file"]) or byid[m["id"]]) as z:
            for f in z.namelist():
                q = f.split("/")
                if len(q) > 3 and q[0] in ("assets", "data"):
                    for i, d in enumerate(q[2:4], 2):
                        if d in KIND and not f.endswith((".png", "/", ".ogg")) and (d != "books" or "oracle" in f): g[(KIND[d], "/".join(q[:i+1]))] += 1; break
    n["page"] += bool(page); n["wiki"] += bool(wiki); n["guide"] += bool(g)
    out.append(f"| `{m['id']}` | {m['name']} | " + " · ".join(([f"[wiki]({wiki})"] if wiki else []) + [f"[Modrinth]({page})" if page else f"[CurseForge search](https://www.curseforge.com/minecraft/search?class=mc-mods&search={urllib.parse.quote(m['name'] or m['id'])})"]) + " | " + "<br>".join(f"{k}: `{d}` ({c} files)" for (k, d), c in g.most_common(3)) + " |")
open(R + "/tracker/REFERENCES.md", "w").write("# Where to read how each mod behaves\n\nMade by `scripts/references.py`; do not edit. The guide book inside the jar is the best source: it belongs to exactly our version. Wikis and videos often show another version: check every number in the running original.\nNever follow a link to source code.\n\n| Id | Mod | Pages | Guide inside the jar |\n|---|---|---|---|\n" + "\n".join(out) + "\n"); print(dict(n), len(out))
