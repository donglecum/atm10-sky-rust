#!/usr/bin/env python3
"""sky_jars.py <mods folder> [--get]: jars of Sky's own mod list that are missing in the folder (by SHA-1); --get fetches exact matches from Modrinth"""
import hashlib, json, os, pathlib, sys, urllib.request
L = json.load(open(os.path.expanduser("~/horizon/work/sky/config/crash_assistant/modlist.json"), encoding="utf-8-sig")); D = pathlib.Path(sys.argv[1])
have = {hashlib.sha1(p.read_bytes()).hexdigest(): p.name for p in D.iterdir() if ".jar" in p.name}
L = {k: v for k, v in L.items() if isinstance(v, dict) and v.get("modrinthHash")}
miss = {k: v for k, v in L.items() if v["modrinthHash"] not in have}
print(len(L), "listed,", len(have), "here,", len(miss), "missing;", "not on the list:", sorted(n for h, n in have.items() if h not in {v["modrinthHash"] for v in L.values()}))
for k, v in sorted(miss.items()):
    got = ""
    if "--get" in sys.argv:
        ask = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "sky-jars/1.0"}), timeout=60).read()
        try:
            f = next(f for f in json.loads(ask(f"https://api.modrinth.com/v2/version_file/{v['modrinthHash']}?algorithm=sha1"))["files"] if f["hashes"]["sha1"] == v["modrinthHash"])
            b = ask(f["url"]); ok = hashlib.sha1(b).hexdigest() == v["modrinthHash"]; got = "fetched" if ok else "WRONG HASH"
            if ok: (D / os.path.basename(k)).write_bytes(b)
        except Exception as e: got = f"no: {e}"
    print(" ", k, v["modId"], got)
