# -*- coding: utf-8 -*-
"""
Prueba automática de BNP (bordes de una nube de puntos), sin AutoCAD.

Ejecuta el BNP_BordesNube.lsp REAL del bundle (MemoPRO.bundle/Contents/LISP/
Batimetria, el que genera construir_bundle.py desde fuente/) con el intérprete
minilisp.py y un AutoCAD simulado (POINT, capas, polilíneas, cuadro de
diálogo, preguntas y deshacer):

1. La copia de la red de triángulos es igual a la de fuente/MEMO_MallaTIN.lsp
   y el archivo del bundle está al día con fuente/BNP_BordesNube.lsp.
2. Bordes: para cada caso, los bordes que da el LISP se comparan con los que
   salen en Python de los mismos triángulos (las aristas de un solo
   triángulo que queda); el área encerrada es la de los triángulos que
   quedan. Casos: cuadrícula con hueco (isla), dos zonas separadas, forma de
   U, dos triángulos que se tocan en un punto, puntos sueltos, repetidos,
   alineados, coordenadas UTM, transectos de batimetría con una isla.
3. El comando: cuadro, la sugerida, Enter = todos los visibles, Cambiar,
   Quitar, Esc, un solo deshacer, 2D/3D, capas nuevas o bloqueadas, área
   mínima de islas, avisos, ajustes recordados.

    python herramientas/probar_bnp.py
"""
import math
import os
import random
import re
import shutil
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import copiar_tin  # noqa: E402
import probar_xyz as PX  # noqa: E402
from minilisp import Sym  # noqa: E402
from probar_xyz import Abortar, Ename, campo, dot  # noqa: E402

BNP = os.path.join(os.path.dirname(AQUI), "fuente", "BNP_BordesNube.lsp")
LSP = os.path.join(os.path.dirname(AQUI), "MemoPRO.bundle", "Contents", "LISP", "Batimetria", "BNP_BordesNube.lsp")
FALLAS = []


def chk(cond, msg):
    print("   %s %s" % ("ok   " if cond else "FALLA", msg))
    if not cond:
        FALLAS.append(msg)


class CAD(PX.CAD):
    """El AutoCAD simulado de probar_xyz, con lo que además usa BNP."""

    def __init__(self, carpeta, lsp=None):
        self.colores = {"0": 7}
        super().__init__(carpeta, lsp or LSP)
        self.env, self.kw, self.preguntas, self.pendiente = {}, [], [], None
        self.vertices = {}              # Ename.i -> [(x y z)] de cada POLYLINE 3D
        self.n_polilineas = 0
        self.fallar_polilinea = None     # la n-ésima polilínea no se puede dibujar
        self.L.builtins.update({
            Sym("ENTMAKE"): self.entmake, Sym("ENTLAST"): self.entlast,
            Sym("INITGET"): lambda *a: setattr(self, "palabras", a[-1] if a and isinstance(a[-1], str) else "") or None,
            Sym("GETKWORD"): self.getkword,
            Sym("GETENV"): lambda k: self.env.get(k.upper()),
            Sym("SETENV"): lambda k, v: self.env.__setitem__(k.upper(), v) or v,
            Sym("LOG"): math.log, Sym("SNVALID"): self.snvalid,
        })

    # ---------------------------------------------------------------- dibujo
    def capa(self, nombre, flags=0, color=7):
        self.capas[nombre.upper()] = flags
        self.colores[nombre.upper()] = color

    def punto(self, capa, x, y, z, lote=None, linea=0):
        e = super().punto(capa, x, y, z)
        self.ents[e.i][1].append(dot(410, "Model"))
        return e

    def tblsearch(self, tabla, nombre):
        if tabla.upper() == "LAYER" and nombre.upper() in self.capas:
            return [dot(0, "LAYER"), dot(2, nombre), dot(70, self.capas[nombre.upper()]),
                    dot(62, self.colores.get(nombre.upper(), 7))]
        return None

    def snvalid(self, nombre, *_):
        return Sym("T") if (isinstance(nombre, str) and nombre and len(nombre) <= 255
                            and not any(c in nombre for c in '<>/\\":;?*|,=`')) else None

    def entmake(self, d):
        tipo = campo(d, 0)
        if tipo in ("LWPOLYLINE", "POLYLINE"):
            self.n_polilineas += 1
            if self.fallar_polilinea is not None and self.n_polilineas == self.fallar_polilinea:
                return None
        if tipo == "LAYER":
            self.capa(campo(d, 2), campo(d, 70) or 0, campo(d, 62) or 7)
            return d
        if campo(d, 8) is not None and campo(d, 8).upper() not in self.capas:
            self.capa(campo(d, 8))                  # AutoCAD crea la capa que falte
        if tipo == "LWPOLYLINE":
            vs = [x for x in d if isinstance(x, list) and x and x[0] == 10]
            if campo(d, 90) != len(vs) or campo(d, 70) != 1 or any(len(v) != 3 for v in vs):
                raise AssertionError("LWPOLYLINE mal armada")
            self.ents.append([Ename(len(self.ents)), PX.copia(d), None, True])
            return d
        if tipo == "POLYLINE":
            if campo(d, 70) != 9 or campo(d, 66) != 1:
                raise AssertionError("POLYLINE 3D mal armada")
            self.pendiente = [PX.copia(d), []]
            return d
        if tipo == "VERTEX":
            if self.pendiente is None or campo(d, 70) != 32:
                raise AssertionError("VERTEX sin POLYLINE")
            self.pendiente[1].append(tuple(campo(d, 10)))
            return d
        if tipo == "SEQEND":
            if self.pendiente is None:
                raise AssertionError("SEQEND sin POLYLINE")
            self.ents.append([Ename(len(self.ents)), self.pendiente[0], None, True])
            self.vertices[len(self.ents) - 1] = self.pendiente[1]
            self.pendiente = None
            return d
        raise AssertionError("entmake de %s" % tipo)

    def entlast(self):
        return self.ents[-1][0] if self.ents else None

    def getkword(self, pregunta=""):
        self.preguntas.append(pregunta)
        r = self.kw.pop(0) if self.kw else None
        if r == "ESC":
            h = self.L.get(Sym("*ERROR*"))
            if h is not None:
                self.L.aplicar(h, ["Function cancelled"])
            raise Abortar()
        if r is not None and r not in self.palabras.split():
            raise AssertionError("getkword: %r no es una opción de %r" % (r, self.palabras))
        return r

    def polilineas(self, capa=None, vivas=True):
        """[(tipo, capa, [(x y z)])] de las polilíneas."""
        out = []
        for e, d, _xd, vivo in self.ents:
            t = campo(d, 0)
            if t in ("LWPOLYLINE", "POLYLINE") and (vivo or not vivas) and (capa is None or campo(d, 8) == capa):
                if t == "LWPOLYLINE":
                    vs = [(x[1], x[2], campo(d, 38)) for x in d if isinstance(x, list) and x and x[0] == 10]
                else:
                    vs = self.vertices[e.i]
                out.append((t, campo(d, 8), vs))
        return out

    # -------------------------------------------------------------- cuadros
    def start_dialog(self):
        """Como en probar_xyz, y además un paso puede ser una secuencia:
        [("tiles", {...}), ("boton", "accept"), ...] hasta que se cierre."""
        paso = self.guion.pop(0) if self.guion else {"boton": "cancel", "sin_guion": True}
        if paso.get("cuadro", self.actual) != self.actual:
            raise AssertionError("se abrió %s y el guion esperaba %s" % (self.actual, paso["cuadro"]))
        foto = {"cuadro": self.actual, "tiles": dict(self.tiles), "modos": dict(self.modos),
                "listas": {k: list(v) for k, v in self.listas.items()}, "sin_guion": paso.get("sin_guion"),
                "errores": []}
        secuencia = paso.get("secuencia") or [("tiles", paso.get("tiles", {})),
                                              ("acciones", paso.get("acciones", ())), ("boton", paso["boton"])]
        self.hecho = None
        for tipo, valor in secuencia:
            if tipo == "tiles":
                self.tiles.update(valor)
            elif tipo == "acciones":
                for k in valor:
                    self.accion(k)
            elif tipo == "boton":
                self.accion(valor)
                foto["errores"].append(self.tiles.get("error", ""))
                if self.hecho is not None:
                    break
        foto["despues"] = {"tiles": dict(self.tiles), "modos": dict(self.modos)}
        self.vistos.append(foto)
        if self.hecho is None:
            raise AssertionError("el cuadro %s no se cerró" % self.actual)
        return self.hecho

    def correr(self, comando="c:BNP"):
        return super().correr(comando)

    def claves_dcl(self, cuadro):
        """Claves (key = "...") del cuadro, en orden."""
        i = self.dcl.find(cuadro + " : dialog")
        j, nivel = self.dcl.index("{", i), 0
        for k in range(j, len(self.dcl)):
            nivel += {"{": 1, "}": -1}.get(self.dcl[k], 0)
            if nivel == 0:
                return re.findall(r'key\s*=\s*"([^"]+)"', self.dcl[j:k + 1])
        raise AssertionError("cuadro %s sin cerrar" % cuadro)


# ---------------------------------------------------------------------------
# Geometría de referencia (Python)
# ---------------------------------------------------------------------------
def area(pts):
    """Área con signo (positiva en contra del reloj)."""
    s = 0.0
    for (x1, y1, *_), (x2, y2, *_) in zip(pts, pts[1:] + pts[:1]):
        s += x1 * y2 - x2 * y1
    return s / 2.0


def perimetro(pts):
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:] + pts[:1]))


def arreglo(L, nombre):
    return L.glob[Sym(nombre)].datos


def referencia(L, lmax):
    """Con los triángulos que armó el LISP: los que quedan, las aristas de
    borde (con su triángulo a la derecha) y el área de lo que queda."""
    nt = L.glob[Sym("BNT:*NT*")]
    t = arreglo(L, "BNT:*T*")[:nt]
    ix, iy = arreglo(L, "BNT:*X*"), arreglo(L, "BNT:*Y*")
    ox, oy = arreglo(L, "BNP:*OX*"), arreglo(L, "BNP:*OY*")
    u = L.glob[Sym("BNT:*U*")]
    l2 = (lmax / u) ** 2 * (1.0 + 1e-9) if lmax > 0 else 0.0
    quedan = []
    for k in range(0, nt, 3):
        a, b, c = t[k:k + 3]
        lados = [(ix[p] - ix[q]) ** 2 + (iy[p] - iy[q]) ** 2 for p, q in ((a, b), (b, c), (c, a))]
        if l2 == 0.0 or max(lados) <= l2:
            quedan.append((a, b, c))
    aristas = set()
    for a, b, c in quedan:
        aristas |= {(a, b), (b, c), (c, a)}
    borde = {(p, q) for p, q in aristas if (q, p) not in aristas}
    sup = sum(abs(area([(ox[a], oy[a]), (ox[b], oy[b]), (ox[c], oy[c])])) for a, b, c in quedan)
    usados = {p for tri in quedan for p in tri}
    return quedan, borde, sup, usados


def lisp_bordes(cad, puntos, lmax):
    """bnp:preparar + bnp:bordes con los puntos [(x y z)]: (prep, lazos, sueltos, quedan)."""
    L = cad.L
    prep = L.llamar("bnp:preparar", [[float(x), float(y), float(z)] for x, y, z in puntos])
    if prep[2] == 0:
        return prep, None, None, None
    res = L.llamar("bnp:bordes", float(lmax))
    return prep, res[0] or [], res[1], res[2]


def revisar_bordes(cad, puntos, lmax, nombre, ext=None, islas=None):
    """Compara los bordes del LISP con la referencia; devuelve (exteriores, islas) en coordenadas."""
    prep, lazos, sueltos, quedan = lisp_bordes(cad, puntos, lmax)
    L = cad.L
    ox, oy = arreglo(L, "BNP:*OX*"), arreglo(L, "BNP:*OY*")
    q, borde, sup, usados = referencia(L, lmax)
    mias = []
    for lz in lazos:
        mias += [(lz[k], lz[(k + 1) % len(lz)]) for k in range(len(lz))]
    coords = [[(ox[i], oy[i]) for i in lz] for lz in lazos]
    areas = [area(c) for c in coords]
    e = [c for c, a in zip(coords, areas) if a < 0]
    i = [c for c, a in zip(coords, areas) if a > 0]
    cuenta = len(mias) == len(set(mias)) == len(borde) and set(mias) == borde
    cerrados = all(len(lz) >= 3 for lz in lazos)
    fuera = prep[0] - len(usados) - L.glob[Sym("BNT:*SALTADOS*")]
    chk(cuenta and cerrados and abs(-sum(areas) - sup) <= 1e-6 * max(1.0, sup) and quedan == len(q)
        and sueltos == fuera
        and (ext is None or len(e) == ext) and (islas is None or len(i) == islas),
        "%s: %d exterior(es), %d isla(s); %d aristas de borde = referencia; área %.3f = triángulos que quedan; "
        "%d puntos fuera" % (nombre, len(e), len(i), len(mias), -sum(areas), sueltos))
    return e, i, prep, sueltos


# ---------------------------------------------------------------------------
# Datos
# ---------------------------------------------------------------------------
X0, Y0 = 512345.678, 2134567.89      # UTM


def cuadricula(nx, ny, paso=1.0, x0=X0, y0=Y0, fuera=None, z=lambda x, y: 10.0 + 0.01 * x - 0.02 * y):
    pts = []
    for j in range(ny):
        for i in range(nx):
            x, y = i * paso, j * paso
            if fuera and fuera(x, y):
                continue
            pts.append((x0 + x, y0 + y, z(x, y)))
    return pts


def hueco(cx, cy, r):
    return lambda x, y: (x - cx) ** 2 + (y - cy) ** 2 < r * r


def transectos(semilla=3):
    """Lago redondo de 200 m de radio medido con líneas cada 10 m (un punto
    cada 4 m), con una isla de 45 m de radio donde no hay puntos."""
    rnd = random.Random(semilla)
    pts = []
    for k in range(-20, 21):
        x = 10.0 * k
        y = -200.0
        while y <= 200.0:
            if x * x + y * y <= 200.0 ** 2 and (x - 40.0) ** 2 + (y + 20.0) ** 2 > 45.0 ** 2:
                pts.append((X0 + x + rnd.uniform(-0.3, 0.3), Y0 + y, -3.0 - 0.02 * (200 - math.hypot(x, y))))
            y += 4.0
    return pts


def dibujo(carpeta, puntos, capa="PUNTOS", lsp=None):
    cad = CAD(carpeta, lsp)
    cad.capa(capa)
    for x, y, z in puntos:
        cad.punto(capa, x, y, z)
    return cad


def todos(_e):
    return True


def acepta(**tiles):
    return {"cuadro": "bnp_bordes", "tiles": tiles, "boton": "accept"}


# ---------------------------------------------------------------------------
# 1. La copia de la red
# ---------------------------------------------------------------------------
def copia():
    print("\n1. LA RED DE TRIÁNGULOS")
    m = copiar_tin.revisar(BNP, "bnt")
    chk(m is None, "la copia (prefijo bnt:) es igual a la de fuente/MEMO_MallaTIN.lsp y no usa mpt: (no necesita "
        "que MALLA-PUNTOS esté cargado)" + ("" if m is None else ": " + m))


# ---------------------------------------------------------------------------
# 2. Bordes
# ---------------------------------------------------------------------------
def bordes(carpeta):
    print("\n2. BORDES (contra la referencia en Python)")
    cad = dibujo(carpeta, [])

    # A) cuadrícula 21 x 21 con un hueco redondo en medio
    pts = cuadricula(21, 21, fuera=hueco(10.0, 10.0, 4.0))
    e, i, prep, sueltos = revisar_bordes(cad, pts, 3.0, "A) cuadrícula con hueco, lado máximo 3", 1, 1)
    lados = cad.L.llamar("bnt:lados")
    chk(abs(lados[0] - 1.0) < 1e-6 and abs(area(e[0]) + 400.0) < 1e-6 and len(e[0]) == 80
        and abs(perimetro(e[0]) - 80.0) < 1e-6 and sueltos == 0,
        "A) lado típico 1; el exterior es el cuadrado de 20 x 20 (80 puntos, área 400) por todos los puntos de la orilla")
    hueco_pts = {(round(x - X0, 6), round(y - Y0, 6)) for x, y in i[0]}
    orilla = {(round(x - X0, 6), round(y - Y0, 6)) for x, y, _ in pts
              if 4.0 <= math.hypot(x - X0 - 10.0, y - Y0 - 10.0) < 5.0}
    chk(hueco_pts <= orilla and len(hueco_pts) >= 12,
        "A) la isla pasa por los puntos de la orilla del hueco (%d puntos)" % len(hueco_pts))
    e0, i0, _, _ = revisar_bordes(cad, pts, 0.0, "A) sin límite (0): la envolvente", 1, 0)
    e9, i9, _, _ = revisar_bordes(cad, pts, 1.2, "A) lado máximo 1.2 (menos que la diagonal): no queda nada", 0, 0)

    # B) dos zonas separadas
    pts = cuadricula(8, 8) + cuadricula(6, 5, x0=X0 + 30.0, y0=Y0 + 4.0)
    revisar_bordes(cad, pts, 3.0, "B) dos zonas separadas", 2, 0)

    # C) forma de U: el borde sigue la entrada (no es la envolvente)
    pts = cuadricula(21, 21, fuera=lambda x, y: 7.0 < x < 13.0 and y > 5.0)
    e, i, _, _ = revisar_bordes(cad, pts, 3.0, "C) forma de U", 1, 0)
    chk(310.0 <= -area(e[0]) <= 320.0,
        "C) el área del exterior es la de la U (%.0f: 400 menos la entrada de 6 x 15), no la del cuadrado (400)"
        % -area(e[0]))

    # D) dos triángulos que se tocan en un punto: dos bordes, no un ocho
    pts = [(X0, Y0, 1.0), (X0 + 2.0, Y0, 1.0), (X0 + 1.0, Y0 + 1.7, 2.0), (X0, Y0 + 3.4, 3.0), (X0 + 2.0, Y0 + 3.4, 3.0)]
    e, i, _, _ = revisar_bordes(cad, pts, 2.5, "D) dos triángulos que se tocan en un punto", 2, 0)
    chk(sorted(len(x) for x in e) == [3, 3], "D) cada uno con sus 3 puntos")

    # E) puntos sueltos lejos y repetidos
    pts = cuadricula(11, 11) + [(X0 + 60.0, Y0, 5.0), (X0 + 60.0, Y0 + 40.0, 5.0), (X0 - 30.0, Y0 + 50.0, 5.0)]
    pts += [(X0 + 3.0, Y0 + 3.0, 99.0), (X0 + 3.00002, Y0 + 3.00001, 101.0)]   # repetidos (a 0.1 mm)
    pts += [(X0 + 60.00001, Y0 + 40.0, 7.0)]                                   # repetido del último
    e, i, prep, sueltos = revisar_bordes(cad, pts, 3.0, "E) tres puntos sueltos y tres repetidos", 1, 0)
    z = arreglo(cad.L, "BNT:*Z*")
    ox, oy = arreglo(cad.L, "BNP:*OX*"), arreglo(cad.L, "BNP:*OY*")
    k = [n for n in range(prep[0]) if abs(ox[n] - X0 - 3.0) < 0.001 and abs(oy[n] - Y0 - 3.0) < 0.001]
    u = [n for n in range(prep[0]) if abs(ox[n] - X0 - 60.0) < 0.001 and abs(oy[n] - Y0 - 40.0) < 0.001]
    chk(sueltos == 3 and prep[1] == 3 and len(k) == 1 and abs(z[k[0]] - (99.0 + 101.0 + 10.0 + 0.03 - 0.06) / 3.0) < 1e-9
        and len(u) == 1 and abs(z[u[0]] - 6.0) < 1e-9,
        "E) 3 puntos fuera; los que están en la misma X,Y cuentan como uno con la Z promedio (también el último)")
    cmd = dibujo(carpeta, cuadricula(5, 5) + [(X0 + 1.0, Y0 + 1.0, 3.0)])
    cmd.selecciones = [todos]
    cmd.correr()
    chk("(1 repetido en la misma X,Y)" in cmd.vistos[0]["tiles"]["t_puntos"]
        and "25 puntos distintos y 32 triángulos (1 repetido en la misma X,Y)." in cmd.texto(),
        "E) dice cuántos puntos repetidos hubo, en el cuadro y en la línea de comandos")

    # F2) un lado igual a la longitud máxima queda; uno apenas mayor, no
    tri = [(X0, Y0, 0.0), (X0 + 3.0, Y0, 0.0), (X0, Y0 + 4.0, 0.0)]
    a = revisar_bordes(cad, tri, 5.0, "F2) triángulo 3-4-5 con longitud máxima 5", 1, 0)
    b = revisar_bordes(cad, tri, 4.999, "F2) el mismo con 4.999", 0, 0)

    # F) alineados / pocos
    prep, lazos, _, _ = lisp_bordes(cad, [(X0 + k, Y0 + 2.0 * k, 1.0) for k in range(10)], 3.0)
    chk(prep[2] == 0 and lazos is None, "F) puntos alineados: no hay triángulos")

    # G) transectos de batimetría con una isla
    pts = transectos()
    prep = cad.L.llamar("bnp:preparar", [[x, y, z] for x, y, z in pts])
    lados = cad.L.llamar("bnt:lados")
    sug = cad.L.llamar("bnp:redondear", 3.0 * lados[0])
    e, i, prep, sueltos = revisar_bordes(cad, pts, sug, "G) lago medido con líneas cada 10 m (%d puntos), con la "
                                         "sugerida %s" % (len(pts), sug), 1, 1)
    a_isla = area(i[0])
    chk(9.0 <= lados[0] <= 11.0 and 25.0 <= sug <= 35.0 and math.pi * 35.0 ** 2 < a_isla < math.pi * 55.0 ** 2,
        "G) lado típico %.2f (las líneas van cada 10 m), sugerida %s; la isla mide %.0f m2 (círculo de 45 m: %.0f)"
        % (lados[0], sug, a_isla, math.pi * 45.0 ** 2))

    # H) nube al azar con un hueco cuadrado, en coordenadas grandes
    rnd = random.Random(11)
    pts = []
    while len(pts) < 1500:
        x, y = rnd.uniform(0, 300), rnd.uniform(0, 200)
        if not (120 < x < 180 and 70 < y < 130):
            pts.append((X0 + x, Y0 + y, rnd.uniform(-5, 5)))
    cad.L.llamar("bnp:preparar", [[x, y, z] for x, y, z in pts])
    lados = cad.L.llamar("bnt:lados")
    sug = cad.L.llamar("bnp:redondear", 3.0 * lados[0])
    revisar_bordes(cad, pts, sug, "H) 1500 puntos al azar con un hueco de 60 x 60, sugerida %s" % sug, None, 1)

    # I) redondeo de la sugerida
    r = [cad.L.llamar("bnp:redondear", v) for v in (12.36, 0.734, 123.6, 3.0, 0.0)]
    chk([round(v, 9) for v in r] == [12.0, 0.73, 120.0, 3.0, 0.0], "I) sugerida con 2 cifras: %s" % r)
    t = [cad.L.llamar("bnp:txt", v, 3) for v in (12.0, 0.5, 3.14159, 1234.5)]
    n = [cad.L.llamar("bnp:num", s) for s in (" 12,5 ", "30", "abc", "", "1e5")]
    chk(t == ["12", "0.5", "3.142", "1234.5"] and n == [12.5, 30.0, None, None, None],
        "I) números: %s, %s" % (t, n))


# ---------------------------------------------------------------------------
# 3. El comando
# ---------------------------------------------------------------------------
def nube():
    """Cuadrícula con hueco (exterior 20 x 20 y una isla) más dos puntos sueltos."""
    return cuadricula(21, 21, fuera=hueco(10.0, 10.0, 4.0)) + [(X0 + 80.0, Y0, 1.0), (X0 + 80.0, Y0 + 30.0, 1.0)]


def comando(carpeta):
    print("\n3. EL COMANDO")
    pts = nube()

    # A) Enter = todos los visibles; la sugerida; Si
    cad = dibujo(carpeta, pts)
    cad.capa("APAGADA", color=-3)
    cad.capa("CONGELADA", flags=1)
    for k in range(4):
        cad.punto("APAGADA", X0 + 300.0 + k, Y0, 0.0)
        cad.punto("CONGELADA", X0, Y0 + 300.0 + k, 0.0)
    cad.selecciones = [None]
    cad.guion = [acepta()]
    cad.kw = [None]
    r = cad.correr()
    foto = cad.vistos[0]
    a = cad.texto()
    ext = cad.polilineas("BORDE_EXTERIOR")
    isl = cad.polilineas("BORDE_ISLAS")
    chk(r == "fin" and foto["tiles"].get("eb_lado") == "3" and "Sugerida: 3 (3 veces el lado tipico)" in foto["tiles"]["t_sugerida"]
        and "Lado tipico de los triangulos: 1;" in foto["tiles"]["t_lados"]
        and "Lado típico de los triángulos: 1; el más largo: " in cad.texto()
        and foto["tiles"]["t_puntos"].startswith("%d puntos distintos y " % len(pts)),
        "A) el cuadro dice los puntos, el lado típico (1) y trae la sugerida (3)")
    chk("8 puntos en capas apagadas o congeladas: no se usan." in a and len(ext) == 1 and len(isl) == 1
        and ext[0][0] == "LWPOLYLINE" and len(ext[0][2]) == 80 and abs(area(ext[0][2]) - 400.0) < 1e-6
        and area(isl[0][2]) < 0 and all(v[2] == 0.0 for v in ext[0][2] + isl[0][2]),
        "A) Enter: todos los POINT visibles; exterior (80 puntos, área 400, contra reloj) e isla (horario), 2D en elevación 0")
    chk(cad.colores.get("BORDE_EXTERIOR") == 1 and cad.colores.get("BORDE_ISLAS") == 5
        and "Borde exterior: 1 polilínea en la capa BORDE_EXTERIOR; perímetro 80, área 400." in a
        and "Islas: 1 polilínea en la capa BORDE_ISLAS" in a and "2 puntos quedaron fuera de los bordes" in a
        and "Listo. U deshace los bordes." in a,
        "A) capas nuevas (rojo y azul) y el resumen: perímetro, área, islas y puntos fuera")
    chk(cad.marcas == ["inicio", "fin"] and cad.var("DIMZIN") == 8 and cad.limpio()
        and cad.env.get("MEMO_BNP_CAPA_EXT") == "BORDE_EXTERIOR" and cad.env.get("MEMO_BNP_TIPO") == "0"
        and cad.L.glob.get(Sym("BNT:*X*")) is None and cad.L.glob.get(Sym("BNP:*OX*")) is None,
        "A) un solo deshacer, DIMZIN como estaba, sin DCL temporal, ajustes guardados y memoria libre")
    chk(any("[Si/Cambiar/Quitar]" in p for p in cad.preguntas), "A) pregunta ¿Están bien los bordes? [Si/Cambiar/Quitar]")
    claves = cad.claves_dcl("bnp_bordes")
    chk(len(claves) == len(set(claves)) and cad.usadas["bnp_bordes"] <= set(claves) | {"accept", "cancel", "error"}
        and "errtile;" in cad.dcl and "ok_cancel;" in cad.dcl
        and foto["listas"].get("pl_tipo") == ["2D, en elevacion 0", "3D, con la Z de cada punto"]
        and all(ord(c) < 128 for c in cad.dcl),
        "A) el DCL tiene todas las claves que usa el programa, sin repetir, con su línea de avisos, y sin acentos")

    # B) longitud sin triángulos -> aviso; Cambiar; Quitar
    cad = dibujo(carpeta, pts)
    cad.selecciones = [todos]
    cad.guion = [acepta(eb_lado="0,5"), acepta(eb_lado="3"),
                 acepta(tg_islas="0")]
    cad.kw = ["Cambiar", "Quitar"]
    r = cad.correr()
    al = " ".join(cad.alertas)
    vivas = cad.polilineas()
    todas = cad.polilineas(vivas=False)
    chk(r == "fin" and "no queda ningún triángulo" in al and "la sugerida es 3" in al and len(cad.vistos) == 3,
        "B) con 0,5 no queda ningún triángulo: avisa con la sugerida y vuelve al cuadro")
    chk(len(todas) == 3 and not vivas and "Islas: 1, sin dibujar" in cad.texto() and "Bordes quitados." in cad.texto()
        and cad.marcas == ["inicio", "fin"] and cad.limpio() and "MEMO_BNP_ISLAS" not in cad.env,
        "B) Cambiar borra los bordes y vuelve al cuadro; sin islas sólo el exterior; Quitar borra todo y no guarda ajustes")
    chk(cad.vistos[2]["tiles"].get("eb_lado") == "3", "B) al Cambiar, el cuadro trae la longitud que se usó")

    # C) Esc en la pregunta: se borra lo dibujado
    cad = dibujo(carpeta, pts)
    cad.selecciones = [todos]
    cad.guion = [acepta()]
    cad.kw = ["ESC"]
    r = cad.correr()
    chk(r == "abortado" and not cad.polilineas() and len(cad.polilineas(vivas=False)) == 2
        and cad.marcas == ["inicio", "fin"] and cad.var("DIMZIN") == 8 and cad.limpio()
        and "BNP:" not in cad.texto() and cad.L.glob.get(Sym("BNT:*X*")) is None,
        "C) Esc: borra los bordes de esa vez, cierra el deshacer, restaura DIMZIN y borra el DCL, sin mensaje de error")

    # D) 3D, capas propias, área mínima; la vez siguiente recuerda todo menos la longitud
    cad = dibujo(carpeta, pts)
    cad.selecciones = [todos]
    cad.guion = [acepta(pl_tipo="1", eb_capa_ext="MI BORDE", eb_capa_isla="MIS ISLAS", eb_area="2,5")]
    cad.kw = ["Si"]
    r = cad.correr()
    ext = cad.polilineas("MI BORDE")
    isl = cad.polilineas("MIS ISLAS")
    zs = {(round(x - X0, 6), round(y - Y0, 6)): z for x, y, z in pts}
    chk(r == "fin" and len(ext) == 1 and ext[0][0] == "POLYLINE" and len(isl) == 1
        and all(abs(zs[(round(x - X0, 6), round(y - Y0, 6))] - z) < 1e-9 for x, y, z in ext[0][2] + isl[0][2]),
        "D) 3D: POLYLINE 3D cerradas con la Z de cada punto, en las capas escritas")
    env = dict(cad.env)
    cad2 = dibujo(carpeta, cuadricula(9, 9, paso=2.0))
    cad2.env = env
    cad2.selecciones = [todos]
    cad2.guion = [{"cuadro": "bnp_bordes", "boton": "cancel"}]
    r = cad2.correr()
    t = cad2.vistos[0]["tiles"]
    chk(r == "fin" and t.get("pl_tipo") == "1" and t.get("eb_capa_ext") == "MI BORDE" and t.get("eb_area") == "2.5"
        and t.get("eb_lado") == "6" and not cad2.polilineas() and "BNP cancelado" in cad2.texto() and cad2.limpio(),
        "D) la vez siguiente trae 3D, las capas y el área, y la sugerida de los puntos nuevos (6); Cancelar no dibuja")

    # E) área mínima: la isla (unos 50 m2) no se dibuja con 100
    cad = dibujo(carpeta, pts)
    cad.selecciones = [todos]
    cad.guion = [acepta(eb_area="100")]
    cad.kw = [None]
    cad.correr()
    chk(len(cad.polilineas("BORDE_EXTERIOR")) == 1 and not cad.polilineas("BORDE_ISLAS")
        and "1 de área menor que 100 no se dibujaron" in cad.texto() and "BORDE_ISLAS" not in cad.capas,
        "E) islas de menos de 100: no se dibujan, lo dice, y no se crea su capa")

    # F) el cuadro revisa lo escrito
    cad = dibujo(carpeta, pts)
    cad.capa("CERRADA", flags=4)
    cad.selecciones = [todos]
    cad.guion = [{"cuadro": "bnp_bordes", "secuencia": [
        ("tiles", {"eb_lado": "abc"}), ("boton", "accept"),
        ("tiles", {"eb_lado": "-1"}), ("boton", "accept"),
        ("tiles", {"eb_lado": "3", "eb_area": "x"}), ("boton", "accept"),
        ("tiles", {"eb_area": "0", "eb_capa_ext": "A<B"}), ("boton", "accept"),
        ("tiles", {"eb_capa_ext": "CERRADA"}), ("boton", "accept"),
        ("tiles", {"eb_capa_ext": "BORDE", "eb_capa_isla": ""}), ("boton", "accept"),
        ("tiles", {"eb_capa_isla": "ISLA"}), ("boton", "accept")]}]
    cad.kw = [None]
    r = cad.correr()
    err = cad.vistos[0]["errores"]
    chk(r == "fin" and len(err) == 7 and err[0].startswith("Longitud maxima") and err[1].startswith("Longitud maxima")
        and err[2].startswith("Islas de area") and err[3].startswith("Capa del borde exterior")
        and "CERRADA esta bloqueada" in err[4] and err[5].startswith("Capa de las islas")
        and len(cad.polilineas("BORDE")) == 1 and len(cad.polilineas("ISLA")) == 1,
        "F) avisa abajo del cuadro sin cerrarlo: número no válido, negativo, área, nombre de capa, capa bloqueada")
    chk(cad.vistos[0]["modos"].get("eb_area") == 0 and cad.vistos[0]["modos"].get("eb_capa_isla") == 0,
        "F) con la casilla de islas marcada se pueden escribir el área y la capa de las islas")

    # G) la casilla de islas apaga el área y la capa
    cad = dibujo(carpeta, pts)
    cad.selecciones = [todos]
    cad.guion = [{"cuadro": "bnp_bordes", "tiles": {"tg_islas": "0", "eb_area": "zz", "eb_capa_isla": "<>"},
                  "acciones": ["tg_islas"], "boton": "accept"}]
    cad.kw = [None]
    r = cad.correr()
    d = cad.vistos[0]["despues"]["modos"]
    chk(r == "fin" and d.get("eb_area") == 1 and d.get("eb_capa_isla") == 1 and len(cad.polilineas()) == 1
        and cad.env.get("MEMO_BNP_ISLAS") == "0" and cad.env.get("MEMO_BNP_CAPA_ISLA") == "BORDE_ISLAS",
        "G) sin islas: el área y la capa se apagan y no se revisan; sólo el exterior")
    env = dict(cad.env)
    cad = dibujo(carpeta, pts)
    cad.env = env
    cad.selecciones = [todos]
    cad.guion = [{"cuadro": "bnp_bordes", "tiles": {"eb_lado": "7"}, "acciones": ["b_sugerida"], "boton": "cancel"}]
    cad.correr()
    f = cad.vistos[0]
    chk(f["tiles"].get("tg_islas") == "0" and f["modos"].get("eb_area") == 1 and f["modos"].get("eb_capa_isla") == 1,
        "G) la vez siguiente abre sin islas, con el área y la capa de islas apagadas")
    chk(f["despues"]["tiles"].get("eb_lado") == "3" and f["despues"]["tiles"].get("error") == "",
        "G) el botón Usar la sugerida vuelve a poner la sugerida (3)")

    # H) pocos puntos, alineados, nada
    for nombre, p, msg in (("2 puntos", pts[:2], "Se necesitan al menos 3 puntos (POINT); hay 2."),
                           ("alineados", [(X0 + k, Y0 + k, 0.0) for k in range(6)], "están todos en una línea"),
                           ("ninguno", [], "Se necesitan al menos 3 puntos (POINT); hay 0.")):
        cad = dibujo(carpeta, p)
        cad.selecciones = [todos if p else None]
        r = cad.correr()
        chk(r == "fin" and msg in cad.texto() and not cad.vistos and not cad.polilineas() and cad.marcas == ["inicio", "fin"]
            and cad.limpio(), "H) %s: lo dice, no abre el cuadro y no dibuja" % nombre)

    # I) falla al dibujar una polilínea: lo dice
    cad = dibujo(carpeta, pts)
    cad.selecciones = [todos]
    cad.guion = [acepta()]
    cad.kw = [None]
    cad.fallar_polilinea = 1
    cad.correr()
    chk("1 polilíneas no se pudieron dibujar" in cad.texto() and len(cad.polilineas()) == 1,
        "I) si una polilínea no se puede dibujar, lo avisa")

    # J) capa apagada para los bordes: avisa
    cad = dibujo(carpeta, pts)
    cad.capa("BORDE_EXTERIOR", color=-1)
    cad.selecciones = [todos]
    cad.guion = [acepta()]
    cad.kw = [None]
    cad.correr()
    chk("la capa BORDE_EXTERIOR está apagada o congelada" in cad.texto() and len(cad.polilineas()) == 2,
        "J) si la capa de los bordes está apagada, lo avisa")

    # K) seleccionar sólo una parte y BORDESNUBE
    cad = dibujo(carpeta, pts)
    cad.selecciones = [lambda e: campo(e[1], 10)[0] < X0 + 10.5]
    cad.guion = [acepta()]
    cad.kw = [None]
    r = cad.correr("c:BORDESNUBE")
    ext = cad.polilineas("BORDE_EXTERIOR")
    xs = [v[0] for v in ext[0][2]] if ext else [0]
    chk(r == "fin" and len(ext) == 1 and max(xs) <= X0 + 10.0 + 1e-9 and cad.pedidas == 1,
        "K) BORDESNUBE con una parte de los puntos: el borde es el de esa parte")


def zonas(carpeta):
    """Dos zonas separadas por el comando: el resumen suma las dos."""
    cad = dibujo(carpeta, cuadricula(8, 8) + cuadricula(6, 5, x0=X0 + 30.0, y0=Y0 + 4.0))
    cad.selecciones = [todos]
    cad.guion = [acepta()]
    cad.kw = [None]
    r = cad.correr()
    ext = cad.polilineas("BORDE_EXTERIOR")
    chk(r == "fin" and len(ext) == 2 and all(area(x[2]) > 0 for x in ext)
        and "Borde exterior: 2 polilíneas (zonas separadas) en la capa BORDE_EXTERIOR; perímetro 46, área 69." in cad.texto()
        and "Islas: ninguna." in cad.texto(),
        "L) dos zonas separadas: dos exteriores; el resumen suma perímetros (28 + 18) y áreas (49 + 20)")


def bundle():
    """El archivo del bundle: el de fuente/ en ANSI (Windows-1252) con CRLF,
    con el encabezado de la versión. Es el que se prueba."""
    version = re.search(r'^VERSION = "([^"]+)"', open(os.path.join(AQUI, "construir_bundle.py"), encoding="utf-8").read(),
                        re.M).group(1)
    datos = open(LSP, "rb").read()
    fuente = open(BNP, encoding="utf-8").read().replace("\r\n", "\n").replace("\n", "\r\n").encode("cp1252")
    cab = ("Origen: @fuente/BNP_BordesNube.lsp" in datos.decode("latin-1")
           and datos.startswith((";;; MemoPRO %s - archivo generado" % version).encode()))
    chk(cab and datos.endswith(fuente) and datos.count(b"\n") == datos.count(b"\r\n"),
        "el archivo del bundle (MemoPRO %s) está al día con fuente/BNP_BordesNube.lsp, en ANSI y con CRLF" % version)


def main():
    carpeta = tempfile.mkdtemp(prefix="bnp_")
    try:
        if not os.path.exists(LSP):
            raise SystemExit("No existe %s: ejecute construir_bundle.py" % LSP)
        copia()
        bundle()
        bordes(carpeta)
        comando(carpeta)
        zonas(carpeta)
    finally:
        shutil.rmtree(carpeta, ignore_errors=True)
    print("\nRESULTADO: %s" % ("OK" if not FALLAS else "%d FALLAS" % len(FALLAS)))
    sys.exit(1 if FALLAS else 0)


if __name__ == "__main__":
    main()
