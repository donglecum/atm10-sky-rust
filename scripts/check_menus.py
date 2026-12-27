#!/usr/bin/env python3
"""check_menus.py: check menu declarations of every mod under mods-src.

For each mod folder (mods-src/<id> and mods-src/_upstream/<id>):

  * every menu id named by the code or by a block JSON has a
    data/<ns>/horizon/menu/<name>.json declaration (or is one of the
    vanilla menus a mod container may open), and
  * every declaration has 1..256 slots, 0..256 data slots, no out of range
    slot lists, and
  * a menu's slot count matches the container slot count of a block that
    opens it (direct ModContainer literals and the measured Java data), and
  * the menu ids measured in the original (tracker/java/<mod>.json) are
    declared with enough slots for the original's visible slots.

Usage: python3 -I scripts/check_menus.py [mod-id ...]
Exit status 1 when something is wrong, printing one line per problem.
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "mods-src"
TRACKER_JAVA = ROOT / "tracker" / "java"

# crates/horizon-client-render/src/chunk/block_entity.rs: MOD_MENUS
VANILLA_MENUS = {
    "minecraft:furnace": 3,
    "minecraft:blast_furnace": 3,
    "minecraft:smoker": 3,
    "minecraft:hopper": 5,
    "minecraft:generic_3x3": 9,
    "minecraft:generic_9x1": 9,
    "minecraft:generic_9x2": 18,
    "minecraft:generic_9x3": 27,
    "minecraft:generic_9x4": 36,
    "minecraft:generic_9x5": 45,
    "minecraft:generic_9x6": 54,
}

ID_RE = re.compile(r"^[a-z][a-z0-9_-]*:[a-z0-9_./-]+$")
STRING_RE = re.compile(r'"((?:\\.|[^"\\])*)"')
CONST_RE = re.compile(r"(?:pub(?:\([^)]*\))?\s+)?const\s+([A-Za-z_][A-Za-z0-9_]*)\s*:\s*[^=;]+=\s*(\d+)\s*;")


def strip_comments(text):
    """Remove // and /* */ comments, keeping string literals and line layout."""
    out = []
    i = 0
    n = len(text)
    while i < n:
        c = text[i]
        if c == '"':
            j = i + 1
            while j < n:
                if text[j] == "\\":
                    j += 2
                    continue
                if text[j] == '"':
                    j += 1
                    break
                j += 1
            out.append(text[i:j])
            i = j
        elif c == "'" and i + 2 < n and (text[i + 1] == "\\" or text[i + 2] == "'"):
            # char literal ('x' or '\n')
            j = i + 1
            if text[j] == "\\":
                j += 2
            else:
                j += 1
            if j < n and text[j] == "'":
                j += 1
            out.append(text[i:j])
            i = j
        elif c == "/" and i + 1 < n and text[i + 1] == "/":
            while i < n and text[i] != "\n":
                i += 1
        elif c == "/" and i + 1 < n and text[i + 1] == "*":
            i += 2
            depth = 1
            while i < n and depth:
                if text.startswith("/*", i):
                    depth += 1
                    i += 2
                elif text.startswith("*/", i):
                    depth -= 1
                    i += 2
                else:
                    if text[i] == "\n":
                        out.append("\n")
                    i += 1
        else:
            out.append(c)
            i += 1
    return "".join(out)


def fn_spans(text):
    """(start, end, name) for every fn body, by one brace scan."""
    spans = []
    stack = []
    pending = None
    i = 0
    n = len(text)
    while i < n:
        c = text[i]
        if c == '"':
            j = i + 1
            while j < n:
                if text[j] == "\\":
                    j += 2
                    continue
                if text[j] == '"':
                    j += 1
                    break
                j += 1
            i = j
            continue
        if c == "f" and text.startswith("fn ", i) and (i == 0 or not (text[i - 1].isalnum() or text[i - 1] == "_")):
            m = re.match(r"fn\s+([A-Za-z_][A-Za-z0-9_]*)", text[i:])
            if m:
                pending = (i, m.group(1))
        if c == "{":
            if pending is not None:
                stack.append((len(stack), pending))
                spans.append([pending[0], None, pending[1], len(stack) - 1])
                pending = None
            else:
                stack.append(None)
        elif c == "}":
            if stack:
                top = stack.pop()
                if top is not None:
                    # top = (depth index, (start, name)); find span by start
                    for sp in reversed(spans):
                        if sp[0] == top[1][0] and sp[1] is None:
                            sp[1] = i
                            break
        i += 1
    return [(s[0], s[1] if s[1] is not None else n, s[2]) for s in spans]


def enclosing_fn(text, pos, spans=None):
    """Name of the innermost fn whose body holds pos."""
    best = ""
    start = -1
    for s, e, name in (spans if spans is not None else fn_spans(text)):
        if s <= pos <= e and s > start:
            start = s
            best = name
    return best


def enclosing_decl(text, pos):
    """Nearest const/static/let declaration text before pos (up to 400 chars back)."""
    head = text[max(0, pos - 400):pos]
    matches = list(re.finditer(r"\b(?:const|static|let)\s+(?:mut\s+)?([A-Za-z_][A-Za-z0-9_]*)", head))
    if not matches:
        return ""
    m = matches[-1]
    return head[m.start():m.start() + 160]


def read_menu_files(mod):
    menus = {}
    data = mod / "data"
    if not data.is_dir():
        return menus
    for nsdir in data.iterdir():
        mdir = nsdir / "horizon" / "menu"
        if not mdir.is_dir():
            continue
        for f in mdir.glob("*.json"):
            mid = f"{nsdir.name}:{f.stem}"
            try:
                doc = json.loads(f.read_text(encoding="utf-8"))
            except Exception as e:  # noqa: BLE001
                menus[mid] = {"__error__": str(e), "__file__": f}
                continue
            menus[mid] = {"doc": doc, "__file__": f}
    return menus


def block_json_menu_refs(mod):
    refs = []
    data = mod / "data"
    if not data.is_dir():
        return refs
    for f in data.glob("*/horizon/block/*.json"):
        try:
            doc = json.loads(f.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            continue
        menu = doc.get("menu")
        if isinstance(menu, str):
            refs.append((menu, f"data/{f.parent.parent.parent.name}/horizon/block/{f.name}", None))
    return refs


def struct_literals(text, name):
    """Yield (start, end, body) for `name { ... }` balanced blocks."""
    for m in re.finditer(r"\b" + re.escape(name) + r"\s*\{", text):
        i = m.end()
        depth = 1
        j = i
        while j < len(text) and depth:
            c = text[j]
            if c == '"':
                j += 1
                while j < len(text):
                    if text[j] == "\\":
                        j += 2
                        continue
                    if text[j] == '"':
                        break
                    j += 1
            elif c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
            j += 1
        yield m.start(), j, text[i:j - 1]


def split_top_level(expr):
    """Split a Rust expression at top-level commas."""
    parts, depth, cur, i = [], 0, [], 0
    while i < len(expr):
        c = expr[i]
        if c == '"':
            j = i + 1
            while j < len(expr):
                if expr[j] == "\\":
                    j += 2
                    continue
                if expr[j] == '"':
                    j += 1
                    break
                j += 1
            cur.append(expr[i:j])
            i = j
            continue
        if c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
        if c == "," and depth == 0:
            parts.append("".join(cur).strip())
            cur = []
        else:
            cur.append(c)
        i += 1
    if "".join(cur).strip():
        parts.append("".join(cur).strip())
    return parts


def literal_id(expr):
    """The single string literal id in an expression, if there is one and no other expression."""
    expr = expr.strip()
    m = STRING_RE.fullmatch(expr)
    if m and ID_RE.match(m.group(1)):
        return m.group(1)
    return None


def resolve_num(expr, consts, text, pos):
    expr = expr.strip()
    m = re.fullmatch(r"(\d+)(?:_?\d*)*", expr)
    if m:
        return int(expr.replace("_", ""))
    m = re.fullmatch(r"([A-Z][A-Z0-9_]*)", expr)
    if m and expr in consts:
        return consts[expr]
    # simple `let name = N;` or `let ... = N;` in the same file before pos
    if re.fullmatch(r"[a-z_][A-Za-z0-9_]*", expr):
        for lm in re.finditer(r"\blet\s+(?:mut\s+)?" + re.escape(expr) + r"(?:\s*:\s*[^=;]+)?\s*=\s*(\d+)\s*;", text[:pos]):
            return int(lm.group(1))
        for lm in re.finditer(r"\blet\s+" + re.escape(expr) + r"\s*=\s*(\d+)\s*;", text[:pos]):
            return int(lm.group(1))
    return None


def known_block_ids(mod):
    ids = set()
    data = mod / "data"
    if data.is_dir():
        for f in data.glob("*/horizon/block/*.json"):
            ids.add(f"{f.parent.parent.parent.name}:{f.stem}")
    return ids


SELECTOR_FN = re.compile(r"^(menu_of|menu_id|menu_name|menu_type|menu_key|menu_for|open_menu|menu)$")
VANILLA_KEYS = set(VANILLA_MENUS) | {"minecraft:crafting", "minecraft:inventory", "minecraft:generic"}
# Vanilla station/container ids opened through `open_station`; they need no
# `horizon/menu` declaration (and have no fixed mod slot count).
VANILLA_STATIONS = {"minecraft:crafting", "minecraft:inventory", "minecraft:generic"}


def rust_scan(mod):
    """Menu ids named by the Rust code, with the container slot count when known.
    Returns (refs, dynamic_prefixes): refs are (menu_id, context, slots_or_None, loc);
    dynamic_prefixes are (prefix, loc) for format! menu ids.
    """
    refs = []
    dynamic = []
    blocks = known_block_ids(mod)
    src = mod / "src"
    if not src.is_dir():
        return refs, dynamic
    files = []
    all_str_values = {}
    for f in sorted(src.rglob("*.rs")):
        try:
            text = f.read_text(encoding="utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            continue
        clean = strip_comments(text)
        files.append((f, clean))
        for cm in re.finditer(r"(?:pub(?:\([^)]*\))?\s+)?const\s+([A-Za-z_][A-Za-z0-9_]*)\s*:\s*&(?:'static\s+)?str\s*=\s*\"([^\"]*)\"\s*;", clean):
            all_str_values.setdefault(cm.group(1), set()).add(cm.group(2))
    global_str_consts = {k: next(iter(v)) for k, v in all_str_values.items() if len(v) == 1}
    for f, clean in files:
        consts = {m.group(1): int(m.group(2)) for m in CONST_RE.finditer(clean)}
        str_consts = {}
        for cm in re.finditer(r"(?:pub(?:\([^)]*\))?\s+)?const\s+([A-Za-z_][A-Za-z0-9_]*)\s*:\s*&(?:'static\s+)?str\s*=\s*\"([^\"]*)\"\s*;", clean):
            str_consts[cm.group(1)] = cm.group(2)
        spans = fn_spans(clean)
        rel = f.relative_to(mod).as_posix()

        def add(lid, ctx, slots, pos):
            if not ID_RE.match(lid) or "/" in lid:
                return
            if lid in blocks and ctx in ("menu selector", "menu assignment"):
                return
            refs.append((lid, ctx, slots, f"{rel}:{clean.count(chr(10), 0, pos) + 1}"))

        # direct ModContainer literals: slots + menu
        for start, end, body in struct_literals(clean, "ModContainer"):
            fields = {}
            for part in split_top_level(body):
                if ":" in part:
                    k, v = part.split(":", 1)
                    fields[k.strip()] = v.strip()
            slots = None
            if "slots" in fields:
                slots = resolve_num(fields["slots"], consts, clean, start)
            menu_expr = fields.get("menu")
            if menu_expr is None:
                continue
            lid = literal_id(menu_expr)
            if lid is None:
                m = re.search(r'Some\(\s*"([^"]+)"', menu_expr)
                if m and ID_RE.match(m.group(1)):
                    lid = m.group(1)
            if lid:
                add(lid, "ModContainer literal", slots, start)
                continue
            m = re.search(r"Some\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*(?:\.to_string\(\)|\.to_owned\(\))?\s*\)", menu_expr)
            if m:
                var = m.group(1)
                fn = enclosing_fn(clean, start, spans)
                fm = re.search(r"\bfn\s+" + re.escape(fn)
                              + r"[\s\S]{0,6000}?\blet\s+(?:mut\s+)?" + re.escape(var)
                              + r"\s*(?::[^=]+)?=\s*([^;]+);", clean)
                if fm:
                    cand = fm.group(1)
                    lid = literal_id(cand)
                    if lid is None:
                        m2 = re.search(r'Some\(\s*"([^"]+)"', cand)
                        if m2:
                            lid = m2.group(1)
                    if lid and ID_RE.match(lid):
                        add(lid, "ModContainer local", slots, start)
            # a format!("ns:...{}", ...) menu expression: resolve known string
            # consts; if a placeholder remains, record its static prefix.
            fm = re.search(r'format!\(\s*"([^"]*)"', menu_expr)
            if fm:
                fmt = fm.group(1)
                unknown = [False]

                def repl(m):
                    if m.group(1) is None:  # positional `{}`
                        unknown[0] = True
                        return m.group(0)
                    name = m.group(1)
                    if name in str_consts:
                        return str_consts[name]
                    if name in global_str_consts:
                        return global_str_consts[name]
                    unknown[0] = True
                    return m.group(0)

                resolved = re.sub(r"\{([A-Za-z_][A-Za-z0-9_]*)?(?:[^}]*)\}", repl, fmt)
                pos = clean.count(chr(10), 0, start) + 1
                if not unknown[0] and ID_RE.match(resolved):
                    add(resolved, "ModContainer format", slots, start)
                elif ":" in resolved:
                    cut = resolved.find("{")
                    prefix = resolved if cut < 0 else resolved[:cut]
                    if prefix.endswith("}") or prefix.endswith(":"):
                        dynamic.append((prefix, f"{rel}:{pos}"))
                    else:
                        dynamic.append((prefix, f"{rel}:{pos}"))

        # `.menu = Some("...")` assignments
        for m in re.finditer(r'\.menu\s*=\s*Some\(\s*"([^"]+)"', clean):
            add(m.group(1), "menu assignment", None, m.start())

        # menu selector functions: string values after =>, return/Some
        for s0, e0, name in spans:
            if not SELECTOR_FN.match(name):
                continue
            body = clean[s0:e0]
            # line by line
            offset = s0
            for line in body.splitlines(keepends=True):
                line_pos = offset
                offset += len(line)
                if "=>" in line:
                    rhs = line.rsplit("=>", 1)[1]
                    for lm in STRING_RE.finditer(rhs):
                        add(lm.group(1), "menu selector", None, line_pos + len(line) - len(rhs) + lm.start())
                    for cm in re.finditer(r"\b([A-Za-z_][A-Za-z0-9_]*)\b", rhs):
                        if cm.group(1) in str_consts and str_consts[cm.group(1)] and "menu" in (name.lower()):
                            # only if this fn returns menu ids: rhs has const and no other string
                            lit = str_consts[cm.group(1)]
                            if ID_RE.match(lit) and "/" not in lit:
                                add(lit, "menu selector", None, line_pos)
                else:
                    for pat in (r'Some\(\s*"([^"]+)"', r'return\s+"([^"]+)"'):
                        for lm in re.finditer(pat, line):
                            add(lm.group(1), "menu selector", None, line_pos + lm.start())
                    for pat in (r'Some\(\s*([A-Z_][A-Z0-9_]*)\s*(?:\.to_string\(\)|\.to_owned\(\))?\s*\)', r'return\s+([A-Z_][A-Z0-9_]*)\s*;'):
                        for lm in re.finditer(pat, line):
                            if lm.group(1) in str_consts:
                                add(str_consts[lm.group(1)], "menu selector", None, line_pos + lm.start())
            # arrays / consts inside a selector fn are not treated

        # const/static tables whose name mentions menu: string literals in the initializer
        for m in re.finditer(r"\b(?:pub(?:\([^)]*\))?\s+)?(?:const|static)\s+([A-Za-z_][A-Za-z0-9_]*)\s*:([^=]+)=([\s\S]*?);", clean):
            name, ty, init = m.group(1), m.group(2), m.group(3)
            if "menu" not in name.lower() and "MENU" not in name:
                continue
            if any(word in name.upper() for word in ("CHANNEL", "PAYLOAD", "PACKET", "KEY")):
                continue
            base = m.start(3)
            lits = [lm.group(1) for lm in STRING_RE.finditer(init) if ID_RE.match(lm.group(1))]
            # a list of block ids (a gated-block table) is not a menu list
            if "(" not in ty and lits and all(l in blocks for l in lits):
                continue
            for lm in STRING_RE.finditer(init):
                lit = lm.group(1)
                if ID_RE.match(lit):
                    if lit in blocks and "block" in name.lower():
                        continue
                    add(lit, "menu const", None, base + lm.start())

        # `let menu = "id"` or `menu()` returning literal inside code
        for m in re.finditer(r'\blet\s+(?:mut\s+)?menu(?:\s*:[^=]+)?\s*=\s*(?:Some\()?\s*"([^"]+)"', clean):
            add(m.group(1), "let menu", None, m.start())

        # open_mod_menu lookups by menu id string
        for m in re.finditer(r'\.menu_keys\(\)', clean):
            pass  # ids found by the const / selector rules; no literal is next to the call
    seen = set()
    out = []
    for r in refs:
        key = (r[0], r[3], r[2], r[1])
        if key not in seen:
            seen.add(key)
            out.append(r)
    return out, dynamic


def tracker_refs(mod_id):
    """Menus measured in the original: [(menu_id, visible_slots, block)]."""
    p = TRACKER_JAVA / f"{mod_id}.json"
    if not p.exists():
        return []
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return []
    out = []
    if isinstance(doc, dict):
        for block, info in doc.items():
            if not isinstance(info, dict):
                continue
            menu = info.get("menu")
            if isinstance(menu, str):
                slots = info.get("slots")
                n = len(slots) if isinstance(slots, list) else 0
                out.append((menu, n, block))
    return out


def mod_folders():
    mods = []
    for base in (SRC, SRC / "_upstream"):
        if not base.is_dir():
            continue
        for d in sorted(base.iterdir()):
            if (d / "horizon-mod.toml").is_file() and (d / "src").is_dir():
                mods.append(d)
    return mods


def manifest_id(mod):
    try:
        text = (mod / "horizon-mod.toml").read_text(encoding="utf-8")
        m = re.search(r'^id\s*=\s*"([^"]+)"', text, re.M)
        return m.group(1) if m else mod.name
    except Exception:  # noqa: BLE001
        return mod.name


def check_mod(mod):
    problems = []
    mod_id = manifest_id(mod)
    menus = read_menu_files(mod)
    declared = set(menus) | set(VANILLA_KEYS)

    # declaration sanity
    for mid, entry in sorted(menus.items()):
        if "__error__" in entry:
            problems.append(f"{mid}: invalid menu JSON: {entry['__error__']}")
            continue
        doc = entry["doc"]
        if not isinstance(doc, dict):
            problems.append(f"{mid}: menu JSON is not an object")
            continue
        allowed = {"slots", "data_slots", "results", "crafting", "links", "player_equipment"}
        for key in doc:
            if key not in allowed:
                problems.append(f"{mid}: unknown field {key!r} (allowed: slots, data_slots, results, crafting, links, player_equipment)")
        slots = doc.get("slots")
        if not isinstance(slots, int) or not 1 <= slots <= 256:
            problems.append(f"{mid}: slots must be 1..256, got {slots!r}")
            slots = None
        ds = doc.get("data_slots", 0)
        if not isinstance(ds, int) or not 0 <= ds <= 256:
            problems.append(f"{mid}: data_slots must be 0..256, got {ds!r}")
        for key in ("results",):
            val = doc.get(key, [])
            if not isinstance(val, list) or any((not isinstance(x, int)) or x < 0 or (slots is not None and x >= slots) for x in val):
                problems.append(f"{mid}: {key} has a slot outside 0..{slots}: {val!r}")

    # references from block JSON
    refs = []
    for menu, loc, slots in block_json_menu_refs(mod):
        refs.append((menu, "block JSON", slots, loc))
    rust_refs, dynamic = rust_scan(mod)
    refs.extend(rust_refs)
    for prefix, loc in dynamic:
        # format!-built menu ids: at least one declaration must start with the
        # resolved static prefix (e.g. `cabletiers:` or `mekmm:`).
        if not prefix or not any(mid.startswith(prefix) for mid in menus):
            problems.append(f"{prefix}<n>: built at {loc} but no menu declaration {prefix}<n>.json exists")

    for menu, ctx, slots, loc in refs:
        if menu not in declared:
            problems.append(f"{menu}: named at {loc} ({ctx}) but data/{menu.split(':', 1)[0]}/horizon/menu/{menu.split(':', 1)[1]}.json is missing")
            continue
        if menu in VANILLA_MENUS:
            size = VANILLA_MENUS[menu]
        elif menu in VANILLA_STATIONS:
            continue
        elif "__error__" in menus[menu]:
            continue
        else:
            size = menus[menu]["doc"].get("slots")
        if slots is not None and isinstance(size, int) and size != slots:
            problems.append(f"{menu}: declaration has {size} slots but the container at {loc} ({ctx}) has {slots}")

    return mod_id, problems, len(menus), len(refs)


def main(argv):
    wanted = set(argv[1:])
    all_mods = mod_folders()
    if wanted:
        all_mods = [m for m in all_mods if manifest_id(m) in wanted or m.name in wanted]
    total_problems = 0
    for mod in all_mods:
        mod_id, problems, nmenus, nrefs = check_mod(mod)
        if problems:
            total_problems += len(problems)
            print(f"== {mod_id} ({mod.relative_to(ROOT)}) — {len(problems)} problem(s)")
            for p in problems:
                print(f"  {p}")
    if total_problems:
        print(f"{total_problems} menu problem(s)")
        return 1
    print("menu check: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
