# -*- coding: utf-8 -*-
"""
Prueba automática de ESON_EtiquetarSondajes.lsp (etiquetar sondajes), sin
AutoCAD: el LISP real en minilisp y un AutoCAD simulado.

1. El archivo: paréntesis, llamadas, compatibilidad, copia ASCII.
2. La cifra: profundidad sin "-0.00", decimales, formatos (decimal más chico
   con y sin punto), nombres de capa por intervalo y por banda de la tabla.
3. El comando de punta a punta: lugar de la etiqueta, rotación, capas, color,
   datos extendidos con el punto, reemplazar las anteriores, selección previa,
   Cancelar, errores del cuadro, y que RSON y PIT leen lo que escribe ESON.

    python herramientas/probar_eson.py
"""
import math
import os
import shutil
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import compat  # noqa: E402
import lispestricto as E  # noqa: E402
import probar_pit as PP  # noqa: E402
from minilisp import Sym  # noqa: E402
from probar_xyz import Ename, campo, dot  # noqa: E402

RAIZ = os.path.dirname(AQUI)
FUENTE = os.path.join(RAIZ, "fuente", "ESON_EtiquetarSondajes.lsp")
RSON = os.path.join(RAIZ, "fuente", "RSON_ReducirSondajes.lsp")
PIT = os.path.join(RAIZ, "fuente", "PIT_PuntoInsTexto.lsp")
FALLAS = []


def chk(cond, msg):
    print("   %s %s" % ("ok   " if cond else "FALLA", msg))
    if not cond:
        FALLAS.append(msg)


def cp1252(carpeta, fuente):
    dest = os.path.join(carpeta, os.path.basename(fuente))
    open(dest, "w", encoding="cp1252").write(open(fuente, encoding="utf-8").read().replace("\n", "\r\n"))
    return dest


class CAD(PP.CAD):
    def __init__(self, carpeta, *otros):
        super().__init__(carpeta, cp1252(carpeta, FUENTE))
        for o in otros:
            self.L.cargar(cp1252(carpeta, o))
        B = self.L.builtins
        B[Sym("REGAPP")] = lambda n: n
        B[Sym("ENTLAST")] = lambda: self.ents[-1][0] if self.ents else None
        self.n_handle = 0x100

    def entmake(self, d):
        tipo = campo(d, 0)
        if tipo in ("TEXT", "MTEXT"):
            xd, datos = None, []
            for x in d:
                if isinstance(x, list) and x and x[0] == -3:
                    xd = x
                else:
                    datos.append(x)
            if campo(datos, 8) is not None and campo(datos, 8).upper() not in self.capas:
                raise AssertionError("capa %s sin crear" % campo(datos, 8))
            self.ents.append([Ename(len(self.ents)), datos, xd, True])
            return d
        return super().entmake(d)

    def sondaje(self, x, y, z, color=None):
        self.n_handle += 1
        d = [dot(0, "POINT"), dot(8, "SONDAS"), dot(5, "%X" % self.n_handle), [10, x, y, z]]
        if color:
            d.append(dot(62, color))
        return self.ent(d)

    def etiquetas(self, capa=None):
        return [r for r in self.ents if r[3] and campo(r[1], 0) in ("TEXT", "MTEXT")
                and (capa is None or campo(r[1], 8) == capa)]


def cuadro(**tiles):
    return {"cuadro": "eson", "tiles": tiles, "boton": "accept"}


def escena(carpeta, *otros):
    cad = CAD(carpeta, *otros)
    pts = [cad.sondaje(10.0 * k, 50.0, z) for k, z in enumerate([-18.36, -5.2, -0.4, 0.4, -12.0])]
    return cad, pts


# ----------------------------------------------------------------------- 1
def archivo(carpeta):
    print("1. El archivo")
    t = open(FUENTE, encoding="utf-8").read()
    chk(E.estructura(t) == [], "paréntesis y cadenas bien cerrados")
    ll = E.llamadas(t, conocidas=("memo:tc-usar-p", "memo:tc-rgb", "memo:tc-banda", "memo:tc-bandas"))
    chk(ll == [], "llamadas con su número de argumentos y variables declaradas%s" % ("" if not ll else ": %s" % ll[:3]))
    chk(compat.revisar(t) == [], "compatibilidad AutoCAD/ZWCAD: sin errores")
    dest = os.path.join(carpeta, "ESON_ascii.lsp")
    r = subprocess.run([sys.executable, os.path.join(AQUI, "lsp_ascii.py"), FUENTE, dest], capture_output=True, text=True)
    ok = r.returncode == 0 and os.path.exists(dest) and all(c < 128 for c in open(dest, "rb").read())
    chk(ok, "copia ASCII (para cargar con APPLOAD)")


# ----------------------------------------------------------------------- 2
def cifra(carpeta):
    print("\n2. La cifra")
    cad = CAD(carpeta)
    cfg = cad.f("eson:ajustes")

    def con(**c):
        return [dot(x[1], c[x[1]]) if x[1] in c else x for x in cfg]
    casos = [(-18.36, 2, "18.36"), (0.004, 2, "0.00"), (-0.004, 2, "0.00"), (0.4, 2, "-0.40"), (-7.0, 1, "7.0"), (-7.04, 0, "7")]
    mal = [(z, d, cad.f("eson:cadena", cad.f("eson:valor", z, cfg), d), v) for z, d, v in casos
           if cad.f("eson:cadena", cad.f("eson:valor", z, cfg), d) != v]
    chk(not mal, "profundidad sin signo en lo hondo, sin -0.00, con los decimales pedidos%s" % ("" if not mal else ": %s" % mal))
    f = [("0", "1", "18.36"), ("1", "1", "18.{\\H0.7x;36}"), ("2", "1.0", "18{\\H0.7x;\\A0;36}"),
         ("1", "0.7", "\\W0.7;18.{\\H0.7x;36}"), ("2", "0.7", "\\W0.7;18{\\H0.7x;\\A0;36}")]
    mal = [(k, cad.f("eson:contenido", "18.36", con(formato=k, ancho=w)), v) for k, w, v in f
           if cad.f("eson:contenido", "18.36", con(formato=k, ancho=w)) != v]
    chk(not mal and cad.f("eson:contenido", "7", con(formato="2")) == "7",
        "formatos: normal, decimal más chico con punto y sin punto (carta); factor de ancho con \\W%s" % ("" if not mal else ": %s" % mal))
    capas = [(cad.f("eson:nombre-capa", z, con(capas="1", intervalo=iv)), v) for z, iv, v in
             [(-18.36, "1.0", "ESON_SONDAS_18_a_19"), (-0.2, "0.5", "ESON_SONDAS_0.0_a_0.5"), (0.4, "1.0", "ESON_SONDAS_-1_a_0")]]
    chk(all(a == b for a, b in capas), "capas por intervalo de profundidad: %s" % [a for a, _b in capas])
    cad.L.ev(cad.L.leer("(defun memo:tc-usar-p () T)")[0])
    cad.L.ev(cad.L.leer("(defun memo:tc-bandas () '((0.0 (1 1 1)) (5.0 (2 2 2)) (10.0 (3 3 3)) (10.01 (4 4 4))))")[0])
    cad.L.ev(cad.L.leer("(defun memo:tc-banda (z / d) (setq d (- z)) (cond ((< d 0.0) 1) ((< d 5.0) 2) ((< d 10.0) 3) (4)))")[0])
    nombres = [cad.f("eson:nombre-capa", z, con(capas="2")) for z in (0.5, -2.0, -7.0, -12.0)]
    chk(nombres == ["ESON_SONDAS_menos_de_0.00", "ESON_SONDAS_0.00_a_5.00", "ESON_SONDAS_5.00_a_10.00", "ESON_SONDAS_10.00_o_mas"],
        "capas por banda de la tabla: %s" % nombres)


# ----------------------------------------------------------------------- 3
def comando(carpeta):
    print("\n3. ESON de punta a punta")
    cad, pts = escena(carpeta)
    cad.guion = [cuadro(posicion="0", elev="1")]
    cad.selecciones = [lambda r: campo(r[1], 0) == "POINT"]
    chk(cad.correr("c:ESON") == "fin", "corre completo")
    foto = cad.vistos[0]["tiles"]
    chk((foto.get("altura"), foto.get("ancho"), foto.get("sep"), foto.get("dec"), foto.get("estilo"), foto.get("elev"), foto.get("posicion"))
        == ("0.6", "0.7", "1.2", "2", "MONOTXT4", "0", "1"),
        "valores de inicio como las Etiquetas de IXYZ (0.6, 0.7, 1.2, 2, MONOTXT4, Z 0, debajo)")
    et = cad.etiquetas("ESON_SONDAS")
    textos = sorted(campo(r[1], 1) for r in et)
    chk(textos == sorted(["18.36", "5.20", "0.40", "-0.40", "12.00"]) and all(campo(r[1], 0) == "TEXT" for r in et),
        "una etiqueta por punto, profundidad con 2 decimales: %s" % textos)
    lugar = all(campo(r[1], 11)[:2] == campo(cad.ents[pts[k].i][1], 10)[:2] and campo(r[1], 72) == 1 and campo(r[1], 73) == 2
                for k, r in enumerate(et))
    chk(lugar and all(campo(r[1], 40) == 0.6 and campo(r[1], 41) == 0.7 and campo(r[1], 7) == "Standard" for r in et)
        and "MONOTXT4 no encontrado; se utilizara Standard" in cad.texto() and all(campo(r[1], 11)[2] == campo(cad.ents[pts[k].i][1], 10)[2] for k, r in enumerate(et)),
        "centrada sobre el punto, a la elevación del punto")
    chk(all(r[2] and r[2][1][0] == "MEMO_ESON" and r[2][1][1] == (1005, campo(cad.ents[pts[k].i][1], 5))
            or (isinstance(r[2][1][1], tuple) and r[2][1][1][2] == campo(cad.ents[pts[k].i][1], 5))
            for k, r in enumerate(et)), "cada etiqueta guarda el handle de su punto (MEMO_ESON)")
    chk(cad.marcas == ["inicio", "fin"], "un solo deshacer")
    s = cad.texto()
    chk("ESON: 5 etiquetas (Z de -18.36 a 0.40) en la capa ESON_SONDAS." in s and "RSON" in s, "el reporte dice cuántas, la Z y la capa")
    foto = cad.vistos[0]
    chk(foto["modos"].get("intervalo") == 1 and foto["modos"].get("factor") == 1,
        "con Una capa y formato normal, Intervalo y Tamaño del decimal en gris")

    # otra vez, sobre los mismos puntos: reemplaza; carta, debajo, girada, por intervalo
    env = dict(cad.env)
    cad.env.update(env)
    cad.guion = [cuadro(formato="2", posicion="1", rotacion="90", capas="1", intervalo="5", dec="1", elev="0")]
    cad.selecciones = [lambda r: campo(r[1], 0) == "POINT" and r[0] in pts[:3]]
    cad.correr("c:ESON")
    vivas = cad.etiquetas()
    nuevas = [r for r in vivas if campo(r[1], 0) == "MTEXT"]
    chk(len(vivas) == 5 and len(nuevas) == 3 and "Se reemplazaron 3 etiquetas anteriores" in cad.texto(),
        "reemplaza sólo las de los puntos seleccionados (3 nuevas, 2 viejas quedan)")
    chk(sorted(campo(r[1], 1) for r in nuevas) == sorted(["\\W0.7;18{\\H0.7x;\\A0;4}", "\\W0.7;5{\\H0.7x;\\A0;2}", "\\W0.7;0{\\H0.7x;\\A0;4}"]),
        "formato de carta: decimal más chico abajo, sin punto, 1 decimal")
    p0 = campo(cad.ents[pts[0].i][1], 10)
    e0 = next(r for r in nuevas if "18{" in campo(r[1], 1))
    chk(abs(campo(e0[1], 10)[0] - (p0[0] + 1.2)) < 1e-9 and abs(campo(e0[1], 10)[1] - p0[1]) < 1e-9
        and campo(e0[1], 10)[2] == 0.0 and abs(campo(e0[1], 50) - math.pi / 2) < 1e-9 and campo(e0[1], 71) == 8,
        "debajo del punto a la separación 1.2 (girada 90°: a la derecha), centrada abajo, en Z 0")
    chk(sorted({campo(r[1], 8) for r in nuevas}) == ["ESON_SONDAS_0_a_5", "ESON_SONDAS_15_a_20", "ESON_SONDAS_5_a_10"],
        "una capa por intervalo de 5 m")

    # punto decimal sobre el punto; color del punto; selección previa
    cad, pts = escena(carpeta)
    cad.ents[pts[0].i][1].append(dot(62, 3))
    cad.previa = [pts[0], pts[1]]
    cad.guion = [cuadro(posicion="2", color="2")]
    chk(cad.correr("c:ESON") == "fin" and cad.pedidas == 0, "usa lo que estaba seleccionado antes de escribir ESON")
    et = cad.etiquetas()
    e0 = next(r for r in et if campo(r[1], 1) == "18.36")
    w = PP.ANCHO * 0.6 * 0.7 * len("18.")
    chk(len(et) == 2 and abs(campo(e0[1], 11)[0] - (0.0 - w)) < 1e-9 and campo(e0[1], 72) == 0 and campo(e0[1], 73) == 2,
        "el punto decimal queda sobre el punto (la etiqueta empieza un '18.' antes)")
    chk(campo(e0[1], 62) == 3 and campo(next(r for r in et if r is not e0)[1], 62) is None, "color del punto (o por capa)")

    # color por la tabla
    cad, pts = escena(carpeta)
    cad.L.ev(cad.L.leer("(defun memo:tc-usar-p () T)")[0])
    cad.L.ev(cad.L.leer("(defun memo:tc-bandas () '((0.0 (1 1 1)) (10.0 (3 3 3))))")[0])
    cad.L.ev(cad.L.leer("(defun memo:tc-banda (z) (if (< (- z) 10.0) 1 2))")[0])
    cad.L.ev(cad.L.leer("(defun memo:tc-rgb (z) (if (< (- z) 10.0) '(0 0 255) '(255 0 0)))")[0])
    cad.guion = [cuadro(color="1")]
    cad.selecciones = [lambda r: True]
    cad.correr("c:ESON")
    tc = {campo(r[1], 1): campo(r[1], 420) for r in cad.etiquetas()}
    chk(tc["18.36"] == 255 * 65536 and tc["5.20"] == 255, "color de la tabla de colores por la Z")

    # Cancelar y errores del cuadro
    cad, pts = escena(carpeta)
    cad.guion = [{"cuadro": "eson", "boton": "cancel"}]
    chk(cad.correr("c:ESON") == "fin" and not cad.etiquetas() and cad.pedidas == 0, "Cancelar: no hace nada")
    for tiles, msg in [({"altura": "0"}, "altura debe ser mayor"), ({"factor": "2"}, "tamaño del decimal"),
                       ({"capas": "1", "intervalo": "-1"}, "intervalo"), ({"capa": "A<B"}, "Nombre de capa")]:
        cad, pts = escena(carpeta)
        cad.guion = [{"cuadro": "eson", "tiles": tiles, "acciones": ["accept"], "boton": "cancel"}]
        cad.correr("c:ESON")
        aviso = cad.vistos[0]["despues"]["tiles"].get("aviso", "")
        chk(msg in aviso and not cad.etiquetas(), "%s: el cuadro avisa (%s) y no cierra" % (tiles, aviso))

    # RSON y PIT leen lo que escribe ESON
    for formato in ("0", "1", "2"):
        cad, pts = escena(carpeta, RSON)
        cad.guion = [cuadro(formato=formato)]
        cad.selecciones = [lambda r: True]
        cad.correr("c:ESON")
        leidos = [cad.f("rson:numero", campo(r[1], 1)) for r in cad.etiquetas()]
        chk(sorted(round(v, 2) for v in leidos) == sorted([18.36, 5.2, 0.4, -0.4, 12.0]),
            "formato %s: RSON lee la cifra de cada etiqueta" % formato)
    cad, pts = escena(carpeta, PIT)
    cad.guion = [cuadro(formato="2")]
    cad.selecciones = [lambda r: True]
    cad.correr("c:ESON")
    leidos = sorted(round(cad.f("pit:cifra", cad.f("pit:limpiar-mtext", campo(r[1], 1))), 2) for r in cad.etiquetas())
    chk(leidos == sorted([18.36, 5.2, 0.4, -0.4, 12.0]), "PIT lee las etiquetas de carta (para volver a hacer puntos)")


def main():
    carpeta = tempfile.mkdtemp(prefix="eson_")
    try:
        archivo(carpeta)
        cifra(carpeta)
        comando(carpeta)
    finally:
        shutil.rmtree(carpeta, ignore_errors=True)
    print("\n" + ("TODO BIEN" if not FALLAS else "FALLARON %d:\n  - %s" % (len(FALLAS), "\n  - ".join(FALLAS))))
    return 1 if FALLAS else 0


if __name__ == "__main__":
    sys.exit(main())
