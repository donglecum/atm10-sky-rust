#!/usr/bin/env python3
"""twice.py <mod folder>... [--fix]: finds a part attached with block_part AND as the block entity's part
(the game refuses to start: "X is attached to Y twice"). block_entity_part attaches the block half by itself.

Two kinds of finding:
  [nearby] the two calls name the same struct within 3 lines. A heuristic; --fix drops the block_part line.
  [proven] same function and brace block, and the block id is traced through let/const to the block entity
           type's .blocks(..), however far apart. Never changed by --fix: repair by hand.
A [nearby] hit whose blocks are provably different is left out. Anything that cannot be traced (loops,
helpers, other files, variables as parts) is not guessed at, so silence is not proof.

Name rules, from the pinned SDK (fe2aeab): in .blocks(..) a bare name is the mod's own; in block_key(..)
a bare name is minecraft:."""
import pathlib, re, sys

TOKEN = re.compile(r'''(?P<skip>\s+|//[^\n]*)
 |(?P<comment>/\*)
 |(?P<raw>[bc]?r(?P<h>\#*)"(?P<rawbody>.*?)"(?P=h))
 |(?P<str>[bc]?"(?P<body>(?:\\.|[^"\\])*)")
 |(?P<char>b?'(?:\\[^']+|[^\\'])')
 |(?P<word>'?\w+)
 |(?P<punct>::|=>|->|.)''', re.X | re.S)
OPEN = {"(": ")", "[": "]", "{": "}"}


def lex(text):
    """[(kind, value, line)] without comments; block comments nest."""
    out, pos, line = [], 0, 1
    while pos < len(text):
        m = TOKEN.match(text, pos)
        end = m.end()
        kind = m.lastgroup
        if kind == "comment":
            depth = 1
            for c in re.compile(r"/\*|\*/").finditer(text, end):
                depth += 1 if c[0] == "/*" else -1
                end = c.end()
                if not depth:
                    break
            else:
                end = len(text)
        elif kind == "str":
            out.append(("str", m["body"], line))
        elif kind == "raw":
            out.append(("str", m["rawbody"], line))
        elif kind not in ("skip", "char"):
            out.append((kind, m[0], line))
        line += text.count("\n", pos, end)
        pos = end
    return out


def pairs(toks):
    """Index of each bracket's partner."""
    stack, match = [], {}
    for i, (kind, v, _) in enumerate(toks):
        if kind != "punct":
            continue
        if v in OPEN:
            stack.append(i)
        elif v in OPEN.values() and stack and OPEN[toks[stack[-1]][1]] == v:
            j = stack.pop()
            match[i], match[j] = j, i
    return match


def split(toks, match, start, end, sep=","):
    parts, last, i = [], start, start
    while i < end:
        if toks[i][1] in OPEN and toks[i][0] == "punct":
            i = match.get(i, i)
        elif toks[i][:2] == ("punct", sep):
            parts.append((last, i))
            last = i + 1
        i += 1
    if last < end:
        parts.append((last, end))
    return parts


class Source:
    def __init__(self, text, mod_id):
        self.toks = lex(text)
        self.match = pairs(self.toks)
        self.mod_id = mod_id

    def val(self, i):
        """Punctuation or word at i; "" for strings and out of range, so their contents never match."""
        if 0 <= i < len(self.toks) and self.toks[i][0] != "str":
            return self.toks[i][1]
        return ""

    def find(self, name, scopes):
        for scope in reversed(scopes):
            if name in scope["names"]:
                return scope["names"][name]
        return None

    def text_of(self, a, b, scopes):
        """The string named by tokens a..b (a literal, or a let/const of one), else None."""
        while self.val(a) == "&":
            a += 1
        if b - a != 1:
            return None
        if self.toks[a][0] == "str":
            return None if "\\" in self.toks[a][1] else self.toks[a][1]
        found = self.find(self.val(a), scopes)
        return found[1] if found and found[0] == "str" else None

    def block_id(self, a, b, scopes):
        """The full block id of a BlockKey expression, else None."""
        while self.val(a) == "&":
            a += 1
        if b - a >= 4 and [self.val(b - 4), self.val(b - 3), self.val(b - 2), self.val(b - 1)] == [".", "clone", "(", ")"]:
            b -= 4
        if b - a == 1:
            found = self.find(self.val(a), scopes)
            return found[1] if found and found[0] == "block" else None
        if b - a >= 5 and [self.val(a + 1), self.val(a + 2), self.val(a + 3)] == [".", "block_key", "("] \
                and self.match.get(a + 3) == b - 1:
            name = self.text_of(a + 4, b - 1, scopes)
            if name is not None:
                return name if ":" in name else "minecraft:" + name
        return None

    def entity_blocks(self, a, b, scopes):
        """(known block ids, whether that is all of them) for `r.block_entity_type(..).blocks(..).build()`."""
        if not (b - a > 4 and self.val(a + 1) == "." and self.val(a + 2) == "block_entity_type"
                and self.val(b - 3) == "build"):
            return None
        found, i = None, a + 3
        while i < b:
            if self.val(i) == "blocks" and self.val(i + 1) == "(" and i + 1 in self.match:
                j = i + 2 + (self.val(i + 2) == "&")
                if self.val(j) != "[" or j not in self.match:
                    return None
                ids, complete = set(), True
                for x, y in split(self.toks, self.match, j + 1, self.match[j]):
                    name = self.text_of(x, y, scopes)
                    if name is None:
                        complete = False
                    else:
                        ids.add(name if ":" in name else f"{self.mod_id}:{name}" if self.mod_id else "?:" + name)
                found = (ids, complete and (self.mod_id is not None or not any(n[:2] == "?:" for n in ids)))
            if self.val(i) in OPEN:
                i = self.match.get(i, i)
            i += 1
        return found

    def part_type(self, a, b):
        """The part's type as written (`Table`, `gui::Screen`), or None when it is not certain."""
        path, i = [], a
        while i < b and self.toks[i][0] == "word":
            path.append(self.val(i))
            i += 1
            if self.val(i) != "::":
                break
            i += 1
        if not path or not re.match(r"[A-Z]\w*[a-z]", path[-1]):
            return None
        if i < b and not (self.val(i) in ("{", "(") and self.match.get(i) == b - 1):
            if not (self.val(i) == "." and self.val(i + 1) == "clone" and i + 4 == b):
                return None
        if path[0] in ("crate", "self"):
            path = path[1:]
        return "::".join(path)

    def starts_statement(self, i):
        """Whether the receiver at i begins an unconditional statement (not a match arm, closure or cfg'd line)."""
        if self.val(i - 1) == "=":
            j = i - 2
            while j >= 0 and self.val(j) not in (";", "{", "}", "let"):
                j -= 1
            if self.val(j) != "let":
                return False
            i = j - 1 if self.val(j - 1) == "if" else j
        return self.val(i - 1) in (";", "{", "}")

    def declare(self, i, scopes):
        """Record the `let`/`const`/`static` at i; anything not understood hides older names."""
        j = i + 1
        while j < len(self.toks) and self.val(j) not in ("=", ";"):
            j = self.match.get(j, j) if self.val(j) in OPEN else j
            j += 1
        names = scopes[-1]["names"]
        head = i + 1 + (self.val(i + 1) == "mut")
        simple = head < len(self.toks) and self.val(head + 1) in ("=", ":", ";")
        if not simple:
            for k in range(i + 1, j):
                if self.toks[k][0] == "word":
                    names[self.val(k)] = None
            return
        name, value = self.val(head), None
        if self.val(j) == "=":
            end = j + 1
            while end < len(self.toks) and self.val(end) != ";":
                end = self.match.get(end, end) if self.val(end) in OPEN else end
                end += 1
            start = j + 1
            if (text := self.text_of(start, end, scopes)) is not None:
                value = ("str", text)
            elif (block := self.block_id(start, end, scopes)) is not None:
                value = ("block", block)
            elif (kind := self.entity_blocks(start, end, scopes)) is not None:
                value = ("kind", kind)
        names[name] = value

    def calls(self):
        """Every traced block_part / block_entity_part call: dicts with the scope it stands in."""
        out, scopes, header = [], [{"names": {}, "id": 0}], 0
        # Module constants may be used above where they are written.
        depth = 0
        for i in range(len(self.toks)):
            v = self.val(i)
            if v == "{":
                depth += 1
            elif v == "}":
                depth -= 1
            elif v in ("const", "static") and not depth:
                self.declare(i, scopes)
        i = 0
        while i < len(self.toks):
            v = self.val(i)
            if v == "#" and [self.val(i + k) for k in range(1, 7)] == ["[", "cfg", "(", "test", ")", "]"]:
                j = i + 7
                while j < len(self.toks) and self.val(j) not in ("{", ";"):
                    j += 1
                i = self.match.get(j, j) + 1
                header = i
                continue
            if v == "{":
                # Names a header may bind (fn and closure parameters, for, if let, match arms).
                shadow = {self.val(k): None for k in range(header, i) if self.toks[k][0] == "word"}
                scopes.append({"names": shadow, "id": i + 1})
                header = i + 1
            elif v == "}":
                if len(scopes) > 1:
                    scopes.pop()
                header = i + 1
            elif v == ";":
                header = i + 1
            elif v in ("let", "const", "static"):
                if self.val(i - 1) not in ("if", "while"):
                    self.declare(i, scopes)
            elif v == "=" and self.toks[i - 1][0] == "word" and self.val(i - 2) in (";", "{", "}"):
                for scope in reversed(scopes):
                    if self.val(i - 1) in scope["names"]:
                        scope["names"][self.val(i - 1)] = None
                        break
            elif v in ("block_part", "block_entity_part", "block_entity_part_with_state") \
                    and self.val(i - 1) == "." and self.val(i + 1) == "(" and i + 1 in self.match:
                args = split(self.toks, self.match, i + 2, self.match[i + 1])
                if len(args) == 2:
                    (a, b), (c, d) = args
                    call = {"name": v, "scope": scopes[-1]["id"], "recv": self.val(i - 2),
                            "line": self.toks[i][2], "end": self.toks[self.match[i + 1]][2],
                            "part": self.part_type(c, d), "statement": self.starts_statement(i - 2)}
                    if v == "block_part":
                        call["block"] = self.block_id(a, b, scopes)
                    else:
                        while self.val(a) == "&":
                            a += 1
                        found = self.find(self.val(a), scopes) if b - a == 1 else None
                        call["kind"] = found[1] if found and found[0] == "kind" else None
                    out.append(call)
            i += 1
        return out


def analyse(text, mod_id):
    """(proven [(block_part line, entity part line, block id, type)], lines of block_part calls proven distinct)."""
    if "block_part" not in text or "block_entity_part" not in text:
        return [], set()
    calls = Source(text, mod_id).calls()
    blocks = [c for c in calls if c["name"] == "block_part"]
    entities = [c for c in calls if c["name"] != "block_part"]
    proven, distinct = [], {}
    for b in blocks:
        same = [e for e in entities if b["part"] and e["part"] == b["part"]]
        for e in same:
            if b["block"] and e["kind"] and b["block"] in e["kind"][0] and b["scope"] == e["scope"] \
                    and b["recv"] == e["recv"] and b["statement"] and e["statement"]:
                proven.append((b["line"], e["line"], b["block"], b["part"]))
                break
        apart = bool(same) and b["block"] is not None and all(
            e["kind"] and e["kind"][1] and b["block"] not in e["kind"][0] for e in same)
        distinct[b["line"]] = distinct.get(b["line"], True) and apart
    return proven, {line for line, apart in distinct.items() if apart}


ARG = lambda l: (m := re.search(r",\s*((?:\w+::)*\w+(?:\.clone\(\))?)\s*(?:\{[^}]*\}|\([^()]*\))?\s*\)\s*(?:;|\{|\.)", l)) and m[1].split("::")[-1].replace(".clone()", "")


def nearby(lines):
    """Indexes of block_part lines with the same struct in a block entity part within 3 lines."""
    hits = []
    for i, l in enumerate(lines):
        if ".block_part(" not in l or l.lstrip().startswith("//") or not (t := ARG(l)):
            continue
        for k in range(max(0, i - 3), min(len(lines), i + 4)):
            if not lines[k].lstrip().startswith("//") and re.search(r"block_entity_part\(|\bentity\(r,", lines[k]) and ARG(lines[k]) == t:
                hits.append(i)
                break
    return hits


def mod_id_of(folder):
    try:
        m = re.search(r'^id\s*=\s*"([^"]+)"', (folder / "horizon-mod.toml").read_text(encoding="utf-8"), re.M)
    except OSError:
        return None
    return m and m[1]


def main(argv):
    fix = "--fix" in argv
    found = left = 0
    for d in argv:
        if d.startswith("--"):
            continue
        mod_id = mod_id_of(pathlib.Path(d))
        for f in sorted(pathlib.Path(d).glob("src/**/*.rs")):
            text = f.read_text(encoding="utf-8")
            lines = text.split("\n")
            proven, distinct = analyse(text, mod_id)
            old = [i for i in nearby(lines) if i + 1 not in distinct]
            for i in old:
                found += 1
                print(f"{f}:{i + 1}: [nearby] {lines[i].strip()}")
            for line, other, block, part in proven:
                if line - 1 in old:
                    continue
                found += 1
                left += 1
                print(f"{f}:{line}: [proven] {part} on {block}, also its block entity part at line {other}; "
                      "not changed by --fix")
            if fix and old:
                f.write_text("\n".join(l for i, l in enumerate(lines) if i not in old), encoding="utf-8")
    return 1 if (left if fix else found) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
