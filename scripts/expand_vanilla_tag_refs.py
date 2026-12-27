"""Expand `#<mod>:<tag>` references inside a port's vanilla tag files (data/minecraft/tags/**) into plain ids.

At Horizon 7ec3f5b a vanilla tag that references a mod tag fails to load ("missing following references").
Usage: python -I expand_vanilla_tag_refs.py <port folder> <mod namespace>
"""
import glob, json, os, sys

root, ns = sys.argv[1], sys.argv[2]

def load(kind, name):
    p = os.path.join(root, 'data', ns, 'tags', kind, name + '.json')
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else None

def expand(kind, vals, depth=0):
    out = []
    for v in vals:
        v = v if isinstance(v, str) else v.get('id')
        if v.startswith('#' + ns + ':') and depth < 16:
            t = load(kind, v[len(ns) + 2:])
            if t:
                out += expand(kind, t['values'], depth + 1)
        else:
            out.append(v)
    return out

for kind in ('block', 'item', 'entity_type', 'fluid'):
    for p in glob.glob(os.path.join(root, 'data', 'minecraft', 'tags', kind, '**', '*.json'), recursive=True):
        d = json.load(open(p, encoding='utf-8'))
        if any(isinstance(v, str) and v.startswith('#' + ns + ':') for v in d.get('values', [])):
            d['values'] = sorted(set(expand(kind, d['values'])))
            json.dump(d, open(p, 'w', encoding='utf-8'), indent=2)
            print('expanded', os.path.relpath(p, root), len(d['values']))
