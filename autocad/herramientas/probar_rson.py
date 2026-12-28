# -*- coding: utf-8 -*-
"""
Prueba automática de RSON_ReducirSondajes.lsp (reducir sondajes dibujados),
sin AutoCAD: el LISP real en minilisp y un AutoCAD simulado.

1. El archivo: paréntesis, llamadas, compatibilidad, copia ASCII.
2. Leer: números de etiquetas, cada etiqueta con su punto, signo de las
   etiquetas (cota o profundidad), etiquetas solas y bloques con atributo.
3. Plano (sin encimar) y Celda contra un cálculo independiente en Python.
4. El comando de punta a punta: capa _ELIMINADOS o borrar, Cambiar, No, U.
5. Muchos sondajes: el tiempo crece en proporción (sin ciclos cuadráticos).

    python herramientas/probar_rson.py
"""
import math
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import compat  # noqa: E402
import lispestricto as E  # noqa: E402
import probar_hyp as PH  # noqa: E402
from minilisp import Sym  # noqa: E402
from probar_xyz import Ename, campo, dot  # noqa: E402

FUENTE = os.path.join(os.path.dirname(AQUI), "fuente", "RSON_ReducirSondajes.lsp")
LSP = os.path.join(os.path.dirname(AQUI), "MemoPRO.bundle", "Contents", "LISP", "Batimetria", "RSON_ReducirSondajes.lsp")
FALLAS = []
T = Sym("T")
ANCHO = 0.8          # ancho de cada letra / altura, en el textbox simulado


def chk(cond, msg):
    print("   %s %s" % ("ok   " if cond else "FALLA", msg))
    if not cond:
        FALLAS.append(msg)


def py(x):
    if isinstance(x, tuple) and x and x[0] == "DOT":
        return (py(x[1]), py(x[2]))
    if isinstance(x, list):
        return [py(v) for v in x]
    return x


class CAD(PH.CAD):
    def __init__(self, carpeta):
        super().__init__(carpeta, LSP)      # el archivo del bundle, el que carga MemoPRO
        B = self.L.builtins
        B[Sym("TEXTBOX")] = self.textbox
        B[Sym("SET")] = lambda s, v: self.L.glob.__setitem__(s, v) or v
        B[Sym("EVAL")] = lambda x: self.L.ev(x)
        B[Sym("ENTUPD")] = lambda e: e
        B[Sym("GETDIST")] = lambda *a: self.kw.pop(0) if self.kw else None

    @staticmethod
    def textbox(d):
        h, s = campo(d, 40), campo(d, 1)
        f = campo(d, 41) or 1.0
        return [[0.0, 0.0, 0.0], [ANCHO * h * f * len(s), h, 0.0]]

    def entmake(self, d):
        if campo(d, 0) == "LAYER":
            self.capa(campo(d, 2), campo(d, 70) or 0, campo(d, 62) or 7)
            return d
        return super().entmake(d)

    def f(self, nombre, *a):
        return self.L.aplicar(self.L.get(Sym(nombre.upper())), list(a))

    # ---------------------------------------------------------------- dibujo
    def ent(self, datos):
        self.ents.append([Ename(len(self.ents)), datos, None, True])
        return self.ents[-1][0]

    def texto(self, x, y, s, h=1.0, capa="ETIQUETAS", rot=0.0):
        return self.ent([dot(0, "TEXT"), dot(8, capa), [10, x, y, 0.0], dot(40, h), dot(1, s), dot(50, rot),
                         dot(41, 1.0), dot(7, "Standard")])

    def sondaje(self, x, y, z, etiqueta=None, h=1.0, capa="SONDAJES"):
        """Como XYZ-Tools: punto con su Z y la etiqueta centrada debajo."""
        p = self.punto(capa, x, y, z)
        t = None
        if etiqueta is not None:
            w = ANCHO * h * len(etiqueta)
            t = self.texto(x - w / 2, y - 0.6 * h - h, etiqueta, h)
        return p, t

    def bloque(self, x, y, valor, h=1.0, capa="SONDAJES"):
        e = self.ent([dot(0, "INSERT"), dot(8, capa), dot(2, "SONDA"), dot(66, 1), [10, x, y, 0.0]])
        self.ent([dot(0, "ATTRIB"), dot(8, capa), [10, x, y, 0.0], dot(40, h), dot(1, "P-%d" % int(x)), dot(70, 1)])
        self.ent([dot(0, "ATTRIB"), dot(8, capa), [10, x + 0.5, y, 0.0], dot(40, h), dot(1, valor), dot(70, 0)])
        self.ent([dot(0, "SEQEND"), dot(8, capa)])
        return e

    def capa_de(self, e):
        return campo(self.ents[e.i][1], 8)

    def vivo(self, e):
        return self.ents[e.i][3]


# ------------------------------------------------------------------ referencia
def reducir_plano_py(sond, margen, criterio):
    """sond: [(id, elev, caja)]. Sin encimar, en orden de preferencia (Python, fuerza bruta)."""
    orden = sorted(sond, key=lambda s: -s[1]) if criterio == "Somero" else (
        sorted(sond, key=lambda s: s[1]) if criterio == "Profundo" else list(sond))
    m = margen / 2
    quedan = []
    for s in orden:
        c = (s[2][0] - m, s[2][1] - m, s[2][2] + m, s[2][3] + m)
        if all(not (c[0] < o[2] and o[0] < c[2] and c[1] < o[3] and o[1] < c[3]) for _, o in quedan):
            quedan.append((s, c))
    return [s[0] for s, _ in quedan]


def reducir_celdas_py(sond, tam, criterio):
    """sond: [(id, x, y, elev)] en orden de dibujo."""
    celdas, orden = {}, []
    for s in sond:
        k = (math.floor(s[1] / tam), math.floor(s[2] / tam))
        if k not in celdas:
            celdas[k] = s
            orden.append(k)
            continue
        a = celdas[k]
        if criterio == "Somero":
            mejor = s[3] > a[3]
        elif criterio == "Profundo":
            mejor = s[3] < a[3]
        elif criterio == "Centro":
            c = ((k[0] + 0.5) * tam, (k[1] + 0.5) * tam)
            mejor = math.dist(s[1:3], c) < math.dist(a[1:3], c)
        else:
            mejor = False
        if mejor:
            celdas[k] = s
    return [celdas[k][0] for k in orden]


def caja_etiqueta(x, y, s, h=1.0):
    w = ANCHO * h * len(s)
    return (x - w / 2, y - 1.6 * h, x + w / 2, y - 0.6 * h)


# ---------------------------------------------------------------------- pruebas
def archivo(carpeta):
    print("1. El archivo")
    t = open(FUENTE, encoding="utf-8").read()
    chk(E.estructura(t) == [] and E.llamadas(t) == [], "paréntesis y llamadas como los lee AutoCAD")
    nuevo_, cambios = compat.adaptar(t)
    chk(nuevo_ == t and compat.revisar(t) == [], "compatible con ZWCAD y AutoCAD en inglés, sin cambios")
    t.encode("cp1252")
    chk(True, "se puede guardar en ANSI (Windows-1252)")
    destino = os.path.join(carpeta, "ascii.lsp")
    r = subprocess.run([sys.executable, os.path.join(AQUI, "lsp_ascii.py"), FUENTE, destino], capture_output=True, text=True)
    chk(r.returncode == 0 and E.estructura(open(destino, encoding="ascii").read()) == [], "copia ASCII para entregar")
    cad = CAD(carpeta)
    chk(cad.L.get(Sym("C:RSON")) is not None, "RSON definido")
    datos = open(LSP, "rb").read()
    chk(datos.endswith(t.replace("\r\n", "\n").replace("\n", "\r\n").encode("cp1252"))
        and b"Origen: @fuente/RSON_ReducirSondajes.lsp" in datos, "el archivo del bundle está al día con fuente/, en ANSI y CRLF")


def leer(carpeta):
    print("\n2. Leer los sondajes")
    cad = CAD(carpeta)
    for s, v in [("5.30", 5.3), ("-5.3", -5.3), ("5,30", 5.3), ("5.3 m", 5.3), ("12", 12.0), ("{\\fArial|b0;7.25}", 7.25),
                 ("18.{\\H0.7x;36}", 18.36), ("18{\\H0.7x;\\A0;36}", 18.36), ("-0{\\H0.7x;\\A0;4}", -0.4), ("\\A1;7\\S^25;", 7.25),
                 ("P-12", None), ("N", None), ("", None), ("12.3.4", None), ("m", None)]:
        chk(cad.f("rson:numero", s) == v, "número de %r: %r" % (s, v))
    # XYZ-Tools: puntos con Z negativa y etiqueta en valor absoluto debajo
    pts = []
    for i, z in enumerate([-2.5, -3.75, -10.0, -0.4]):
        pts.append(cad.sondaje(10.0 * i, 0.0, z, "%.2f" % -z))
    sola = cad.texto(100.0, 50.0, "8.10")                       # etiqueta sin punto
    blq = cad.bloque(200.0, 0.0, "6.5 m")
    nada = cad.texto(300.0, 0.0, "MUELLE 3")                    # texto sin número
    cfg = py(cad.f("rson:cfg"))
    r = py(cad.f("rson:leer", [e[0] for e in cad.ents if campo(e[1], 0) in ("POINT", "TEXT", "INSERT")], cad.f("rson:cfg")))
    son, npu, nce, nes, nbl, signo, omit, h = r
    chk((npu, nce, nes, nbl, signo, omit) == (4, 4, 1, 1, "Profundidad", 1),
        "4 puntos con su etiqueta, 1 etiqueta sola, 1 bloque, 1 texto sin número; las etiquetas dicen profundidad")
    por_id = {s[3][0].i: s for s in son}
    chk(all(por_id[p.i][3] == [p, t] and por_id[p.i][2] == campo(cad.ents[p.i][1], 10)[2] for p, t in pts),
        "cada punto con su etiqueta, elevación = su Z (cota)")
    chk(por_id[sola.i][2] == -8.1 and por_id[blq.i][2] == -6.5, "etiqueta sola y bloque: profundidad 8.10 y 6.5 -> elevación -8.10 y -6.50")
    chk(cfg[5] == ("zpuntos", "Cota"), "Z de los puntos: Cota de fábrica")
    # etiquetas escritas como cota
    cad2 = CAD(carpeta)
    for i, z in enumerate([-2.5, -3.75]):
        cad2.sondaje(10.0 * i, 0.0, z, "%.2f" % z)
    s2 = cad2.texto(100.0, 50.0, "-8.10")
    r2 = py(cad2.f("rson:leer", [e[0] for e in cad2.ents], cad2.f("rson:cfg")))
    chk(r2[5] == "Cota" and [s for s in r2[0] if s[3] == [s2]][0][2] == -8.1, "etiquetas con signo (cota): se ve con su punto; la sola, -8.10")
    # puntos en profundidad positiva
    cad3 = CAD(carpeta)
    p3, _ = cad3.sondaje(0.0, 0.0, 4.0, "4.00")
    cfg3 = cad3.f("rson:pon", cad3.f("rson:cfg"), "zpuntos", "Profundidad")
    r3 = py(cad3.f("rson:leer", [e[0] for e in cad3.ents], cfg3))
    chk(r3[0][0][2] == -4.0 and r3[5] == "Profundidad", "Z de los puntos = Profundidad: Z 4 es 4 m de hondo (elevación -4)")
    # etiqueta lejos: no se junta
    cad4 = CAD(carpeta)
    cad4.punto("S", 0.0, 0.0, -1.0)
    cad4.texto(0.0, -5.0, "1.00")
    r4 = py(cad4.f("rson:leer", [e[0] for e in cad4.ents], cad4.f("rson:cfg")))
    chk(r4[2] == 0 and r4[3] == 1, "una etiqueta a más de una altura del punto no es suya")


def reducir(carpeta):
    print("\n3. Plano (sin encimar) y Celda contra Python")
    rnd = random.Random(7)
    for caso in range(6):
        cad = CAD(carpeta)
        n = rnd.randint(40, 160)
        lado = rnd.uniform(20, 60)
        sond = []
        for i in range(n):
            x, y = rnd.uniform(0, lado), rnd.uniform(0, lado)
            z = -round(rnd.uniform(0.5, 15.0), 3) - i * 1e-6        # sin empates
            etq = "%.2f" % -z
            p, _ = cad.sondaje(x, y, z, etq)
            sond.append((p.i, z, caja_etiqueta(x, y, etq), x, y))
        ss = [e[0] for e in cad.ents]
        datos = cad.f("rson:leer", ss, cad.f("rson:cfg"))
        for criterio, margen in [("Somero", 0.2), ("Profundo", 0.0), ("Primero", 0.5)]:
            res = py(cad.f("rson:plano-sin-encimar", py(datos)[0], criterio, margen, 1.0))
            quedan = [s[3][0].i for s in res[0]]
            ref = reducir_plano_py([(s[0], s[1], s[2]) for s in sond], margen, criterio)
            chk(sorted(quedan) == sorted(ref) and len(res[0]) + len(res[1]) == n,
                "caso %d, %s, margen %.1f: quedan %d de %d, igual que Python" % (caso, criterio, margen, len(quedan), n))
        for criterio in ("Somero", "Profundo", "Centro", "Primero"):
            tam = rnd.choice([2.0, 5.0, 7.5])
            res = py(cad.f("rson:celdas", py(datos)[0], criterio, tam))
            quedan = [s[3][0].i for s in res[0]]
            ref = reducir_celdas_py([(s[0], s[3], s[4], s[1]) for s in sond], tam, criterio)
            chk(sorted(quedan) == sorted(ref), "caso %d, celda %.1f, %s: %d celdas, igual que Python" % (caso, tam, criterio, len(ref)))
    # sin encimar: lo más somero siempre queda
    cad = CAD(carpeta)
    a, _ = cad.sondaje(0.0, 0.0, -5.0, "5.00")
    b, _ = cad.sondaje(0.5, 0.0, -1.2, "1.20")
    c, _ = cad.sondaje(30.0, 0.0, -9.0, "9.00")
    res = py(cad.f("rson:plano-sin-encimar", py(cad.f("rson:leer", [e[0] for e in cad.ents], cad.f("rson:cfg")))[0], "Somero", 0.2, 1.0))
    chk(sorted(s[3][0].i for s in res[0]) == sorted([b.i, c.i]), "dos etiquetas encimadas: se queda la más somera (1.20), la otra se quita; la lejana queda")


def comando(carpeta):
    print("\n4. RSON de punta a punta")
    def campo_de_prueba():
        cad = CAD(carpeta)
        pares = [cad.sondaje(x * 0.5, 0.0, -1.0 - x * 0.1, "%.2f" % (1.0 + x * 0.1)) for x in range(10)]
        blq = cad.bloque(100.0, 0.0, "3.3")
        return cad, pares, blq
    cad, pares, blq = campo_de_prueba()
    cad.selecciones.append(None)                       # Enter: todos
    cad.responder(None, "Si")
    cad.comando("RSON")
    quedan = [p for p, t in pares if cad.capa_de(p) == "SONDAJES"]
    chk(len(quedan) < 10 and pares[0][0] in quedan, "Plano: quedan %d de 10 sondajes encimados; el más somero (1.00) queda" % len(quedan))
    chk(all(cad.capa_de(t) == ("ETIQUETAS" if cad.capa_de(p) == "SONDAJES" else "ETIQUETAS_ELIMINADOS") for p, t in pares),
        "cada etiqueta va con su punto (las quitadas, a ETIQUETAS_ELIMINADOS)")
    chk(cad.colores.get("SONDAJES_ELIMINADOS") == -8 and cad.colores.get("ETIQUETAS_ELIMINADOS") == -8, "capas _ELIMINADOS apagadas (color -8)")
    chk(cad.capa_de(blq) == "SONDAJES", "el bloque lejano queda")
    chk(cad.marcas.count("inicio") == cad.marcas.count("fin") == 1, "un solo deshacer")
    chk(any("con etiqueta" in s for s in cad.salida if isinstance(s, str)), "dice cuántos puntos tienen etiqueta")
    # Borrar y celda
    cad, pares, blq = campo_de_prueba()
    cad.selecciones.append(lambda e: True)
    cad.responder("Quitados", "Borrar", "Metodo", "Celda", "Celda", 2.0, "Criterio", "Profundo", None, "Si")
    cad.comando("RSON")
    vivos = [p for p, t in pares if cad.vivo(p)]
    chk(len(vivos) == 3 and all(cad.vivo(t) == cad.vivo(p) for p, t in pares),
        "Celda de 2 m, Profundo, Borrar: 3 celdas, 3 sondajes; las etiquetas se borran con su punto")
    chk([round(campo(cad.ents[p.i][1], 10)[2], 2) for p in vivos] == [-1.3, -1.7, -1.9], "en cada celda, el más profundo")
    chk(cad.env.get("MEMO_RSON_METODO") == "Celda" and cad.env.get("MEMO_RSON_QUITAR") == "Borrar", "recuerda los ajustes")
    # No y Cambiar
    cad, pares, blq = campo_de_prueba()
    cad.selecciones.append(lambda e: True)
    cad.responder(None, "Cambiar", "Margen", 0.0, None, "No")
    cad.comando("RSON")
    chk(all(cad.capa_de(p) == "SONDAJES" for p, t in pares) and not cad.marcas, "Cambiar vuelve a las opciones; No no cambia nada")


def costo(carpeta):
    print("\n5. Muchos sondajes")
    tiempos = []
    for n in (400, 1600):
        cad = CAD(carpeta)
        rnd = random.Random(n)
        lado = math.sqrt(n) * 3.0
        for i in range(n):
            x, y = rnd.uniform(0, lado), rnd.uniform(0, lado)
            cad.sondaje(x, y, -rnd.uniform(1, 20), "%.2f" % rnd.uniform(1, 20))
        ss = [e[0] for e in cad.ents]
        t = time.time()
        datos = cad.f("rson:leer", ss, cad.f("rson:cfg"))
        res = cad.f("rson:plano-sin-encimar", py(datos)[0], "Somero", 0.2, 1.0)
        cad.f("rson:celdas", py(datos)[0], "Somero", 5.0)
        tiempos.append(time.time() - t)
        chk(len(py(datos)[0]) == n, "%d sondajes leídos (%.1f s); quedan %d sin encimar" % (n, tiempos[-1], len(py(res)[0])))
    chk(tiempos[1] < tiempos[0] * 7, "4 veces más sondajes: %.1f veces más tiempo (proporcional, no cuadrático)" % (tiempos[1] / tiempos[0]))


def main():
    carpeta = tempfile.mkdtemp(prefix="rson_")
    try:
        archivo(carpeta)
        leer(carpeta)
        reducir(carpeta)
        comando(carpeta)
        costo(carpeta)
    finally:
        shutil.rmtree(carpeta, ignore_errors=True)
    print("\n" + ("TODO BIEN" if not FALLAS else "%d FALLAS:\n  - " % len(FALLAS) + "\n  - ".join(FALLAS)))
    return 1 if FALLAS else 0


if __name__ == "__main__":
    sys.exit(main())
