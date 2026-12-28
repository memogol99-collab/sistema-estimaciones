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
4. Siguiendo un arroyo: levantado a todo lo ancho sólo en los extremos, el
   tramo que falta sigue el cauce con fondo 10% hacia el centro.
5. Rellenar hasta el borde: fuera de la interpolación, talud de 50% hasta el
   borde del polígono.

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
import catalogo  # noqa: E402

MALLA = os.path.join(os.path.dirname(AQUI), "MemoPRO.bundle", "Contents", "LISP", "Topografia", "MP_MallaPuntos.lsp")

FALLAS = []


def chk(cond, msg):
    print("   %s %s" % ("ok   " if cond else "FALLA", msg))
    if not cond:
        FALLAS.append(msg)


OMISION = {c[0]: c[1] for c in catalogo.CONFIG}       # MEMO_CONFIG de omisión


def nuevo_lisp(cfg=None):
    L = Lisp()
    L.cargar(MALLA)
    cfg = L.cfg = dict(cfg or {})            # MEMO_CONFIG (L.cfg: lo que quedó guardado)
    # como memo:cfg: sin valor guardado, el de omisión del catálogo
    leer = lambda k: cfg.get(k) or OMISION.get(k, "")
    L.glob[Sym("MEMO:CFG")] = leer
    L.glob[Sym("MEMO:CFG-NUM")] = lambda k: float(leer(k)) if re.fullmatch(r"\s*[-+]?\d+\.?\d*\s*", leer(k)) else 0.0
    L.glob[Sym("MEMO:CFG-SET")] = lambda k, v: (cfg.__setitem__(k, v), v)[1]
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

    # porcentajes del cuadro de MLL
    leer = {"50": 50.0, " 30 % ": 30.0, "12,5": 12.5, "-20": -20.0, "0": 0.0, "0.5%": 0.5, "1000": 1000.0,
            "abc": None, "": None, "1000.5": None, "-1001": None, "%": None, "50abc": None}
    mal = [(k, L.llamar("mpt:pct", k), v) for k, v in leer.items() if L.llamar("mpt:pct", k) != v]
    texto = {50.0: "50", 12.5: "12.5", 12.25: "12.25", 0.05: "0.05", 7.1: "7.1", -20.0: "-20", 0.3 * 100: "30",
             -0.001: "0", 1000.0: "1000", 10.0: "10", 100.0: "100", 0.0: "0", 2.999: "3"}
    mal += [(k, L.llamar("mpt:pct-txt", k), v) for k, v in texto.items() if L.llamar("mpt:pct-txt", k) != v]
    chk(not mal and L.llamar("mpt:pct", None) is None,
        "porcentajes del cuadro: ' 30 %% ' = 30, '12,5' = 12.5, 'abc' y 2000 no valen; se escriben como 50, 12.5, 0.05%s" % (" " + repr(mal) if mal else ""))

    # relleno hasta el borde: la Z del borde de la red más cercano más el
    # talud por la distancia, igual que revisando todos los bordes
    def bordes():
        g = lambda n: L.glob.get(Sym(n.upper()))
        nt = g("mpt:*nt*")
        t, h = g("mpt:*t*").datos[:nt], g("mpt:*h*").datos[:nt]
        X, Y, Z = g("mpt:*x*").datos, g("mpt:*y*").datos, g("mpt:*z*").datos
        u, x0, y0, l2 = g("mpt:*u*"), g("mpt:*x0*"), g("mpt:*y0*"), g("mpt:*lado2*")
        largo = lambda tt: l2 > 0 and any((X[t[tt + i]] - X[t[tt + (i + 1) % 3]]) ** 2
                                          + (Y[t[tt + i]] - Y[t[tt + (i + 1) % 3]]) ** 2 > l2 for i in range(3))
        E = []
        for tt in range(0, nt, 3):
            if not largo(tt):
                for k in range(3):
                    if h[tt + k] == -1 or largo(h[tt + k] - h[tt + k] % 3):
                        a, b = t[tt + k], t[tt + (k + 1) % 3]
                        E.append((x0 + X[a] * u, y0 + Y[a] * u, Z[a], x0 + X[b] * u, y0 + Y[b] * u, Z[b]))
        return E

    def bruto(E, x, y):
        mejor = None
        for ax, ay, az, bx, by, bz in E:
            dx, dy = bx - ax, by - ay
            t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
            d = math.hypot(x - ax - t * dx, y - ay - t * dy)
            if mejor is None or d < mejor[0]:
                mejor = (d, az + t * (bz - az))
        return mejor[1] + 0.5 * mejor[0]
    for nombre, pts, lado in (("canal de 300 x 12", [(rnd.uniform(0, 300), rnd.uniform(0, 12), rnd.uniform(4, 6)) for _ in range(400)], 0.0),
                              ("dos grupos, lado máximo 15", g1 + g2, 15.0),
                              ("cuadrícula 20 x 20", [(x * 5.0, y * 5.0, 1 + 0.1 * x + 0.3 * y) for x in range(20) for y in range(20)], 0.0),
                              ("UTM", [(560000 + rnd.uniform(0, 800), 2110000 + rnd.uniform(0, 600), rnd.uniform(1, 50)) for _ in range(300)], 0.0)):
        preparar(L, pts, lado=lado)
        m = L.llamar("mpr:preparar")
        E = bordes()
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        w, h = max(xs) - min(xs), max(ys) - min(ys)
        dif = n = 0
        for _ in range(200):
            x, y = rnd.uniform(min(xs) - w, max(xs) + w), rnd.uniform(min(ys) - h - 30, max(ys) + h + 30)
            if z(x, y) is None:
                dif, n = max(dif, abs(L.llamar("mpr:z", [x, y]) - bruto(E, x, y))), n + 1
        chk(m == len(E) and n > 100 and dif < 1e-6,
            "relleno, %s: %d bordes; en %d puntos fuera de la red, la Z del borde más cercano más 50%% de la "
            "distancia, como revisando todos (diferencia %.1e)" % (nombre, m, n, dif))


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
        self.modos, self.modos_ini = {}, {}      # mode_tile: 0 se puede escribir, 1 apagado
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
        B[Sym("MODE_TILE")] = lambda k, m: self.modos.__setitem__(k, m)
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
        self.actual, self.tiles, self.acciones, self.modos = nombre, {}, {}, {}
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
        self.modos_ini, self.acciones_cfg = dict(self.modos), dict(self.acciones)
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


    # I) exportar la malla: pregunta carpeta y formato; XYZ con espacios (HYPACK),
    #    CSV con encabezado; "Solo exportar" no dibuja nada y no borra la malla anterior
    def con_archivo(L, cad, ruta, env):
        B = L.builtins
        pedidos = []
        B[Sym("GETFILED")] = lambda tit, defecto, ext, fl: (pedidos.append((defecto, ext)), ruta)[1]
        B[Sym("GETENV")] = lambda k: env.get(k)
        B[Sym("SETENV")] = lambda k, v: env.__setitem__(k, v) or v
        B[Sym("VL-FILENAME-EXTENSION")] = lambda r: os.path.splitext(r)[1] or None
        B[Sym("VL-FILENAME-DIRECTORY")] = lambda r: os.path.dirname(r)
        return pedidos

    env = {}
    for solo, nombre in (("0", "malla_h.xyz"), ("1", "malla_s.csv")):
        L, cad, pts = preparar_dibujo()
        sal = os.path.join(carpeta, "exportes")
        os.makedirs(sal, exist_ok=True)
        ruta = os.path.join(sal, nombre)
        pedidos = con_archivo(L, cad, ruta, env)
        cad.cuadro = {"eb_dx": "10", "eb_dy": "10", "tgl_csv": "1", "eb_csv_nom": "MIMALLA", "tgl_solo": solo}
        cad.respuestas = ["", [0.0, 0.0], [200.0, 100.0]]
        cad.selecciones = [None]
        chk(correr(L, cad), "I) exportar (%s): corre completo" % ("solo exportar" if solo == "1" else "dibujar y exportar"))
        lineas = open(ruta, encoding="latin-1").read().splitlines() if os.path.exists(ruta) else []
        malla = cad.vivas("POINT", "MALLA_PUNTOS")
        n = len([(i, j) for j in range(0, 101, 10) for i in range(0, 201, 10)
                 if dist_contorno(casco([(x, y) for x, y in pts]), i, j) > 1e-6])
        if solo == "0":
            chk(pedidos and pedidos[0][0].endswith("MIMALLA.xyz") and pedidos[0][1].startswith("xyz"),
                "I) pregunta dónde guardar; propone MIMALLA.xyz (XYZ por omisión)")
            filas = [l.split(" ") for l in lineas]
            chk(len(lineas) == n == len(malla) and all(len(f) == 3 for f in filas)
                and [tuple(map(float, f)) for f in filas] == [tuple(campo(d, 10)) for d in malla if campo(d, 10)[2] != 555.0],
                "I) XYZ: %d renglones 'x y z' con espacios, sin encabezado, en el orden en que se dibujan" % len(lineas))
            chk(env.get("MEMO_MALLA_EXT") == "xyz" and env.get("MEMO_MALLA_CARPETA") == sal + "\\" and env.get("MEMO_MALLA_SOLO") == "0",
                "I) recuerda la carpeta y el formato")
        else:
            chk(pedidos and pedidos[0][0].startswith(sal + "\\"), "I) la siguiente vez propone la carpeta anterior")
            chk(lineas and lineas[0] == "X,Y,Z" and len(lineas) == n + 1 and all(l.count(",") == 2 for l in lineas[1:]),
                "I) CSV: encabezado X,Y,Z y %d renglones con comas" % (len(lineas) - 1))
            chk(len(malla) == 5 and all(campo(d, 10)[2] == 555.0 for d in malla)
                and not cad.vivas("TEXT") and "Solo exportar: la malla no se dibuja." in cad.texto(),
                "I) solo exportar: no dibuja puntos ni etiquetas y deja la malla anterior como estaba")
    L, cad, pts = preparar_dibujo()
    con_archivo(L, cad, None, env)
    cad.cuadro = {"eb_dx": "10", "eb_dy": "10", "tgl_csv": "1", "tgl_solo": "1"}
    cad.respuestas = ["", [0.0, 0.0], [200.0, 100.0]]
    cad.selecciones = [None]
    chk(correr(L, cad), "I) cancelar el archivo con Solo exportar: corre completo")
    chk("No se exporta la malla." in cad.texto() and len([d for d in cad.vivas("POINT", "MALLA_PUNTOS") if campo(d, 10)[2] != 555.0]) > 0,
        "I) si cancela el archivo, dibuja la malla (no se pierde el cálculo)")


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

    def zsec(sc, v):
        """Corte levantado: la orilla A (v = 0) 60 cm más alta que la B (v = 1)
        y el cauce 1 m más hondo al centro."""
        return f(sc) + 0.3 - 0.6 * v - 4.0 * v * (1 - v)

    def secciones(estaciones, vs=(0.02, 0.25, 0.5, 0.75, 0.98)):
        """Cortes levantados a todo lo ancho del cauce (dentro del polígono)."""
        r = []
        for sc in estaciones:
            cx, cy, tx, ty = en_eje(sc)
            for v in vs:
                o = ancho(sc) / 2 - v * ancho(sc)          # hacia la orilla A (izquierda)
                r.append(("T", cx - ty * o, cy + tx * o, zsec(sc, v)))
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

    # Z de las orillas: la de los puntos levantados junto a ellas (v = 0.02 y 0.98)
    ca, cb = zsec(0, 0.02) - f(0), zsec(0, 0.98) - f(0)

    def esperado(sc, v, fondo=0.1, za=None, zb=None):
        """Corte proyectado: de la orilla A (v = 0) a la B (v = 1) en línea recta
        y el fondo más bajo hacia el centro."""
        za = f(sc) + ca if za is None else za
        zb = f(sc) + cb if zb is None else zb
        return za + (zb - za) * v - fondo * ancho(sc) * min(v, 1 - v)

    def errores(cad, desde, hasta, **k):
        """Dentro del cauce, entre los cadenamientos desde y hasta, la malla
        contra el corte esperado."""
        e = []
        for d in cad.vivas("POINT", "MALLA_PUNTOS"):
            x, y, z = campo(d, 10)
            if dentro_pol(pol, x, y):
                sc, o = proyectar(x, y)
                if desde <= sc <= hasta:
                    e.append(abs(z - esperado(sc, (ancho(sc) / 2 - o) / ancho(sc), **k)))
        return e

    # 10 y 20 m más allá de cada extremo del arroyo, siguiendo el eje: no son
    # del cauce (no deben contar)
    (x0, y0), (x1, y1) = eje[0], eje[1]
    (xa, ya), (xb, yb) = eje[-1], eje[-2]
    fuera = [("F", x0 - (x1 - x0) / math.dist(eje[0], eje[1]) * k, y0 - (y1 - y0) / math.dist(eje[0], eje[1]) * k, 115.0)
             for k in (10, 20)]
    fuera += [("F", xa + (xa - xb) / math.dist(eje[-1], eje[-2]) * k, ya + (ya - yb) / math.dist(eje[-1], eje[-2]) * k, 85.0)
              for k in (10, 20)]

    def dibujo(levantados, extra=(), cfg=None):
        L = nuevo_lisp(cfg)
        cad = CAD(L, carpeta)
        cad.capa("TOPO")
        cad.capa("ARROYO")
        for _, x, y, z in list(levantados) + fuera + list(extra):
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

    def proyectados(txt):
        m = re.search(r"Cauce: (\d+) puntos proyectados", txt)
        return int(m.group(1)) if m else 0

    esquinas = [[-20.0, -90.0], [620.0, 90.0]]
    es_pol = lambda d: campo(d, 0) == "LWPOLYLINE"
    con_arroyo = {"eb_dx": "4", "eb_dy": "4", "tgl_arroyo": "1"}
    sin_arroyo = {"eb_dx": "4", "eb_dy": "4", "tgl_arroyo": "0"}
    # levantado a todo lo ancho del cauce sólo en los dos extremos; en medio
    # (de 62 a 700) no se pudo levantar
    estaciones = list(range(2, 63, 10)) + list(range(700, 791, 10))
    levantados = secciones(estaciones)

    # H) extremos levantados: confirma los extremos que encontró
    L, cad = dibujo(levantados)
    t0 = time.time()
    chk(correr(L, cad, con_arroyo, [""] + esquinas + [""], [None, es_pol]),
        "H) siguiendo un arroyo: corre completo (%.1f s)" % (time.time() - t0))
    txt = cad.texto()
    malla_h = malla(cad)
    n_h = proyectados(txt)
    m = re.search(r"Cauce: \d+ puntos proyectados.*?ancho medio ([\d.]+) m", txt)
    ancho_medio = float(m.group(1)) if m else 0.0
    dcl = cad.dcl.get("mp_config.dcl", "")
    chk('key = "tgl_arroyo"; label = "Seguir un arroyo' in dcl and 'key = "tgl_relleno"; label = "Rellenar hasta el borde' in dcl,
        "H) el cuadro trae las dos casillas aparte: 'Rellenar hasta el borde' y 'Seguir un arroyo'")
    colores = sorted(set(t[2] for t in cad.trazos))
    verdes = [math.dist(t[0][:2], t[1][:2]) for t in cad.trazos if t[2] == 3]
    chk(len(cad.trazos) == (len(A) - 1) + (len(B) - 1) + 25 and colores == [2, 3, 4] and max(verdes) < 14
        and any("los cortes (verde) deben cruzar el arroyo" in p for p in cad.preguntas) and "Ojo:" not in txt,
        "H) marca en pantalla las orillas (amarillo y azul) y 25 cortes (verde) de orilla a orilla (de %.1f a %.1f m) "
        "y pregunta si están bien" % (min(verdes), max(verdes)))
    real = sum(ancho(66 + 630 * i / 1000) for i in range(1001)) / 1001      # el del tramo que falta
    chk(re.search(r"Arroyo: eje de 79\d\.\d\d m", txt) and abs(ancho_medio - real) < 0.15,
        "H) el eje mide lo del arroyo (~792 m) y los cortes van de frente: ancho medio %.2f m en el tramo que falta "
        "(real %.2f)" % (ancho_medio, real))
    chk("Puntos levantados en el cauce: %d dentro del polígono." % len(levantados) in txt
        and "de los %d y %d puntos levantados más cercanos a cada una" % (len(estaciones), len(estaciones)) in txt
        and re.search(r"Tramos sin levantar: 1, de unos 6[23]\d m en total \(entre puntos, los de más de 31 m", txt)
        and ("Puntos utilizados: %d + %d proyectados en el arroyo" % (len(levantados) + len(fuera), n_h)) in txt
        and n_h > 400 and "Fondo con 10% de cada orilla hacia el centro" in txt
        and "Talud" not in txt and "sólo un lado" not in txt and "más allá de los puntos" not in txt,
        "H) usa los %d puntos del cauce (no los de más allá de los extremos), las orillas con los %d de cada una, "
        "y proyecta %d en el tramo sin levantar (fondo 10%%, sin talud)" % (len(levantados), len(estaciones), n_h))
    e1 = errores(cad, 80, 680)
    chk(len(e1) > 300 and resumen(e1)[1] < 0.06 and resumen(e1)[0] < 0.02,
        "H) en el tramo sin levantar sigue el arroyo: cada orilla con la Z de los puntos de los dos extremos, el fondo "
        "10%% más bajo hacia el centro: error medio %.3f m, máximo %.3f m (%d puntos de malla)" % (resumen(e1) + (len(e1),)))
    # la misma malla sin seguir el arroyo (red normal)
    correr(L, cad, sin_arroyo, [""] + esquinas, [None])
    malla_0 = malla(cad)
    chk(cad.inicial.get("tgl_arroyo") == "1", "H) la siguiente vez el cuadro ya trae marcada la casilla")
    e0 = errores(cad, 80, 680)
    chk(e0 and resumen(e0)[1] > 3 * resumen(e1)[1] and resumen(e0)[0] > 3 * resumen(e1)[0],
        "H) sin seguir el arroyo no sale así: error medio %.3f m, máximo %.3f m" % resumen(e0))
    lev = [p for p in malla_h if dentro_pol(pol, *p) and not 45 < proyectar(*p)[0] < 715]
    chk(len(lev) > 50 and all(p in malla_0 and abs(malla_h[p] - malla_0[p]) < 1e-9 for p in lev),
        "H) donde está levantado, la malla es la de los puntos, igual que sin el arroyo (%d puntos de malla)" % len(lev))

    # H2) fondo 0 (de orilla a orilla en línea recta) y un tramo mínimo más
    # largo que el que falta: ya no proyecta nada
    L, cad = dibujo(levantados, cfg={"MALLA_ARROYO_FONDO": "5"})
    correr(L, cad, dict(con_arroyo, eb_fondo="0"), [""] + esquinas + [""], [None, es_pol])
    e2 = errores(cad, 80, 680, fondo=0.0)
    chk(cad.inicial.get("eb_fondo") == "5" and cad.modos_ini.get("eb_fondo") == 1
        and "Fondo con 0% de cada orilla" in cad.texto() and len(e2) > 300 and resumen(e2)[1] < 0.06
        and L.cfg.get("MALLA_ARROYO_FONDO") == "0",
        "H2) 'De orilla a orilla baja hacia el centro' trae lo de MEMO_CONFIG (5); con 0 en el cuadro, de orilla a "
        "orilla en línea recta (error máximo %.3f m) y queda 0 en MEMO_CONFIG" % resumen(e2)[1])
    correr(L, cad, sin_arroyo, [""] + esquinas, [None])
    chk(cad.inicial.get("eb_fondo") == "0" and cad.modos_ini.get("eb_fondo") == 0,
        "H2) la siguiente vez el cuadro trae 0, ya para escribir (la casilla quedó marcada)")
    L, cad = dibujo(levantados, cfg={"MALLA_ARROYO_TRAMO": "700"})
    correr(L, cad, con_arroyo, [""] + esquinas + [""], [None, es_pol])
    chk("El arroyo está levantado en todo su largo (ningún tramo de más de 700 m sin puntos): no se proyecta nada" in cad.texto()
        and malla(cad) == malla_0,
        "H2) MEMO_CONFIG > MALLA_ARROYO_TRAMO = 700: el hueco de 638 m no cuenta; la malla es la de los puntos")

    # H3) un punto levantado a media cauce, en el tramo que falta: se usa como
    # está (parte el tramo en dos) y no cambia la Z de las orillas
    cx, cy, tx, ty = en_eje(400.0)
    hondo = ("T", cx, cy, f(400.0) - 2.0)
    L, cad = dibujo(levantados, extra=[hondo])
    correr(L, cad, con_arroyo, [""] + esquinas + [""], [None, es_pol])
    txt3 = cad.texto()
    malla_3 = malla(cad)
    cerca = sorted((math.dist(p, (cx, cy)), malla_3[p] - malla_h.get(p, 1e9)) for p in malla_3 if math.dist(p, (cx, cy)) < 3.0)
    lejos = [abs(malla_3[p] - malla_h.get(p, 1e9)) for p in malla_3 if math.dist(p, (cx, cy)) > 15.0 and dentro_pol(pol, *p)]
    chk("Puntos levantados en el cauce: %d dentro del polígono." % (len(levantados) + 1) in txt3
        and "Tramos sin levantar: 2," in txt3 and 0 < n_h - proyectados(txt3) <= 15
        and "de los %d y %d puntos levantados" % (len(estaciones), len(estaciones)) in txt3
        and cerca and cerca[0][1] < -0.1 and all(dz < -0.01 for _, dz in cerca)
        and len(malla_3) == len(malla_h) and max(lejos) < 1e-9,
        "H3) un punto levantado a media cauce se usa como está: la malla junto a él baja (%s) y en el cauce, a más "
        "de 15 m, queda igual" % ", ".join("%.2f m a %.1f m" % (dz, dd) for dd, dz in cerca))

    # H4) las dos casillas juntas: dentro del polígono del arroyo, lo mismo;
    # fuera de él (y de los puntos), sube al 50% hasta las esquinas
    L, cad = dibujo(levantados)
    t0 = time.time()
    chk(correr(L, cad, dict(con_arroyo, tgl_relleno="1"), [""] + esquinas + [""], [None, es_pol]),
        "H4) seguir un arroyo y rellenar hasta el borde juntos: corre completo (%.1f s)" % (time.time() - t0))
    malla_4 = malla(cad)
    nx, ny = int((esquinas[1][0] - esquinas[0][0]) / 4) + 1, int((esquinas[1][1] - esquinas[0][1]) / 4) + 1
    txt4 = cad.texto()
    chk(proyectados(txt4) == n_h and "Relleno hasta el borde:" in txt4 and "Malla ajustada" not in txt4
        and len(malla_4) == nx * ny and all(abs(malla_4.get(p, 1e9) - z) < 1e-9 for p, z in malla_h.items()),
        "H4) con las dos casillas: la misma malla del arroyo y además todo el rectángulo (%d puntos de malla)" % len(malla_4))

    # I) los extremos no le gustan al usuario: los marca con dos clics
    L, cad = dibujo(levantados)
    clic1 = [(A[-1][0] + B[-1][0]) / 2 + 1.0, (A[-1][1] + B[-1][1]) / 2]
    clic2 = [(A[0][0] + B[0][0]) / 2 - 1.0, (A[0][1] + B[0][1]) / 2]
    chk(correr(L, cad, con_arroyo, [""] + esquinas + ["N", clic1, clic2, ""], [None, es_pol])
        and proyectados(cad.texto()) == n_h and resumen(errores(cad, 80, 680))[1] < 0.06
        and sum("los cortes (verde)" in p for p in cad.preguntas) == 2,
        "I) con No, se marcan los extremos con dos clics, se vuelven a mostrar los cortes y sale lo mismo")

    # I2) los clics, en las orillas en lugar de los extremos: los cortes salen
    # a lo largo del arroyo; avisa, y con No se vuelven a marcar
    L, cad = dibujo(levantados)
    mal1, mal2 = list(A[len(A) // 2]), list(B[len(B) // 2])
    chk(correr(L, cad, con_arroyo, [""] + esquinas + ["N", mal1, mal2, "N", clic1, clic2, ""], [None, es_pol])
        and "Ojo: los cortes miden" in cad.texto() and "parece que los extremos no son los correctos" in cad.texto()
        and proyectados(cad.texto()) == n_h,
        "I2) clics en las orillas en vez de los extremos: avisa que los cortes no cruzan el arroyo y se vuelven a marcar")

    # J) puntos sólo junto a una orilla (la A): la otra toma su Z
    L, cad = dibujo(secciones(estaciones, vs=(0.02, 0.25)))
    correr(L, cad, con_arroyo, [""] + esquinas + [""], [None, es_pol])
    eJ = [abs(z - esperado(sc, v, za=f(sc) + ca, zb=f(sc) + ca)) for (x, y), z in malla(cad).items()
          if dentro_pol(pol, x, y) for sc, o in [proyectar(x, y)] if 80 <= sc <= 680 for v in [(ancho(sc) / 2 - o) / ancho(sc)]]
    chk("Sólo una orilla tiene puntos: la otra toma su Z." in cad.texto() and len(eJ) > 300 and resumen(eJ)[1] < 0.06,
        "J) puntos sólo junto a una orilla: la otra toma su Z (error máximo %.3f m)" % resumen(eJ)[1])
    # J2) sin puntos en el cauce (sólo los de más allá de los extremos): avisa y no crea malla
    L, cad = dibujo([])
    chk(correr(L, cad, con_arroyo, [""] + esquinas + [""], [None, es_pol])
        and "no hay puntos levantados en el cauce" in cad.texto() and not cad.vivas("POINT", "MALLA_PUNTOS")
        and L.glob.get(Sym("MPT:*X*")) is None,
        "J2) sin puntos en el cauce: avisa, no crea malla y libera la memoria")
    # J3) sólo puntos por fuera, a 1.5 m de las orillas: cuentan como de la
    # orilla (a menos de un cuarto del ancho); todo el polígono se proyecta.
    # Con MEMO_CONFIG > MALLA_ARROYO_DIST = 1 ya no cuentan.
    bordos = []
    for sc in estaciones:
        cx, cy, tx, ty = en_eje(sc)
        for sg, dz in ((1, 0.3), (-1, -0.3)):
            o = sg * (ancho(sc) / 2 + 1.5)
            bordos.append(("T", cx - ty * o, cy + tx * o, f(sc) + dz))
    L, cad = dibujo(bordos)
    correr(L, cad, con_arroyo, [""] + esquinas + [""], [None, es_pol])
    eB = [abs(z - esperado(sc, v, za=f(sc) + 0.3, zb=f(sc) - 0.3)) for (x, y), z in malla(cad).items()
          if dentro_pol(pol, x, y) for sc, o in [proyectar(x, y)] if 80 <= sc <= 680 for v in [(ancho(sc) / 2 - o) / ancho(sc)]]
    chk("Puntos levantados en el cauce: 0 dentro del polígono y %d junto a las orillas por fuera (a menos de 2.5" % len(bordos) in cad.texto()
        and len(eB) > 300 and resumen(eB)[1] < 0.06,
        "J3) puntos a 1.5 m por fuera de las orillas: cuentan como de la orilla (error máximo %.3f m)" % resumen(eB)[1])
    L, cad = dibujo(bordos, cfg={"MALLA_ARROYO_DIST": "1"})
    correr(L, cad, con_arroyo, [""] + esquinas + [""], [None, es_pol])
    chk("no hay puntos levantados en el cauce" in cad.texto() and not cad.vivas("POINT", "MALLA_PUNTOS"),
        "J3) MEMO_CONFIG > MALLA_ARROYO_DIST = 1: los de 1.5 m por fuera ya no cuentan")

    # J4) sin puntos junto a las orillas (sólo a media cauce): las orillas
    # toman la Z de los más cercanos a cada una
    L, cad = dibujo(secciones(estaciones, vs=(0.4, 0.5, 0.6)))
    correr(L, cad, con_arroyo, [""] + esquinas + [""], [None, es_pol])
    eM = [abs(z - esperado(sc, v, za=zsec(sc, 0.4), zb=zsec(sc, 0.6))) for (x, y), z in malla(cad).items()
          if dentro_pol(pol, x, y) for sc, o in [proyectar(x, y)] if 80 <= sc <= 680 for v in [(ancho(sc) / 2 - o) / ancho(sc)]]
    chk("de los %d y %d puntos levantados" % (len(estaciones), len(estaciones)) in cad.texto() and "Sólo una orilla" not in cad.texto()
        and len(eM) > 300 and resumen(eM)[1] < 0.06,
        "J4) sin puntos junto a las orillas: cada orilla con los más cercanos a ella (error máximo %.3f m)" % resumen(eM)[1])

    # L) levantado sólo a media arroyo (300 a 360): hacia los dos extremos
    # del polígono el cauce sigue con la Z del primer y del último corte
    L, cad = dibujo(secciones(range(300, 361, 10)))
    correr(L, cad, con_arroyo, [""] + esquinas + [""], [None, es_pol])
    txt = cad.texto()
    eL = [abs(z - esperado(sc, v, za=f(300 if sc < 300 else 360) + ca, zb=f(300 if sc < 300 else 360) + cb))
          for (x, y), z in malla(cad).items() if dentro_pol(pol, x, y)
          for sc, o in [proyectar(x, y)] if sc < 280 or sc > 380 for v in [(ancho(sc) / 2 - o) / ancho(sc)]]
    m = re.search(r"En (\d+) cortes \(más allá de los puntos levantados\) el cauce sigue con la Z de los últimos", txt)
    chk("Tramos sin levantar: 2," in txt and m and int(m.group(1)) > 150 and len(eL) > 300 and resumen(eL)[1] < 0.06,
        "L) más allá de los cortes levantados el cauce sigue con la Z del primero y del último (%s cortes; error máximo %.3f m)"
        % (m.group(1) if m else "0", resumen(eL)[1]))

    # L2) la orilla A levantada también de 500 a 560 y la B no: en el tramo
    # que falta (360 a 500) la orilla B, lejos de sus puntos, pasa a la Z de la A
    L, cad = dibujo(secciones(range(300, 361, 10)) + secciones(range(500, 561, 10), vs=(0.02,)))
    correr(L, cad, con_arroyo, [""] + esquinas + [""], [None, es_pol])
    txt = cad.texto()
    eU = [abs(z - esperado(sc, v, za=f(sc) + ca, zb=f(sc) + ca)) for (x, y), z in malla(cad).items()
          if dentro_pol(pol, x, y) for sc, o in [proyectar(x, y)] if 400 <= sc <= 490 for v in [(ancho(sc) / 2 - o) / ancho(sc)]]
    m = re.search(r"En (\d+) cortes sólo un lado tiene puntos cerca: ahí la orilla sin puntos toma la Z de la otra", txt)
    chk(m and 25 <= int(m.group(1)) <= 40 and len(eU) > 30 and resumen(eU)[1] < 0.06,
        "L2) una orilla levantada más lejos que la otra: la que no tiene puntos toma la Z de la otra (%s cortes; "
        "error máximo %.3f m en %d puntos de malla)" % (m.group(1) if m else "0", resumen(eU)[1], len(eU)))

    # M) el polígono es una POLYLINE 3D (de 3DPOLY) con un vértice de control
    # de curva (no cuenta): sale igual que con la LWPOLYLINE
    L, cad = dibujo(levantados)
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
        and proyectados(cad.texto()) == n_h and malla(cad) == malla_h,
        "M) polígono del arroyo como POLYLINE 3D: la misma malla que con LWPOLYLINE")

    # K) Enter en vez del polígono: sigue sin arroyo
    L, cad = dibujo(levantados)
    chk(correr(L, cad, con_arroyo, [""] + esquinas, [None, None])
        and "Sin arroyo (no se seleccionó una polilínea)" in cad.texto() and malla(cad) == malla_0,
        "K) Enter en lugar del polígono: hace la malla normal")


def relleno():
    print("\n5. RELLENAR HASTA EL BORDE (AutoCAD simulado)")
    carpeta = tempfile.mkdtemp(prefix="relleno_")
    rnd = random.Random(5)
    plano = lambda x, y: 10.0 + 0.02 * x - 0.03 * y
    # el fondo de un canal levantado; el polígono es la orilla del canal
    pts = [(rnd.uniform(10, 90), rnd.uniform(6, 14)) for _ in range(300)]
    canal = [(0.0, 0.0), (100.0, 0.0), (100.0, 20.0), (0.0, 20.0)]

    def borde(H, x, y, z):
        """(distancia, Z) del punto más cercano del contorno H; z: Z ahí."""
        mejor = None
        for i in range(len(H)):
            (ax, ay), (bx, by) = H[i], H[(i + 1) % len(H)]
            dx, dy = bx - ax, by - ay
            t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
            px, py = ax + t * dx, ay + t * dy
            d = math.hypot(x - px, y - py)
            if mejor is None or d < mejor[0]:
                mejor = (d, z(px, py))
        return mejor

    def dibujo(puntos, z, cfg=None, pol=canal):
        L = nuevo_lisp(cfg)
        cad = CAD(L, carpeta)
        cad.capa("TOPO")
        cad.capa("LIMITE")
        cad.entmake([dot(0, "LWPOLYLINE"), dot(8, "LIMITE"), dot(90, len(pol)), dot(70, 1)] + [[10, x, y] for x, y in pol])
        for x, y in puntos:
            cad.punto("TOPO", x, y, z(x, y))
        return L, cad

    def correr(L, cad, cuadro):
        cad.cuadro, cad.respuestas, cad.salida = cuadro, ["S", "N"], []
        cad.selecciones = [lambda d: campo(d, 0) == "LWPOLYLINE", lambda d: campo(d, 8) == "TOPO"]
        try:
            L.llamar("c:MALLA-PUNTOS")
            return True
        except Exception as e:          # noqa: BLE001
            print("   ERROR al correr: %r" % e)
            return False

    def revisar(cad, H, z, talud):
        """Errores dentro del contorno de los puntos (contra z) y fuera (contra
        la Z del borde más cercano más el talud por la distancia)."""
        dentro, fuera = [], []
        for d in cad.vivas("POINT", "MALLA_PUNTOS"):
            x, y, zz = campo(d, 10)
            if dist_contorno(H, x, y) > 1e-6:
                dentro.append(abs(zz - z(x, y)))
            else:
                dist, zb = borde(H, x, y, z)
                fuera.append(abs(zz - (zb + talud * dist)))
        return dentro, fuera

    H = casco(pts)
    nodos = {(float(i), float(j)) for i in range(1, 100) for j in range(1, 20)}     # los de dentro del canal
    # R) sin la casilla: como antes, sólo el contorno de los puntos
    L, cad = dibujo(pts, plano)
    chk(correr(L, cad, {"eb_dx": "1", "eb_dy": "1"}), "R) sin rellenar: corre completo")
    sin = {(round(x, 3), round(y, 3)): zz for x, y, zz in (campo(d, 10) for d in cad.vivas("POINT", "MALLA_PUNTOS"))}
    chk("Malla ajustada a la zona de los puntos" in cad.texto() and cad.inicial.get("tgl_relleno") == "0"
        and all(dist_contorno(H, x, y) > 1e-6 for x, y in sin),
        "R) sin la casilla: la malla sólo cubre el contorno de los puntos (%d puntos)" % len(sin))
    # R1) con la casilla: todo el polígono; fuera de la interpolación, la Z del
    # borde de los puntos más el 50% de la distancia a él
    L, cad = dibujo(pts, plano)
    t0 = time.time()
    chk(correr(L, cad, {"eb_dx": "1", "eb_dy": "1", "tgl_relleno": "1"}),
        "R1) rellenar hasta el borde: corre completo (%.1f s)" % (time.time() - t0))
    txt = cad.texto()
    con = {(round(x, 3), round(y, 3)): zz for x, y, zz in (campo(d, 10) for d in cad.vivas("POINT", "MALLA_PUNTOS"))}
    dentro, fuera = revisar(cad, H, plano, 0.5)
    m = re.search(r"Relleno hasta el borde: (\d+) puntos fuera de la interpolación, con talud de 50% \(hasta ([\d.]+) m", txt)
    chk("Malla ajustada" not in txt and "relleno hasta el borde con talud" in txt
        and nodos <= set(con) and all(0 <= x <= 100 and 0 <= y <= 20 for x, y in con),
        "R1) cubre todo el polígono, no sólo el contorno de los puntos (%d puntos de malla)" % len(con))
    chk(all(con.get(p) == v for p, v in sin.items()),
        "R1) dentro del contorno de los puntos, la misma malla que sin rellenar")
    chk(m and int(m.group(1)) == len(fuera) > 1000 and max(fuera) <= 0.0051,
        "R1) fuera de la interpolación: Z del borde de los puntos más el 50%% de la distancia (%d puntos, error máximo %.4f; "
        "hasta %s m)" % (len(fuera), max(fuera or [9]), m.group(2) if m else "?"))
    chk(cad.inicial.get("tgl_relleno") == "0" and correr(L, cad, {"eb_dx": "1", "eb_dy": "1"})
        and cad.inicial.get("tgl_relleno") == "1", "R1) la siguiente vez el cuadro ya trae marcada la casilla")
    # R2) MEMO_CONFIG > MALLA_RELLENO_TALUD = 100: sube un metro por metro
    L, cad = dibujo(pts, plano, cfg={"MALLA_RELLENO_TALUD": "100"})
    correr(L, cad, {"eb_dx": "1", "eb_dy": "1", "tgl_relleno": "1"})
    _, fuera = revisar(cad, H, plano, 1.0)
    chk(cad.inicial.get("eb_talud") == "100" and "talud de 100%" in cad.texto() and len(fuera) > 1000 and max(fuera) <= 0.0051,
        "R2) MEMO_CONFIG > MALLA_RELLENO_TALUD = 100: el cuadro lo trae y sube 1 m por metro (error máximo %.4f)" % max(fuera or [9]))

    # R5) los porcentajes en el cuadro, cada uno bajo su casilla
    L, cad = dibujo(pts, plano)
    correr(L, cad, {"eb_dx": "1", "eb_dy": "1"})
    dcl = cad.dcl.get("mp_config.dcl", "")
    orden = [dcl.find(k) for k in ('key = "tgl_relleno"', 'label = "Porcentaje en talud:"', 'key = "eb_talud"', 'key = "tgl_arroyo"',
                                   'label = "De orilla a orilla baja hacia el centro:"', 'key = "eb_fondo"', 'key = "eb_dx"')]
    chk(min(orden) >= 0 and orden == sorted(orden) and "errtile;" in dcl
        and cad.inicial.get("eb_talud") == "50" and cad.inicial.get("eb_fondo") == "10"
        and cad.modos_ini.get("eb_talud") == 1 and cad.modos_ini.get("eb_fondo") == 1 and L.cfg == {},
        "R5) el cuadro trae 'Porcentaje en talud' (50) bajo 'Rellenar hasta el borde' y 'De orilla a orilla baja hacia "
        "el centro' (10) bajo 'Seguir un arroyo'; sin su casilla no se escriben; sin cambios no toca MEMO_CONFIG")
    # clic en cada casilla: su porcentaje se puede escribir; otro clic, ya no
    clics, cad.tiles, cad.modos = [], {}, {}
    for casilla, caja in (("tgl_relleno", "eb_talud"), ("tgl_arroyo", "eb_fondo")):
        for v in ("1", "0"):
            cad.set_tile(casilla, v)
            L.ev(L.leer(cad.acciones_cfg.get(casilla, "nil"))[0])
            clics.append((cad.modos.get(caja), cad.modos.get("eb_fondo" if caja == "eb_talud" else "eb_talud")))
    chk(clics == [(0, 1), (1, 1), (0, 1), (1, 1)],
        "R5) al marcar una casilla se puede escribir su porcentaje (y sólo el suyo); al desmarcarla, ya no%s"
        % ("" if clics == [(0, 1), (1, 1), (0, 1), (1, 1)] else " " + repr(clics)))
    # R6) 30 en el cuadro (con espacios y %): sube 30 cm por metro y queda en MEMO_CONFIG
    L, cad = dibujo(pts, plano)
    correr(L, cad, {"eb_dx": "1", "eb_dy": "1", "tgl_relleno": "1", "eb_talud": " 30 % "})
    _, fuera = revisar(cad, H, plano, 0.3)
    chk("con talud de 30% (hasta" in cad.texto() and len(fuera) > 1000 and max(fuera) <= 0.0051
        and L.cfg == {"MALLA_RELLENO_TALUD": "30"},
        "R6) 'Porcentaje en talud' = 30 en el cuadro: sube 30 cm por metro (error máximo %.4f) y queda en MEMO_CONFIG"
        % max(fuera or [9]))
    correr(L, cad, {"eb_dx": "1", "eb_dy": "1"})
    chk(cad.inicial.get("eb_talud") == "30" and cad.modos_ini.get("eb_talud") == 0,
        "R6) la siguiente vez el cuadro trae 30, ya para escribir (la casilla quedó marcada)")
    # R7) con coma decimal
    L, cad = dibujo(pts, plano)
    correr(L, cad, {"eb_dx": "1", "eb_dy": "1", "tgl_relleno": "1", "eb_talud": "12,5"})
    _, fuera = revisar(cad, H, plano, 0.125)
    chk("con talud de 12.5% (hasta" in cad.texto() and len(fuera) > 1000 and max(fuera) <= 0.0051
        and L.cfg == {"MALLA_RELLENO_TALUD": "12.5"},
        "R7) '12,5' (con coma) también sirve: talud de 12.5%% (error máximo %.4f)" % max(fuera or [9]))
    # R9) sin MEMO_Lib (sin MEMO_CONFIG): el porcentaje del cuadro se usa y se
    # recuerda mientras el dibujo esté abierto
    L, cad = dibujo(pts, plano)
    for k in ("MEMO:CFG", "MEMO:CFG-NUM", "MEMO:CFG-SET"):
        del L.glob[Sym(k)]
    correr(L, cad, {"eb_dx": "1", "eb_dy": "1", "tgl_relleno": "1", "eb_talud": "30"})
    _, fuera = revisar(cad, H, plano, 0.3)
    ini = cad.inicial.get("eb_talud")
    correr(L, cad, {"eb_dx": "1", "eb_dy": "1"})
    chk(ini == "50" and "con talud de 30% (hasta" in cad.texto() and max(fuera or [9]) <= 0.0051
        and cad.inicial.get("eb_talud") == "30",
        "R9) sin MEMO_CONFIG (sin la biblioteca de MemoPRO): usa el 30 del cuadro y la siguiente vez lo trae")
    # R8) algo que no es un número: avisa en el cuadro y no lo cierra
    for malo, clave, aviso in (("abc", "eb_talud", "Porcentaje en talud: escriba un numero"),
                               ("2000", "eb_fondo", "De orilla a orilla baja hacia el centro: escriba un numero")):
        L, cad = dibujo(pts, plano)
        cad.cuadro, cad.respuestas, cad.salida = {"eb_dx": "1", "eb_dy": "1", "tgl_relleno": "1", "tgl_arroyo": "1", clave: malo}, [], []
        cad.selecciones = []
        try:
            L.llamar("c:MALLA-PUNTOS")
        except RuntimeError:
            pass
        chk(aviso in cad.tiles.get("error", "") and cad.modos.get(clave) == 2 and cad.hecho is None
            and not cad.vivas("POINT", "MALLA_PUNTOS") and L.cfg == {},
            "R8) '%s' en %s: avisa en el cuadro, lleva el cursor ahí y no lo cierra" % (malo, clave))
    # R3) dos grupos con lado máximo 15: el hueco entre ellos también se rellena
    g1 = [(rnd.uniform(5, 25), rnd.uniform(3, 17)) for _ in range(60)]
    g2 = [(rnd.uniform(75, 95), rnd.uniform(3, 17)) for _ in range(60)]
    z2 = lambda x, y: 5.0 + 0.01 * x
    L, cad = dibujo(g1 + g2, z2, cfg={"MALLA_LADO_MAX": "15"})
    correr(L, cad, {"eb_dx": "1", "eb_dy": "1", "tgl_relleno": "1"})
    hueco = {(round(x, 3), round(y, 3)): zz for x, y, zz in (campo(d, 10) for d in cad.vivas("POINT", "MALLA_PUNTOS"))
             if 40 <= x <= 60}
    H1, H2 = casco(g1), casco(g2)
    eh = []
    for (x, y), zz in hueco.items():
        d1, b1 = borde(H1, x, y, z2)
        d2, b2 = borde(H2, x, y, z2)
        eh.append(abs(zz - min((d1, b1 + 0.5 * d1), (d2, b2 + 0.5 * d2))[1]))
    chk(len(hueco) == len([p for p in con if 40 <= p[0] <= 60]) > 21 * 18 and max(eh) <= 0.0051,
        "R3) con MALLA_LADO_MAX, el hueco sin triángulos también se rellena desde el borde más cercano (%d puntos, "
        "error máximo %.4f)" % (len(hueco), max(eh or [9])))
    # R4) los puntos quedan fuera del área: avisa y no crea nada, aunque rellene
    L, cad = dibujo([(x + 500, y) for x, y in pts], plano)
    correr(L, cad, {"eb_dx": "1", "eb_dy": "1", "tgl_relleno": "1"})
    chk("quedan fuera del área de la malla" in cad.texto() and not cad.vivas("POINT", "MALLA_PUNTOS"),
        "R4) puntos fuera del área: avisa y no crea malla (no rellena desde lejos)")


def main():
    curvas()
    puntos()
    extremos()
    comando()
    arroyo()
    relleno()
    print("\nRESULTADO:", "OK" if not FALLAS else "%d prueba(s) fallaron" % len(FALLAS))
    return 1 if FALLAS else 0


if __name__ == "__main__":
    sys.exit(main())
