# -*- coding: utf-8 -*-
"""
Prueba automática de HYP_LineasBordes.lsp (líneas planeadas .LNW y bordes
.BRD de HYPACK), sin AutoCAD.

Ejecuta el LISP real con el intérprete minilisp.py y un AutoCAD simulado
(polilíneas, textos, datos extendidos, preguntas en la línea de comandos,
archivos y deshacer):

1. Funciones: leer números y renglones, cadenamientos, arcos de polilínea,
   paralelas (contra un cálculo independiente en Python), transversales,
   punto dentro de un borde, lectura de .LNW y .BRD con variantes.
2. Comandos: LNWP, LNWT, ILNW, ELNW, IBRD y EBRD de punta a punta, con los
   archivos que escriben, ida y vuelta, Esc, Cambiar y Quitar, y deshacer.

    python herramientas/probar_hyp.py
"""
import math
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import probar_bnp as PB  # noqa: E402
import probar_xyz as PX  # noqa: E402
from minilisp import Sym  # noqa: E402
from probar_xyz import Abortar, Ename, campo, dot  # noqa: E402

FUENTE = os.path.join(os.path.dirname(AQUI), "fuente", "HYP_LineasBordes.lsp")
LSP = os.path.join(os.path.dirname(AQUI), "MemoPRO.bundle", "Contents", "LISP", "Batimetria", "HYP_LineasBordes.lsp")
FALLAS = []
T = Sym("T")


def chk(cond, msg):
    print("   %s %s" % ("ok   " if cond else "FALLA", msg))
    if not cond:
        FALLAS.append(msg)


def cerca(a, b, tol=1e-6):
    return abs(a - b) <= tol


def mismos_puntos(a, b, tol=1e-6):
    return a is not None and len(a) == len(b) and all(cerca(p[0], q[0], tol) and cerca(p[1], q[1], tol)
                                                     for p, q in zip(a, b))


class CAD(PB.CAD):
    """El AutoCAD simulado de BNP, con lo que además usa HYP."""

    def __init__(self, carpeta, lsp):
        super().__init__(carpeta, lsp)
        self.preguntas_todas = []
        self.archivos = []
        self.L.builtins.update({
            Sym("ENTNEXT"): self.entnext,
            Sym("GETDIST"): lambda p="": self.pedir(p, (int, float)),
            Sym("GETREAL"): lambda p="": self.pedir(p, (int, float)),
            Sym("GETINT"): lambda p="": self.pedir(p, (int,)),
            Sym("GETSTRING"): self.getstring,
            Sym("ENTSEL"): lambda p="": self.pedir(p, (list,)),
            Sym("GETFILED"): self.getfiled,
            Sym("TRANS"): lambda *a: (_ for _ in ()).throw(AssertionError("trans no se esperaba")),
        })

    # ---------------------------------------------------------------- preguntas
    def responder(self, *r):
        self.kw.extend(r)

    def _esc(self):
        h = self.L.get(Sym("*ERROR*"))
        if h is not None:
            self.L.aplicar(h, ["Function cancelled"])
        raise Abortar()

    def pedir(self, pregunta, tipos):
        self.preguntas_todas.append(pregunta)
        r = self.kw.pop(0) if self.kw else None
        if r == "ESC":
            self._esc()
        if r is not None and not isinstance(r, tipos):
            raise AssertionError("respuesta %r no sirve para %r" % (r, pregunta))
        return r

    def getstring(self, *a):
        pregunta = a[-1] if a and isinstance(a[-1], str) else ""
        self.preguntas_todas.append(pregunta)
        r = self.kw.pop(0) if self.kw else ""
        if r == "ESC":
            self._esc()
        if not isinstance(r, str):
            raise AssertionError("getstring: %r" % (r,))
        return r

    def getkword(self, pregunta=""):
        self.preguntas_todas.append(pregunta)
        return super().getkword(pregunta)

    def getfiled(self, titulo, defecto, ext, banderas):
        self.archivos.append((titulo, defecto, ext, int(banderas)))
        r = self.kw.pop(0) if self.kw else None
        if r == "ESC":
            self._esc()
        return r

    # ---------------------------------------------------------------- dibujo
    def entmake(self, d):
        tipo = campo(d, 0)
        if tipo == "LAYER":
            self.capa(campo(d, 2), campo(d, 70) or 0, campo(d, 62) or 7)
            return d
        if campo(d, 8) is not None and campo(d, 8).upper() not in self.capas:
            self.capa(campo(d, 8))
        if tipo not in ("LWPOLYLINE", "TEXT", "LINE", "CIRCLE", "POLYLINE", "VERTEX", "SEQEND"):
            raise AssertionError("entmake de %s" % tipo)
        if tipo == "LWPOLYLINE":
            vs = [x for x in d if isinstance(x, list) and x and x[0] == 10]
            if campo(d, 90) != len(vs) or any(len(v) != 3 for v in vs) or campo(d, 70) not in (0, 1):
                raise AssertionError("LWPOLYLINE mal armada")
        if tipo == "TEXT":
            if not isinstance(campo(d, 1), str) or not campo(d, 40) or campo(d, 40) <= 0:
                raise AssertionError("TEXT mal armado")
        xd = None
        datos = []
        for x in d:
            if isinstance(x, list) and x and x[0] == -3:
                xd = PX.copia(x)
                if xd[1][0] != "MEMO_HYP":
                    raise AssertionError("datos extendidos de otra aplicación")
            else:
                datos.append(PX.copia(x))
        self.ents.append([Ename(len(self.ents)), datos, xd, True])
        return d

    def entnext(self, e=None):
        i = -1 if e is None else e.i
        for j in range(i + 1, len(self.ents)):
            if self.ents[j][3]:
                return self.ents[j][0]
        return None

    def vivas(self, tipo=None, capa=None):
        return [x for x in self.ents if x[3] and (tipo is None or campo(x[1], 0) == tipo)
                and (capa is None or str(campo(x[1], 8)).upper() == capa.upper())]

    @staticmethod
    def pts(ent):
        return [(v[1], v[2]) for v in ent[1] if isinstance(v, list) and v and v[0] == 10]

    @staticmethod
    def nombre(ent):
        if not ent[2]:
            return None
        for x in ent[2][1][1:]:
            if x[1] == 1000:
                return x[2]
        return None

    # objetos de prueba
    def lwpoly(self, pts, cerrada=False, bulges=None, capa="0"):
        d = [dot(0, "LWPOLYLINE"), dot(100, "AcDbEntity"), dot(8, capa), dot(100, "AcDbPolyline"),
             dot(90, len(pts)), dot(70, 1 if cerrada else 0), dot(38, 0.0)]
        for i, p in enumerate(pts):
            d.append([10, float(p[0]), float(p[1])])
            d.append(dot(42, float((bulges or {}).get(i, 0.0))))
        d.append([210, 0.0, 0.0, 1.0])
        self.ents.append([Ename(len(self.ents)), d, None, True])
        return self.ents[-1][0]

    def linea_de(self, a, b, capa="0"):
        self.ents.append([Ename(len(self.ents)), [dot(0, "LINE"), dot(8, capa), [10, float(a[0]), float(a[1]), 0.0],
                                                  [11, float(b[0]), float(b[1]), 0.0]], None, True])
        return self.ents[-1][0]

    def circulo(self, c, r, capa="0"):
        self.ents.append([Ename(len(self.ents)), [dot(0, "CIRCLE"), dot(8, capa), [10, float(c[0]), float(c[1]), 0.0],
                                                  dot(40, float(r))], None, True])
        return self.ents[-1][0]

    def polyline(self, pts, cerrada=False, bulges=None, flags3d=0, capa="0"):
        self.ents.append([Ename(len(self.ents)), [dot(0, "POLYLINE"), dot(8, capa), dot(66, 1),
                                                  dot(70, (1 if cerrada else 0) | flags3d)], None, True])
        cab = self.ents[-1][0]
        for i, p in enumerate(pts):
            self.ents.append([Ename(len(self.ents)), [dot(0, "VERTEX"), dot(8, capa),
                                                      [10, float(p[0]), float(p[1]), float(p[2]) if len(p) > 2 else 0.0],
                                                      dot(42, float((bulges or {}).get(i, 0.0))), dot(70, 32 if flags3d else 0)],
                              None, True])
        self.ents.append([Ename(len(self.ents)), [dot(0, "SEQEND"), dot(8, capa)], None, True])
        return cab

    def llamar(self, nombre, *args):
        return self.L.aplicar(self.L.get(Sym(nombre.upper())), list(args))

    def comando(self, nombre):
        try:
            self.llamar("C:" + nombre)
            r = True
        except Abortar:
            r = False
        if self.kw:
            FALLAS.append("%s dejó respuestas sin usar: %r" % (nombre, self.kw))
            print("   FALLA %s dejó respuestas sin usar: %r" % (nombre, self.kw))
            self.kw.clear()
        return r


def copia_cp1252(carpeta):
    destino = os.path.join(carpeta, "HYP_LineasBordes.lsp")
    texto = open(FUENTE, encoding="utf-8").read()
    open(destino, "wb").write(texto.replace("\r\n", "\n").replace("\n", "\r\n").encode("cp1252"))
    return destino


def nuevo(carpeta):
    """Se prueba el archivo del bundle (el que carga MemoPRO)."""
    return CAD(carpeta, LSP)


def bundle():
    """El archivo del bundle: el de fuente/ en ANSI (Windows-1252) con CRLF y el encabezado de la versión."""
    version = re.search(r'^VERSION = "([^"]+)"', open(os.path.join(AQUI, "construir_bundle.py"), encoding="utf-8").read(),
                        re.M).group(1)
    datos = open(LSP, "rb").read()
    fuente = open(FUENTE, encoding="utf-8").read().replace("\r\n", "\n").replace("\n", "\r\n").encode("cp1252")
    cab = ("Origen: @fuente/HYP_LineasBordes.lsp" in datos.decode("latin-1")
           and datos.startswith((";;; MemoPRO %s - archivo generado" % version).encode()))
    chk(cab and datos.endswith(fuente) and datos.count(b"\n") == datos.count(b"\r\n"),
        "el archivo del bundle (MemoPRO %s) está al día con fuente/HYP_LineasBordes.lsp, en ANSI y con CRLF" % version)


def py(x):
    """Lista de LISP (listas y DOT) a Python."""
    if isinstance(x, tuple) and x and x[0] == "DOT":
        return (py(x[1]), py(x[2]))
    if isinstance(x, list):
        return [py(v) for v in x]
    return x


def renglones(ruta):
    return open(ruta, encoding="latin-1", newline="").read().splitlines()


# --------------------------------------------------------------------- Python
def paralela_py(pts, d):
    """Paralela con esquinas en punta, sin tramos vueltos ni extremos
    demasiado cerca del eje, calculada aparte."""
    def unit(a, b):
        L = math.dist(a, b)
        return ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
    tramos = []
    for a, b in zip(pts, pts[1:]):
        u = unit(a, b)
        tramos.append(((a[0] - d * u[1], a[1] + d * u[0]), u, (b[0] - d * u[1], b[1] + d * u[0])))

    def eje(p):
        return min(dist_seg(p, a, b) for a, b in zip(pts, pts[1:]))
    while True:
        res = [tramos[0][0]]
        for (p, u, _), (q, v, _) in zip(tramos, tramos[1:]):
            den = u[0] * v[1] - u[1] * v[0]
            if abs(den) > 1e-12:
                t = ((q[0] - p[0]) * v[1] - (q[1] - p[1]) * v[0]) / den
                res.append((p[0] + t * u[0], p[1] + t * u[1]))
            else:
                res.append(q)
        res.append(tramos[-1][2])
        if len(tramos) < 2:
            return res
        vueltos = [j for j, (_, u, _) in enumerate(tramos)
                   if (res[j + 1][0] - res[j][0]) * u[0] + (res[j + 1][1] - res[j][1]) * u[1] <= 1e-9]
        if vueltos:
            tramos = [t for j, t in enumerate(tramos) if j not in vueltos]
        elif eje(res[0]) < abs(d) - 1e-6:
            del tramos[0]
        elif eje(res[-1]) < abs(d) - 1e-6:
            del tramos[-1]
        else:
            return res


def dist_seg(p, a, b):
    ax, ay = b[0] - a[0], b[1] - a[1]
    L2 = ax * ax + ay * ay
    t = max(0.0, min(1.0, ((p[0] - a[0]) * ax + (p[1] - a[1]) * ay) / L2)) if L2 else 0.0
    return math.dist(p, (a[0] + t * ax, a[1] + t * ay))


def dentro(p, poli):
    c = False
    n = len(poli)
    for i in range(n):
        a, b = poli[i], poli[(i + 1) % n]
        if (a[1] > p[1]) != (b[1] > p[1]):
            x = a[0] + (p[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
            if p[0] < x:
                c = not c
    return c


# --------------------------------------------------------------------- pruebas
def estructura(carpeta):
    """Como lo lee AutoCAD (minilisp perdona un ")" de más; AutoCAD no)."""
    import compat
    import lispestricto
    import lsp_ascii
    print("\n0. El archivo")
    texto = open(FUENTE, encoding="utf-8").read()
    p = lispestricto.estructura(texto)
    chk(not p, "paréntesis y formas especiales %s" % p)
    p = lispestricto.llamadas(texto)
    chk(not p, "número de argumentos y variables declaradas %s" % p)
    chk(compat.adaptar(texto)[1] == [] and compat.revisar(texto) == [], "nada que adaptar para ZWCAD o AutoCAD en inglés")
    nombres = set(re.findall(r"(?im)^\(defun c:(\w+)", texto))
    chk(nombres == {"LNWP", "LNWT", "RLNW", "ILNW", "ELNW", "IBRD", "EBRD"}, "comandos definidos: %s" % sorted(nombres))
    try:
        texto.encode("cp1252")
        ok = True
    except UnicodeEncodeError:
        ok = False
    chk(ok, "se puede guardar en Windows-1252")
    entrega = os.path.join(carpeta, "ascii.lsp")
    r = subprocess.run([sys.executable, os.path.join(AQUI, "lsp_ascii.py"), FUENTE, entrega], capture_output=True, text=True)
    chk(r.returncode == 0, "copia ASCII para entregar " + r.stderr[-200:])
    if r.returncode == 0:
        a = open(entrega, "rb").read().decode("ascii")
        chk(lsp_ascii.cadenas(a) == lsp_ascii.cadenas(texto) and not lispestricto.estructura(a),
            "la copia ASCII tiene las mismas cadenas y la misma estructura")


def funciones(carpeta):
    print("\n1. Funciones")
    cad = nuevo(carpeta)
    f = cad.llamar

    casos = [("PTS 1.5 2", ["PTS", "1.5", "2"]), ("  10\t20 ", ["10", "20"]), ("10,20", ["10", "20"]),
             ("10;20", ["10", "20"]), ("1,5 2,5", ["1,5", "2,5"]), ("", None), ("LNN Linea 7", ["LNN", "Linea", "7"])]
    for texto, esperado in casos:
        chk(py(f("hyp:partes", texto)) == esperado, "partes de %r: %r" % (texto, esperado))
    for texto, v in [("12,5", 12.5), (" 30 ", 30.0), ("-1.5e3", -1500.0), ("abc", None), ("", None)]:
        r = f("hyp:num", texto)
        chk((r is None and v is None) or (r is not None and v is not None and cerca(r, v)), "número de %r = %r" % (texto, v))
    for v, t in [(0.0, "0+000"), (20.0, "0+020"), (1250.0, "1+250"), (20.5, "0+020.5"), (999.9996, "1+000"),
                 (-15.0, "-0+015"), (12345.678, "12+345.678")]:
        chk(f("hyp:cadena", v) == t, "cadenamiento %r = %s (dio %s)" % (v, t, f("hyp:cadena", v)))

    # arcos: semicírculo de (0,0) a (2,0) con abombado 1 (contrario al reloj, por abajo)
    a = py(f("hyp:arco", [0.0, 0.0], [2.0, 0.0], 1.0))
    chk(len(a) == 36, "semicírculo en 36 tramos de 5 grados (dio %d)" % len(a))
    chk(all(cerca(math.dist(p, (1, 0)), 1.0, 1e-9) for p in a), "todos los puntos del semicírculo en el círculo")
    chk(all(p[1] <= 1e-9 for p in a), "el semicírculo va por debajo de la cuerda")
    a = py(f("hyp:arco", [0.0, 0.0], [10.0, 0.0], -0.2))
    chk(all(p[1] >= -1e-9 for p in a), "abombado negativo: por arriba de la cuerda")
    th = 4 * math.atan(0.2)
    r = 5.0 / math.sin(th / 2)
    centro = (5.0, -5.0 * math.cos(th / 2) / math.sin(th / 2))
    chk(all(cerca(math.dist(p, centro), r, 1e-6) for p in a), "arco abierto: radio correcto")
    chk(mismos_puntos([a[-1]], [(10.0, 0.0)]), "el arco termina en su punto final")

    # paralelas exactas
    eje = [[0.0, 0.0], [100.0, 0.0], [100.0, 100.0]]
    chk(mismos_puntos(py(f("hyp:paralela", eje[:2], 10.0)), [(0, 10), (100, 10)]), "paralela de una recta a la izquierda")
    chk(mismos_puntos(py(f("hyp:paralela", eje, 10.0)), [(0, 10), (90, 10), (90, 100)]), "paralela de una L por dentro")
    chk(mismos_puntos(py(f("hyp:paralela", eje, -10.0)), [(0, -10), (110, -10), (110, 100)]), "paralela de una L por fuera")
    # contra Python con ejes al azar (curvas suaves y zigzags)
    rnd = random.Random(7)
    malas = 0
    for k in range(60):
        n = rnd.randint(2, 9)
        x, y, ang = 1000.0 * rnd.random(), 1000.0 * rnd.random(), rnd.uniform(0, 2 * math.pi)
        pts = [[x, y]]
        for _ in range(n - 1):
            ang += rnd.uniform(-1.2, 1.2)
            L = rnd.uniform(5, 80)
            x, y = x + L * math.cos(ang), y + L * math.sin(ang)
            pts.append([x, y])
        d = rnd.choice([-1, 1]) * rnd.uniform(1, 40)
        lisp = py(f("hyp:paralela", pts, d))
        ref = paralela_py(pts, d)
        # Python sin limpiar: comparar quitando repetidos y vértices en línea
        limp = py(f("hyp:limpiar", [list(p) for p in ref]))
        if not mismos_puntos(lisp, limp, 1e-6):
            malas += 1
        if min(min(dist_seg(q, a, b) for a, b in zip(pts, pts[1:])) for q in lisp) < abs(d) - 1e-6:
            malas += 1
    chk(malas == 0, "60 paralelas al azar iguales al cálculo en Python y ningún vértice más cerca que la distancia (%d malas)" % malas)
    # el caso que OFFSET resuelve quitando un tramo: un diente angosto por dentro
    diente = [[0.0, 0.0], [50.0, 0.0], [51.0, 4.0], [52.0, 0.0], [100.0, 0.0]]
    p = py(f("hyp:paralela", diente, -10.0))
    chk(all(min(dist_seg(q, a, b) for a, b in zip(diente, diente[1:])) >= 10.0 - 1e-6 for q in p),
        "paralela de un diente por dentro: ningún vértice más cerca que la distancia (sin lazos)")

    # extender
    chk(mismos_puntos(py(f("hyp:extender", [[0.0, 0.0], [10.0, 0.0], [10.0, 10.0]], 5.0)),
                      [(-5, 0), (10, 0), (10, 15)]), "extender los dos extremos")

    # lista de paralelas
    cfg = py(f("hyp:cfg-p"))
    chk(dict(x for x in cfg if len(x) == 2)["sep"] == 20.0, "ajustes iniciales: separación 20")

    def lista(**cambios):
        c = f("hyp:cfg-p")
        for k, v in cambios.items():
            c = f("hyp:pon", c, k, v)
        return [(n, d) for n, d in (py(f("hyp:lista-p", c)) or [])]
    chk(lista(cant=2) == [("L001", 40.0), ("L002", 20.0), ("L003", 0.0), ("L004", -20.0), ("L005", -40.0)],
        "Ambos, 2 por lado y eje: L001 (izquierda) a L005 (derecha)")
    chk(lista(cant=2, eje="No", lado="Derecho", pref="R-", inicio=10) == [("R-010", -20.0), ("R-011", -40.0)],
        "Derecho sin eje, prefijo R- desde el 10")
    chk(lista(cant=0, eje="No") == [], "sin líneas")
    chk(len(lista(cant=600)) == 1201 and lista(cant=600)[0][0] == "L0001", "1201 líneas: los números con 4 cifras")

    # transversales
    def trans(eje, **cambios):
        c = f("hyp:cfg-t")
        for k, v in cambios.items():
            c = f("hyp:pon", c, k, v)
        return py(f("hyp:calcular-t", eje, c))
    t = trans(eje)
    chk([n for n, _ in t] == ["0+%03d" % (20 * k) for k in range(11)], "transversales cada 20 de 0+000 a 0+200")
    chk(mismos_puntos(t[0][1], [(0, 50), (0, -50)]), "la primera: 50 a la izquierda y 50 a la derecha")
    s = math.sqrt(0.5)
    chk(mismos_puntos(t[5][1], [(100 - 50 * s, 50 * s), (100 + 50 * s, -50 * s)]),
        "en el vértice (0+100) va por la bisectriz")
    chk(mismos_puntos(t[10][1], [(50, 100), (150, 100)]), "la última, perpendicular al último tramo")
    t = trans(eje, cad0=1010.0)
    nombres = [n for n, _ in t]
    chk(nombres[0] == "1+010" and nombres[1] == "1+020" and nombres[-2] == "1+200" and nombres[-1] == "1+210"
        and len(nombres) == 12, "cadenamiento inicial 1+010: extremos más las cerradas a 20 (%s)" % nombres)
    chk(mismos_puntos(t[1][1], [(10, 50), (10, -50)]), "1+020 cae a 10 del inicio")
    t = trans(eje, cad0=1010.0, extremos="No", alt="Si", izq=30.0, der=0.0, pref="T")
    chk(t[0][0] == "T1+020" and len(t) == 10, "sin extremos y con prefijo T")
    chk(mismos_puntos(t[0][1], [(10, 30), (10, 0)]) and mismos_puntos(t[1][1], [(30, 0), (30, 30)]),
        "sentido alternado y solo a la izquierda")

    # punto dentro
    formas = {
        "cuadrado": [(0, 0), (10, 0), (10, 10), (0, 10)],
        "U": [(0, 0), (30, 0), (30, 30), (20, 30), (20, 10), (10, 10), (10, 30), (0, 30)],
        "C angosta": [(0, 0), (100, 0), (100, 1), (1, 1), (1, 99), (100, 99), (100, 100), (0, 100)],
    }
    for k in range(20):
        n = rnd.randint(5, 14)
        cx, cy0 = rnd.uniform(-1e5, 1e5), rnd.uniform(-1e5, 1e5)
        formas["estrella %d" % k] = [(cx + (r if i % 2 else r / 3) * math.cos(2 * math.pi * i / (2 * n)),
                                      cy0 + (r if i % 2 else r / 3) * math.sin(2 * math.pi * i / (2 * n)))
                                     for i in range(2 * n) for r in [rnd.uniform(50, 500)]]
    malas = [k for k, v in formas.items()
             if not (lambda p: p is not None and dentro(p, v))(py(f("hyp:adentro", [list(q) for q in v])))]
    chk(not malas, "punto de adentro dentro del polígono en %d formas (%s)" % (len(formas), malas))
    chk(cerca(f("hyp:area", [[0, 0], [10, 0], [10, 10], [0, 10]]), 100.0), "área de un cuadrado")

    # .LNW
    texto = ["LNS 2", "LIN 2", "PTS 1000.5 2000.25", "PTS 1100 2000", "LNN Linea uno", "EOL",
             "LIN 3", "PTS 1,5 2,5", "pts 3 4", "PTS 5 6", "LNN  L-2 ", "EOL"]
    r = py(f("hyp:leer-lnw", texto))
    chk(r[0] == [["Linea uno", [[1000.5, 2000.25], [1100.0, 2000.0]]], ["L-2", [[1.5, 2.5], [3.0, 4.0], [5.0, 6.0]]]]
        and r[1] is None, "LNW: dos líneas, nombres con espacios, decimales con coma, minúsculas")
    r = py(f("hyp:leer-lnw", ["LNS 3", "LIN 1", "PTS 1 1", "LNN sola", "EOL", "LIN 2", "PTS 0 0", "PTS x y",
                              "PTS 1 1", "EOL", "LIN 2", "PTS 5 5", "PTS 6 6", "LNN ultima"]))
    chk([l[0] for l in r[0]] == ["2", "ultima"], "LNW: sin nombre usa el número; la de 1 punto no se dibuja")
    chk(len(r[1]) == 3 and any("menos de 2" in a for a in r[1]) and any("EOL" in a for a in r[1])
        and any("PTS" in a for a in r[1]), "LNW: avisos de 1 punto, PTS malo y sin EOL (%s)" % r[1])
    r = py(f("hyp:leer-lnw", ["LNS 5", "LIN 2", "PTS 0 0", "PTS 1 1", "LNN a", "EOL"]))
    chk(r[1] and "LNS 5" in r[1][0], "LNW: aviso si LNS no coincide")
    chk(py(f("hyp:texto-lnw", [["A 1", [[1.0, 2.0], [3.5, 4.25]]]])) ==
        ["LNS 1", "LIN 2", "PTS 1.00 2.00", "PTS 3.50 4.25", "LNN A 1", "EOL"], "LNW escrito con 2 decimales, como HYPACK")

    # .BRD
    brd = ["0 0", "100 0", "100 100", "0 100", "0 0", "50 50"]
    r = py(f("hyp:leer-brd", brd))
    chk(r[0] == [[[0.0, 0.0], [100.0, 0.0], [100.0, 100.0], [0.0, 100.0]]] and r[1] == [50.0, 50.0] and r[2] is None,
        "BRD: un polígono y el punto de adentro")
    r = py(f("hyp:leer-brd", ["Borde de prueba", "0,0", "10,0", "10,10", "0,0"]))
    chk(len(r[0]) == 1 and len(r[0][0]) == 3 and r[1] is None and len(r[2]) == 2, "BRD: comas, encabezado, sin punto de referencia (2 avisos)")
    r = py(f("hyp:leer-brd", ["0 0", "10 0", "10 10", "0 0", "20 20", "30 20", "30 30", "20 20", "5 2"]))
    chk(len(r[0]) == 2 and r[1] == [5.0, 2.0] and r[2] is None, "BRD: dos polígonos")
    r = py(f("hyp:leer-brd", ["0 0", "10 0", "10 10", "0 10"]))
    chk(len(r[0]) == 1 and len(r[0][0]) == 4 and any("cerró" in a for a in r[2]), "BRD: sin cerrar, se cierra con aviso")
    r = py(f("hyp:leer-brd", ["0 0", "10 0", "10 10", "0 0", "50 50"]))
    chk(r[1] == [50.0, 50.0] and r[2] is None, "BRD: punto de referencia fuera (Outside) sin aviso")
    r = py(f("hyp:leer-brd", ["0 0", "10 0", "10 10", "0 0"]))
    chk(any("Inside" in a for a in r[2]), "BRD: sin punto de referencia se avisa que se toma como Inside")
    for k, v in formas.items():
        q = py(f("hyp:afuera", [list(x) for x in v]))
        if dentro(q, v):
            chk(False, "punto de afuera fuera de %s" % k)
    r = py(f("hyp:leer-brd", ["hola", "1 2"]))
    chk(r[0] is None, "BRD: sin polígono")


def largo_dentro_py(pts, poli, fuera=False):
    """Largo de la línea pts que queda dentro (o fuera) del polígono, calculado aparte."""
    total = 0.0
    n = len(poli)
    for a, b in zip(pts, pts[1:]):
        ts = [0.0, 1.0]
        ex, ey = b[0] - a[0], b[1] - a[1]
        for i in range(n):
            c, d = poli[i], poli[(i + 1) % n]
            fx, fy = d[0] - c[0], d[1] - c[1]
            den = ex * fy - ey * fx
            if abs(den) < 1e-12:
                continue
            t = ((c[0] - a[0]) * fy - (c[1] - a[1]) * fx) / den
            u = ((c[0] - a[0]) * ey - (c[1] - a[1]) * ex) / den
            if 0 <= t <= 1 and 0 <= u <= 1:
                ts.append(t)
        ts.sort()
        for t0, t1 in zip(ts, ts[1:]):
            m = (a[0] + ex * (t0 + t1) / 2, a[1] + ey * (t0 + t1) / 2)
            borde = min(dist_seg(m, poli[i], poli[(i + 1) % n]) for i in range(n)) < 1e-6
            if borde or dentro(m, poli) != fuera:
                total += (t1 - t0) * math.hypot(ex, ey)
    return total


def largo(pts):
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))


def recorte(carpeta):
    print("\n4. Recortar líneas a un polígono")
    cad = nuevo(carpeta)
    f = cad.llamar
    cuadro = [[0.0, 0.0], [100.0, 0.0], [100.0, 100.0], [0.0, 100.0]]
    chk(py(f("hyp:recortar", [[-50.0, 50.0], [150.0, 50.0]], cuadro, None)) == [[[0.0, 50.0], [100.0, 50.0]]],
        "una recta que cruza un cuadrado: queda la parte de adentro")
    r = py(f("hyp:recortar", [[-50.0, 50.0], [150.0, 50.0]], cuadro, T))
    chk(r == [[[-50.0, 50.0], [0.0, 50.0]], [[100.0, 50.0], [150.0, 50.0]]], "Fuera: quedan las dos partes de afuera")
    chk(f("hyp:recortar", [[-50.0, 150.0], [150.0, 150.0]], cuadro, None) is None, "una recta que no toca: nada")
    chk(py(f("hyp:recortar", [[10.0, 10.0], [20.0, 20.0]], cuadro, None)) == [[[10.0, 10.0], [20.0, 20.0]]],
        "una recta toda adentro: igual")
    u = [[0.0, 0.0], [30.0, 0.0], [30.0, 30.0], [20.0, 30.0], [20.0, 10.0], [10.0, 10.0], [10.0, 30.0], [0.0, 30.0]]
    r = py(f("hyp:recortar", [[-5.0, 20.0], [35.0, 20.0]], u, None))
    chk(r == [[[0.0, 20.0], [10.0, 20.0]], [[20.0, 20.0], [30.0, 20.0]]], "una U: dos partes")
    r = py(f("hyp:recortar", [[-10.0, 50.0], [50.0, 50.0], [50.0, -10.0]], cuadro, None))
    chk(r == [[[0.0, 50.0], [50.0, 50.0], [50.0, 0.0]]], "una polilínea con vértice adentro")
    r = py(f("hyp:recortar", [[-10.0, 30.0], [100.0, 30.0], [200.0, 30.0]], cuadro, None))
    chk(r == [[[0.0, 30.0], [100.0, 30.0]]], "un vértice de la línea justo en el lado del polígono")
    # al azar contra el cálculo en Python
    rnd = random.Random(11)
    malas = 0
    for k in range(80):
        n = rnd.randint(5, 16)
        cx, cy = rnd.uniform(-1e4, 1e4), rnd.uniform(-1e4, 1e4)
        poli = [[cx + rr * math.cos(2 * math.pi * i / n), cy + rr * math.sin(2 * math.pi * i / n)]
                for i in range(n) for rr in [rnd.uniform(30, 120)]]
        pts = [[cx + rnd.uniform(-150, 150), cy + rnd.uniform(-150, 150)] for _ in range(rnd.randint(2, 5))]
        fuera = rnd.random() < 0.3
        piezas = py(f("hyp:recortar", pts, poli, T if fuera else None)) or []
        bien = abs(sum(largo(q) for q in piezas) - largo_dentro_py(pts, poli, fuera)) < 1e-6
        for q in piezas:
            for a, b in zip(q, q[1:]):
                if dentro(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), poli) == fuera:
                    bien = False
        malas += 0 if bien else 1
    chk(malas == 0, "80 recortes al azar: el largo que queda es el de Python y todo queda del lado pedido (%d malos)" % malas)
    # bordes escalonados cada 0.5 m (como los que exporta HYPACK) con líneas
    # que pasan justo por vértices o van encima de un lado
    malas = 0
    for k in range(60):
        n = rnd.randint(8, 30)
        poli, x, y = [], 0.0, 0.0
        cx, cy = rnd.choice([0.0, 572000.0]), rnd.choice([0.0, 2111000.0])
        for i in range(n):
            ang = 2 * math.pi * i / n
            rr = rnd.choice([10, 12, 15, 20])
            poli.append([cx + round(2 * rr * math.cos(ang)) / 2, cy + round(2 * rr * math.sin(ang)) / 2])
        poli = [q for i, q in enumerate(poli) if q != poli[i - 1]]
        if len(poli) < 3 or abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poli, poli[1:] + poli[:1]))) < 1:
            continue
        if rnd.random() < 0.5:
            v = rnd.choice(poli)
            pts = [[v[0], cy - 30.0], [v[0], cy + 30.0]] if rnd.random() < 0.5 else [[cx - 30.0, v[1]], [cx + 30.0, v[1]]]
        else:
            pts = [[cx + rnd.choice([-30, 30]) * 1.0, cy + rnd.randint(-40, 40) / 2], [cx + rnd.randint(-40, 40) / 2, cy + rnd.choice([-30, 30]) * 1.0]]
        fuera = rnd.random() < 0.3
        piezas = py(f("hyp:recortar", pts, poli, T if fuera else None)) or []
        if abs(sum(largo(q) for q in piezas) - largo_dentro_py(pts, poli, fuera)) > 1e-6:
            malas += 1
    chk(malas == 0, "60 bordes escalonados con líneas por vértices y lados: igual que Python (%d malos)" % malas)

    # nombres de las partes
    r = py(f("hyp:aplicar-recorte", [["0+020", [[-5.0, 20.0], [35.0, 20.0]]], ["0+040", [[-5.0, 50.0], [35.0, 50.0]]],
                                     ["0+060", [[-5.0, 5.0], [35.0, 5.0]]]], [u, None]))
    chk([l[0] for l in r[0]] == ["0+020", "0+020-2", "0+060"] and r[1] == 1 and r[2] == 1,
        "partes de más: 0+020-2; la que queda fuera no está (%s)" % [l[0] for l in r[0]])

    # LNWT con Recortar
    eje = cad.lwpoly([(0, 50), (100, 50)])
    pol = cad.lwpoly([(0, 0), (100, 0), (100, 100), (60, 100), (60, 30), (40, 30), (40, 100), (0, 100)], cerrada=True)
    cad.responder([eje, [0.0, 50.0, 0.0]], "Intervalo", 10.0, "Largo", 80.0, 80.0, "Extremos", "No",
                  "Recortar", [pol, [0.0, 0.0, 0.0]], None, "No", None, "Si", "No")
    cad.comando("LNWT")
    t = cad.vivas("LWPOLYLINE", "HYP_TRANSVERSALES")
    nombres = [CAD.nombre(x) for x in t]
    chk(len(t) == 11 and nombres[5] == "0+050" and mismos_puntos(CAD.pts(t[10]), [(100, 100), (100, 0)]) and mismos_puntos(CAD.pts(t[5]), [(50, 30), (50, 0)])
        and mismos_puntos(CAD.pts(t[0]), [(0, 100), (0, 0)]),
        "LNWT Recortar: dentro del polígono (hueco de 40 a 60: 0+050 sólo abajo; las que van sobre el borde, 0+000 y 0+100, se quedan)")
    chk(any("Recortar=dentro de un polígono de 8 vértices" in s for s in cad.salida), "LNWT: el menú dice el recorte")

    # RLNW sobre líneas importadas con rótulo
    cad2 = nuevo(carpeta)
    lnw = os.path.join(carpeta, "r.lnw")
    open(lnw, "w").write("LNS 3\nLIN 2\nPTS -50 20\nPTS 150 20\nLNN A\nEOL\nLIN 2\nPTS -50 500\nPTS 150 500\nLNN B\nEOL\n"
                         "LIN 2\nPTS 50 -50\nPTS 50 150\nLNN C\nEOL\n")
    cad2.responder(lnw, "Si", 2.0)
    cad2.comando("ILNW")
    isla = cad2.lwpoly([(40, 0), (60, 0), (60, 40), (40, 40)], cerrada=True, capa="BORDE_ISLAS")
    marco = cad2.lwpoly([(0, 0), (100, 0), (100, 100), (0, 100)], cerrada=True)
    cad2.selecciones.append(lambda e: True)
    cad2.responder([marco, [0.0, 0.0, 0.0]], None, "No")
    cad2.comando("RLNW")
    l = cad2.vivas("LWPOLYLINE", "HYP_LINEAS")
    chk(sorted(CAD.nombre(x) for x in l) == ["A", "C"] and mismos_puntos(CAD.pts([x for x in l if CAD.nombre(x) == "A"][0]),
                                                                       [(0, 20), (100, 20)]),
        "RLNW Dentro: A y C recortadas al marco, B (fuera) borrada; los bordes seleccionados no se tocan")
    txt = cad2.vivas("TEXT", "HYP_NOMBRES")
    chk(sorted(campo(x[1], 1) for x in txt) == ["A", "C"]
        and any(campo(x[1], 1) == "A" and cerca(campo(x[1], 11)[1], 20.0) and cerca(campo(x[1], 11)[0], -1.0) for x in txt),
        "RLNW: los rótulos van al nuevo inicio, el de B se borra")
    chk(len(cad2.vivas("LWPOLYLINE", "0")) == 1 and len(cad2.vivas("LWPOLYLINE", "BORDE_ISLAS")) == 1, "RLNW: los polígonos siguen igual")
    chk(any("2 líneas recortadas" in s for s in cad2.salida) and any("1 línea quedó" in s for s in cad2.salida), "RLNW: lo dice")
    cad2.selecciones.append(lambda e: str(campo(e[1], 8)) == "HYP_LINEAS")
    cad2.responder([isla, [0.0, 0.0, 0.0]], None)
    cad2.comando("RLNW")
    l = cad2.vivas("LWPOLYLINE", "HYP_LINEAS")
    chk(sorted(CAD.nombre(x) for x in l) == ["A", "A-2", "C"]
        and mismos_puntos(CAD.pts([x for x in l if CAD.nombre(x) == "C"][0]), [(50, 40), (50, 100)]),
        "RLNW con la isla (propone Fuera): A se parte en A y A-2; C queda arriba de la isla")
    chk(any("<Fuera>" in q for q in cad2.preguntas_todas[-1:]), "RLNW: con una isla de BNP propone Fuera")
    salida = os.path.join(carpeta, "rr.lnw")
    cad2.selecciones.append(lambda e: str(campo(e[1], 8)) == "HYP_LINEAS")
    cad2.responder(salida)
    cad2.comando("ELNW")
    chk([x[4:] for x in renglones(salida) if x.startswith("LNN")] == ["A", "A-2", "C"], "ELNW después de recortar: A, A-2, C")
    chk(cad2.marcas.count("inicio") == cad2.marcas.count("fin"), "deshacer: cada inicio con su fin")

    # Ajustar al borde: alargar las que no llegan y cortar las que se pasan
    print("\n5. Ajustar al borde (alargar y recortar)")
    rec = [cuadro, None, T]
    chk(py(f("hyp:recortar-con", [[20.0, 50.0], [80.0, 50.0]], rec)) == [[[0.0, 50.0], [100.0, 50.0]]],
        "una línea corta adentro se alarga hasta los dos lados")
    chk(py(f("hyp:recortar-con", [[-50.0, 50.0], [80.0, 50.0]], rec)) == [[[0.0, 50.0], [100.0, 50.0]]],
        "una que se pasa por un lado y no llega al otro: se corta y se alarga")
    chk(py(f("hyp:recortar-con", [[-50.0, 50.0], [150.0, 50.0]], rec)) == [[[0.0, 50.0], [100.0, 50.0]]],
        "una que se pasa por los dos: sólo se corta")
    chk(f("hyp:recortar-con", [[120.0, 50.0], [130.0, 50.0]], rec) is None, "una que queda toda afuera: se quita (aunque su prolongación cruce)")
    r = py(f("hyp:recortar-con", [[22.0, 20.0], [28.0, 20.0]], [u, None, T]))
    chk(r == [[[20.0, 20.0], [30.0, 20.0]]], "en la U: se alarga sólo hasta el brazo donde está, no al otro")
    r = py(f("hyp:recortar-con", [[5.0, 20.0], [25.0, 20.0]], [u, None, T]))
    chk(r == [[[0.0, 20.0], [10.0, 20.0]], [[20.0, 20.0], [30.0, 20.0]]], "en la U, una que cruza el hueco: dos partes alargadas")
    r = py(f("hyp:recortar-con", [[10.0, 50.0], [50.0, 50.0], [50.0, 90.0]], rec))
    chk(r == [[[0.0, 50.0], [50.0, 50.0], [50.0, 100.0]]], "una polilínea se alarga en la dirección de su primer y último tramo")
    chk(py(f("hyp:recortar-con", [[20.0, 50.0], [80.0, 50.0]], [cuadro, None, None])) == [[[20.0, 50.0], [80.0, 50.0]]],
        "sin ajustar no se alarga")
    chk(py(f("hyp:recortar-con", [[20.0, 50.0], [80.0, 50.0]], [cuadro, T, T])) is None,
        "Fuera no alarga (quedaría infinita): sólo recorta")
    # al azar: lo que queda está dentro, toca el borde en sus extremos, y contiene lo de adentro de la original
    malas = 0
    for k in range(60):
        n = rnd.randint(5, 14)
        cx, cy = rnd.uniform(-1e4, 1e4), rnd.uniform(-1e4, 1e4)
        poli = [[cx + rr * math.cos(2 * math.pi * i / n), cy + rr * math.sin(2 * math.pi * i / n)]
                for i in range(n) for rr in [rnd.uniform(30, 120)]]
        a = [cx + rnd.uniform(-60, 60), cy + rnd.uniform(-60, 60)]
        ang = rnd.uniform(0, 2 * math.pi)
        b = [a[0] + 40 * math.cos(ang), a[1] + 40 * math.sin(ang)]
        piezas = py(f("hyp:recortar-con", [a, b], [poli, None, T])) or []
        borde = lambda q: min(dist_seg(q, poli[i], poli[(i + 1) % n]) for i in range(n)) < 1e-6  # noqa: E731
        bien = all(borde(q[0]) and borde(q[-1]) for q in piezas)
        bien = bien and sum(largo(q) for q in piezas) >= largo_dentro_py([a, b], poli) - 1e-6
        for q in piezas:
            for x, y in zip(q, q[1:]):
                bien = bien and (dentro(((x[0] + y[0]) / 2, (x[1] + y[1]) / 2), poli) or borde(((x[0] + y[0]) / 2, (x[1] + y[1]) / 2)))
        malas += 0 if bien else 1
    chk(malas == 0, "60 al azar: cada parte va de borde a borde, adentro, y cubre lo que había adentro (%d malas)" % malas)

    # LNWT con ajustar: transversales cortas llegan al borde de un polígono irregular
    cad3 = nuevo(carpeta)
    eje = cad3.lwpoly([(0, 50), (100, 50)])
    pol = cad3.lwpoly([(-10, 0), (110, 10), (110, 90), (-10, 120)], cerrada=True)
    cad3.responder([eje, [0.0, 50.0, 0.0]], "Intervalo", 50.0, "Largo", 5.0, 5.0, "Extremos", "No",
                   "Recortar", [pol, [0.0, 0.0, 0.0]], None, "Si", None, "Si", "No")
    cad3.comando("LNWT")
    t = cad3.vivas("LWPOLYLINE", "HYP_TRANSVERSALES")
    chk(len(t) == 3 and all(any(cerca(min(dist_seg(q, a, b) for a, b in zip(PP, PP[1:] + PP[:1])), 0.0) for q in [CAD.pts(x)[0]])
                            and cerca(min(dist_seg(CAD.pts(x)[1], a, b) for a, b in zip(PP, PP[1:] + PP[:1])), 0.0) for x in t
                            for PP in [[(-10, 0), (110, 10), (110, 90), (-10, 120)]]),
        "LNWT ajustar: transversales de 5 m se alargan hasta el borde (los dos extremos en el borde)")
    chk(any("ajustar al borde" in x for x in cad3.salida) and cad3.env.get("MEMO_HYP_AJUSTAR") == "Si",
        "el menú dice ajustar al borde y se recuerda")

    def rotulo_en_inicio(c, capa):
        """Cada línea con su rótulo junto a su inicio (medio texto antes), y ningún rótulo suelto."""
        lineas = c.vivas("LWPOLYLINE", capa)
        textos = c.vivas("TEXT", "HYP_NOMBRES")
        if len(textos) != len(lineas):
            return False
        for x in lineas:
            q = CAD.pts(x)[0]
            t = [y for y in textos if campo(y[1], 1) == CAD.nombre(x)]
            if len(t) != 1 or math.dist((campo(t[0][1], 11)[0], campo(t[0][1], 11)[1]), q) > campo(t[0][1], 40):
                return False
        return True
    chk(rotulo_en_inicio(cad3, "HYP_TRANSVERSALES"), "LNWT ajustar: cada rótulo de cadenamiento en el nuevo inicio de su línea")

    # RLNW con ajustar: líneas importadas con rótulo; unas se alargan, otras se cortan
    cad4 = nuevo(carpeta)
    lnw = os.path.join(carpeta, "aj.lnw")
    open(lnw, "w").write("LNS 3\nLIN 2\nPTS 30 20\nPTS 70 20\nLNN 0+020\nEOL\n"
                         "LIN 2\nPTS -40 50\nPTS 60 50\nLNN 0+050\nEOL\nLIN 2\nPTS 50 60\nPTS 50 300\nLNN 0+080\nEOL\n")
    cad4.responder(lnw, "Si", 2.0)
    cad4.comando("ILNW")
    marco = cad4.lwpoly([(0, 0), (100, 0), (100, 100), (0, 100)], cerrada=True)
    cad4.selecciones.append(lambda e: str(campo(e[1], 8)) == "HYP_LINEAS")
    cad4.responder([marco, [0.0, 0.0, 0.0]], None, "Si")
    cad4.comando("RLNW")
    l = {CAD.nombre(x): CAD.pts(x) for x in cad4.vivas("LWPOLYLINE", "HYP_LINEAS")}
    chk(mismos_puntos(l.get("0+020"), [(0, 20), (100, 20)]) and mismos_puntos(l.get("0+050"), [(0, 50), (100, 50)])
        and mismos_puntos(l.get("0+080"), [(50, 0), (50, 100)]),
        "RLNW ajustar: 0+020 se alarga a los dos lados, 0+050 se corta y se alarga, 0+080 se alarga hacia atrás y se corta")
    chk(rotulo_en_inicio(cad4, "HYP_LINEAS"), "RLNW ajustar: los rótulos se mueven al nuevo inicio de cada línea")


def costo(carpeta):
    """En AutoLISP (nth l i), (last l) y (length l) recorren la lista: con un
    borde de 8000 vértices, usarlos dentro de un ciclo tardaría minutos en
    AutoCAD aunque aquí (listas de Python) sea instantáneo. Se cuenta cuántos
    elementos recorrerían."""
    print("\n3. Bordes grandes (como los de HYPACK, de miles de vértices)")
    cad = nuevo(carpeta)
    B = cad.L.builtins
    cuenta = [0]

    def medir(nombre, costo_de):
        f = B[Sym(nombre)]

        def g(*a):
            cuenta[0] += costo_de(*a)
            return f(*a)
        B[Sym(nombre)] = g
    largo = lambda l: len(l) if isinstance(l, list) else 0  # noqa: E731
    medir("NTH", lambda i, l: int(i) + 1)
    medir("LAST", lambda l: largo(l))
    medir("LENGTH", lambda l: largo(l))
    medir("APPEND", lambda *ls: sum(largo(l) for l in ls[:-1]) + 1)
    medir("REVERSE", lambda l: largo(l))
    n = 8000
    poli = [(572500.0 + 300 * math.cos(2 * math.pi * k / n) * (1 + 0.2 * math.sin(7 * 2 * math.pi * k / n)),
             2111500.0 + 200 * math.sin(2 * math.pi * k / n)) for k in range(n)]
    renglones = ["%.2f %.2f" % p for p in poli] + ["%.2f %.2f" % poli[0], "%.2f %.2f" % (poli[0][0] + 1.0, poli[0][1])]
    poli = [tuple(float(v) for v in r.split()) for r in renglones[:n]]
    for nombre, hacer in [
            ("leer el .BRD", lambda: cad.llamar("hyp:leer-brd", renglones)),
            ("área", lambda: cad.llamar("hyp:area", [list(p) for p in poli])),
            ("punto dentro", lambda: cad.llamar("hyp:dentro-p", [poli[0][0] - 1.0, poli[0][1]], [list(p) for p in poli])),
            ("punto de adentro", lambda: cad.llamar("hyp:adentro", [list(p) for p in poli])),
            ("vértices de la polilínea", lambda: cad.llamar("hyp:vertices", cad.lwpoly(poli, cerrada=True))),
            ("paralela", lambda: cad.llamar("hyp:paralela", [list(p) for p in poli[:2000]], 5.0))]:
        cuenta[0] = 0
        r = hacer()
        chk(cuenta[0] < 60 * n, "%s: recorre %d elementos (menos de %d)" % (nombre, cuenta[0], 60 * n))
        if nombre == "leer el .BRD":
            r = py(r)
            chk(len(r[0]) == 1 and len(r[0][0]) == n and r[2] is None and not dentro(r[1], poli),
                "8000 vértices: un polígono y el punto de referencia 1 m afuera = Outside (como BORDE_ISLA)")


def comandos(carpeta):
    print("\n2. Comandos")
    cad = nuevo(carpeta)
    # eje: recta, arco de 90 grados (abombado tan(22.5)) y recta
    b = math.tan(math.radians(22.5))
    eje = cad.lwpoly([(0, 0), (100, 0), (200, 100), (200, 200)], bulges={1: b})
    n0 = len(cad.ents)
    lnw = os.path.join(carpeta, "paralelas.lnw")
    cad.responder([eje, [10.0, 0.0, 0.0]],
                  "Separacion", 25.0, "Cantidad", 2, "Nombres", "P", 1, "Texto", 3.0,
                  None,                 # dibujar
                  "Cambiar",            # volver a las opciones
                  "eXtender", 10.0, None,
                  "Si", "Si", lnw)
    ok = cad.comando("LNWP")
    lineas = cad.vivas("LWPOLYLINE", "HYP_LINEAS")
    textos = cad.vivas("TEXT", "HYP_NOMBRES")
    chk(ok and len(lineas) == 5 and len(textos) == 5, "LNWP: 5 líneas y 5 nombres (Cambiar borró las primeras)")
    chk([CAD.nombre(l) for l in lineas] == ["P001", "P002", "P003", "P004", "P005"], "LNWP: nombres P001 a P005")
    eje_pts = py(cad.llamar("hyp:vertices", eje))[0]
    medio = CAD.pts(lineas[2])
    chk(len(medio) == len(eje_pts) and cerca(medio[0][0], -10) and cerca(medio[-1][1], 210),
        "LNWP: la del eje sigue el arco y se alarga 10 en cada extremo")
    izq = CAD.pts(lineas[0])
    dmin = min(min(dist_seg(q, a, c) for a, c in zip(eje_pts, eje_pts[1:])) for q in izq[1:-1])
    chk(cerca(dmin, 50.0, 1e-6) and cerca(izq[0][1], 50.0), "LNWP: la primera a 50 a la izquierda (2 x 25)")
    chk(cad.marcas == ["inicio", "fin"], "LNWP: un solo deshacer")
    chk(cad.L.glob[Sym("*SYSVAR-DIMZIN*")] == 8, "LNWP: DIMZIN como estaba")
    chk(cad.env.get("MEMO_HYP_SEP") == "25" and cad.env.get("MEMO_HYP_PREF") == "P", "LNWP: recuerda los ajustes")
    chk(cad.archivos and cad.archivos[-1][2] == "lnw" and cad.archivos[-1][3] == 1, "LNWP: pide dónde guardar el .LNW")
    r = renglones(lnw)
    chk(r[0] == "LNS 5" and r[1] == "LIN %d" % len(medio) and r.count("EOL") == 5 and "LNN P003" in r,
        "LNWP: archivo .LNW con 5 líneas")

    # ILNW del mismo archivo
    antes = len(cad.vivas("LWPOLYLINE", "HYP_LINEAS"))
    cad.responder(lnw, "No")
    cad.comando("ILNW")
    nuevas = cad.vivas("LWPOLYLINE", "HYP_LINEAS")[antes:]
    chk(len(nuevas) == 5 and all(mismos_puntos(CAD.pts(a), CAD.pts(b), 0.0051) for a, b in zip(nuevas, lineas)),
        "ILNW: lee el archivo y quedan iguales (al centímetro, 2 decimales)")
    chk(len(cad.vivas("TEXT")) == 5, "ILNW sin rótulos")

    # ELNW: selección revuelta, conserva el orden; una línea sin nombre al final
    suelta = cad.linea_de((0, -100), (50, -100))
    orden = [lineas[3], lineas[0], cad.ents[suelta.i], lineas[4], lineas[1], lineas[2]]
    ids = [x[0].i for x in orden]
    cad.selecciones.append(lambda e: e[0].i in ids)
    salida = os.path.join(carpeta, "exportadas.lnw")
    cad.responder(salida)
    cad.comando("ELNW")
    r = renglones(salida)
    nombres = [s[4:] for s in r if s.startswith("LNN ")]
    chk(nombres == ["P001", "P002", "P003", "P004", "P005", "L001"], "ELNW: en el orden de creación; la suelta es L001 (%s)" % nombres)
    chk(r[0] == "LNS 6", "ELNW: LNS 6")

    # Quitar y Esc no dejan nada
    n = len(cad.vivas())
    cad.responder([eje, [10.0, 0.0, 0.0]], None, "Quitar")
    cad.comando("LNWP")
    chk(len(cad.vivas()) == n, "LNWP Quitar: no queda nada")
    cad.responder([eje, [10.0, 0.0, 0.0]], None, "ESC")
    ok = cad.comando("LNWP")
    chk(not ok and len(cad.vivas()) == n, "LNWP Esc después de dibujar: se borran")
    chk(cad.L.glob[Sym("*SYSVAR-DIMZIN*")] == 8, "Esc: DIMZIN como estaba")
    m = len(cad.vivas("LWPOLYLINE", "HYP_LINEAS"))
    cad.responder([cad.circulo((0, 0), 5), [5.0, 0.0, 0.0]], [eje, [1.0, 0.0, 0.0]], "Lado", "Izquierdo",
                  "Eje", "No", "Cantidad", 1, None, "Si", "No")
    cad.comando("LNWP")
    chk(any("polilínea" in p for p in cad.salida), "LNWP: un círculo no sirve de eje")
    nueva = cad.vivas("LWPOLYLINE", "HYP_LINEAS")[m:]
    chk(len(nueva) == 1 and cerca(CAD.pts(nueva[0])[0][1], 25.0), "LNWP: luego con la polilínea, una sola línea a la izquierda (a 25, la separación recordada)")

    # LNWT
    cad2 = nuevo(carpeta)
    eje = cad2.polyline([(0, 0), (100, 0), (100, 100)])           # POLYLINE 2D de las de antes
    trans = os.path.join(carpeta, "trans.lnw")
    cad2.responder([eje, [5.0, 0.0, 0.0]], "Cadenamiento", 1010.0, "Largo", 30.0, 20.0, "Alternar", "Si",
                   None, "Si", "Si", trans)
    cad2.comando("LNWT")
    t = cad2.vivas("LWPOLYLINE", "HYP_TRANSVERSALES")
    chk(len(t) == 12 and CAD.nombre(t[0]) == "1+010" and CAD.nombre(t[-1]) == "1+210", "LNWT: 12 transversales de 1+010 a 1+210")
    chk(mismos_puntos(CAD.pts(t[1]), [(10, -20), (10, 30)]), "LNWT: la 2a al revés (alternado), 30 izq y 20 der")
    r = renglones(trans)
    chk(r[0] == "LNS 12" and r[1] == "LIN 2" and r[2] == "PTS 0.00 30.00" and r[4] == "LNN 1+010",
        "LNWT: archivo .LNW")
    chk(cad2.env.get("MEMO_HYP_CAD0") == "1010", "LNWT: recuerda el cadenamiento")

    # IBRD / EBRD
    cad3 = nuevo(carpeta)
    brd = os.path.join(carpeta, "borde.brd")
    open(brd, "w").write("100.5 200\n300 200\n300,400\n100.5 400\n100.5 200\n150 300\n")
    cad3.responder(brd)
    cad3.comando("IBRD")
    b = cad3.vivas("LWPOLYLINE", "HYP_BORDE")
    chk(len(b) == 1 and campo(b[0][1], 70) == 1 and len(CAD.pts(b[0])) == 4, "IBRD: polilínea cerrada de 4 vértices")
    chk(any("área 39900" in s for s in cad3.salida), "IBRD: dice el área")
    salida = os.path.join(carpeta, "vuelta.brd")
    cad3.responder([b[0][0], [0.0, 0.0, 0.0]], None, salida)
    cad3.comando("EBRD")
    chk(any("<Dentro>" in q for q in cad3.preguntas_todas), "EBRD: propone Dentro para un borde Inside")
    r = renglones(salida)
    chk(r[:5] == ["100.50 200.00", "300.00 200.00", "300.00 400.00", "100.50 400.00", "100.50 200.00"]
        and len(r) == 6, "EBRD: vértices y el primero repetido")
    p = tuple(float(v) for v in r[5].split())
    chk(dentro(p, [(100.5, 200), (300, 200), (300, 400), (100.5, 400)]), "EBRD: el último renglón está dentro")
    # EBRD de un círculo, de una polilínea con arco y de una abierta
    for nombre, obj, n_esperado in [
            ("círculo", cad3.circulo((10, 10), 5), 72),
            ("polilínea con arco", cad3.lwpoly([(0, 0), (10, 0), (10, 10), (0, 10)], cerrada=True, bulges={3: 1.0}), 3 + 36),
            ("POLYLINE cerrada", cad3.polyline([(0, 0), (10, 0), (5, 8)], cerrada=True), 3)]:
        f = os.path.join(carpeta, "b.brd")
        cad3.responder([obj, [0.0, 0.0, 0.0]], None, f)
        cad3.comando("EBRD")
        r = renglones(f)
        pts = [tuple(float(v) for v in s.split()) for s in r]
        chk(len(pts) == n_esperado + 2 and pts[0] == pts[-2] and dentro(pts[-1], pts[:-2]),
            "EBRD %s: %d vértices, cerrado y con punto de adentro" % (nombre, n_esperado))
    abierta = cad3.lwpoly([(0, 0), (10, 0), (10, 10)])
    cad3.responder([abierta, [0.0, 0.0, 0.0]], None, os.path.join(carpeta, "c.brd"))
    cad3.comando("EBRD")
    chk(any("no está cerrada" in s for s in cad3.salida), "EBRD: avisa si la polilínea no está cerrada")
    recta = cad3.lwpoly([(0, 0), (10, 0), (20, 0)], cerrada=True)
    cad3.responder([recta, [0.0, 0.0, 0.0]], None)
    cad3.comando("EBRD")
    chk(any("no encierra" in s for s in cad3.salida), "EBRD: una polilínea sin área no sirve")
    # Outside: la isla de HYPACK (se eliminan los puntos de adentro)
    isla = os.path.join(carpeta, "isla.brd")
    open(isla, "w").write("0 0\n10 0\n10 10\n0 10\n0 0\n-5 5\n")
    cad3.responder(isla)
    cad3.comando("IBRD")
    o = cad3.vivas("LWPOLYLINE", "HYP_BORDE_OUTSIDE")
    chk(len(o) == 1 and any("Outside" in s for s in cad3.salida[-1:]), "IBRD Outside: capa HYP_BORDE_OUTSIDE y lo dice")
    f = os.path.join(carpeta, "isla2.brd")
    cad3.responder([o[0][0], [0.0, 0.0, 0.0]], None, f)
    cad3.comando("EBRD")
    r = renglones(f)
    q = tuple(float(v) for v in r[-1].split())
    chk(any("<Fuera>" in x for x in cad3.preguntas_todas[-1:]) and not dentro(q, [(0, 0), (10, 0), (10, 10), (0, 10)])
        and "Outside" in cad3.salida[-1], "EBRD de un borde Outside: propone Fuera y el punto queda afuera")
    bnp = cad3.lwpoly([(0, 0), (8, 0), (4, 6)], cerrada=True, capa="BORDE_ISLAS")
    cad3.responder([bnp, [0.0, 0.0, 0.0]], None, f)
    cad3.comando("EBRD")
    chk(any("<Fuera>" in x for x in cad3.preguntas_todas[-1:]), "EBRD: una isla de BNP (capa BORDE_ISLAS) propone Fuera")
    cad3.responder([bnp, [0.0, 0.0, 0.0]], "Dentro", f)
    cad3.comando("EBRD")
    q = tuple(float(v) for v in renglones(f)[-1].split())
    chk(dentro(q, [(0, 0), (8, 0), (4, 6)]), "EBRD: se puede cambiar a Dentro")
    dos = os.path.join(carpeta, "dos.brd")
    open(dos, "w").write("0 0\n100 0\n100 100\n0 100\n0 0\n200 0\n210 0\n210 10\n200 0\n50 50\n")
    cad3.responder(dos)
    cad3.comando("IBRD")
    chk("1 Outside" in cad3.salida[-1] and "1 Inside" in cad3.salida[-1], "IBRD: dos polígonos, uno de cada lado")
    cad3.responder(None)
    chk(cad3.comando("IBRD") and len(cad3.vivas("LWPOLYLINE", "HYP_BORDE")) == 2, "IBRD: cancelar el archivo no hace nada")
    chk(cad3.marcas.count("inicio") == cad3.marcas.count("fin"), "deshacer: cada inicio con su fin")


def main():
    carpeta = tempfile.mkdtemp(prefix="hyp_")
    try:
        estructura(carpeta)
        bundle()
        funciones(carpeta)
        comandos(carpeta)
        costo(carpeta)
        recorte(carpeta)
    finally:
        shutil.rmtree(carpeta, ignore_errors=True)
    print("\n" + ("TODO BIEN" if not FALLAS else "%d FALLAS:\n  - " % len(FALLAS) + "\n  - ".join(FALLAS)))
    return 1 if FALLAS else 0


if __name__ == "__main__":
    sys.exit(main())
