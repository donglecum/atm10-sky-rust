#!/usr/bin/env python3
"""Find places where a port could lock the same static twice on one thread (a freeze in a native mod).

A std Mutex relocked by its own thread panics in wasm (the mod stops) and hangs in a native build.
Reports, per guard scope: RELOCK  = the scope locks the same static again, directly or through our own functions;
                          REENTER = the scope calls a game method that can fire a hook which locks that static.
Heuristic, text-based: every hit needs reading, and no hit is not a proof.
usage: audit_locks.py [mod ids...]
"""
import pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[1] / "mods-src"
LOCK = re.compile(r"\b(\w+)\(\s*&\s*([A-Z][A-Z0-9_]+)\s*\)|\b([A-Z][A-Z0-9_]+)\s*\.\s*(?:lock|write|read)\(\)")
# Game calls that run other hooks before they return.
FIRES = re.compile(r"\.(set_block\w*|destroy_block|remove_block|hurt|kill|discard|spawn\w*|add_entity|summon\w*|teleport\w*|"
                   r"open_mod_menu|open_menu|close_menu|close_container|pop_resource|give\w*|add_item|drop\w*|explode|"
                   r"run_command|execute\w*|set_health|heal|add_effect|send_block_updated|update_neighbou?rs\w*|use_item\w*|place\w*)\(")
HOOK = re.compile(r"^    fn (\w+)\s*\(\s*&self", re.M)


def strip(s):
    s = re.sub(r"//[^\n]*", lambda m: " " * len(m.group()), s)
    s = re.sub(r'"(?:\\.|[^"\\])*"', lambda m: '"' + re.sub(r"[^\n]", " ", m.group()[1:-1]) + '"', s, flags=re.S)
    return re.sub(r"'(?:\\.|[^'\\])'", "' '", s)


def close(s, i):
    """Index just past the block that `i` sits in (i is inside it)."""
    d = 0
    while i < len(s):
        if s[i] == "{": d += 1
        elif s[i] == "}":
            d -= 1
            if d < 0: return i
        i += 1
    return len(s)


def audit(mod):
    files = {p: strip(p.read_text(errors="replace")) for p in sorted((mod / "src").rglob("*.rs"))}
    files = {p: s.split("#[cfg(test)]")[0] for p, s in files.items()}
    text = "\n".join(files.values())
    helpers = {m.group(1) for m in re.finditer(r"fn (\w+)(?:<[^>]*>)?\([^)]*Mutex<", text)}
    # `fn lock() -> MutexGuard<..>` helpers: a plain call of one is an acquisition. Named per file, since
    # several modules may each have their own `lock`; `module::lock()` counts as that module's.
    getters = {}
    for p, t in files.items():
        for m in re.finditer(r"fn (\w+)\(\s*\)\s*->\s*(?:std::sync::)?MutexGuard<", t):
            stem = p.parent.name if p.stem == "mod" else p.stem
            getters[(p, m.group(1))] = f"G_{stem}_{m.group(1)}".upper()
            files[p] = files[p][:m.start()] + re.sub(r"\S", " ", files[p][m.start():close(files[p], files[p].index("{", m.end()) + 1) + 1]) + files[p][close(files[p], files[p].index("{", m.end()) + 1) + 1:]
    by_mod = {((q.parent.name if q.stem == "mod" else q.stem), n): g for (q, n), g in getters.items()}
    names = {n for _, n in getters}
    if names:
        call = re.compile(r"(?:\b(\w+)::)?(?<![\w.])(" + "|".join(names) + r")\(\s*\)")
        for p in files:
            def sub(m, p=p):
                g = by_mod.get((m.group(1), m.group(2))) if m.group(1) else getters.get((p, m.group(2))) or next((v for (q, n), v in getters.items() if n == m.group(2) and len([1 for k in getters if k[1] == n]) == 1), None)
                return f"{g}.lock()" if g else m.group()
            files[p] = call.sub(sub, files[p])
    text = "\n".join(files.values())
    def locks(s): return {(m.group(2) if m.group(1) in helpers else None) or m.group(3) for m in LOCK.finditer(s)} - {None}
    direct, calls = {}, {}
    for m in re.finditer(r"(?<!\w)fn (\w+)[^{};]*(?:;(?=[^{]*\])[^{};]*)*\{", text):
        b = text[m.end():close(text, m.end())]
        direct.setdefault(m.group(1), set()).update(locks(b))
        calls.setdefault(m.group(1), set()).update(re.findall(r"(?<![\w.])(\w+)\(", b))
    changed = True
    while changed:
        changed = False
        for f, cs in calls.items():
            for c in cs:
                if c != f and c in direct and not direct[c] <= direct[f]:
                    direct[f] |= direct[c]; changed = True
    hooked = set().union(*[direct.get(h, set()) for h in HOOK.findall(text)] or [set()])
    out = []
    for p, s in files.items():
        for m in LOCK.finditer(s):
            name = m.group(2) if m.group(1) in helpers else m.group(3)
            if not name: continue
            start = max(s.rfind(c, 0, m.start()) for c in ";{}")
            head, rest = s[start + 1:m.start()], s[m.end():]
            stop = re.search(r"[;{}]", rest)
            if not stop: continue
            tail = rest[:stop.start()]
            bound = re.search(r"\blet\s+(?:mut\s+)?(?:Ok\((?:mut\s+)?)?(\w+)", head)
            opens = re.search(r"\b(?:if|while)\s+let\b|\bmatch\b|\bfor\b", head)
            if stop.group() == "{" and not opens:        # a closure or block inside one statement
                scope = rest[:(re.search(r";|\n\s*\}", rest) or stop).start()]
            elif stop.group() == "{":                    # if let / match / for / while let: held through the body
                a = m.end() + stop.end(); scope = s[a:close(s, a)]
            elif bound and re.fullmatch(r"\s*(?:\.(?:unwrap|expect|ok)\([^()]*\)|\.unwrap_or_else\(\|\w+\|\s*\w+\.into_inner\(\)\)|\.unwrap_or_else\([\w:]+\))*\s*\??\s*\)*", tail) and "*" not in head.split("=")[-1]:
                a = m.end() + stop.end(); scope = s[a:close(s, a)]
                d = re.search(r"\bdrop\(\s*" + bound.group(1) + r"\s*\)", scope)
                if d: scope = scope[:d.start()]
            else: scope = tail                            # a temporary: held to the end of the statement
            line = s[:m.start()].count("\n") + 1
            again = locks(scope) & {name}
            via = sorted({c for c in re.findall(r"(?<![\w.])(\w+)\(", scope) if name in direct.get(c, ()) and c not in helpers})
            fires = sorted(set(FIRES.findall(scope)))
            if again or via: out.append(f"RELOCK  {mod.name} {p.name}:{line} {name} {'direct' if again else 'via ' + ', '.join(via)}")
            elif fires and name in hooked: out.append(f"REENTER {mod.name} {p.name}:{line} {name} {', '.join(fires)}")
    return out


if __name__ == "__main__":
    mods = [ROOT / m for m in sys.argv[1:]] or [d for d in sorted(ROOT.iterdir()) if (d / "src").is_dir()]
    hits = [h for m in mods for h in audit(m)]
    print("\n".join(hits)); print(f"{len(mods)} mods, {len(hits)} places to read")
