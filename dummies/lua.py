"""A tiny Lua 5.1 interpreter and table writer.

DCS keeps its settings and control layouts in Lua files. Module layouts are real
programs (they load other files, count device ids, join tables), so a plain
text search is not enough to know the exact id of a control.

This interpreter has no file, network or OS access of its own. The only way out
is the functions the caller passes in, and the step limit stops endless loops.
"""
import re


class LuaError(Exception):
    pass


class Table:
    __slots__ = ("h", "meta")

    def __init__(self, items=None):
        self.h = {}
        self.meta = None
        if items:
            for k, v in items.items():
                self.set(k, v)

    @staticmethod
    def norm(k):
        return int(k) if isinstance(k, float) and k.is_integer() else k

    def get(self, k):
        # bool is an int in Python: keep t[true] and t[1] apart
        if isinstance(k, bool):
            k = ("bool", k)
        v = self.h.get(self.norm(k))
        if v is None and self.meta is not None:
            idx = self.meta.get("__index")
            if isinstance(idx, Table):
                return idx.get(k)
            if callable(idx):
                r = idx(self, k)
                return r[0] if r else None
        return v

    def set(self, k, v):
        if k is None:
            raise LuaError("table index is nil")
        if isinstance(k, bool):
            k = ("bool", k)
        k = self.norm(k)
        if v is None:
            self.h.pop(k, None)
        else:
            self.h[k] = v

    def length(self):
        n = len(self.h)
        if n and n in self.h and n + 1 not in self.h:
            return n
        n = 0
        while n + 1 in self.h:
            n += 1
        return n

    def array(self):
        return [self.h[i] for i in range(1, self.length() + 1)]


TOKEN = re.compile(r"""
  (?P<ws>\s+)
 |(?P<comment>--\[(?P<ceq>=*)\[.*?\](?P=ceq)\]|--[^\n]*)
 |(?P<long>\[(?P<eq>=*)\[.*?\](?P=eq)\])
 |(?P<num>0[xX][0-9a-fA-F]+|(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)
 |(?P<name>[A-Za-z_]\w*)
 |(?P<str>"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')
 |(?P<op>\.\.\.|\.\.|==|~=|<=|>=|[-+*/%^\#<>=(){}\[\];:,.])
""", re.X | re.S)

KEYWORDS = set("and break do else elseif end false for function if in local nil not "
               "or repeat return then true until while".split())
ESC = {"n": "\n", "t": "\t", "r": "\r", "a": "\a", "b": "\b", "f": "\f", "v": "\v", "\n": "\n"}


def unescape(s):
    def sub(m):
        c = m.group(1)
        return chr(int(c)) if c.isdigit() else ESC.get(c, c)
    return re.sub(r"\\(\d{1,3}|.)", sub, s, flags=re.S)


def tokenize(src):
    out, pos, line = [], 0, 1
    src = src.lstrip("\ufeff").replace("\r\n", "\n")
    if src.startswith("#"):
        src = "--" + src
    while pos < len(src):
        m = TOKEN.match(src, pos)
        if not m:
            raise LuaError(f"line {line}: unexpected {src[pos]!r}")
        kind, text = m.lastgroup, m.group(0)
        if m.group("ws") is None and m.group("comment") is None:
            if m.group("long") is not None:
                n = len(m.group("eq")) + 2
                out.append(("str", re.sub(r"\A\n", "", text[n:-n]), line))
            elif m.group("num") is not None:
                out.append(("num", int(text, 16) if text[:2].lower() == "0x"
                            else float(text) if re.search(r"[.eE]", text) else int(text), line))
            elif m.group("str") is not None:
                out.append(("str", unescape(text[1:-1]), line))
            elif m.group("name") is not None:
                out.append(("kw" if text in KEYWORDS else "name", text, line))
            else:
                out.append(("op", text, line))
        line += text.count("\n")
        pos = m.end()
    out.append(("eof", None, line))
    return out


BIN = {"or": (1, 1), "and": (2, 2), "<": (3, 3), ">": (3, 3), "<=": (3, 3), ">=": (3, 3),
       "~=": (3, 3), "==": (3, 3), "..": (5, 4), "+": (6, 6), "-": (6, 6),
       "*": (7, 7), "/": (7, 7), "%": (7, 7), "^": (10, 9)}


class Parser:
    def __init__(self, src):
        self.t = tokenize(src)
        self.i = 0

    def peek(self, v):
        k = self.t[self.i]
        return k[0] in ("op", "kw") and k[1] == v

    def accept(self, v):
        if self.peek(v):
            self.i += 1
            return True
        return False

    def expect(self, v):
        if not self.accept(v):
            raise LuaError(f"line {self.t[self.i][2]}: expected {v!r}, got {self.t[self.i][1]!r}")

    def name(self):
        k = self.t[self.i]
        if k[0] != "name":
            raise LuaError(f"line {k[2]}: expected a name, got {k[1]!r}")
        self.i += 1
        return k[1]

    def chunk(self):
        b = self.block()
        if self.t[self.i][0] != "eof":
            raise LuaError(f"line {self.t[self.i][2]}: unexpected {self.t[self.i][1]!r}")
        return b

    def block(self):
        out = []
        while not (self.t[self.i][0] == "eof" or any(self.peek(k) for k in ("end", "else", "elseif", "until"))):
            if self.accept(";"):
                continue
            if self.accept("return"):
                ex = []
                if not (self.t[self.i][0] == "eof" or any(
                        self.peek(k) for k in ("end", "else", "elseif", "until", ";"))):
                    ex = self.exprs()
                self.accept(";")
                out.append(("return", ex))
                break
            out.append(self.stat())
        return out

    def body(self):
        b = self.block()
        self.expect("end")
        return b

    def stat(self):
        if self.accept("break"):
            return ("break",)
        if self.accept("do"):
            return ("do", self.body())
        if self.accept("while"):
            c = self.expr()
            self.expect("do")
            return ("while", c, self.body())
        if self.accept("repeat"):
            b = self.block()
            self.expect("until")
            return ("repeat", b, self.expr())
        if self.accept("if"):
            arms, other = [], []
            while True:
                c = self.expr()
                self.expect("then")
                arms.append((c, self.block()))
                if self.accept("elseif"):
                    continue
                if self.accept("else"):
                    other = self.block()
                self.expect("end")
                return ("if", arms, other)
        if self.accept("for"):
            n = [self.name()]
            if self.accept("="):
                a = self.exprs()
                self.expect("do")
                return ("fornum", n[0], a, self.body())
            while self.accept(","):
                n.append(self.name())
            self.expect("in")
            e = self.exprs()
            self.expect("do")
            return ("forin", n, e, self.body())
        if self.accept("function"):
            target = ("var", self.name())
            method = False
            while self.peek(".") or self.peek(":"):
                method = self.accept(":")
                if not method:
                    self.expect(".")
                target = ("index", target, ("const", self.name()))
                if method:
                    break
            return ("assign", [target], [self.func(method)])
        if self.accept("local"):
            if self.accept("function"):
                n = self.name()
                return ("localfunc", n, self.func(False))
            n = [self.name()]
            while self.accept(","):
                n.append(self.name())
            return ("local", n, self.exprs() if self.accept("=") else [])
        e = self.suffixed()
        if self.peek("=") or self.peek(","):
            ts = [e]
            while self.accept(","):
                ts.append(self.suffixed())
            self.expect("=")
            return ("assign", ts, self.exprs())
        if e[0] not in ("call", "method"):
            raise LuaError(f"line {self.t[self.i][2]}: syntax error")
        return ("expr", e)

    def func(self, method):
        self.expect("(")
        params, var = ["self"] if method else [], False
        while not self.accept(")"):
            if self.accept("..."):
                var = True
            else:
                params.append(self.name())
            self.accept(",")
        return ("function", params, var, self.body())

    def exprs(self):
        out = [self.expr()]
        while self.accept(","):
            out.append(self.expr())
        return out

    def expr(self, limit=0):
        for u in ("not", "-", "#"):
            if self.accept(u):
                left = ("un", u, self.expr(8))
                break
        else:
            left = self.simple()
        while True:
            k = self.t[self.i]
            p = BIN.get(k[1]) if k[0] in ("op", "kw") else None
            if not p or p[0] <= limit:
                return left
            self.i += 1
            left = ("bin", k[1], left, self.expr(p[1]))

    def simple(self):
        k = self.t[self.i]
        if k[0] in ("num", "str"):
            self.i += 1
            return ("const", k[1])
        for w, v in (("nil", None), ("true", True), ("false", False)):
            if self.accept(w):
                return ("const", v)
        if self.accept("..."):
            return ("vararg",)
        if self.peek("{"):
            return self.table()
        if self.accept("function"):
            return self.func(False)
        return self.suffixed()

    def suffixed(self):
        if self.accept("("):
            e = ("paren", self.expr())
            self.expect(")")
        else:
            e = ("var", self.name())
        while True:
            k = self.t[self.i]
            if self.accept("."):
                e = ("index", e, ("const", self.name()))
            elif self.accept("["):
                e = ("index", e, self.expr())
                self.expect("]")
            elif self.accept(":"):
                n = self.name()
                e = ("method", e, n, self.args())
            elif k[0] == "str" or self.peek("(") or self.peek("{"):
                e = ("call", e, self.args(), k[2])
            else:
                return e

    def args(self):
        k = self.t[self.i]
        if k[0] == "str":
            self.i += 1
            return [("const", k[1])]
        if self.peek("{"):
            return [self.table()]
        self.expect("(")
        if self.accept(")"):
            return []
        a = self.exprs()
        self.expect(")")
        return a

    def table(self):
        self.expect("{")
        items = []
        while not self.accept("}"):
            if self.accept("["):
                key = self.expr()
                self.expect("]")
                self.expect("=")
                items.append((key, self.expr()))
            elif self.t[self.i][0] == "name" and self.t[self.i + 1][:2] == ("op", "="):
                key = ("const", self.name())
                self.i += 1
                items.append((key, self.expr()))
            else:
                items.append((None, self.expr()))
            if not (self.accept(",") or self.accept(";")) and not self.peek("}"):
                self.expect("}")
        return ("table", items)


class Scope:
    __slots__ = ("v", "up")

    def __init__(self, up=None):
        self.v, self.up = {}, up

    def find(self, n):
        s = self
        while s is not None:
            if n in s.v:
                return s
            s = s.up


class _Return(Exception):
    def __init__(self, v):
        self.v = v


class _Break(Exception):
    pass


def truthy(v):
    return v is not None and v is not False


def tostr(v):
    if v is None:
        return "nil"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return "%.14g" % v
    return v if isinstance(v, str) else "table" if isinstance(v, Table) else "function"


def tonum(v):
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        return v
    if isinstance(v, str):
        try:
            return int(v, 0) if re.fullmatch(r"\s*[+-]?(0[xX][0-9a-fA-F]+|[1-9]\d*|0)\s*", v) else float(v)
        except ValueError:
            return None
    return None


class Lua:
    def __init__(self, env=None, fallback=None, max_steps=5_000_000):
        self.g = Table(stdlib(self))
        for k, v in (env or {}).items():
            self.g.set(k, v)
        self.g.set("_G", self.g)
        self.fallback = fallback      # looked up when a global is unknown
        self.steps, self.max = 0, max_steps

    def run(self, src, args=()):
        ast = Parser(src).chunk()
        try:
            self.block(ast, Scope(), list(args))
        except _Return as r:
            return r.v
        except RecursionError:
            raise LuaError("nested too deeply")
        return []

    def call(self, f, args):
        if not callable(f):
            raise LuaError(f"attempt to call a {'nil' if f is None else type(f).__name__} value")
        r = f(*args)
        return r if isinstance(r, list) else [] if r is None else [r]

    def block(self, stats, sc, va):
        for s in stats:
            self.steps += 1
            if self.steps > self.max:
                raise LuaError("script ran for too long")
            getattr(self, "s_" + s[0])(s, sc, va)

    def s_return(self, s, sc, va):
        raise _Return(self.multi(s[1], sc, va))

    def s_break(self, s, sc, va):
        raise _Break()

    def s_do(self, s, sc, va):
        self.block(s[1], Scope(sc), va)

    def s_expr(self, s, sc, va):
        self.multi([s[1]], sc, va)

    def s_while(self, s, sc, va):
        try:
            while truthy(self.ev(s[1], sc, va)):
                self.steps += 1
                if self.steps > self.max:
                    raise LuaError("script ran for too long")
                self.block(s[2], Scope(sc), va)
        except _Break:
            pass

    def s_repeat(self, s, sc, va):
        try:
            while True:
                self.steps += 1
                if self.steps > self.max:
                    raise LuaError("script ran for too long")
                inner = Scope(sc)
                self.block(s[1], inner, va)
                if truthy(self.ev(s[2], inner, va)):
                    return
        except _Break:
            pass

    def s_if(self, s, sc, va):
        for c, b in s[1]:
            if truthy(self.ev(c, sc, va)):
                return self.block(b, Scope(sc), va)
        self.block(s[2], Scope(sc), va)

    def s_fornum(self, s, sc, va):
        a = [tonum(x) for x in self.multi(s[2], sc, va)] + [1]
        i, stop, step = a[0], a[1], a[2]
        if None in (i, stop, step) or step == 0:
            raise LuaError("bad 'for' limits")
        try:
            while i <= stop if step > 0 else i >= stop:
                self.steps += 1
                if self.steps > self.max:
                    raise LuaError("script ran for too long")
                inner = Scope(sc)
                inner.v[s[1]] = i
                self.block(s[3], inner, va)
                i += step
        except _Break:
            pass

    def s_forin(self, s, sc, va):
        f, st, ctl = (self.multi(s[2], sc, va) + [None] * 3)[:3]
        try:
            while True:
                self.steps += 1
                if self.steps > self.max:
                    raise LuaError("script ran for too long")
                r = self.call(f, [st, ctl])
                if not r or r[0] is None:
                    return
                ctl = r[0]
                inner = Scope(sc)
                for i, n in enumerate(s[1]):
                    inner.v[n] = r[i] if i < len(r) else None
                self.block(s[3], inner, va)
        except _Break:
            pass

    def s_local(self, s, sc, va):
        v = self.multi(s[2], sc, va)
        for i, n in enumerate(s[1]):
            sc.v[n] = v[i] if i < len(v) else None

    def s_localfunc(self, s, sc, va):
        sc.v[s[1]] = None
        sc.v[s[1]] = self.ev(s[2], sc, va)

    def s_assign(self, s, sc, va):
        v = self.multi(s[2], sc, va)
        for i, t in enumerate(s[1]):
            x = v[i] if i < len(v) else None
            if t[0] == "var":
                o = sc.find(t[1])
                if o:
                    o.v[t[1]] = x
                else:
                    self.g.set(t[1], x)
            elif t[0] == "index":
                o = self.ev(t[1], sc, va)
                if not isinstance(o, Table):
                    raise LuaError(f"attempt to index a {tostr(o)} value")
                o.set(self.ev(t[2], sc, va), x)
            else:
                raise LuaError("cannot assign")

    def multi(self, ex, sc, va):
        out = []
        for i, e in enumerate(ex):
            if i == len(ex) - 1 and e[0] in ("call", "method", "vararg"):
                out += self.many(e, sc, va)
            else:
                out.append(self.ev(e, sc, va))
        return out

    def many(self, e, sc, va):
        if e[0] == "vararg":
            return va
        if e[0] == "call":
            f = self.ev(e[1], sc, va)
            if not callable(f):
                raise LuaError(f"line {e[3]}: attempt to call {e[1][-1] if e[1][0] == 'var' else 'field'} (a {tostr(f)} value)")
            return self.call(f, self.multi(e[2], sc, va))
        o = self.ev(e[1], sc, va)
        return self.call(self.index(o, e[2]), [o] + self.multi(e[3], sc, va))

    def index(self, o, k):
        if isinstance(o, Table):
            return o.get(k)
        if isinstance(o, str):
            return self.g.get("string").get(k)
        raise LuaError(f"attempt to index a {tostr(o)} value (field {tostr(k)!r})")

    def ev(self, e, sc, va):
        op = e[0]
        if op == "const":
            return e[1]
        if op == "var":
            s = sc.find(e[1])
            if s:
                return s.v[e[1]]
            v = self.g.get(e[1])
            return self.fallback(e[1]) if v is None and self.fallback else v
        if op == "index":
            return self.index(self.ev(e[1], sc, va), self.ev(e[2], sc, va))
        if op in ("call", "method", "vararg"):
            r = self.many(e, sc, va)
            return r[0] if r else None
        if op == "paren":
            return self.ev(e[1], sc, va)
        if op == "table":
            t, n = Table(), 1
            for i, (k, v) in enumerate(e[1]):
                if k is not None:
                    t.set(self.ev(k, sc, va), self.ev(v, sc, va))
                elif i == len(e[1]) - 1 and v[0] in ("call", "method", "vararg"):
                    for x in self.many(v, sc, va):
                        t.set(n, x)
                        n += 1
                else:
                    t.set(n, self.ev(v, sc, va))
                    n += 1
            return t
        if op == "function":
            _, params, var, body = e

            def fn(*args):
                inner = Scope(sc)
                for i, p in enumerate(params):
                    inner.v[p] = args[i] if i < len(args) else None
                try:
                    self.block(body, inner, list(args[len(params):]) if var else [])
                except _Return as r:
                    return r.v
                return []
            return fn
        if op == "un":
            v = self.ev(e[2], sc, va)
            if e[1] == "not":
                return not truthy(v)
            if e[1] == "#":
                if isinstance(v, (Table, str)):
                    return v.length() if isinstance(v, Table) else len(v)
                raise LuaError("attempt to get length of a non-table")
            n = tonum(v)
            if n is None:
                raise LuaError("arithmetic on a non-number")
            return -n
        o = e[1]
        a = self.ev(e[2], sc, va)
        if o == "and":
            return self.ev(e[3], sc, va) if truthy(a) else a
        if o == "or":
            return a if truthy(a) else self.ev(e[3], sc, va)
        b = self.ev(e[3], sc, va)
        if o in ("==", "~="):
            same = a is b or (type(a) is bool) == (type(b) is bool) and a == b
            return same == (o == "==")
        if o == "..":
            if any(isinstance(x, (bool, Table)) or x is None or callable(x) for x in (a, b)):
                raise LuaError("attempt to concatenate a non-string")
            return tostr(a) + tostr(b)
        if o in ("<", ">", "<=", ">="):
            if not (isinstance(a, str) and isinstance(b, str)):
                if isinstance(a, str) or isinstance(b, str) or tonum(a) is None or tonum(b) is None:
                    raise LuaError("attempt to compare different types")
            return {"<": a < b, ">": a > b, "<=": a <= b, ">=": a >= b}[o]
        x, y = tonum(a), tonum(b)
        if x is None or y is None:
            raise LuaError("arithmetic on a non-number")
        if o in "/%" and y == 0:
            return float("nan")
        if o == "^":
            if abs(y) > 1024:
                raise LuaError("number too large")
            r = float(x) ** y
        else:
            r = {"+": lambda: x + y, "-": lambda: x - y, "*": lambda: x * y,
                 "/": lambda: x / y, "%": lambda: x % y}[o]()
        return Table.norm(r)


def pattern(p):
    """Translate a Lua pattern to a Python one (enough for DCS scripts)."""
    cls = {"a": "A-Za-z", "d": "0-9", "l": "a-z", "s": r"\s", "u": "A-Z", "w": "A-Za-z0-9", "x": "0-9A-Fa-f",
           "p": r"!-/:-@\[-`{-~"}
    out, i, inset = "", 0, False
    while i < len(p):
        c = p[i]
        if c == "%" and i + 1 < len(p):
            i += 1
            n = p[i]
            if n.lower() in cls:
                body = cls[n.lower()]
                out += body if inset else f"[{'^' if n.isupper() else ''}{body}]"
            else:
                out += re.escape(n)
        elif c == "[":
            inset = True
            out += c
        elif c == "]":
            inset = False
            out += c
        elif c == "-" and not inset:
            out += "*?"
        elif c in "{}|\\":
            out += "\\" + c
        else:
            out += c
        i += 1
    return out


def stdlib(L):
    def nxt(t, k=None):
        keys = list(t.h)
        raw = ("bool", k) if isinstance(k, bool) else Table.norm(k)
        i = 0 if k is None else keys.index(raw) + 1
        if i >= len(keys):
            return [None]
        key = keys[i]
        return [key[1] if isinstance(key, tuple) else key, t.h[key]]

    def pairs(t):
        if not isinstance(t, Table):
            raise LuaError("bad argument to 'pairs'")
        it = iter(list(t.h.items()))

        def step(_s, _c):
            for k, v in it:
                return [k[1] if isinstance(k, tuple) else k, v]
            return [None]
        return [step, t, None]

    def ipairs(t):
        if not isinstance(t, Table):
            raise LuaError("bad argument to 'ipairs'")
        return [lambda s, i: [None] if s.get(i + 1) is None else [i + 1, s.get(i + 1)], t, 0]

    def insert(t, a, *b):
        if not b:
            t.set(t.length() + 1, a)
        else:
            for i in range(t.length(), a - 1, -1):
                t.set(i + 1, t.get(i))
            t.set(a, b[0])

    def remove(t, i=None):
        n = t.length()
        i = n if i is None else i
        v = t.get(i)
        for j in range(i, n + 1):
            t.set(j, t.get(j + 1))
        return [v]

    def pcall(f, *a):
        try:
            return [True] + L.call(f, a)
        except (LuaError, TypeError, ValueError, AttributeError) as e:
            return [False, str(e)]

    def error(m=None, *_):
        raise LuaError(tostr(m))

    def fmt(f, *a):
        a = [tostr(x) if not isinstance(x, (int, float, str)) else x for x in a]
        f = re.sub(r"%(\d{4,})", "%", f).replace("%q", '"%s"').replace("%i", "%d")
        try:
            return f % tuple(a)
        except (TypeError, ValueError) as e:
            raise LuaError(str(e))

    def gsub(s, p, r, n=None):
        def rep(m):
            if isinstance(r, str):
                return re.sub(r"%(.)", lambda k: m.group(0) if k[1] == "0" else (m.group(int(k[1])) if m.re.groups else m.group(0))
                              if k[1].isdigit() else k[1], r)
            key = m.group(1) if m.re.groups else m.group(0)
            v = r.get(key) if isinstance(r, Table) else (L.call(r, [key]) or [None])[0]
            return tostr(v) if truthy(v) else m.group(0)
        out, c = re.subn(pattern(p), rep, tostr(s), count=n or 0)
        return [out, c]

    def find(s, p, init=1, plain=None):
        m = re.compile(re.escape(p) if truthy(plain) else pattern(p)).search(s, max(0, int(init) - 1))
        return [m.start() + 1, m.end()] + list(m.groups()) if m else [None]

    def match(s, p, init=1):
        m = re.compile(pattern(p)).search(s, max(0, int(init) - 1))
        return [None] if not m else list(m.groups()) or [m.group(0)]

    def sub(s, i, j=-1):
        n = len(s)
        i = max(1, i + n + 1 if i < 0 else i)
        j = j + n + 1 if j < 0 else min(j, n)
        return s[i - 1:j] if i <= j else ""

    def rep(s, n):
        if len(s) * n > 1_000_000:
            raise LuaError("string too long")
        return s * max(0, int(n))

    def setmeta(t, m):
        t.meta = m
        return [t]

    import math
    return {
        "pairs": pairs, "ipairs": ipairs, "next": nxt, "pcall": pcall, "error": error,
        "print": lambda *a: [], "tostring": lambda v=None: [tostr(v)], "tonumber": lambda v=None, b=10: [tonum(v)],
        "type": lambda v=None: ["nil" if v is None else "boolean" if isinstance(v, bool) else "number"
                                if isinstance(v, (int, float)) else "string" if isinstance(v, str)
                                else "table" if isinstance(v, Table) else "function"],
        "assert": lambda v=None, m="assertion failed", *a: [v, m, *a] if truthy(v) else error(m),
        "unpack": lambda t: t.array(), "setmetatable": setmeta, "getmetatable": lambda t: [getattr(t, "meta", None)],
        "rawget": lambda t, k: [t.h.get(k)], "select": lambda n, *a: [len(a)] if n == "#" else list(a[n - 1:]),
        "table": Table({"insert": insert, "remove": remove, "getn": lambda t: [t.length()],
                        "concat": lambda t, s="": [s.join(tostr(x) for x in t.array())], "sort": lambda *a: []}),
        "string": Table({"format": fmt, "gsub": gsub, "find": find, "match": match, "sub": sub, "rep": rep,
                         "len": lambda s: [len(s)], "lower": lambda s: [s.lower()], "upper": lambda s: [s.upper()]}),
        "math": Table({"floor": lambda x: [math.floor(x)], "ceil": lambda x: [math.ceil(x)], "abs": lambda x: [abs(x)],
                       "max": lambda *a: [max(a)], "min": lambda *a: [min(a)], "pi": math.pi,
                       "rad": lambda x: [math.radians(x)], "sin": lambda x: [math.sin(x)], "cos": lambda x: [math.cos(x)],
                       "huge": float("inf")}),
    }


# ---- plain data files -------------------------------------------------------

def to_py(v):
    """Lua table -> dict. Lists stay dicts with keys 1, 2, 3 so nothing is lost."""
    return {(k[1] if isinstance(k, tuple) else k): to_py(x) for k, x in v.h.items()} if isinstance(v, Table) else v


def load_data(src):
    """Read a data-only Lua file. Returns (dict of globals, returned value)."""
    L = Lua(max_steps=200_000)
    std = set(L.g.h)
    r = L.run(src)
    return {k: to_py(v) for k, v in L.g.h.items() if k not in std}, to_py(r[0]) if r else None


def quote(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\r", "\\r") + '"'


def dump(v, depth=0):
    """Write a value exactly the way DCS does: tabs, sorted keys, %.14g numbers."""
    if isinstance(v, dict):
        tab = "\t" * (depth + 1)
        rows = "".join(f"{tab}[{quote(k) if isinstance(k, str) else tostr(k)}] = {dump(v[k], depth + 1)},\n"
                       for k in sorted(v, key=lambda k: (isinstance(k, str), k)))
        return "{\n" + rows + "\t" * depth + "}"
    return quote(v) if isinstance(v, str) else tostr(v)
