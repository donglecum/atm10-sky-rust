#!/usr/bin/env python3
"""add_entity_rows.py [--apply] <package or mod folder>...: declare the attribute set of every living creature a mod defines in data.

Horizon gives a creature from `horizon/entity_type/*.json` its template's behaviour but no live attribute row (pin fe2aeab): armor,
speed and equipment changes fail ("movement attribute: UnknownEntity") and a shulker-based one stops the server. The documented way
out is `declare_entity_attributes` in the mod's own code. This writes `src/entity_rows.rs` from the data files and calls it first in
`register`. Run it again after changing a creature's data file."""
import json, os, pathlib, re, sys, zipfile
APPLY = "--apply" in sys.argv; THROWN = {"minecraft:snowball"}
for a in [x for x in sys.argv[1:] if x != "--apply"]:
    p = pathlib.Path(a); pkg = p.suffix == ".hmod"
    if pkg:
        with zipfile.ZipFile(p) as z: files = {n: z.read(n) for n in z.namelist() if not n.endswith("/")}
    else: files = {str(f.relative_to(p)): f.read_bytes() for g in ("data/*/horizon/entity_type/**/*.json", "src/**/*.rs", "horizon-mod.toml") for f in p.glob(g)}
    rows = []
    for n, b in sorted(files.items()):
        if k := re.fullmatch(r"data/([^/]+)/horizon/entity_type/(.+)\.json", n):
            d = json.loads(b)
            if d.get("template") not in THROWN: rows.append((k[1], k[2], d["template"], d.get("attributes") or {}))
    own = "src/entity_rows.rs"
    if not rows or any("declare_entity_attributes" in b.decode(errors="replace") for n, b in files.items() if n.endswith(".rs") and n != own): continue
    mid = re.search(r'(?m)^id\s*=\s*"([^"]+)"', files["horizon-mod.toml"].decode())[1]
    out = ["//! Made by scripts/add_entity_rows.py from data/*/horizon/entity_type: the live attribute row of each creature.",
           "use mod_api::*;", "", "/// Type id, template, attribute values that differ from the template's.",
           "type Row = (&'static str, &'static str, &'static [(&'static str, f64)]);", "const ROWS: &[Row] = &["]
    for ns, path, t, at in rows:
        i = path if ns == mid else f"{ns}:{path}"
        out.append(f'    ("{i}", "{t}", &[' + ", ".join(f'("{k}", {float(v)!r})' for k, v in sorted(at.items())) + "]),")
    out += ["];", "", "/// Declare them all; called first in `register`.", "pub fn declare(r: &mut dyn Registrar) {", "    for (id, template, values) in ROWS {",
            "        let values = values.iter().map(|(k, v)| ((*k).to_owned(), *v)).collect();", "        // a refusal is collected by the registrar and names the mod",
            "        let _ = r.declare_entity_attributes(id, template, values);", "    }", "}", ""]
    new = {own: "\n".join(out).encode()}
    host = next((n for n, b in sorted(files.items(), key=lambda x: x[0] != "src/lib.rs") if n.endswith(".rs") and re.search(rb"fn register\s*\(\s*&self,\s*\w+: &mut dyn Registrar", b)), None)
    if not host:  # a mod without `register`: give its hooks one
        host = next((n for n, b in files.items() if n.endswith(".rs") and re.search(rb"(?m)^impl Hooks for \w+ \{\r?\n", b)), None)
        if not host: print(p.name, "NO register() FOUND"); continue
        s = re.sub(r"(?m)^(impl Hooks for \w+ \{\r?\n)", r"\1    fn register(&self, r: &mut dyn Registrar, _: &RegistrationContext) {\n    }\n\n", files[host].decode(), count=1)
    else: s = files[host].decode()
    m = re.search(r"fn register\s*\(\s*&self,\s*(\w+): &mut dyn Registrar[^{]*\{\r?\n", s)
    if "entity_rows::declare" not in s:
        s = s[:m.end()] + f"        crate::entity_rows::declare({m[1]});\n" + s[m.end():]
    lib = s if host == "src/lib.rs" else files["src/lib.rs"].decode()
    if "mod entity_rows;" not in lib:
        k = re.search(r"(?m)^(?:#\[[^\n]*\]\r?\n)*(?:pub )?mod \w+;", lib) or re.search(r"(?m)^use ", lib); lib = lib[:k.start()] + "mod entity_rows;\n" + lib[k.start():]
    if host == "src/lib.rs": new[host] = lib.encode()
    else: new[host] = s.encode(); new["src/lib.rs"] = lib.encode()
    ch = [n for n, b in new.items() if files.get(n) != b]; print(p.name, len(rows), "creatures", ch)
    if APPLY and ch:
        if pkg:
            files.update(new)
            with zipfile.ZipFile(str(p) + ".t", "w", zipfile.ZIP_DEFLATED) as z:
                for n, b in files.items(): z.writestr(zipfile.ZipInfo(n), b, zipfile.ZIP_DEFLATED)
            os.replace(str(p) + ".t", p)
        else:
            for n in ch: (p / n).write_bytes(new[n])
