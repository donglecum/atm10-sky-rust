#!/usr/bin/env python3
"""check_startup_data.py <mod folder>...: pre-pack checks for the data/assets mistakes that
show up as start-up noise in a Horizon log (run before pack-mod.py; no game needed).

Reports:
  advancement   a non-root advancement with display.background (world refuses it)
  worldgen      an old `config` wrapper / removed feature type in worldgen/feature
  pool-weight   template pool weight outside 1..150
  loader        model JSON with a custom loader Horizon does not know
  model         blockstate/item model or model parent/texture file missing
  texture       missing texture file, or a PNG whose zlib rows do not match its IHDR
  tag           tag entry (required) naming a missing mod id/damage type, or banned ids
  .-print       no; see stdout
"""
import glob, json, os, re, struct, sys, zlib, zipfile

JAR = os.path.expanduser('~/.local/share/horizon-launcher/minecraft/versions/26.4.1/26.4.1.jar')
VANILLA = set()
if os.path.exists(JAR):
    with zipfile.ZipFile(JAR) as z:
        VANILLA = set(z.namelist())
VAN_ITEMS = {n[len('assets/minecraft/items/'):-5] for n in VANILLA if n.startswith('assets/minecraft/items/') and n.endswith('.json')}
VAN_TAGS = {n for n in VANILLA if n.startswith('data/minecraft/tags/') and n.endswith('.json')}

def files(root, pattern='**/*.json'):
    for p in glob.glob(os.path.join(root, pattern), recursive=True):
        rel = os.path.relpath(p, root).split(os.sep)
        if any(x in ('target', '.git', '.horizon', '_jars', 'reference') for x in rel):
            continue
        yield p

def read(p):
    try: return json.load(open(p, encoding='utf-8'))
    except Exception: return None

def main():
    folders = [os.path.abspath(a) for a in sys.argv[1:]]
    if not folders:
        print(__doc__); return 2
    # namespace -> package root (the folder whose assets/<ns> or data/<ns> holds it)
    pkg_root = {}
    for d in folders:
        if not os.path.isdir(d): continue
        for top in ('assets', 'data'):
            base = os.path.join(d, top)
            if os.path.isdir(base):
                for ns in os.listdir(base):
                    if os.path.isdir(os.path.join(base, ns)):
                        pkg_root.setdefault(ns, d)
    # all tags present: data/<ns>/tags/<kind>/<path>.json (nested kind kept)
    tags = {}
    for d in folders:
        for p in files(d, '**/tags/**/*.json'):
            m = re.search(r'/tags/([^/]+)/(.+)\.json$', p)
            if m: tags.setdefault(m.group(1), set()).add(m.group(2))
            if re.search(r'/data/([^/]+)/tags/([^/]+)/(.+)\.json$', p):
                pass
    # tag ids as ns:path per kind
    tag_ids = {}
    for d in folders:
        for top in ('data',):
            for nsdir in glob.glob(os.path.join(d, top, '*')):
                if not os.path.isdir(nsdir): continue
                ns = os.path.basename(nsdir)
                for p in files(nsdir, 'tags/**/*.json'):
                    m = re.search(r'/tags/([^/]+)/(.+)\.json$', p)
                    if m: tag_ids.setdefault(m.group(1), set()).add(ns + ':' + m.group(2))
    def have_tag(kind, ident):
        if ident in tag_ids.get(kind, ()): return True
        return ('data/minecraft/tags/%s/%s.json' % (kind, ident.split(':',1)[-1])) in VAN_TAGS
    # declared item/block ids
    items = set('minecraft:'+x for x in VAN_ITEMS)
    blocks = set()
    for d in folders:
        for p in list(files(d, '**/horizon/item/*.json')) + list(files(d, '**/horizon/block/*.json')):
            m = re.search(r'/data/([^/]+)/horizon/(item|block)/(.+)\.json$', p)
            if not m: continue
            ident = m.group(1) + ':' + m.group(3)
            items.add(ident)
            if m.group(2) == 'block':
                blocks.add(ident)
    issues = []
    def issue(kind, path, msg): issues.append((kind, path, msg))
    for d in folders:
        # advancements backgrounds
        for p in files(d, '**/advancement/**/*.json'):
            v = read(p)
            if isinstance(v, dict) and v.get('parent') and isinstance(v.get('display'), dict) and 'background' in v['display']:
                issue('advancement', p, 'non-root advancement has display.background')
        # tags: banned renamed ids and required mod damage entries without definitions
        for p in files(d, '**/tags/**/*.json'):
            v = read(p)
            if not isinstance(v, dict): continue
            kind = re.search(r'/tags/([^/]+)/', p)
            kind = kind.group(1) if kind else ''
            for e in v.get('values', []):
                ident = e if isinstance(e, str) else (e.get('id') if isinstance(e, dict) else None)
                req = not isinstance(e, dict) or e.get('required', True)
                if not isinstance(ident, str): continue
                if ident == 'minecraft:flowing_water' and kind in ('fluid', 'block'):
                    issue('tag', p, '26.4.1 has no minecraft:flowing_water in fluid tags')
                if ident.startswith('#'):
                    continue
                if not req or ':' not in ident: continue
                if kind == 'damage_type' and ident.split(':')[0] not in ('minecraft',) and not have_tag('damage_type', ident):
                    # damage type definition file rather than tag
                    ns, path = ident.split(':',1)
                    if not any(os.path.exists(os.path.join(x,'data',ns,'damage_type',path+'.json')) for x in folders):
                        issue('tag', p, f'required damage type {ident} has no data/<ns>/damage_type definition')
        # worldgen old config wrappers / feature types
        for p in files(d, '**/worldgen/feature/**/*.json'):
            v = read(p)
            if isinstance(v, dict):
                if 'config' in v: issue('worldgen', p, 'old `config` wrapper (26.4.1 flattens feature config)')
                if v.get('type') in ('minecraft:basalt_columns', 'minecraft:forest_rock'):
                    issue('worldgen', p, f"removed feature type {v.get('type')}")
                if 'firstOctave' in json.dumps(v): issue('worldgen', p, 'old noise firstOctave/amplitudes')
        for p in files(d, '**/worldgen/template_pool/**/*.json'):
            v = read(p)
            if isinstance(v, dict):
                for e in v.get('elements', []):
                    w = e.get('weight', 1) if isinstance(e, dict) else 1
                    if isinstance(w, int) and not (1 <= w <= 150):
                        issue('pool-weight', p, f'weight {w} outside 1..150')
        # growing plants
        for p in files(d, '**/horizon/block/*.json'):
            v = read(p)
            if isinstance(v, dict) and v.get('template') in ('minecraft:kelp','minecraft:cave_vines','minecraft:twisting_vines','minecraft:weeping_vines'):
                if 'growing_plant' not in v:
                    head = os.path.basename(p)[:-5]
                    # body block must be another block file using *_plant template
                    issue('growing-plant', p, 'vanilla growing-plant template without growing_plant pair')
        # models
        for p in files(d, '**/models/**/*.json'):
            v = read(p)
            if not isinstance(v, dict): continue
            loader = v.get('loader')
            if loader and loader not in ('minecraft:obj', 'neoforge:obj'):
                issue('loader', p, f'unknown loader {loader}')
            # resolve parent
            par = v.get('parent')
            if isinstance(par, str) and not par.startswith('#'):
                ns, path = (par.split(':',1) if ':' in par else ('minecraft', par))
                if not any(os.path.exists(os.path.join(x, 'assets', ns, 'models', path + '.json')) for x in folders):
                    if ('assets/%s/models/%s.json' % (ns, path)) not in VANILLA:
                        issue('model', p, f'missing parent {par}')
            # textures
            for key, val in (v.get('textures') or {}).items():
                if not isinstance(val, str) or val.startswith('#'): continue
                ns, path = (val.split(':',1) if ':' in val else ('minecraft', val))
                if not any(os.path.exists(os.path.join(x, 'assets', ns, 'textures', path + '.png')) for x in folders):
                    if (ns == 'minecraft' and path.startswith('trims/')): continue
                    if ('assets/%s/textures/%s.png' % (ns, path)) not in VANILLA:
                        issue('texture', p, f'missing texture {val}')
        # missing block models referenced by blockstates / item models
        for p in files(d, '**/blockstates/*.json'):
            v = read(p)
            if not isinstance(v, dict): continue
            models = [x.get('model') for x in (v.get('variants') or {}).values() if isinstance(x, dict)]
            for part in v.get('multipart') or []:
                ap = part.get('apply') if isinstance(part, dict) else None
                if isinstance(ap, dict): models.append(ap.get('model'))
            for m in models:
                if not isinstance(m, str): continue
                ns, path = (m.split(':',1) if ':' in m else ('minecraft', m))
                if not any(os.path.exists(os.path.join(x, 'assets', ns, 'models', path + '.json')) for x in folders):
                    if ('assets/%s/models/%s.json' % (ns, path)) not in VANILLA:
                        issue('model', p, f'blockstate names missing model {m}')
        for p in files(d, '**/items/*.json'):
            v = read(p)
            if not isinstance(v, dict): continue
            mdl = (v.get('model') or {}).get('model') if isinstance(v.get('model'), dict) else None
            if isinstance(mdl, str):
                ns, path = (mdl.split(':',1) if ':' in mdl else ('minecraft', mdl))
                if not any(os.path.exists(os.path.join(x, 'assets', ns, 'models', path + '.json')) for x in folders):
                    if ('assets/%s/models/%s.json' % (ns, path)) not in VANILLA:
                        issue('model', p, f'item model names missing model {mdl}')
        # recipes: ingredient tags / items
        for p in files(d, '**/recipe/**/*.json'):
            v = read(p)
            if not isinstance(v, dict): continue
            seen = []
            def walk(o, in_result=False):
                if isinstance(o, dict):
                    for k, val in o.items():
                        if k in ('result', 'results', 'output', 'outputs') and not in_result:
                            # still check tag refs (some custom recipe validators do)
                            walk(val, True)
                        elif k in ('conditions', 'neoforge:conditions'):
                            continue
                        else: walk(val, in_result)
                elif isinstance(o, list):
                    for x in o: walk(x, in_result)
                elif isinstance(o, str):
                    if o == 'minecraft:air':
                        issue('recipe', p, 'ingredient names minecraft:air')
                    elif o.startswith('#') and ':' in o:
                        tag = o[1:]
                        kind = 'item'
                        # heuristic: fluid recipes use fluid tag; try item then fluid/block
                        if not (have_tag(kind, tag) or have_tag('fluid', tag) or have_tag('block', tag)):
                            seen.append(tag)
            walk(v)
            for tag in sorted(set(seen)):
                issue('recipe', p, f'unresolved ingredient tag #{tag}')
    # PNG sanity for all textures in folders (cheap structural check)
    for d in folders:
        for p in glob.glob(os.path.join(d, 'assets', '*', 'textures', '**', '*.png'), recursive=True):
            if '/target/' in p or '/.git/' in p: continue
            try:
                b = open(p, 'rb').read()
                if b[:8] != b'\x89PNG\r\n\x1a\n': issue('texture', p, 'not a PNG'); continue
                pos = 8; idat = b''; w = h = bd = ct = interlace = None
                while pos + 8 <= len(b):
                    ln = struct.unpack('>I', b[pos:pos+4])[0]; typ = b[pos+4:pos+8]; data = b[pos+8:pos+8+ln]; pos += 12 + ln
                    if typ == b'IHDR': w, h, bd, ct, _c, _f, interlace = struct.unpack('>IIBBBBB', data)
                    elif typ == b'IDAT': idat += data
                    elif typ == b'IEND': break
                if ct is None: issue('texture', p, 'PNG has no IHDR'); continue
                ch = {0:1, 2:3, 3:1, 4:2, 6:4}.get(ct)
                if ch and interlace == 0 and len(idat) < 1024 * 1024:
                    raw = zlib.decompress(idat)
                    row = (w * ch * bd + 7) // 8
                    want = h * (1 + row)
                    if len(raw) != want:
                        issue('texture', p, f'PNG zlib rows {len(raw)} != IHDR expects {want}')
            except Exception as e:
                issue('texture', p, f'unreadable PNG: {e}')
    # dedup and print
    seen = set()
    for kind, p, msg in issues:
        k = (kind, p, msg)
        if k in seen: continue
        seen.add(k)
        print(f'{kind}: {os.path.relpath(p, os.getcwd())}: {msg}')
    print(f'{len(seen)} issue(s)')
    return 1 if seen else 0

if __name__ == '__main__':
    sys.exit(main())
