# -*- coding: utf-8 -*-
"""
Prueba automática de PIT_PuntoInsTexto.lsp (punto en texto) 6.0, sin
AutoCAD: el LISP real en minilisp y un AutoCAD simulado.

1. El archivo: paréntesis, llamadas, compatibilidad, copia ASCII.
2. Cifras: "-18 36", "18,36", MTEXT con el decimal más chico, lo que no es cifra.
3. El comando de punta a punta: lugar del punto (inserción bien tomada en
   TEXT a la izquierda y en MTEXT), decimal en texto aparte, signo, bloques,
   no duplicar, textos sin cifra seleccionados, exportar XYZ, borrar textos,
   centro del texto, Cancelar, ajustes recordados, color por tabla.
4. Muchos textos: el tiempo crece en proporción (sin ciclos cuadráticos).

    python herramientas/probar_pit.py
"""
import os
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

RAIZ = os.path.dirname(AQUI)
FUENTE = os.path.join(RAIZ, "fuente", "PIT_PuntoInsTexto.lsp")
BUNDLE = os.path.join(RAIZ, "MemoPRO.bundle", "Contents", "LISP", "Batimetria", "PIT_PuntoInsTexto.lsp")
LSP = BUNDLE if os.path.exists(BUNDLE) and "PIT 6.1" in open(BUNDLE, encoding="cp1252").read() else FUENTE
FALLAS = []
ANCHO = 0.8          # ancho de cada letra / altura, en el textbox simulado


def chk(cond, msg):
    print("   %s %s" % ("ok   " if cond else "FALLA", msg))
    if not cond:
        FALLAS.append(msg)


class CAD(PH.CAD):
    def __init__(self, carpeta, lsp=None):
        if lsp is None:
            lsp = LSP
            if lsp.endswith(".lsp") and lsp == FUENTE:       # fuente en UTF-8: copia en cp1252
                lsp = os.path.join(carpeta, "pit.lsp")
                open(lsp, "w", encoding="cp1252").write(open(FUENTE, encoding="utf-8").read().replace("\n", "\r\n"))
        super().__init__(carpeta, lsp)
        B = self.L.builtins
        B[Sym("TEXTBOX")] = self.textbox
        B[Sym("PROMPT")] = lambda m: self.salida.append(m) and None
        B[Sym("SET")] = lambda s, v: self.L.glob.__setitem__(s, v) or v
        B[Sym("EVAL")] = lambda x: self.L.ev(x)
        B[Sym("SSADD")] = lambda e=None, ss=None: (ss.append(e) or ss) if ss is not None else ([e] if e else [])
        self.marcados = None
        self.previa = None                 # objetos seleccionados antes de escribir PIT
        base = B[Sym("SSGET")]
        B[Sym("SSGET")] = lambda *a: (list(self.previa) if self.previa else None) \
            if a and isinstance(a[0], str) and a[0].upper() == "_I" else base(*a)
        B[Sym("SSSETFIRST")] = lambda a, b=None: setattr(self, "marcados", list(b or [])) or [a, b]

    @staticmethod
    def textbox(d):
        h, s = campo(d, 40), campo(d, 1)
        f = campo(d, 41) or 1.0
        return [[0.0, 0.0, 0.0], [ANCHO * h * f * len(s), h, 0.0]]

    def entmake(self, d):
        if campo(d, 0) == "POINT":
            if campo(d, 8) is not None and campo(d, 8).upper() not in self.capas:
                self.capa(campo(d, 8))
            self.ents.append([Ename(len(self.ents)), list(d), None, True])
            return d
        return super().entmake(d)

    def f(self, nombre, *a):
        return self.L.aplicar(self.L.get(Sym(nombre.upper())), list(a))

    def ent(self, datos):
        self.ents.append([Ename(len(self.ents)), datos, None, True])
        return self.ents[-1][0]

    def txt(self, x, y, s, h=1.0, z=0.0, just=None, rot=0.0):
        """TEXT; just=(72, 73, (x11 y11)) para texto alineado. Como AutoCAD,
        el texto a la izquierda trae el grupo 11 en 0,0,0."""
        d = [dot(0, "TEXT"), dot(8, "SONDAS"), [10, x, y, z], dot(40, h), dot(1, s), dot(50, rot), dot(41, 1.0)]
        if just:
            d += [dot(72, just[0]), dot(73, just[1]), [11, just[2][0], just[2][1], z]]
        else:
            d += [dot(72, 0), dot(73, 0), [11, 0.0, 0.0, 0.0]]
        return self.ent(d)

    def mtext(self, x, y, s, h=1.0, adj=1, ancho=3.0):
        return self.ent([dot(0, "MTEXT"), dot(8, "SONDAS"), [10, x, y, 0.0], dot(40, h), dot(1, s), dot(71, adj),
                         dot(42, ancho), dot(43, h), [11, 1.0, 0.0, 0.0]])

    def bloque(self, x, y, valor):
        e = self.ent([dot(0, "INSERT"), dot(8, "SONDAS"), dot(2, "SONDA"), dot(66, 1), [10, x, y, 0.0]])
        self.ent([dot(0, "ATTRIB"), dot(8, "SONDAS"), [10, x, y, 0.0], dot(40, 1.0), dot(1, "P-1"), dot(70, 1)])
        self.ent([dot(0, "ATTRIB"), dot(8, "SONDAS"), [10, x + 0.5, y, 0.0], dot(40, 1.0), dot(1, valor), dot(70, 0)])
        self.ent([dot(0, "SEQEND"), dot(8, "SONDAS")])
        return e

    def puntos(self, capa="PIT_PUNTOS"):
        return [d for _e, d, _x, v in self.ents if v and campo(d, 0) == "POINT" and campo(d, 8) == capa]

    def vivo(self, e):
        return self.ents[e.i][3]


def cuadro(**tiles):
    return {"cuadro": "pit", "tiles": tiles, "boton": "accept"}


def xyz_de(d):
    return tuple(round(v, 3) for v in campo(d, 10))


# ----------------------------------------------------------------------- 1
def archivo(carpeta):
    print("1. El archivo")
    t = open(FUENTE, encoding="utf-8").read()
    chk(E.estructura(t) == [], "paréntesis y cadenas bien cerrados")
    ll = E.llamadas(t, conocidas=("memo:tc-usar-p", "memo:tc-rgb"))
    chk(ll == [], "llamadas con su número de argumentos y variables declaradas%s" % ("" if not ll else ": %s" % ll[:3]))
    chk(compat.revisar(t) == [], "compatibilidad AutoCAD/ZWCAD: sin errores")
    dest = os.path.join(carpeta, "PIT_ascii.lsp")
    r = subprocess.run([sys.executable, os.path.join(AQUI, "lsp_ascii.py"), FUENTE, dest], capture_output=True, text=True)
    ok = r.returncode == 0 and os.path.exists(dest)
    if ok:
        b = open(dest, "rb").read()
        ok = all(c < 128 for c in b) and b.count(b"\r\n") == b.count(b"\n")
    chk(ok, "copia ASCII con CRLF (para cargar con APPLOAD)")


# ----------------------------------------------------------------------- 2
def cifras(carpeta):
    print("\n2. Cifras")
    cad = CAD(carpeta)
    casos = {"-18 36": -18.36, "18.36": 18.36, "-18,36": -18.36, " 7 ": 7.0, "+2.5": 2.5, "0 45": 0.45,
             "abc": None, "18 36 2": None, "1,2,3": None, "-": None, "18.": None, ".5": None, "": None, "12a": None}
    mal = [(s, cad.f("pit:cifra", s), v) for s, v in casos.items()
           if not ((v is None and cad.f("pit:cifra", s) is None)
                   or (v is not None and cad.f("pit:cifra", s) is not None and abs(cad.f("pit:cifra", s) - v) < 1e-9))]
    chk(not mal, "lee -18 36, 18.36, -18,36; no lee lo que no es cifra%s" % ("" if not mal else ": %s" % mal))
    mt = {"18{\\H0.7x;36}": "18.36", "\\A1;-4\\S^75;": "-4.75", "{\\fArial|b0|i0;12.5}": "12.5",
          "\\A1;7{\\H0.7x;25}": "7.25", "12.5{\\H0.7x;3}": "12.53", "A\\PB": "A B", "{\\C1;9}": "9"}
    mal = [(s, cad.f("pit:limpiar-mtext", s), v) for s, v in mt.items() if cad.f("pit:limpiar-mtext", s) != v]
    chk(not mal, "MTEXT: el decimal más chico (\\H o apilado \\S) pone el punto; quita los demás códigos%s"
        % ("" if not mal else ": %s" % mal))


# ----------------------------------------------------------------------- 3
def escena(carpeta):
    cad = CAD(carpeta)
    e = {}
    e["izq"] = cad.txt(100.0, 200.0, "18 36")                              # a la izquierda: grupo 11 en 0,0
    e["cen"] = cad.txt(148.0, 199.5, "5.20", just=(1, 0, (150.0, 200.0)))   # centrado: se usa el 11
    e["mt"] = cad.mtext(300.0, 200.0, "\\A1;7{\\H0.7x;25}")                   # MTEXT: el 11 es la dirección
    e["ent"] = cad.txt(400.0, 200.0, "12")                                   # entero ...
    e["dec"] = cad.txt(400.0 + 2 * ANCHO + 0.05, 200.3, "5", h=0.6)          # ... y su decimal aparte, más chico
    e["solo"] = cad.txt(500.0, 200.0, "9")                                   # entero sin decimal cerca
    e["mal"] = cad.txt(600.0, 200.0, "PUERTO")
    e["elev"] = cad.txt(700.0, 200.0, "abc", z=-3.5)                          # sin cifra pero con elevación
    e["blq"] = cad.bloque(800.0, 200.0, "3.4")
    cad.punto("OTRA", 100.0, 200.0, -18.36)                                     # ya hay un punto ahí
    return cad, e


def comando(carpeta):
    print("\n3. PIT de punta a punta")
    cad, e = escena(carpeta)
    ruta = os.path.join(carpeta, "sondas.xyz")
    cad.guion = [cuadro(signo="1", exportar="1")]
    cad.selecciones = [lambda r: campo(r[1], 0) in ("TEXT", "MTEXT", "INSERT")]
    cad.responder(ruta)
    chk(cad.correr("c:PIT") == "fin", "corre completo")
    pts = {xyz_de(d) for d in cad.puntos()}
    esperados = {(150.0, 200.0, -5.2), (300.0, 200.0, -7.25), (400.0, 200.0, -12.5), (500.0, 200.0, -9.0),
                 (700.0, 200.0, -3.5), (800.0, 200.0, -3.4)}
    chk(pts == esperados, "puntos en su lugar con Z = -cifra: %s" % sorted(pts - esperados or esperados - pts or ["bien"]))
    chk(not any(abs(p[0]) < 2 and abs(p[1]) < 2 for p in pts),
        "ninguno en el origen (antes: texto a la izquierda y MTEXT)")
    chk((100.0, 200.0, -18.36) not in pts, "no duplica: ya había un punto en 100,200")
    cad2, _e2 = escena(carpeta)
    cad2.guion = [cuadro(signo="1")]
    neg = cad2.txt(900.0, 200.0, "-0 40")
    cad2.selecciones = [lambda r: r[0] == neg]
    cad2.correr("c:PIT")
    chk([xyz_de(d) for d in cad2.puntos()] == [(900.0, 200.0, 0.4)],
        "profundidad: una cifra negativa (sobre el nivel de referencia) da Z positiva")
    chk((400.0, 200.0, -12.0) not in pts and not any(p[2] == -5.0 for p in pts),
        "el entero y su decimal aparte salen como una cifra (12.5), no como dos")
    chk(all(campo(d, 62) == 1 for d in cad.puntos()), "rojos (como antes)")
    chk(cad.marcados == [e["mal"]], "el texto sin cifra queda seleccionado para revisarlo")
    s = cad.texto()
    chk("PIT: 6 puntos en la capa PIT_PUNTOS (Z de -18.36 a -3.40)." in s and "1 cifras con el decimal" in s
        and "1 ya tenían un punto" in s and "1 sin cifra que se pueda leer" in s,
        "el reporte dice puntos, Z mínima y máxima, decimales juntados, duplicados y sin cifra")
    lineas = open(ruta).read().splitlines() if os.path.exists(ruta) else []
    chk(len(lineas) == 7 and all(len(l.split(" ")) == 3 for l in lineas) and "100.000 200.000 -18.360" in lineas,
        "exporta a XYZ con espacios los 7 sondajes leídos (también el que ya tenía punto)")
    chk(cad.marcas == ["inicio", "fin"], "un solo deshacer")
    chk(all(cad.vivo(x) for x in e.values()), "conserva los textos")
    chk(cad.env.get("MEMO_PIT_SIGNO") == "1" and cad.env.get("MEMO_PIT_EXPORTAR") == "1", "recuerda los ajustes")
    foto = cad.vistos[0]
    chk(foto["listas"].get("color") == ["Rojo (como antes)", "Por capa", "Tabla de colores (TCOLOR)"]
        and foto["tiles"].get("capa") == "PIT_PUNTOS" and foto["tiles"].get("juntar") == "1",
        "el cuadro trae los colores, la capa PIT_PUNTOS y Juntar decimal marcado")

    # la siguiente vez: lo recordado; centro del texto, borrar textos, por capa, sin juntar
    env = dict(cad.env)
    cad, e = escena(carpeta)
    cad.env.update(env)
    cad.guion = [cuadro(posicion="1", textos="1", color="1", juntar="0", exportar="0", duplicados="0", capa="SONDAS_PIT")]
    cad.selecciones = [lambda r: campo(r[1], 0) in ("TEXT", "MTEXT")]
    chk(cad.correr("c:PIT") == "fin", "segunda vez: corre completo")
    chk(cad.vistos[0]["tiles"].get("signo") == "1", "el cuadro trae lo de la vez anterior (signo profundidad)")
    pts = {xyz_de(d) for d in cad.puntos("SONDAS_PIT")}
    chk((round(100.0 + 2.5 * ANCHO, 3), 200.5, -18.36) in pts and (round(400.0 + ANCHO, 3), 200.5, -12.0) in pts
        and any(p[2] == -5.0 for p in pts),
        "centro del texto; sin juntar: el 12 es 12 y el 5 es otro punto")
    chk(len(pts) == 7 and all(campo(d, 62) is None for d in cad.puntos("SONDAS_PIT")),
        "sin No duplicar también hace el de 100,200; por capa (sin color propio)")
    chk(not cad.vivo(e["izq"]) and not cad.vivo(e["mt"]) and cad.vivo(e["mal"]),
        "borra los textos usados; el que no tiene cifra se queda")

    # seleccionados antes de escribir PIT (el cuadro los quitaba): los usa sin preguntar
    cad, e = escena(carpeta)
    cad.previa = [e["ent"], e["dec"], e["solo"]]
    cad.guion = [cuadro(signo="1")]
    chk(cad.correr("c:PIT") == "fin" and cad.pedidas == 0
        and sorted(xyz_de(d) for d in cad.puntos()) == [(400.0, 200.0, -12.5), (500.0, 200.0, -9.0)]
        and "3 objetos ya seleccionados" in cad.texto(),
        "usa lo que estaba seleccionado antes de escribir PIT, sin volver a pedirlo")
    chk("Capa de los puntos nuevos:" in cad.dcl, "la casilla dice que la capa es la de los puntos nuevos")

    # sólo cosas que no son texto: dice qué se seleccionó
    cad, e = escena(carpeta)
    cad.guion = [cuadro()]
    cad.selecciones = [lambda r: campo(r[1], 0) == "POINT"]
    cad.correr("c:PIT")
    chk("Ninguno de los 1 objetos seleccionados es texto, MTEXT ni bloque: son 1 POINT" in cad.texto() and not cad.puntos()
        and not cad.marcas, "si no hay textos, dice qué se seleccionó (aquí, un POINT) y no hace nada")
    cad, e = escena(carpeta)
    cad.guion = [cuadro()]
    cad.selecciones = [lambda r: r[0] == e["solo"] or campo(r[1], 0) == "POINT"]
    cad.correr("c:PIT")
    chk("Se ignoran 1 POINT." in cad.texto() and len(cad.puntos()) == 1, "con textos y otras cosas: usa los textos y dice qué ignoró")
    cad, e = escena(carpeta)
    cad.guion = [cuadro()]
    cad.selecciones = [None]
    cad.correr("c:PIT")
    chk("No se seleccionó nada. (Los objetos en capas bloqueadas" in cad.texto(), "nada seleccionado: avisa de las capas bloqueadas")

    # Etiquetas como IXYZ: "Etiquetas..." cierra el cuadro, abre el de etiquetas y lo vuelve a abrir
    cad, e = escena(carpeta)
    cad.guion = [{"cuadro": "pit", "tiles": {"signo": "1"}, "boton": "etq_boton"},
                 {"cuadro": "pit_etq", "tiles": {"etiquetas": "1", "e_altura": "0"}, "acciones": ["accept"], "boton": "cancel"},
                 {"cuadro": "pit", "boton": "etq_boton"},
                 {"cuadro": "pit_etq", "tiles": {"etiquetas": "1"}, "boton": "accept"},
                 cuadro()]
    cad.selecciones = [lambda r: r[0] in (e["ent"], e["dec"], e["solo"])]
    chk(cad.correr("c:PIT") == "fin", "con etiquetas: corre completo")
    v = cad.vistos
    chk([f["cuadro"] for f in v] == ["pit", "pit_etq", "pit", "pit_etq", "pit"], "Etiquetas... abre su cuadro y vuelve al de PIT")
    chk(v[1]["tiles"].get("e_altura") == "0.6" and v[1]["tiles"].get("e_ancho") == "0.7" and v[1]["tiles"].get("e_sep") == "1.2"
        and v[1]["tiles"].get("e_dec") == "2" and v[1]["tiles"].get("e_estilo") == "MONOTXT4" and v[1]["tiles"].get("e_capa") == "ETIQUETAS_Z",
        "el cuadro de etiquetas trae los mismos valores de inicio que el de IXYZ")
    chk("altura debe ser mayor" in v[1]["despues"]["tiles"].get("aviso", "") and v[2]["tiles"].get("etiquetas") == "0",
        "altura 0: avisa y no cierra; Cancelar no cambia nada")
    chk(v[2]["tiles"].get("signo") == "1" and v[4]["tiles"].get("etiquetas") == "1",
        "al volver, el cuadro de PIT conserva lo que ya se había cambiado y la casilla Anotar queda marcada")
    et = [d for _e, d, _x, vivo in cad.ents if vivo and campo(d, 0) == "TEXT" and campo(d, 8) == "ETIQUETAS_Z"]
    pts = {xyz_de(d)[:2]: d for d in cad.puntos()}
    bien = len(et) == 2 and all(
        campo(t, 11)[0] in (400.0, 500.0) and abs(campo(t, 11)[1] - 198.8) < 1e-9 and campo(t, 11)[2] == 0.0
        and campo(t, 40) == 0.6 and campo(t, 41) == 0.7 and campo(t, 72) == 1 and campo(t, 73) == 0
        and campo(t, 7) == "Standard" and campo(t, 62) == 1 for t in et)
    chk(bien and sorted(campo(t, 1) for t in et) == ["-12.50", "-9.00"],
        "una etiqueta por punto nuevo, como IXYZ: 1.2 abajo, Z 0, altura 0.6, ancho 0.7, 2 decimales, color del punto, capa ETIQUETAS_Z")
    chk("Estilo de etiqueta MONOTXT4 no encontrado; se utilizara Standard." in cad.texto()
        and "Cada punto nuevo con su etiqueta en la capa ETIQUETAS_Z." in cad.texto(),
        "si falta el estilo usa Standard y lo dice; el reporte dice la capa de las etiquetas")
    cad2, e2 = escena(carpeta)
    cad2.env.update(cad.env)
    cad2.guion = [{"cuadro": "pit", "boton": "etq_boton"},
                  {"cuadro": "pit_etq", "tiles": {"e_abs": "1", "e_z": "1", "e_una": "0", "e_dec": "1"}, "boton": "accept"},
                  cuadro()]
    cad2.selecciones = [lambda r: r[0] == e2["solo"]]
    cad2.correr("c:PIT")
    et = [d for _e, d, _x, vivo in cad2.ents if vivo and campo(d, 0) == "TEXT" and campo(d, 8) == "PIT_PUNTOS"]
    chk(cad2.vistos[0]["tiles"].get("etiquetas") == "1" and len(et) == 1 and campo(et[0], 1) == "9.0" and campo(et[0], 11)[2] == -9.0,
        "recuerda Anotar; valor absoluto, a la elevación del punto, 1 decimal, en la capa de los puntos")

    # Cancelar
    cad, e = escena(carpeta)
    cad.guion = [{"cuadro": "pit", "boton": "cancel"}]
    chk(cad.correr("c:PIT") == "fin" and not cad.puntos() and not cad.marcas and cad.pedidas == 0,
        "Cancelar: no pide selección ni hace nada")

    # Siempre la cifra: el texto con elevación pero sin cifra no da punto
    cad, e = escena(carpeta)
    cad.guion = [cuadro(zfuente="1")]
    cad.selecciones = [lambda r: r[0] in (e["elev"], e["izq"])]
    cad.correr("c:PIT")
    chk(not cad.puntos() and cad.marcados == [e["elev"]],
        "Z siempre de la cifra: el texto elevado sin cifra no da punto (queda seleccionado)")

    # Color por tabla (TCOLOR): usa memo:tc-rgb
    cad, e = escena(carpeta)
    cad.L.ev(cad.L.leer("(defun memo:tc-usar-p () T)")[0])
    cad.L.ev(cad.L.leer("(defun memo:tc-rgb (z) (if (< z -6.0) '(0 0 255) '(255 255 0)))")[0])
    cad.guion = [cuadro(color="2", signo="1")]
    cad.selecciones = [lambda r: r[0] in (e["ent"], e["dec"], e["blq"])]
    cad.correr("c:PIT")
    tc = {xyz_de(d)[2]: campo(d, 420) for d in cad.puntos()}
    chk(tc == {-12.5: 255, -3.4: 255 * 65536 + 255 * 256}, "color de la tabla de colores por la Z de cada punto")


# ----------------------------------------------------------------------- 4
def costo(carpeta):
    print("\n4. Muchos textos")

    def correr(n):
        cad = CAD(carpeta)
        for k in range(n):
            x, y = 10.0 * (k % 50), 10.0 * (k // 50)
            cad.txt(x, y, str(k % 30))
            cad.txt(x + len(str(k % 30)) * ANCHO + 0.05, y + 0.3, str(k % 7), h=0.6)
        cad.guion = [cuadro()]
        cad.selecciones = [lambda r: True]
        t0 = time.time()
        cad.correr("c:PIT")
        return time.time() - t0, len(cad.puntos())
    t1, n1 = correr(300)
    t2, n2 = correr(1200)
    chk(n1 == 300 and n2 == 1200, "cada entero con su decimal: %d y %d puntos" % (n1, n2))
    chk(t2 < 7 * t1, "4 veces más textos tarda %.1f veces más (%.2f s y %.2f s)" % (t2 / t1, t1, t2))


def main():
    carpeta = tempfile.mkdtemp(prefix="pit_")
    try:
        print("PIT 6.1: %s" % os.path.relpath(LSP, RAIZ))
        archivo(carpeta)
        cifras(carpeta)
        comando(carpeta)
        costo(carpeta)
    finally:
        shutil.rmtree(carpeta, ignore_errors=True)
    print("\n" + ("TODO BIEN" if not FALLAS else "FALLARON %d:\n  - %s" % (len(FALLAS), "\n  - ".join(FALLAS))))
    return 1 if FALLAS else 0


if __name__ == "__main__":
    sys.exit(main())
