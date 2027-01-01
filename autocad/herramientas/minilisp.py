# -*- coding: utf-8 -*-
"""
Intérprete MÍNIMO de AutoLISP para probar funciones de cálculo fuera de
AutoCAD (sin dibujo: no hay entmake, command, ssget...).

Implementa alcance dinámico, enteros/reales como AutoLISP, listas,
defun con "/ locales", setq, if, cond, while, foreach, repeat, progn,
and, or, lambda, quote y las funciones de listas y matemáticas usuales.

Uso:
    from minilisp import Lisp
    L = Lisp(); L.cargar("archivo.lsp"); L.llamar("MI:FUNC", arg1, arg2)
"""
import functools
import math
import re


class Sym(str):
    pass


T = Sym("T")


class Func:
    def __init__(self, nombre, params, locales, cuerpo):
        self.nombre, self.params, self.locales, self.cuerpo = nombre, params, locales, cuerpo


class Lisp:
    def __init__(self):
        self.glob = {Sym("PI"): math.pi}
        self.pila = []
        self.builtins = {}
        self._registrar()

    # ------------------------------------------------------------ lector
    def leer(self, texto):
        texto = re.sub(r";\|.*?\|;", " ", texto, flags=re.S)
        toks = re.findall(r'"(?:[^"\\]|\\.)*"|;[^\n]*|[()\']|[^\s()\'";]+', texto)
        toks = [t for t in toks if not t.startswith(";")]
        pos = 0

        def uno():
            nonlocal pos
            t = toks[pos]
            pos += 1
            if t == "(":
                lst = []
                while toks[pos] != ")":
                    if toks[pos] == ".":
                        # (a . b) -> ("DOT", a, b); (a b . c) -> (a . (b . c))
                        pos += 1
                        resto = uno()
                        for x in reversed(lst):
                            resto = ("DOT", x, resto)
                        lst = resto
                        continue
                    lst.append(uno())
                pos += 1
                return lst
            if t == "'":
                return [Sym("QUOTE"), uno()]
            if t.startswith('"'):
                return t[1:-1].encode("latin-1", "replace").decode("unicode_escape", "replace") if "\\" in t else t[1:-1]
            # sólo números como los de AutoLISP: Python también lee "inf", "nan" o "1_000"
            if re.fullmatch(r"[-+]?\d+", t):
                return int(t)
            if re.fullmatch(r"[-+]?(\d+\.?\d*|\.\d+)([eE][-+]?\d+)?", t):
                return float(t)
            return Sym(t.upper())

        out = []
        while pos < len(toks):
            out.append(uno())
        return out

    def cargar(self, ruta):
        texto = open(ruta, "rb").read().decode("latin-1")
        for f in self.leer(texto):
            if isinstance(f, list) and f and f[0] in ("DEFUN", "SETQ"):
                self.ev(f)

    # ------------------------------------------------------------ entorno
    def get(self, s):
        for marco in reversed(self.pila):
            if s in marco:
                return marco[s]
        if s in self.glob:
            return self.glob[s]
        return self.builtins.get(s)

    def set(self, s, v):
        for marco in reversed(self.pila):
            if s in marco:
                marco[s] = v
                return v
        self.glob[s] = v
        return v

    # ------------------------------------------------------------ evaluar
    def ev(self, x):
        if isinstance(x, Sym):
            if x == "T":
                return T
            if x == "NIL":
                return None
            return self.get(x)
        if not isinstance(x, list):
            return x
        if not x:
            return None
        h = x[0]
        if h == "QUOTE":
            return x[1]
        if h == "SETQ":
            v = None
            for i in range(1, len(x), 2):
                v = self.set(x[i], self.ev(x[i + 1]))
            return v
        if h == "DEFUN":
            params, locales, lista = [], [], x[2] or []
            dest = params
            for a in lista:
                if a == "/":
                    dest = locales
                else:
                    dest.append(a)
            f = Func(x[1], params, locales, x[3:])
            # como AutoLISP: (defun *error* ...) con *error* local queda local
            self.set(x[1], f)
            return x[1]
        if h == "LAMBDA":
            params = list(x[1] or [])
            loc = []
            if "/" in params:
                i = params.index("/")
                params, loc = params[:i], params[i + 1:]
            return Func("LAMBDA", params, loc, x[2:])
        if h == "IF":
            if self.ev(x[1]) is not None:
                return self.ev(x[2])
            return self.ev(x[3]) if len(x) > 3 else None
        if h == "COND":
            for cl in x[1:]:
                v = self.ev(cl[0])
                if v is not None:
                    for e in cl[1:]:
                        v = self.ev(e)
                    return v
            return None
        if h == "WHILE":
            v = None
            while self.ev(x[1]) is not None:
                for e in x[2:]:
                    v = self.ev(e)
            return v
        if h == "REPEAT":
            v = None
            for _ in range(int(self.ev(x[1]))):
                for e in x[2:]:
                    v = self.ev(e)
            return v
        if h == "FOREACH":
            var = x[1]
            lst = self.ev(x[2]) or []
            self.pila.append({var: None})
            v = None
            try:
                for e in lst:
                    self.pila[-1][var] = e
                    for b in x[3:]:
                        v = self.ev(b)
            finally:
                self.pila.pop()
            return v
        if h == "PROGN":
            v = None
            for e in x[1:]:
                v = self.ev(e)
            return v
        if h == "AND":
            for e in x[1:]:
                if self.ev(e) is None:
                    return None
            return T
        if h == "OR":
            for e in x[1:]:
                if self.ev(e) is not None:
                    return T
            return None
        f = self.ev(h) if isinstance(h, (Sym, list)) else h
        args = [self.ev(a) for a in x[1:]]
        return self.aplicar(f, args, h)

    def aplicar(self, f, args, nombre="?"):
        if isinstance(f, list) and f and f[0] == "LAMBDA":
            f = self.ev(f)
        elif isinstance(f, Sym):
            f = self.get(f)
        if isinstance(f, Func):
            marco = {p: (args[i] if i < len(args) else None) for i, p in enumerate(f.params)}
            for l in f.locales:
                marco[l] = None
            self.pila.append(marco)
            try:
                v = None
                for e in f.cuerpo:
                    v = self.ev(e)
                return v
            finally:
                self.pila.pop()
        if callable(f):
            return f(*args)
        raise NameError("función no definida: %s" % nombre)

    def llamar(self, nombre, *args):
        return self.aplicar(self.get(Sym(nombre.upper())), list(args), nombre)

    # ------------------------------------------------------------ builtins
    def _registrar(self):
        B = self.builtins
        b = lambda v: T if v else None

        def num(*a):
            return all(isinstance(v, int) and not isinstance(v, bool) for v in a)

        def div(a, *r):
            for v in r:
                a = (int(a / v) if num(a, v) else a / v)
            return a

        def lst(v):
            return v if v else []

        def par(v):
            return isinstance(v, tuple) and len(v) == 3 and v[0] == "DOT"

        def cxr(path):
            def f(v):
                for c in reversed(path):
                    if par(v):                      # (a . b) de cons
                        v = v[1] if c == "A" else v[2]
                        continue
                    v = lst(v)
                    if c == "A":
                        v = v[0] if v else None
                    else:
                        v = v[1:] if len(v) > 1 else None
                return v
            return f

        for name in ("CAR", "CDR", "CADR", "CDDR", "CAAR", "CDAR", "CADDR", "CADDDR", "CADAR", "CDDDR"):
            B[Sym(name)] = cxr(name[1:-1])
        B.update({
            Sym("+"): lambda *a: sum(a) if a else 0,
            Sym("-"): lambda a, *r: (a - sum(r)) if r else -a,
            Sym("*"): lambda *a: math.prod(a),
            Sym("/"): div,
            Sym("1+"): lambda a: a + 1, Sym("1-"): lambda a: a - 1,
            Sym("="): lambda *a: b(all(a[0] == v for v in a[1:])),
            Sym("/="): lambda a, c: b(a != c),
            Sym("<"): lambda *a: b(all(a[i] < a[i + 1] for i in range(len(a) - 1))),
            Sym(">"): lambda *a: b(all(a[i] > a[i + 1] for i in range(len(a) - 1))),
            Sym("<="): lambda *a: b(all(a[i] <= a[i + 1] for i in range(len(a) - 1))),
            Sym(">="): lambda *a: b(all(a[i] >= a[i + 1] for i in range(len(a) - 1))),
            Sym("MIN"): lambda *a: min(a), Sym("MAX"): lambda *a: max(a),
            Sym("ABS"): abs, Sym("SQRT"): lambda a: math.sqrt(a),
            Sym("SIN"): math.sin, Sym("COS"): math.cos,
            Sym("ATAN"): lambda a, c=None: math.atan(a) if c is None else math.atan2(a, c),
            Sym("EXPT"): lambda a, c: a ** c, Sym("REM"): lambda a, c: math.fmod(a, c) if not num(a, c) else a % c,
            Sym("FIX"): lambda a: int(a) if a >= 0 else -int(-a), Sym("FLOAT"): float,
            Sym("NOT"): lambda a: b(a is None), Sym("NULL"): lambda a: b(a is None),
            Sym("LIST"): lambda *a: list(a) if a else None,
            Sym("CONS"): lambda a, c: [a] + lst(c) if isinstance(c, list) or c is None else ("DOT", a, c),
            Sym("APPEND"): lambda *a: (sum((lst(v) for v in a), []) or None),
            Sym("REVERSE"): lambda a: list(reversed(lst(a))) or None,
            Sym("LENGTH"): lambda a: len(lst(a)),
            Sym("NTH"): lambda i, a: lst(a)[i] if i < len(lst(a)) else None,
            Sym("LAST"): lambda a: lst(a)[-1] if a else None,
            Sym("ASSOC"): lambda k, a: next((e for e in lst(a) if (isinstance(e, list) and e and e[0] == k)
                                             or (par(e) and e[1] == k)), None),
            Sym("MEMBER"): lambda k, a: (lambda l: l[l.index(k):] if k in l else None)(lst(a)),
            Sym("SUBST"): lambda n, o, a: [n if e == o else e for e in lst(a)] or None,
            Sym("EQUAL"): lambda a, c, fz=0: b(a == c or (isinstance(a, (int, float)) and isinstance(c, (int, float)) and abs(a - c) <= fz)),
            Sym("EQ"): lambda a, c: b(a is c or a == c),
            Sym("DISTANCE"): lambda p, q: math.dist(p[:2] if len(p) < 3 or len(q) < 3 else p, q[:2] if len(p) < 3 or len(q) < 3 else q),
            Sym("STRCASE"): lambda s, *r: s.lower() if r and r[0] is not None else s.upper(),
            Sym("NUMBERP"): lambda a: b(isinstance(a, (int, float))),
            Sym("PRINC"): lambda *a: a[0] if a else None,
            Sym("ITOA"): str, Sym("RTOS"): lambda v, *a: "%.*f" % (a[1] if len(a) > 1 else 4, v),
            Sym("GETVAR"): lambda n: self.glob.get(Sym("*SYSVAR-" + n.upper() + "*"), 0),
            Sym("SETVAR"): lambda n, v: self.glob.__setitem__(Sym("*SYSVAR-" + n.upper() + "*"), v) or v,
            Sym("STRCAT"): lambda *a: "".join(a),
            Sym("VL-LOAD-COM"): lambda: None,
            Sym("VL-MEMBER-IF"): lambda f, l: (lambda L: next((L[i:] for i, e in enumerate(L) if self.aplicar(f, [e]) is not None), None))(lst(l)),
            # como AutoLISP: devuelve el primer valor no nil del predicado (no T)
            Sym("VL-SOME"): lambda f, *ls: next((r for r in (self.aplicar(f, list(e)) for e in zip(*map(lst, ls)))
                                                if r is not None), None),
            Sym("VL-REMOVE-IF-NOT"): lambda f, l: [e for e in lst(l) if self.aplicar(f, [e]) is not None] or None,
            Sym("VL-REMOVE-IF"): lambda f, l: [e for e in lst(l) if self.aplicar(f, [e]) is None] or None,
            Sym("VL-REMOVE"): lambda x, l: [e for e in lst(l) if e != x] or None,
            Sym("POLAR"): lambda p, a, d: [p[0] + d * math.cos(a), p[1] + d * math.sin(a)] + list(p[2:]),
            Sym("ANGLE"): lambda p, q: math.atan2(q[1] - p[1], q[0] - p[0]) % (2 * math.pi),
            Sym("LOGAND"): lambda *a: functools.reduce(lambda x, y: x & y, a),
            Sym("DISTOF"): lambda t, *m: (lambda x: x)(float(t)) if __import__("re").fullmatch(r"\s*[-+]?(\d+\.?\d*|\.\d+)\s*", t or "") else None,
            Sym("GETENV"): lambda k: None, Sym("SETENV"): lambda k, v: v,
            Sym("APPLY"): lambda f, l: self.aplicar(f, list(l or [])),
            Sym("MAPCAR"): lambda f, *ls: [self.aplicar(f, list(t)) for t in zip(*map(lst, ls))] or None,
        })

        def wc_regex(pat):
            out, i = "", 0
            while i < len(pat):
                c = pat[i]
                if c == "`" and i + 1 < len(pat):
                    out += re.escape(pat[i + 1]); i += 2; continue
                if c == "#": out += "[0-9]"
                elif c == "@": out += "[A-Za-z]"
                elif c == ".": out += "[^A-Za-z0-9]"
                elif c == "*": out += ".*"
                elif c == "?": out += "."
                elif c == "[":
                    j = pat.index("]", i + 1)
                    cl = pat[i + 1:j]
                    out += "[^" + cl[1:] + "]" if cl.startswith("~") else "[" + cl + "]"
                    i = j
                else: out += re.escape(c)
                i += 1
            return out

        def wcmatch(s, pat):
            for alt in pat.split(","):
                neg = alt.startswith("~")
                if neg: alt = alt[1:]
                m = re.fullmatch(wc_regex(alt), s, flags=re.S) is not None
                if m != neg:
                    return T
            return None

        def atof(s):
            m = re.match(r"\s*[-+]?(\d+\.?\d*|\.\d+)", s)
            return float(m.group(0)) if m else 0.0

        def substr(s, i, n=None):
            return s[i - 1:] if n is None else s[i - 1:i - 1 + n]

        def search(pat, s, start=0):
            r = s.find(pat, start)
            return r if r >= 0 else None

        B.update({
            Sym("WCMATCH"): wcmatch, Sym("STRLEN"): len, Sym("SUBSTR"): substr, Sym("ATOF"): atof,
            Sym("ATOI"): lambda s: int(atof(s)),
            Sym("VL-STRING-SEARCH"): search,
            Sym("VL-STRING-TRIM"): lambda c, s: s.strip(c), Sym("VL-STRING-RIGHT-TRIM"): lambda c, s: s.rstrip(c),
            Sym("VL-STRING-LEFT-TRIM"): lambda c, s: s.lstrip(c),
            Sym("VL-STRING-SUBST"): lambda n, o, s, *r: s.replace(o, n, 1),
            Sym("VL-STRING-TRANSLATE"): lambda a, b2, s: s.translate(str.maketrans(a, b2)),
            Sym("VL-STRING->LIST"): lambda s: [ord(c) for c in s] or None,
            Sym("VL-LIST->STRING"): lambda l: "".join(chr(c) for c in lst(l)),
            Sym("CHR"): chr, Sym("ASCII"): lambda s: ord(s[0]) if s else 0,
            Sym("NUMBERP"): lambda a: b(isinstance(a, (int, float))),
            Sym("ZEROP"): lambda a: b(a == 0), Sym("MINUSP"): lambda a: b(a < 0),
            Sym("LISTP"): lambda a: b(a is None or isinstance(a, (list, tuple))),
        })

        def vl_sort(l, f):
            import functools
            def cmp(p, q):
                if self.aplicar(f, [p, q]) is not None:
                    return -1
                if self.aplicar(f, [q, p]) is not None:
                    return 1
                return 0
            return sorted(lst(l), key=functools.cmp_to_key(cmp)) or None

        B[Sym("VL-SORT")] = vl_sort

        def vl_sort_i(l, f):
            # Devuelve las posiciones en orden (conserva los repetidos)
            datos = lst(l)
            if f in ("<", ">"):
                return sorted(range(len(datos)), key=lambda i: datos[i], reverse=(f == ">")) or None
            import functools
            return sorted(range(len(datos)), key=functools.cmp_to_key(
                lambda i, j: -1 if self.aplicar(f, [datos[i], datos[j]]) is not None
                else (1 if self.aplicar(f, [datos[j], datos[i]]) is not None else 0))) or None

        B[Sym("VL-SORT-I")] = vl_sort_i

        # Arreglos (safearray) de una dimensión, como los de AutoCAD:
        # tipo 3 = entero largo, 5 = real. Fuera de rango -> error.
        class Arreglo:
            def __init__(self, tipo, lim):
                if not par(lim):
                    raise RuntimeError("vlax-make-safearray: límites (inferior . superior)")
                self.tipo, self.lo = tipo, lim[1]
                self.datos = [0 if tipo == 3 else 0.0] * (lim[2] - lim[1] + 1)

            def _i(self, i):
                if not isinstance(i, int) or not (0 <= i - self.lo < len(self.datos)):
                    raise RuntimeError("safearray: índice fuera de rango: %r" % (i,))
                return i - self.lo

            def poner(self, i, v):
                if self.tipo == 3 and not (isinstance(v, int) and not isinstance(v, bool)):
                    raise RuntimeError("safearray de enteros: valor no entero %r" % (v,))
                if self.tipo == 5 and not isinstance(v, (int, float)):
                    raise RuntimeError("safearray de reales: valor no numérico %r" % (v,))
                self.datos[self._i(i)] = float(v) if self.tipo == 5 else v
                return v

        def sa_fill(a, l):
            l = lst(l)
            if len(l) > len(a.datos):
                raise RuntimeError("vlax-safearray-fill: demasiados valores")
            for k, v in enumerate(l):
                a.poner(a.lo + k, v)
            return a

        B[Sym("VLAX-MAKE-SAFEARRAY")] = lambda t, lim: Arreglo(t, lim)
        B[Sym("VLAX-SAFEARRAY-GET-ELEMENT")] = lambda a, i: a.datos[a._i(i)]
        B[Sym("VLAX-SAFEARRAY-PUT-ELEMENT")] = lambda a, i, v: a.poner(i, v)
        B[Sym("VLAX-SAFEARRAY-FILL")] = sa_fill
        B[Sym("VLAX-SAFEARRAY->LIST")] = lambda a: list(a.datos) or None

        # Errores atrapados (vl-catch-all-apply) y sin ActiveX: en las
        # pruebas no hay AutoCAD, así que vlax-get-acad-object falla y el
        # código toma su camino de respaldo, igual que en un programa sin COM.
        class ErrorAtrapado:
            def __init__(self, msg):
                self.msg = msg

        def catch_all(f, l=None):
            try:
                return self.aplicar(f, list(lst(l)))
            except Exception as e:      # noqa: BLE001 - igual que AutoLISP: atrapa todo
                return ErrorAtrapado(str(e))

        def sin_activex(*_a):
            raise RuntimeError("ActiveX no disponible en las pruebas")

        B[Sym("VL-CATCH-ALL-APPLY")] = catch_all
        B[Sym("VL-CATCH-ALL-ERROR-P")] = lambda x: b(isinstance(x, ErrorAtrapado))
        B[Sym("VL-CATCH-ALL-ERROR-MESSAGE")] = lambda x: x.msg
        B[Sym("VLAX-GET-ACAD-OBJECT")] = sin_activex
        B[Sym("VL-REGISTRY-READ")] = lambda *a: None
        B[Sym("VL-REGISTRY-WRITE")] = lambda *a: None
        B[Sym("VL-PRINC-TO-STRING")] = lambda x: "nil" if x is None else str(x)

        def tipo(x):
            if x is None:
                return None
            if isinstance(x, Sym):
                return Sym("SYM")
            if isinstance(x, str):
                return Sym("STR")
            if isinstance(x, bool):
                return Sym("SYM")
            if isinstance(x, int):
                return Sym("INT")
            if isinstance(x, float):
                return Sym("REAL")
            if isinstance(x, (list, tuple)):
                return Sym("LIST")
            if isinstance(x, Func):
                return Sym("USUBR")
            if callable(x):
                return Sym("SUBR")
            return Sym("VLA-OBJECT")

        if Sym("TYPE") not in B:
            B[Sym("TYPE")] = tipo
