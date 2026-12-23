# -*- coding: utf-8 -*-
"""
Prueba automática de MALLA-PUNTOS (sin AutoCAD).

Ejecuta el código AutoLISP REAL del bundle (MP_MallaPuntos.lsp) con el
intérprete minilisp.py:

1. Curvas: terrenos sintéticos cuya elevación exacta se conoce; compara el
   método nuevo (ENTRECURVAS) con el anterior (IDW).
2. Puntos: la red de triángulos (TIN). Revisa con aritmética exacta que sea
   de Delaunay (ningún punto dentro del círculo de un triángulo vecino), que
   cubra justo el contorno de los puntos, que un plano salga exacto y los
   casos especiales (repetidos, alineados, Z = 0, capa de la malla, lado
   máximo). Si está scipy, compara además los triángulos con los de scipy.
3. El comando completo con un AutoCAD simulado (cuadro, selección, puntos
   creados): desde puntos, desde puntos con batimetría y color, desde curvas,
   No a la advertencia de muchos puntos y puntos alineados.

    python herramientas/probar_malla.py
"""
import math
import os
import random
import re
import sys
import tempfile
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from minilisp import Lisp, Sym, T  # noqa: E402

MALLA = os.path.join(os.path.dirname(AQUI), "MemoPRO.bundle", "Contents", "LISP", "Topografia", "MP_MallaPuntos.lsp")

FALLAS = []


def chk(cond, msg):
    print("   %s %s" % ("ok   " if cond else "FALLA", msg))
    if not cond:
        FALLAS.append(msg)


def nuevo_lisp(cfg=None):
    L = Lisp()
    L.cargar(MALLA)
    cfg = cfg or {}
    L.glob[Sym("MEMO:CFG")] = lambda k: cfg.get(k, "")
    L.glob[Sym("MEMO:CFG-NUM")] = lambda k: float(cfg.get(k, 0) or 0)
    return L


# ---------------------------------------------------------------------------
# 1. Curvas
# ---------------------------------------------------------------------------
def circulo(r, n=72):
    return [[r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)] for i in range(n)]


CASOS = [
    # nombre, curvas (z verts cerrada), elevación exacta, puntos, error medio máx. permitido
    ("Cono, curvas cada 10 m",
     [[100 - 0.1 * r, circulo(r), Sym("T")] for r in range(10, 101, 10)],
     lambda p: 100 - 0.1 * math.hypot(*p),
     [[float(x), float(y)] for x in range(-90, 91, 6) for y in range(-90, 91, 6) if 10 <= math.hypot(x, y) <= 95],
     0.02),
    ("Plano, curvas rectas cada 30 m",
     [[0.05 * x, [[float(x), 0.0], [float(x), 200.0]], None] for x in range(0, 301, 30)],
     lambda p: 0.05 * p[0],
     [[float(x), float(y)] for x in range(2, 299, 4) for y in range(10, 191, 20)],
     0.01),
    ("Ladera ondulada, curvas cada 1 m",
     [[float(z), [[float(x), (z - 2 * math.sin(x / 20)) / 0.1] for x in range(0, 201, 5)], None] for z in range(0, 21)],
     lambda p: 0.1 * p[1] + 2 * math.sin(p[0] / 20),
     [[float(x), float(y)] for x in range(3, 198, 7) for y in range(30, 170, 7)],
     0.03),
    ("Batimetría (Z negativas), curvas cada 1 m",
     [[-0.1 * r, circulo(r), Sym("T")] for r in range(10, 101, 10)],
     lambda p: -0.1 * math.hypot(*p),
     [[float(x), float(y)] for x in range(-90, 91, 9) for y in range(-90, 91, 9) if 10 <= math.hypot(x, y) <= 95],
     0.02),
]


def curvas():
    print("\n1. DESDE CURVAS")
    L = nuevo_lisp()
    for nombre, cv, exacta, puntos, tolerancia in CASOS:
        L.llamar("mpi:preparar", cv)
        prep = L.llamar("mp-prepare-curves", cv)
        print("== %s (%d puntos)" % (nombre, len(puntos)))
        for metodo, fn in (("ENTRECURVAS", lambda p: L.llamar("mpi:entre-curvas", p)),
                           ("IDW anterior", lambda p: L.llamar("mpi:idw", p, prep, 2))):
            res = [fn(p) for p in puntos]
            err = [abs(r - exacta(p)) for r, p in zip(res, puntos) if r is not None]
            huecos = sum(r is None for r in res)
            medio = sum(err) / len(err) if err else float("inf")
            print("   %-13s error medio %.3f m   máx %.3f m   puntos sin valor %d" % (metodo, medio, max(err or [0]), huecos))
            if metodo == "ENTRECURVAS":
                chk(medio <= tolerancia and not huecos,
                    "ENTRECURVAS: error medio <= %.3f y 0 puntos sin valor" % tolerancia)


# ---------------------------------------------------------------------------
# 2. Puntos: red de triángulos
# ---------------------------------------------------------------------------
def casco(P):
    """Contorno (casco convexo) en sentido contrario al reloj, sin puntos alineados."""
    P = sorted(set(P))
    if len(P) < 3:
        return P

    def cr(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in P:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(P):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def dist_contorno(H, x, y):
    """> 0 dentro del contorno H, < 0 fuera (distancia al borde más cercano)."""
    d = 1e99
    for i in range(len(H)):
        (ax, ay), (bx, by) = H[i], H[(i + 1) % len(H)]
        d = min(d, ((bx - ax) * (y - ay) - (by - ay) * (x - ax)) / math.hypot(bx - ax, by - ay))
    return d


def red(L):
    g = lambda n: L.glob.get(Sym(n.upper()))
    nt = g("mpt:*nt*")
    P = [(int(x), int(y)) for x, y in zip(g("mpt:*x*").datos, g("mpt:*y*").datos)]
    return g("mpt:*t*").datos[:nt], g("mpt:*h*").datos[:nt], P


def revisar_red(L):
    """Errores de la red armada (con enteros de Python: exacto)."""
    t, h, P = red(L)
    err = []

    def orient(a, b, c):
        return (a[1] - c[1]) * (b[0] - c[0]) - (a[0] - c[0]) * (b[1] - c[1])
    suma = 0
    for k in range(0, len(t), 3):
        o = orient(P[t[k]], P[t[k + 1]], P[t[k + 2]])
        if o <= 0:
            err.append("triángulo degenerado o al revés")
        suma += o
    H = casco(P)
    area = abs(sum(H[i][0] * H[i - 1][1] - H[i - 1][0] * H[i][1] for i in range(len(H)))) / 2
    if suma / 2 != area:
        err.append("los triángulos no cubren justo el contorno (%g de %g)" % (suma / 2, area))
    sig = lambda e: e - 2 if e % 3 == 2 else e + 1
    for e in range(len(t)):
        o = h[e]
        if o != -1 and (h[o] != e or t[e] != t[sig(o)] or t[sig(e)] != t[o]):
            err.append("vecinos mal enlazados")
            break
    if len(set(t)) + L.glob[Sym("MPT:*SALTADOS*")] != len(P):
        err.append("puntos que no quedaron en la red")
    malas = 0
    for e in range(len(t)):
        o = h[e]
        if o == -1 or o < e:
            continue
        a0 = e - e % 3
        p0, pr, pl = P[t[a0 + (e + 2) % 3]], P[t[e]], P[t[a0 + (e + 1) % 3]]
        p1 = P[t[(o - o % 3) + (o + 2) % 3]]
        dx, dy, ex, ey, fx, fy = (p0[0] - p1[0], p0[1] - p1[1], pr[0] - p1[0], pr[1] - p1[1], pl[0] - p1[0], pl[1] - p1[1])
        ap, bp, cp = dx * dx + dy * dy, ex * ex + ey * ey, fx * fx + fy * fy
        if dx * (ey * cp - bp * fy) - dy * (ex * cp - bp * fx) + ap * (ex * fy - ey * fx) < 0:
            malas += 1
    if malas:
        err.append("%d aristas no cumplen Delaunay" % malas)
    return err, len(t) // 3


def preparar(L, pts, capas=None, capa_malla="MALLA_PUNTOS", cero=None, lado=0.0):
    datos = [[(capas[i] if capas else "TOPO"), float(x), float(y), float(z)] for i, (x, y, z) in enumerate(pts)]
    return L.llamar("mpt:preparar", datos, capa_malla, cero, lado)


def meandro(largo=600.0, amp=60.0, onda=300.0, paso=3.0):
    """Arroyo serpenteante: eje y = amp sen(2 pi x / onda), ancho 10 + 2 sen(s / 90).
    Devuelve (eje, cadenamientos del eje, orilla A, orilla B); A queda a la izquierda."""
    eje = [(i * paso, amp * math.sin(2 * math.pi * i * paso / onda)) for i in range(int(largo / paso) + 1)]
    s = [0.0]
    for a, b in zip(eje, eje[1:]):
        s.append(s[-1] + math.dist(a, b))
    A, B = [], []
    for k, (x, y) in enumerate(eje):
        d = amp * 2 * math.pi / onda * math.cos(2 * math.pi * x / onda)
        n = math.hypot(d, 1.0)
        w = 10 + 2 * math.sin(s[k] / 90)
        A.append((x - d / n * w / 2, y + 1 / n * w / 2))
        B.append((x + d / n * w / 2, y - 1 / n * w / 2))
    return eje, s, A, B


def herradura():
    """Arroyo en U: 100 m de ida, media vuelta de 40 m de radio y 100 m de regreso."""
    eje = [(float(x), 0.0) for x in range(0, 101, 4)]
    eje += [(100 + 40 * math.sin(a / 20 * math.pi), 40 - 40 * math.cos(a / 20 * math.pi)) for a in range(1, 20)]
    eje += [(float(x), 80.0) for x in range(100, -1, -4)]
    A, B = [], []
    for k in range(len(eje)):
        p0, p1 = eje[max(0, k - 1)], eje[min(len(eje) - 1, k + 1)]
        tx, ty = p1[0] - p0[0], p1[1] - p0[1]
        n = math.hypot(tx, ty)
        A.append((eje[k][0] - ty / n * 5, eje[k][1] + tx / n * 5))
        B.append((eje[k][0] + ty / n * 5, eje[k][1] - tx / n * 5))
    return A, B


def poligono(A, B, girar=0, invertir=False):
    """Polígono del arroyo (orilla A, extremo, orilla B de regreso, extremo) y
    sus dos aristas de extremo."""
    pol = A + B[::-1]
    m = len(pol)
    fines = [len(A) - 1, m - 1]
    if invertir:
        pol = pol[::-1]
        fines = [(m - 2 - f) % m for f in fines]
    pol = pol[girar:] + pol[:girar]
    return pol, sorted((f - girar) % m for f in fines)


def dentro_pol(pol, x, y):
    c, j = False, len(pol) - 1
    for i in range(len(pol)):
        (xi, yi), (xj, yj) = pol[i], pol[j]
        if (yi > y) != (yj > y) and x < xi + (xj - xi) * (y - yi) / (yj - yi):
            c = not c
        j = i
    return c


def puntos():
    print("\n2. DESDE PUNTOS: RED DE TRIÁNGULOS")
    L = nuevo_lisp()
    z = lambda x, y: L.llamar("mpt:z", [float(x), float(y)])
    rnd = random.Random(7)
    try:
        import numpy
        from scipy.spatial import Delaunay
    except ImportError:
        Delaunay = None
    # formas de nube de puntos
    nubes = [
        ("al azar, 600 puntos", [(rnd.uniform(0, 300), rnd.uniform(0, 200), rnd.uniform(10, 20)) for _ in range(600)]),
        ("cuadrícula 20 x 20 (cuatro puntos en un círculo)", [(x * 5.0, y * 5.0, 1 + 0.1 * x + 0.3 * y) for x in range(20) for y in range(20)]),
        ("6 transectos de 120 puntos (batimetría)", [(x * 0.5, y * 20.0 + rnd.uniform(-0.01, 0.01), rnd.uniform(-5, -1)) for y in range(6) for x in range(120)]),
        ("6 transectos exactos (alineados)", [(x * 0.5, y * 20.0, -1.0 - y) for y in range(6) for x in range(120)]),
        ("UTM, 400 puntos", [(560000 + rnd.uniform(0, 800), 2110000 + rnd.uniform(0, 600), rnd.uniform(1, 50)) for _ in range(400)]),
        ("círculo de 64 y su centro", [(100 + 50 * math.cos(2 * math.pi * k / 64), 100 + 50 * math.sin(2 * math.pi * k / 64), 5.0) for k in range(64)] + [(100, 100, 9.0)]),
    ]
    for nombre, pts in nubes:
        t0 = time.time()
        r = preparar(L, pts)
        err, ntri = revisar_red(L) if r else (["no armó la red"], 0)
        chk(not err, "%s: %d triángulos, de Delaunay y cubre el contorno (%.1f s) %s" % (nombre, ntri, time.time() - t0, "; ".join(err)))
        if Delaunay is not None and nombre.startswith("al azar"):
            t, _, P = red(L)
            A = {frozenset(t[k:k + 3]) for k in range(0, len(t), 3)}
            B = {frozenset(map(int, s)) for s in Delaunay(numpy.array(P, dtype=float)).simplices}
            chk(A == B, "%s: mismos triángulos que scipy" % nombre)
    if Delaunay is None:
        print("   (sin scipy: se omite la comparación con scipy)")

    # plano: exacto (al redondeo de 0.1 mm de las coordenadas) y nada fuera del contorno
    plano = lambda x, y: 12.5 + 0.03 * x - 0.07 * y
    pts = [(x, y, plano(x, y)) for x, y in ((rnd.uniform(0, 200), rnd.uniform(0, 100)) for _ in range(300))]
    r = preparar(L, pts)
    caja = [min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)]
    chk(r and r[0] == 300 and abs(r[1] - min(p[2] for p in pts)) < 1e-9 and abs(r[2] - max(p[2] for p in pts)) < 1e-9
        and len(r[6]) == 4 and all(abs(a - b) < 1e-9 for a, b in zip(r[6], caja)),
        "devuelve cuántos puntos, el rango de Z y el rectángulo de los puntos")
    H = casco([(p[0], p[1]) for p in pts])
    peor = malos = dentro = fuera = 0
    for j in range(0, 101, 2):
        for i in range(-10, 211, 2):
            v, d = z(i, j), dist_contorno(H, i, j)
            if abs(d) < 0.002:
                continue
            if d > 0:
                dentro += 1
                malos += v is None
                peor = max(peor, abs(v - plano(i, j)) if v is not None else 0)
            else:
                fuera += 1
                malos += v is not None
    chk(malos == 0, "malla sólo dentro del contorno de los puntos (%d nodos dentro, %d fuera)" % (dentro, fuera))
    chk(peor < 1e-5, "un plano sale exacto (error máx %.1e)" % peor)
    chk(all(abs(z(x, y) - zz) < 1e-5 for x, y, zz in pts[:60]), "en cada punto medido da su propia Z")
    dif = 0
    for _ in range(200):
        x, y = rnd.uniform(-5, 205), rnd.uniform(-5, 105)
        u = L.glob[Sym("MPT:*U*")]
        b = L.llamar("mpt:buscar-todos", float(int((x - L.glob[Sym("MPT:*X0*")]) / u + .5)), float(int((y - L.glob[Sym("MPT:*Y0*")]) / u + .5)))
        dif += (z(x, y) is None) != (b is None)
    chk(dif == 0, "el recorrido entre triángulos encuentra lo mismo que revisar todos (200 puntos al azar)")

    cono = lambda x, y: 100 - 0.1 * math.hypot(x, y)
    preparar(L, [(x, y, cono(x, y)) for x, y in ((rnd.uniform(-100, 100), rnd.uniform(-100, 100)) for _ in range(800))])
    e = [abs(v - cono(x, y)) for x in range(-80, 81, 5) for y in range(-80, 81, 5) for v in [z(x, y)] if v is not None]
    chk(len(e) > 900 and sum(e) / len(e) < 0.02, "cono con 800 puntos: error medio %.3f m" % (sum(e) / len(e)))

    r = preparar(L, [(0, 0, 10), (0, 0, 12), (10, 0, 10), (0, 10, 10), (10, 10, 10)])
    chk(r and r[0] == 4 and abs(z(0, 0) - 11) < 1e-9, "puntos repetidos: se juntan con la Z promedio")
    r = preparar(L, [(0, 0, 5), (10, 0, 5), (0, 10, 5), (10, 10, 0), (5, 5, 99)], capas=["A", "A", "A", "A", "malla_puntos"])
    chk(r and r[0] == 3, "sin los de Z = 0 ni los de la capa de la malla anterior")
    r = preparar(L, [(0, 0, 5), (10, 0, 5), (0, 10, 5), (10, 10, 0)], cero=T)
    chk(r and r[0] == 4 and abs(z(10, 10)) < 1e-9, "con MALLA_CURVA_CERO = SI usa los de Z = 0")
    chk(preparar(L, [(0, 0, 1), (1, 1, 2)]) is None, "menos de 3 puntos: aviso y nada")
    chk(preparar(L, [(0, 0, 1), (0, 0, 2), (0, 0, 3)]) is None, "3 puntos en el mismo lugar: aviso y nada")
    chk(preparar(L, [(i, 2 * i, i + 1) for i in range(10)]) is None and z(1, 2) is None, "todos alineados: aviso y nada")
    g1 = [(rnd.uniform(0, 20), rnd.uniform(0, 20), 5) for _ in range(40)]
    g2 = [(rnd.uniform(80, 100), rnd.uniform(0, 20), 5) for _ in range(40)]
    preparar(L, g1 + g2)
    chk(z(50, 10) is not None, "dos grupos sin lado máximo: hay malla en el hueco entre ellos")
    preparar(L, g1 + g2, lado=15.0)
    chk(z(50, 10) is None and z(10, 10) is not None and z(90, 10) is not None,
        "con lado máximo 15: sin malla en el hueco, sí sobre cada grupo")


# ---------------------------------------------------------------------------
# 3. El comando completo con un AutoCAD simulado
# ---------------------------------------------------------------------------
class Ename:
    def __init__(self, i):
        self.i = i


def extremos():
    print("\n   Extremos del polígono de un arroyo:")
    L = nuevo_lisp()
    _, _, A, B = meandro()
    A2, B2 = herradura()
    casos = [("meandro de 800 m", A, B, 0, False), ("meandro, empezando a media orilla", A, B, 50, False),
             ("meandro dibujado al revés", A, B, 123, True), ("rectángulo de 4 vértices (200 x 10)",
             [(0, 0), (200, 0)], [(0, 10), (200, 10)], 0, False),
             ("herradura (extremos a 80 m uno del otro)", A2, B2, 7, False)]
    for nombre, a, b, girar, inv in casos:
        pol, fines = poligono(a, b, girar, inv)
        pts = [[float(x), float(y)] for x, y in pol]
        L.llamar("mpa:cargar", pts)
        ancho = 2 * L.llamar("mpa:area", pts) / L.glob[Sym("MPA:*PER*")]
        ext = L.llamar("mpa:extremos", 2.5 * ancho)
        o = ext and L.llamar("mpa:orillas", L.llamar("mpa:region", ext[0], ancho), L.llamar("mpa:region", ext[1], ancho))
        chk(ext is not None and sorted(ext) == fines and o and len(o[0]) == len(a) and len(o[1]) == len(b),
            "%s: encuentra sus 2 extremos y las orillas" % nombre)
    # una orilla a la distancia "fuera" de sus puntos (la otra, a "otra" de
    # los suyos) pasa a la Z de la otra: nada mientras la otra tenga puntos
    # hasta w más allá, todo a 3w (con los dos lados más allá de sus puntos
    # por casi lo mismo, cada uno sigue con lo suyo)
    casos = [((0, 0), 0.0), ((5, 0), 0.0), ((10, 0), 0.5), ((15, 0), 1.0), ((40, 0), 1.0),
             ((20, 12), 0.3), ((30.5, 29.6), 0.0), ((3, 10), 0.0), ((10, 10), 0.0), ((30, 40), 0.0)]
    r = [L.llamar("mpa:mezcla", float(a), float(b), 5.0) for (a, b), _ in casos]
    chk(all(abs(x - e) < 1e-9 for x, (_, e) in zip(r, casos)),
        "una orilla lejos de sus puntos pasa poco a poco a la Z de la otra (de w a 3w): %s"
        % ", ".join("%.2f" % x for x in r))


def dot(a, b):
    return ("DOT", a, b)


def campo(datos, codigo):
    for e in datos:
        if isinstance(e, tuple) and e[0] == "DOT" and e[1] == codigo:
            return e[2]
        if isinstance(e, list) and e and e[0] == codigo:
            return e[1:]
    return None


class CAD:
    """Lo mínimo de AutoCAD que usa MALLA-PUNTOS: entidades, capas, selección,
    variables, preguntas en la línea de comandos y cuadros de diálogo."""
    RADIOS = (("rb_puntos", "rb_curvas"), ("rb_5", "rb_10", "rb_15", "rb_20", "rb_custom"))

    def __init__(self, L, carpeta):
        self.L, self.ents, self.capas = L, [], {"0": (7, 0)}
        self.respuestas, self.selecciones, self.salida, self.dcl = [], [], [], {}
        self.cuadro, self.inicial, self.resultado, self.tiles, self.acciones = {}, None, None, {}, {}
        for k, v in dict(CMDECHO=1, FILEDIA=1, CMDACTIVE=0, DATE=2460000.5, PDMODE=0, PDSIZE=0.0, OSMODE=0,
                         TEMPPREFIX=carpeta + os.sep, DWGPREFIX=carpeta + os.sep, TEXTSTYLE="Standard", CLAYER="0").items():
            L.glob[Sym("*SYSVAR-%s*" % k)] = v
        B = L.builtins
        B[Sym("ENTMAKE")] = self.entmake
        B[Sym("ENTGET")] = lambda e: [dot(-1, e)] + self.ents[e.i][1]
        B[Sym("ENTDEL")] = self.entdel
        B[Sym("ENTNEXT")] = lambda e=None: (Ename(0 if e is None else e.i + 1)
                                            if (0 if e is None else e.i + 1) < len(self.ents) else None)
        B[Sym("SSGET")] = self.ssget
        B[Sym("SSLENGTH")] = len
        B[Sym("SSNAME")] = lambda ss, i: ss[i] if i < len(ss) else None
        B[Sym("TBLSEARCH")] = self.tblsearch
        self.preguntas = []

        def pedir(*a):
            self.preguntas.append(a[-1] if a and isinstance(a[-1], str) else "")
            return self.respuestas.pop(0)
        B[Sym("GETSTRING")] = B[Sym("GETPOINT")] = B[Sym("GETCORNER")] = pedir
        B[Sym("COMMAND")] = B[Sym("VL-CMDF")] = lambda *a: None
        B[Sym("OPEN")] = lambda ruta, modo: open(ruta, modo.lower(), encoding="latin-1")
        B[Sym("WRITE-LINE")] = lambda s, f=None: (f.write(s + "\n") if f else self.salida.append(s)) and s
        B[Sym("CLOSE")] = lambda f: f.close()
        B[Sym("PRINC")] = lambda *a: (self.salida.append(a[0]) if a and isinstance(a[0], str) else None, a[0] if a else None)[1]
        B[Sym("ALERT")] = lambda m: self.salida.append(m)
        self.trazos = []
        B[Sym("GRDRAW")] = lambda *a: self.trazos.append(a)
        B[Sym("REDRAW")] = lambda *a: None

        def salir(*a):
            raise RuntimeError("exit")
        B[Sym("EXIT")] = salir
        B[Sym("LOAD_DIALOG")] = self.load_dialog
        B[Sym("NEW_DIALOG")] = self.new_dialog
        B[Sym("SET_TILE")] = self.set_tile
        B[Sym("GET_TILE")] = lambda k: self.tiles.get(k, "0" if k.startswith(("rb_", "tgl_")) else "")
        B[Sym("MODE_TILE")] = lambda *a: None
        B[Sym("ACTION_TILE")] = lambda k, x: self.acciones.__setitem__(k, x)
        B[Sym("START_DIALOG")] = self.start_dialog
        B[Sym("DONE_DIALOG")] = lambda v=None: setattr(self, "hecho", 1 if v is None else v)
        B[Sym("UNLOAD_DIALOG")] = lambda *a: None

    # entidades y capas
    def capa(self, nombre, color=7, flags=0):
        self.capas[nombre.upper()] = (color, flags)

    def entmake(self, d):
        if campo(d, 0) == "LAYER":
            self.capa(campo(d, 2), campo(d, 62) or 7, campo(d, 70) or 0)
        else:
            self.ents.append([Ename(len(self.ents)), list(d), True])
        return d

    def entdel(self, e):
        self.ents[e.i][2] = not self.ents[e.i][2]
        return e

    def punto(self, capa, x, y, z):
        self.entmake([dot(0, "POINT"), dot(8, capa), [10, float(x), float(y), float(z)]])

    def vivas(self, tipo=None, capa=None):
        return [d for _, d, v in self.ents if v and (tipo is None or campo(d, 0) == tipo)
                and (capa is None or campo(d, 8).upper() == capa.upper())]

    def tblsearch(self, tabla, nombre):
        c = self.capas.get(nombre.upper()) if tabla.upper() == "LAYER" else None
        return [dot(0, "LAYER"), dot(2, nombre), dot(62, c[0]), dot(70, c[1])] if c else None

    def ssget(self, *a):
        def pasa(d, filtro):
            for p in filtro or []:
                k, v = p[1], p[2]
                valor = campo(d, k) if k != 410 else (campo(d, 410) or "Model")
                if valor is None or str(valor).upper() not in [x.strip().upper() for x in str(v).split(",")]:
                    return False
            return True
        if a and isinstance(a[0], str) and a[0].upper().lstrip("_") == "X":
            filtro, cand = (a[1] if len(a) > 1 else None), [e for e in self.ents if e[2]]
        else:
            filtro, f = (a[0] if a else None), (self.selecciones.pop(0) if self.selecciones else None)
            if f is None:
                return None          # Enter: nada seleccionado
            cand = [e for e in self.ents if e[2] and f(e[1])]
        return [e[0] for e in cand if pasa(e[1], filtro)] or None

    # cuadros de diálogo
    def load_dialog(self, ruta):
        self.dcl[os.path.basename(ruta)] = open(ruta, encoding="latin-1").read()
        return 5

    def new_dialog(self, nombre, *_):
        self.actual, self.tiles, self.acciones = nombre, {}, {}
        return T

    def set_tile(self, k, v):
        for g in self.RADIOS:
            if k in g and v == "1":
                for o in g:
                    self.tiles[o] = "0"
        self.tiles[k] = v
        return v

    def start_dialog(self):
        if self.actual != "mp_config":
            self.resultado = dict(self.tiles)
            return 1
        self.inicial = dict(self.tiles)          # lo que puso mp:dlg-inicializar
        for k, v in self.cuadro.items():          # lo que "cambia el usuario"
            self.set_tile(k, v)
        self.hecho = None
        self.L.ev(self.L.leer(self.acciones["btn_ok"])[0])
        return self.hecho

    def texto(self):
        return "".join(s for s in self.salida if isinstance(s, str))


def rgb(tc):
    return (tc >> 16, (tc >> 8) & 255, tc & 255)


def comando():
    print("\n3. EL COMANDO COMPLETO (AutoCAD simulado)")
    carpeta = tempfile.mkdtemp(prefix="malla_")
    rnd = random.Random(11)
    plano = lambda x, y: 12.0 + 0.02 * x + 0.05 * y

    def preparar_dibujo(cfg=None, z=plano, n=200):
        L = nuevo_lisp(cfg)
        cad = CAD(L, carpeta)
        cad.capa("TOPO")
        cad.capa("APAGADA", -7)
        cad.capa("MALLA_PUNTOS")
        pts = [(rnd.uniform(5, 195), rnd.uniform(5, 95)) for _ in range(n)]
        for x, y in pts:
            cad.punto("TOPO", x, y, z(x, y))
        for k in range(5):
            cad.punto("APAGADA", 50 + k, 300, 999.0)       # capa apagada: no se usa
            cad.punto("MALLA_PUNTOS", 10 * k, 10, 555.0)   # malla anterior: no se usa y se borra
        return L, cad, pts

    def correr(L, cad):
        try:
            L.llamar("c:MALLA-PUNTOS")
            return True
        except Exception as e:          # noqa: BLE001
            print("   ERROR al correr: %r" % e)
            return False

    # A) desde puntos, opción por omisión
    L, cad, pts = preparar_dibujo()
    cad.cuadro = {"eb_dx": "10", "eb_dy": "10"}
    cad.respuestas = ["", [0.0, 0.0], [200.0, 100.0]]     # sin polígono; esquinas
    cad.selecciones = [None]                              # Enter: todos los puntos visibles
    chk(correr(L, cad), "A) desde puntos: corre completo")
    s = cad.texto()
    chk('key = "rb_puntos"' in cad.dcl.get("mp_config.dcl", "") and cad.inicial.get("rb_puntos") == "1",
        "A) el cuadro trae 'Interpolar desde' con Puntos marcado")
    chk("Puntos utilizados: 200 (" in s and "5 puntos en capas apagadas" in s and "5 puntos de la capa MALLA_PUNTOS" in s,
        "A) usa los 200 puntos visibles; avisa de los de la capa apagada y de la malla anterior")
    malla = cad.vivas("POINT", "MALLA_PUNTOS")
    H = casco([(x, y) for x, y in pts])
    esperados = [(i, j) for j in range(0, 101, 10) for i in range(0, 201, 10) if dist_contorno(H, i, j) > 1e-6]
    chk(len(malla) == len(esperados) and all(campo(d, 10)[2] != 555.0 for d in malla),
        "A) %d puntos de malla: los nodos dentro del contorno (se esperaban %d); la malla anterior se borró" % (len(malla), len(esperados)))
    chk(all(abs(campo(d, 10)[2] - plano(*campo(d, 10)[:2])) <= 0.0051 for d in malla), "A) Z del plano, redondeada a 2 decimales")
    chk("Puntos utilizados:" in cad.dcl.get("mp_result.dcl", "") and cad.resultado.get("curves") == "200",
        "A) el cuadro final dice 'Puntos utilizados: 200'")
    chk(L.glob.get(Sym("MPT:*X*")) is None, "A) al terminar libera la memoria de la red")

    # B) desde puntos con color y batimetría (Z negativas)
    prof = lambda x, y: -2.0 - 0.05 * x - 0.02 * y
    L, cad, pts = preparar_dibujo(z=prof)
    cad.cuadro = {"eb_dx": "10", "eb_dy": "10", "tgl_color": "1", "rb_10": "1", "tgl_bati": "1"}
    cad.respuestas = ["", [0.0, 0.0], [200.0, 100.0]]
    cad.selecciones = [lambda d: campo(d, 8) == "TOPO"]   # selecciona sólo los de TOPO
    chk(correr(L, cad), "B) desde puntos con color y batimetría: corre completo")
    malla = cad.vivas("POINT", "MALLA_PUNTOS")
    colores = {campo(d, 420) for d in malla}
    hondo = min(malla, key=lambda d: campo(d, 10)[2])
    bajo = max(malla, key=lambda d: campo(d, 10)[2])
    chk(len(colores) >= 8, "B) los puntos salen de %d colores (antes, con batimetría, de uno solo)" % len(colores))
    chk(rgb(campo(hondo, 420)) == (11, 9, 68) and rgb(campo(bajo, 420)) == (36, 18, 0),
        "B) lo más hondo azul oscuro y lo menos hondo café (escala invertida)")

    # C) desde curvas, y el cuadro recuerda la opción
    L = nuevo_lisp()
    cad = CAD(L, carpeta)
    cad.capa("CVL_CURV_D")
    for x in range(30, 301, 30):
        cad.entmake([dot(0, "LWPOLYLINE"), dot(8, "CVL_CURV_D"), dot(38, 0.05 * x), dot(70, 0),
                     [10, float(x), 0.0], [10, float(x), 200.0]])
    cad.cuadro = {"eb_dx": "10", "eb_dy": "10", "rb_curvas": "1"}
    cad.respuestas = ["", [0.0, 0.0], [300.0, 200.0]]
    chk(correr(L, cad), "C) desde curvas: corre completo")
    s = cad.texto()
    malla = cad.vivas("POINT", "MALLA_PUNTOS")
    dentro = [d for d in malla if 30 <= campo(d, 10)[0] <= 300]
    chk("Curvas utilizadas: 10" in s and "Curvas utilizadas:" in cad.dcl.get("mp_result.dcl", ""),
        "C) dice 'Curvas utilizadas: 10'")
    chk(len(malla) == 31 * 21 and all(abs(campo(d, 10)[2] - 0.05 * campo(d, 10)[0]) <= 0.0061 for d in dentro),
        "C) malla completa con la Z entre curvas (%d puntos)" % len(malla))
    cad.cuadro = {"eb_dx": "10", "eb_dy": "10"}
    cad.respuestas = ["", [0.0, 0.0], [300.0, 200.0]]
    correr(L, cad)
    chk(cad.inicial.get("rb_curvas") == "1" and cad.inicial.get("rb_puntos") == "0",
        "C) la siguiente vez el cuadro ya trae Curvas marcado")

    # D) No a la advertencia de muchos puntos: no genera nada
    L, cad, pts = preparar_dibujo()
    L.glob[Sym("*MP-MAX-PTS*")] = 5
    cad.cuadro = {"eb_dx": "10", "eb_dy": "10"}
    cad.respuestas = ["", [0.0, 0.0], [200.0, 100.0], "N"]
    cad.selecciones = [None]
    chk(correr(L, cad), "D) No a la advertencia: corre sin error")
    malla = cad.vivas("POINT", "MALLA_PUNTOS")
    chk("Cancelado." in cad.texto() and len(malla) == 5 and all(campo(d, 10)[2] == 555.0 for d in malla),
        "D) no crea malla y deja la anterior como estaba")

    # E) puntos alineados: aviso, nada más
    L = nuevo_lisp()
    cad = CAD(L, carpeta)
    cad.capa("TOPO")
    for k in range(20):
        cad.punto("TOPO", 5.0 * k, 2.0 * k, 10.0 + k)
    cad.cuadro = {"eb_dx": "10", "eb_dy": "10"}
    cad.respuestas = ["", [0.0, 0.0], [100.0, 50.0]]
    cad.selecciones = [None]
    chk(correr(L, cad), "E) puntos alineados: corre sin error")
    chk("todos en una l" in cad.texto() and not cad.vivas("POINT", "MALLA_PUNTOS") and L.glob.get(Sym("MPT:*X*")) is None,
        "E) avisa que están alineados, no crea malla y libera la memoria")

    # F) como la prueba del usuario: 178 puntos en unos 25 x 20 m y un polígono de
    #    800 x 1200 m a 0.50 (3.8 millones de nodos): la malla se limita a la zona
    #    de los puntos y sus nodos son los mismos de la retícula del polígono
    L = nuevo_lisp()
    cad = CAD(L, carpeta)
    cad.capa("TOPO")
    cad.capa("LIMITE")
    pol = [(572395.31, 2111421.85), (573189.14, 2111440.0), (573170.0, 2112629.88), (572401.0, 2112600.0)]
    cad.entmake([dot(0, "LWPOLYLINE"), dot(8, "LIMITE"), dot(90, 4), dot(70, 1)] + [[10, x, y] for x, y in pol])
    cx, cy = 572800.0, 2112000.0
    pts = [(cx + rnd.uniform(0, 24.3), cy + rnd.uniform(0, 19.7)) for _ in range(178)]
    for x, y in pts:
        cad.punto("TOPO", x, y, plano(x - cx, y - cy))
    cad.cuadro = {"eb_dx": "0.5", "eb_dy": "0.5"}
    cad.respuestas = ["S", "N"]          # polígono: Sí; si saliera la advertencia: No
    cad.selecciones = [lambda d: campo(d, 0) == "LWPOLYLINE", lambda d: campo(d, 8) == "TOPO"]
    t0 = time.time()
    chk(correr(L, cad), "F) pocos puntos y un polígono enorme: corre completo")
    t = time.time() - t0
    s = cad.texto()
    x0, y0 = min(p[0] for p in pol), min(p[1] for p in pol)
    bx0, by0, bx1, by1 = min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)
    i0, i1 = max(0, int((bx0 - x0) / 0.5)), min(1587, 1 + int((bx1 - x0) / 0.5))
    j0, j1 = max(0, int((by0 - y0) / 0.5)), min(2416, 1 + int((by1 - y0) / 0.5))
    m = re.search(r"\nMalla: (\d+) x (\d+) = (\d+) pts \(poligono\)\.", s)
    chk("Malla ajustada a la zona de los puntos (el área completa daba 1588 x 2417)" in s and "ADVERTENCIA" not in s
        and m and (int(m.group(1)), int(m.group(2))) == (i1 - i0 + 1, j1 - j0 + 1),
        "F) ajusta la malla a la zona de los puntos: %s en vez de 1588 x 2417, sin advertencia"
        % ("%s x %s" % (m.group(1), m.group(2)) if m else "?"))
    H = casco(pts)
    esperados = {(i, j) for i in range(i0, i1 + 1) for j in range(j0, j1 + 1)
                 if dist_contorno(H, x0 + 0.5 * i, y0 + 0.5 * j) > 1e-6}
    malla = cad.vivas("POINT", "MALLA_PUNTOS")
    nodos, desfase = set(), 0.0
    for d in malla:
        x, y = campo(d, 10)[:2]
        i, j = round((x - x0) / 0.5), round((y - y0) / 0.5)
        desfase = max(desfase, abs(x - (x0 + 0.5 * i)), abs(y - (y0 + 0.5 * j)))
        nodos.add((i, j))
    chk(nodos == esperados and desfase < 1e-6 and len(malla) == len(esperados),
        "F) %d puntos de malla: los nodos de la retícula del polígono dentro del contorno (se esperaban %d) (%.1f s)"
        % (len(malla), len(esperados), t))
    chk(all(abs(campo(d, 10)[2] - plano(campo(d, 10)[0] - cx, campo(d, 10)[1] - cy)) <= 0.0051 for d in malla),
        "F) Z del plano, redondeada a 2 decimales")

    # G) los puntos quedan fuera del área elegida (más arriba o más a la derecha): aviso, y nada más
    for lado, esq1, esq2 in (("arriba", [0.0, 500.0], [200.0, 600.0]), ("a un lado", [500.0, 0.0], [700.0, 100.0])):
        L, cad, pts = preparar_dibujo()
        cad.cuadro = {"eb_dx": "10", "eb_dy": "10"}
        cad.respuestas = ["", esq1, esq2, "N"]
        cad.selecciones = [None]
        chk(correr(L, cad), "G) área %s de los puntos: corre sin error" % lado)
        s = cad.texto()
        malla = cad.vivas("POINT", "MALLA_PUNTOS")
        chk("quedan fuera del área de la malla" in s and "\nMalla: " not in s and "ADVERTENCIA" not in s
            and len(malla) == 5 and all(campo(d, 10)[2] == 555.0 for d in malla) and L.glob.get(Sym("MPT:*X*")) is None,
            "G) área %s: avisa, no crea malla, deja la anterior como estaba y libera la memoria" % lado)


def arroyo():
    print("\n4. SIGUIENDO UN ARROYO (AutoCAD simulado)")
    carpeta = tempfile.mkdtemp(prefix="arroyo_")
    eje, s, A, B = meandro()
    pol, _ = poligono(A, B, girar=50)
    f = lambda sc: 100.0 - 0.01 * sc                      # el arroyo baja 1 cm por metro
    ancho = lambda sc: 10 + 2 * math.sin(sc / 90)

    def en_eje(sc):
        k = max(i for i in range(len(s) - 1) if s[i] <= sc)
        t = (sc - s[k]) / (s[k + 1] - s[k])
        tx, ty = eje[k + 1][0] - eje[k][0], eje[k + 1][1] - eje[k][1]
        n = math.hypot(tx, ty)
        return eje[k][0] + t * tx, eje[k][1] + t * ty, tx / n, ty / n

    def cortes(est_a, est_b, sesgo=0.0):
        """Cortes levantados sólo a los lados (el cauce no se pudo levantar):
        un lado 60 cm más alto que el otro y el terreno sube al alejarse.
        sesgo: ángulo (grados) de la línea del corte contra la normal al eje."""
        r = []
        for lado, est, sg, dz in (("A", est_a, 1, 0.3), ("B", est_b, -1, -0.3)):
            for sc in est:
                cx, cy, tx, ty = en_eje(sc)
                nx, ny = -ty, tx
                th = math.radians(sesgo)
                ux, uy = nx * math.cos(th) + tx * math.sin(th), ny * math.cos(th) + ty * math.sin(th)
                for d in (1.5, 4.0, 8.0, 15.0):
                    # distancia d a la orilla, sobre la línea del corte
                    r.append((lado, cx + sg * ux * (ancho(sc) / 2 + d), cy + sg * uy * (ancho(sc) / 2 + d),
                              f(sc) + 0.1 * d + dz))
        return r

    def proyectar(x, y):
        mejor = None
        for k in range(len(eje) - 1):
            (ax, ay), (bx, by) = eje[k], eje[k + 1]
            dx, dy = bx - ax, by - ay
            t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
            px, py = ax + t * dx, ay + t * dy
            d2 = (x - px) ** 2 + (y - py) ** 2
            if mejor is None or d2 < mejor[0]:
                lado = 1 if dx * (y - ay) - dy * (x - ax) > 0 else -1
                mejor = (d2, s[k] + t * (s[k + 1] - s[k]), lado * math.sqrt(d2))
        return mejor[1], mejor[2]

    def esperado(sc, v, talud, fondo, d=1.5):
        """Corte del cauce: el último punto de cada lado a d de su orilla
        (A más alto que B), talud hasta la orilla y fondo de orilla a orilla
        que baja hacia el centro. v: 0 en la orilla A, 1 en la B."""
        za, zb = f(sc) + 0.1 * d + 0.3, f(sc) + 0.1 * d - 0.3
        ba, bb = za - talud * d, zb - talud * d
        return ba + (bb - ba) * v - fondo * ancho(sc) * min(v, 1 - v)

    def errores(cad, salvo=None, talud=0.5, fondo=0.1):
        """Dentro del cauce, la malla contra el corte esperado. salvo: (x, y)
        alrededor del cual (15 m) no se mide."""
        e = []
        for d in cad.vivas("POINT", "MALLA_PUNTOS"):
            x, y, z = campo(d, 10)
            if dentro_pol(pol, x, y) and not (salvo and math.dist((x, y), salvo) < 15):
                sc, o = proyectar(x, y)
                if 60 <= sc <= 720:
                    v = (ancho(sc) / 2 - o) / ancho(sc)          # 0 en la orilla A, 1 en la B
                    e.append(abs(z - esperado(sc, v, talud, fondo)))
        return e

    def errores_talud(cad):
        """Fuera del polígono, entre el último punto (a 1.5 m) y la orilla:
        talud de 50% hasta la orilla."""
        e = []
        for d in cad.vivas("POINT", "MALLA_PUNTOS"):
            x, y, z = campo(d, 10)
            if not dentro_pol(pol, x, y):
                sc, o = proyectar(x, y)
                dist = abs(o) - ancho(sc) / 2
                if 60 <= sc <= 720 and 0.05 < dist < 1.4:
                    orilla = esperado(sc, 0.0 if o > 0 else 1.0, 0.5, 0.1)
                    e.append(abs(z - (orilla + 0.5 * dist)))
        return e

    # 10 y 20 m más allá de cada extremo del arroyo, siguiendo el eje: no son
    # de ningún lado (no deben contar para las orillas)
    (x0, y0), (x1, y1) = eje[0], eje[1]
    (xa, ya), (xb, yb) = eje[-1], eje[-2]
    fuera = [("F", x0 - (x1 - x0) / math.dist(eje[0], eje[1]) * k, y0 - (y1 - y0) / math.dist(eje[0], eje[1]) * k, 115.0)
             for k in (10, 20)]
    fuera += [("F", xa + (xa - xb) / math.dist(eje[-1], eje[-2]) * k, ya + (ya - yb) / math.dist(eje[-1], eje[-2]) * k, 85.0)
              for k in (10, 20)]

    def dibujo(lados, con=("A", "B", "F"), extra=(), cfg=None):
        L = nuevo_lisp(cfg)
        cad = CAD(L, carpeta)
        cad.capa("TOPO")
        cad.capa("ARROYO")
        for lado, x, y, z in list(lados) + fuera + list(extra):
            if lado in con:
                cad.punto("TOPO", x, y, z)
        cad.entmake([dot(0, "LWPOLYLINE"), dot(8, "ARROYO"), dot(90, len(pol)), dot(70, 1)]
                    + [[10, float(x), float(y)] for x, y in pol])
        return L, cad

    def correr(L, cad, cuadro, respuestas, selecciones):
        cad.cuadro, cad.respuestas, cad.selecciones, cad.salida, cad.trazos = cuadro, respuestas, selecciones, [], []
        try:
            L.llamar("c:MALLA-PUNTOS")
            return True
        except Exception as e:          # noqa: BLE001
            print("   ERROR al correr: %r" % e)
            return False

    def resumen(e):
        return sum(e) / max(1, len(e)), max(e or [0])

    def malla(cad):
        return {(round(x, 3), round(y, 3)): z for x, y, z in (campo(d, 10) for d in cad.vivas("POINT", "MALLA_PUNTOS"))}

    esquinas = [[-20.0, -90.0], [620.0, 90.0]]
    es_pol = lambda d: campo(d, 0) == "LWPOLYLINE"
    con_arroyo = {"eb_dx": "4", "eb_dy": "4", "tgl_arroyo": "1"}
    sin_arroyo = {"eb_dx": "4", "eb_dy": "4", "tgl_arroyo": "0"}
    estaciones = list(range(30, int(s[-1]), 60))
    lados = cortes(estaciones, estaciones)
    por_lado = len(lados) // 2

    # H) cortes cada 60 m, de frente: confirma los extremos que encontró
    L, cad = dibujo(lados)
    t0 = time.time()
    chk(correr(L, cad, con_arroyo, [""] + esquinas + [""], [None, es_pol]),
        "H) siguiendo un arroyo: corre completo (%.1f s)" % (time.time() - t0))
    txt = cad.texto()
    malla_h = malla(cad)
    m = re.search(r"Cauce: (\d+) puntos proyectados.*?ancho medio ([\d.]+) m", txt)
    proyectados, ancho_medio = (int(m.group(1)), float(m.group(2))) if m else (0, 0.0)
    chk('key = "tgl_arroyo"; label = "Seguir un arroyo' in cad.dcl.get("mp_config.dcl", ""),
        "H) el cuadro trae la casilla 'Seguir un arroyo'")
    colores = sorted(set(t[2] for t in cad.trazos))
    verdes = [math.dist(t[0][:2], t[1][:2]) for t in cad.trazos if t[2] == 3]
    chk(len(cad.trazos) == (len(A) - 1) + (len(B) - 1) + 25 and colores == [2, 3, 4] and max(verdes) < 14
        and any("los cortes (verde) deben cruzar el arroyo" in p for p in cad.preguntas) and "Ojo:" not in txt,
        "H) marca en pantalla las orillas (amarillo y azul) y 25 cortes (verde) de orilla a orilla (de %.1f a %.1f m) "
        "y pregunta si están bien" % (min(verdes), max(verdes)))
    real = sum(ancho(s[-1] * i / 1000) for i in range(1001)) / 1001
    chk(re.search(r"Arroyo: eje de 79\d\.\d\d m", txt) and abs(ancho_medio - real) < 0.15,
        "H) el eje mide lo del arroyo (~792 m) y los cortes van de frente: ancho medio %.2f m (real %.2f)" % (ancho_medio, real))
    chk("Puntos de los lados: %d de un lado y %d del otro (a menos" % (por_lado, por_lado) in txt and proyectados > 500
        and ("Puntos utilizados: %d + %d proyectados en el arroyo" % (2 * por_lado + len(fuera), proyectados)) in txt
        and "de los %d y %d puntos más cercanos" % (len(estaciones), len(estaciones)) in txt
        and "Talud de 50% del último punto de cada lado a la orilla; fondo con 10% hacia el centro" in txt,
        "H) usa los %d puntos de cada lado (no los de más allá de los extremos), de ellos los %d de la orilla, "
        "y proyecta %d (talud 50%%, fondo 10%%)" % (por_lado, len(estaciones), proyectados))
    # más allá de los puntos de los dos lados (antes de 30 y después de 750,
    # a más de ~5 m): el cauce sigue con la Z de los últimos
    m = re.search(r"En (\d+) cortes \(más allá de los puntos levantados\) el cauce sigue con la Z de los últimos", txt)
    # (antes de 10 el corte es el de 30 y después de 770 el de 750: sin
    # seguir bajando con el arroyo; el cadenamiento del comando puede ir en
    # cualquier sentido, así que se revisan los dos extremos)
    e_fin, n_ini = [], 0
    for (x, y), z in malla_h.items():
        sc, o = proyectar(x, y)
        if dentro_pol(pol, x, y) and (sc < 10 or sc > 770):
            v = (ancho(sc) / 2 - o) / ancho(sc)
            ult = 30 if sc < 10 else 750
            n_ini += sc < 10
            za, zb = f(ult) + 0.15 + 0.3 - 0.75, f(ult) + 0.15 - 0.3 - 0.75
            e_fin.append(abs(z - (za + (zb - za) * v - 0.1 * ancho(sc) * min(v, 1 - v))))
    chk(m and 12 <= int(m.group(1)) <= 20 and "sólo un lado tiene puntos cerca" not in txt
        and len(e_fin) - n_ini > 10 and n_ini > 3 and max(e_fin) < 0.06,
        "H) en los extremos, más allá de los puntos, el cauce sigue con la Z de los últimos (%s cortes de %d; "
        "error máximo %.3f m)" % (m.group(1) if m else "0", int(round(792 / 3.98)) + 1, max(e_fin or [9])))
    e1 = errores(cad)
    chk(len(e1) > 300 and resumen(e1)[1] < 0.06 and resumen(e1)[0] < 0.02,
        "H) dentro del cauce sigue el arroyo, con el fondo 10%% más bajo hacia el centro: error medio %.3f m, "
        "máximo %.3f m (%d puntos de malla)" % (resumen(e1) + (len(e1),)))
    et = errores_talud(cad)
    chk(len(et) > 50 and resumen(et)[1] < 0.06 and resumen(et)[0] < 0.02,
        "H) del último punto de cada lado a la orilla, talud de 50%%: error medio %.3f m, máximo %.3f m (%d puntos)"
        % (resumen(et) + (len(et),)))
    # la misma malla sin seguir el arroyo (red normal)
    correr(L, cad, sin_arroyo, [""] + esquinas, [None])
    chk(cad.inicial.get("tgl_arroyo") == "1", "H) la siguiente vez el cuadro ya trae marcada la casilla")
    e0 = errores(cad)
    chk(e0 and resumen(e0)[1] > 3 * resumen(e1)[1] and resumen(e0)[0] > 3 * resumen(e1)[0],
        "H) sin seguir el arroyo no sale así: error medio %.3f m, máximo %.3f m" % resumen(e0))

    # H2) cortes de un lado a media distancia de los del otro y chuecos (25
    # grados); talud 0 (de la orilla al último punto, plano) y fondo 10%
    plano = {"MALLA_ARROYO_TALUD": "0"}
    L, cad = dibujo(cortes(estaciones, [sc + 30 for sc in estaciones[:-1]], sesgo=25), cfg=plano)
    correr(L, cad, con_arroyo, [""] + esquinas + [""], [None, es_pol])
    e2 = errores(cad, talud=0.0)
    chk("Talud de 0% del último punto" in cad.texto(), "H2) MEMO_CONFIG > MALLA_ARROYO_TALUD = 0: sin talud")
    correr(L, cad, sin_arroyo, [""] + esquinas, [None])
    e3 = errores(cad, talud=0.0)
    # (los puntos de un corte chueco quedan en otro cadenamiento que el del
    # corte: la referencia ya no es exacta, pero un punto lejano tomado
    # como orilla daría medio metro o más)
    chk(len(e2) > 300 and resumen(e2)[1] < 0.10 and resumen(e2)[0] < 0.04 and resumen(e3)[0] > 5 * resumen(e2)[0],
        "H2) cortes alternados y chuecos: error medio %.3f m, máximo %.3f m (sin arroyo: %.3f y %.3f)"
        % (resumen(e2) + resumen(e3)))

    # H3) un punto levantado dentro del cauce: se usa como está (ahí no se proyecta)
    cx, cy, tx, ty = en_eje(400.0)
    hondo = ("A", cx, cy, f(400.0) - 2.0)
    L, cad = dibujo(lados, extra=[hondo])
    correr(L, cad, con_arroyo, [""] + esquinas + [""], [None, es_pol])
    txt3 = cad.texto()
    malla_3 = malla(cad)
    cerca = sorted((math.dist(p, (cx, cy)), malla_3[p] - malla_h.get(p, 1e9)) for p in malla_3 if math.dist(p, (cx, cy)) < 3.0)
    lejos = [abs(malla_3[p] - malla_h.get(p, 1e9)) for p in malla_3 if math.dist(p, (cx, cy)) > 15.0]
    chk("; 1 dentro del cauce (se usan como están)" in txt3
        and ("Cauce: %d puntos proyectados" % (proyectados - 1)) in txt3
        and ("Puntos utilizados: %d + %d proyectados" % (2 * por_lado + len(fuera) + 1, proyectados - 1)) in txt3
        and cerca and cerca[0][1] < -0.1 and all(dz < -0.01 for _, dz in cerca)
        and len(malla_3) == len(malla_h) and max(lejos) < 1e-9,
        "H3) un punto levantado dentro del cauce se usa como está: la malla junto a él baja (%s) y a más de "
        "15 m queda igual" % ", ".join("%.2f m a %.1f m" % (dz, dd) for dd, dz in cerca))

    # I) los extremos no le gustan al usuario: los marca con dos clics
    L, cad = dibujo(lados)
    clic1 = [(A[-1][0] + B[-1][0]) / 2 + 1.0, (A[-1][1] + B[-1][1]) / 2]
    clic2 = [(A[0][0] + B[0][0]) / 2 - 1.0, (A[0][1] + B[0][1]) / 2]
    chk(correr(L, cad, con_arroyo, [""] + esquinas + ["N", clic1, clic2, ""], [None, es_pol])
        and ("Cauce: %d puntos proyectados" % proyectados) in cad.texto()
        and resumen(errores(cad))[1] < 0.06 and sum("los cortes (verde)" in p for p in cad.preguntas) == 2,
        "I) con No, se marcan los extremos con dos clics, se vuelven a mostrar los cortes y sale lo mismo")

    # I2) los clics, en las orillas en lugar de los extremos: los cortes salen
    # a lo largo del arroyo; avisa, y con No se vuelven a marcar
    L, cad = dibujo(lados)
    mal1, mal2 = list(A[len(A) // 2]), list(B[len(B) // 2])
    chk(correr(L, cad, con_arroyo, [""] + esquinas + ["N", mal1, mal2, "N", clic1, clic2, ""], [None, es_pol])
        and "Ojo: los cortes miden" in cad.texto() and "parece que los extremos no son los correctos" in cad.texto()
        and ("Cauce: %d puntos proyectados" % proyectados) in cad.texto(),
        "I2) clics en las orillas en vez de los extremos: avisa que los cortes no cruzan el arroyo y se vuelven a marcar")

    # J) sin puntos de un lado: avisa y no crea malla
    L, cad = dibujo(lados, con=("A",))
    chk(correr(L, cad, con_arroyo, [""] + esquinas + [""], [None, es_pol]),
        "J) puntos de un solo lado: corre sin error")
    chk("no hay puntos con elevación de un lado del arroyo" in cad.texto() and not cad.vivas("POINT", "MALLA_PUNTOS")
        and L.glob.get(Sym("MPT:*X*")) is None,
        "J) avisa que falta un lado, no crea malla y libera la memoria")
    # J2) con MEMO_CONFIG > MALLA_ARROYO_DIST = 1, los puntos (a 1.5 m) quedan lejos
    L, cad = dibujo(lados, cfg={"MALLA_ARROYO_DIST": "1"})
    correr(L, cad, con_arroyo, [""] + esquinas + [""], [None, es_pol])
    chk("Puntos de los lados: 0 de un lado y 0 del otro (a menos de 1.00 m" in cad.texto()
        and "no hay puntos con elevación de un lado del arroyo" in cad.texto(),
        "J2) MEMO_CONFIG > MALLA_ARROYO_DIST = 1: sólo busca a 1 m de las orillas")

    # L) como en el dibujo del usuario: de un lado sólo hay puntos hasta la
    # mitad del arroyo y más allá el terreno de ese lado (un cerro) queda
    # lejos de la orilla. Antes ese tramo quedaba a la red normal, que subía
    # hacia el cerro; ahora la orilla sin puntos toma la Z de la otra.
    cerro = []
    for sc in range(30, int(s[-1]), 20):
        cx, cy, tx, ty = en_eje(sc)
        cerro += [("A", cx - ty * (ancho(sc) / 2 + d), cy + tx * (ancho(sc) / 2 + d), f(sc) + 0.8 * d) for d in (45.0, 60.0)]
    medio = [p for p in lados if p[0] == "B" or proyectar(p[1], p[2])[0] <= 400]
    L, cad = dibujo(medio, extra=cerro)
    correr(L, cad, con_arroyo, [""] + esquinas + [""], [None, es_pol])
    txt = cad.texto()
    eL, alto, sube = [], [], []
    for d in cad.vivas("POINT", "MALLA_PUNTOS"):
        x, y, z = campo(d, 10)
        sc, o = proyectar(x, y)
        v = (ancho(sc) / 2 - o) / ancho(sc)
        orilla_b = f(sc) + 0.1 * 1.5 - 0.3 - 0.5 * 1.5      # la orilla B (último punto a 1.5 m, talud 50%)
        if dentro_pol(pol, x, y):
            if 470 <= sc <= 720:
                eL.append(abs(z - (orilla_b - 0.1 * ancho(sc) * min(v, 1 - v))))
            if 420 <= sc < 470:
                alto.append(z - orilla_b)
        elif 470 <= sc <= 720 and o > 0 and 0.05 < o - ancho(sc) / 2 < 1.4:
            # por fuera, del lado sin puntos: de la orilla sube hacia el cerro
            # (no hay un "último punto" con su talud)
            sube.append((z - orilla_b) / (o - ancho(sc) / 2))
    m = re.search(r"En (\d+) cortes sólo un lado tiene puntos cerca: ahí la orilla sin puntos toma la Z de la otra", txt)
    chk(m and int(m.group(1)) > 60 and len(eL) > 100 and resumen(eL)[1] < 0.06 and resumen(eL)[0] < 0.02
        and alto and max(alto) < 0.02,
        "L) un lado sin puntos desde media arroyo (y un cerro lejos de ese lado): la orilla sin puntos toma la Z de "
        "la otra y no sube hacia el cerro: error medio %.3f m, máximo %.3f m (%s cortes)"
        % (resumen(eL) + (m.group(1) if m else "0",)))
    chk(len(sube) > 20 and max(sube) < 1.2,
        "L) por fuera, del lado sin puntos, la malla sube de la orilla hacia el cerro sin un talud inventado "
        "(hasta %.2f m por metro, %d puntos)" % (max(sube or [9]), len(sube)))
    correr(L, cad, sin_arroyo, [""] + esquinas, [None])
    eL0 = []
    for d in cad.vivas("POINT", "MALLA_PUNTOS"):
        x, y, z = campo(d, 10)
        if dentro_pol(pol, x, y) and 470 <= proyectar(x, y)[0] <= 720:
            sc, o = proyectar(x, y)
            v = (ancho(sc) / 2 - o) / ancho(sc)
            eL0.append(abs(z - (f(sc) + 0.1 * 1.5 - 0.3 - 0.75 - 0.1 * ancho(sc) * min(v, 1 - v))))
    chk(resumen(eL0)[1] > 2.0, "L) con la red normal ese tramo sí sube hacia el cerro (hasta %.1f m)" % resumen(eL0)[1])

    # M) el polígono es una POLYLINE 3D (de 3DPOLY) con un vértice de control
    # de curva (no cuenta): sale igual que con la LWPOLYLINE
    L, cad = dibujo(lados)
    for e in cad.ents:
        if campo(e[1], 0) == "LWPOLYLINE":
            e[2] = False
    cad.entmake([dot(0, "POLYLINE"), dot(8, "ARROYO"), dot(66, 1), dot(70, 9), [10, 0.0, 0.0, 0.0]])
    for k, (x, y) in enumerate(pol):
        cad.entmake([dot(0, "VERTEX"), dot(8, "ARROYO"), [10, float(x), float(y), 3.0], dot(70, 32)])
        if k == 40:
            cad.entmake([dot(0, "VERTEX"), dot(8, "ARROYO"), [10, 5000.0, 5000.0, 3.0], dot(70, 16)])
    cad.entmake([dot(0, "SEQEND"), dot(8, "ARROYO")])
    chk(correr(L, cad, con_arroyo, [""] + esquinas + [""], [None, lambda d: campo(d, 0) == "POLYLINE"])
        and ("Cauce: %d puntos proyectados" % proyectados) in cad.texto() and malla(cad) == malla_h,
        "M) polígono del arroyo como POLYLINE 3D: la misma malla que con LWPOLYLINE")

    # K) Enter en vez del polígono: sigue sin arroyo
    L, cad = dibujo(lados)
    chk(correr(L, cad, con_arroyo, [""] + esquinas, [None, None])
        and "Sin arroyo (no se seleccionó una polilínea)" in cad.texto() and len(cad.vivas("POINT", "MALLA_PUNTOS")) > 1000,
        "K) Enter en lugar del polígono: hace la malla normal")


def main():
    curvas()
    puntos()
    extremos()
    comando()
    arroyo()
    print("\nRESULTADO:", "OK" if not FALLAS else "%d prueba(s) fallaron" % len(FALLAS))
    return 1 if FALLAS else 0


if __name__ == "__main__":
    sys.exit(main())
