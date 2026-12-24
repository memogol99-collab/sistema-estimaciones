# -*- coding: utf-8 -*-
"""
Prueba de las ortofotos (fuente/ORTO_Ortofotos.lsp, IORTO y RORTO) sin AutoCAD.

0) Que AutoCAD lo pueda cargar: paréntesis y formas especiales (setq, if,
   defun, lambda, cond...) bien armadas; minilisp es más tolerante.
1) Las funciones de cálculo del LISP REAL, con minilisp: números, ventana de
   píxeles, polígono recortado, archivo de mundo, colocación desde el
   GeoTransform o el archivo de mundo y lectura de lo que dice gdalinfo.
2) Si hay GDAL (gdal_translate, gdalwarp, gdalinfo) y python-gdal con numpy:
   crea ortofotos de prueba, corre la MISMA línea de comandos que arma el
   LISP (sólo se cambia cmd.exe por bash) y compara píxel por píxel con la
   original, la máscara del polígono y la georreferencia.

    python3 herramientas/probar_orto.py
"""
import math
import ntpath
import os
import re
import shutil
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from minilisp import Lisp, Sym, T  # noqa: E402

LSP = os.path.join(os.path.dirname(AQUI), "fuente", "ORTO_Ortofotos.lsp")
# la copia del bundle (MemoPRO 3.2.13): la de fuente en ANSI y CRLF, con el encabezado del generador
BUNDLE = os.path.join(os.path.dirname(AQUI), "MemoPRO.bundle", "Contents", "LISP", "Topografia", "ORTO_Ortofotos.lsp")
# Lo que se entrega es la copia en ASCII (herramientas/lsp_ascii.py): es la
# que se carga en minilisp para todas las pruebas.
ENTREGA = os.path.join(tempfile.gettempdir(), "probar_orto_ORTO_Ortofotos.lsp")
FALLAS = []
ENV = {}


def ver(desc, ok, detalle=""):
    print(("  ok    " if ok else "  FALLA ") + desc + ("" if ok else "  -> " + str(detalle)))
    if not ok:
        FALLAS.append(desc)


def cerca(a, b, tol=1e-6):
    if isinstance(a, (list, tuple)):
        return len(a) == len(b) and all(cerca(x, y, tol) for x, y in zip(a, b))
    return abs(a - b) <= tol * max(1.0, abs(b))


def vl_string_position(codigo, s, inicio=None, desde_fin=None):
    i = s.rfind(chr(codigo)) if desde_fin else s.find(chr(codigo), inicio or 0)
    return i if i >= 0 else None


def lisp():
    L = Lisp()
    B = L.builtins
    B[Sym("STRCASE")] = lambda s, low=None: s.lower() if low else s.upper()
    B[Sym("VL-FILENAME-EXTENSION")] = lambda r: os.path.splitext(r.replace("\\", "/"))[1] or None
    B[Sym("CADDDR")] = lambda l: l[3] if l and len(l) > 3 else None
    B[Sym("VL-STRING-POSITION")] = vl_string_position
    B[Sym("VL-FILENAME-BASE")] = lambda r: ntpath.splitext(ntpath.basename(r))[0]
    B[Sym("VL-FILENAME-DIRECTORY")] = ntpath.dirname
    B[Sym("GETENV")] = lambda k: ENV.get(k.upper())
    B[Sym("SETENV")] = lambda k, v: ENV.__setitem__(k.upper(), v) or v
    L.cargar(ENTREGA)
    return L


# ---------------------------------------------------------------- estructura
# minilisp es tolerante (un ")" de más lo ignora); AutoCAD no: un paréntesis
# de más o un (if a b c d) da "error de sintaxis" al cargar. Esto lo revisa
# como lo haría AutoCAD, antes de probar las cuentas.
def estructura():
    import lispestricto
    import lsp_ascii
    print("Estructura del archivo (como la lee AutoCAD)")
    texto = open(LSP, encoding="utf-8").read()
    p = lispestricto.estructura(texto)
    ver("paréntesis y formas especiales (setq, if, defun, lambda, cond...)", not p, "; ".join(p))
    if not p:
        p = lispestricto.llamadas(texto)
        ver("número de argumentos de cada llamada y variables declaradas", not p, "; ".join(p))
    # la copia que se entrega: sólo ASCII, mismas cadenas, misma estructura
    r = subprocess.run([sys.executable, os.path.join(AQUI, "lsp_ascii.py"), LSP, ENTREGA],
                       capture_output=True, text=True)
    ver("copia ASCII para entregar (los acentos no se dañan al copiarla)", r.returncode == 0, r.stderr[-300:])
    if r.returncode == 0:
        crudo = open(ENTREGA, "rb").read()
        ascii_ = crudo.decode("ascii")
        ver("la copia sólo tiene ASCII y CRLF", b"\r\n" in crudo and b"\n" not in crudo.replace(b"\r\n", b""), "")
        ver("la copia tiene las mismas cadenas que el original",
            lsp_ascii.cadenas(ascii_) == lsp_ascii.cadenas(texto), "")
        p = lispestricto.estructura(ascii_) + lispestricto.llamadas(ascii_)
        ver("la copia pasa la misma revisión", not p, "; ".join(p))
    nombres = re.findall(r"(?im)^\(defun (c:\w+)", texto)
    ver("comandos IORTO y RORTO definidos", {"c:IORTO", "c:RORTO"} <= set(nombres), nombres)
    try:
        texto.encode("cp1252")
        ok = True
    except UnicodeEncodeError as e:
        ok = e
    ver("se puede guardar en Windows-1252 (acentos en AutoCAD)", ok is True, ok)


# ---------------------------------------------------------------- funciones
def puras(L):
    print("Funciones de cálculo del LISP")
    f = lambda *a: L.llamar(*a)  # noqa: E731
    red = "\\\\10.10.3.170\\Pr_ObrasPublicas\\02_Proyectos por ZUZR\\ORTO 2024.jp2"
    ver("recurso de una ruta de red", f("ORTO:RECURSO-RED", red) == "\\\\10.10.3.170\\Pr_ObrasPublicas",
        f("ORTO:RECURSO-RED", red))
    ver("recurso de \\\\servidor\\recurso", f("ORTO:RECURSO-RED", "\\\\srv\\datos") == "\\\\srv\\datos",
        f("ORTO:RECURSO-RED", "\\\\srv\\datos"))
    ver("ruta local no es de red", f("ORTO:RECURSO-RED", "D:\\Memo\\x.jp2") is None, f("ORTO:RECURSO-RED", "D:\\x"))
    ENV.clear()
    for d in ("D:\\Ortos", "E:\\copias\\", "d:\\ortos\\", "F:\\a", "G:\\b", "H:\\c", "I:\\d"):
        f("ORTO:RECORDAR-CARPETA", d)
    ver("carpetas recordadas: la última primero, sin repetir, hasta 5",
        f("ORTO:OTRAS-CARPETAS") == ["I:\\d\\", "H:\\c\\", "G:\\b\\", "F:\\a\\", "d:\\ortos\\"],
        f("ORTO:OTRAS-CARPETAS"))
    ENV.clear()
    ver("sin carpetas recordadas", f("ORTO:OTRAS-CARPETAS") is None, f("ORTO:OTRAS-CARPETAS"))
    for txt, val in (("575000.12", 575000.12), ("-0.25", -0.25), ("1.2345e-05", 1.2345e-05),
                     ("0,25", 0.25), (" 3.1E+07 ", 3.1e7), ("2121000", 2121000.0)):
        ver("orto:numero %r" % txt, cerca(f("ORTO:NUMERO", txt), val), f("ORTO:NUMERO", txt))
    for x, txt in ((575000.125, "575000.125"), (0.25, "0.25"), (-0.25, "-0.25"), (5, "5"),
                   (1e-05, "0.00001"), (-0.0, "0"), (2120775.0, "2120775")):
        ver("orto:num %r" % x, f("ORTO:NUM", x) == txt, f("ORTO:NUM", x))
    ver("archivos de mundo de .jp2", f("ORTO:MUNDOS", "C:\\o\\ORTO 2024.jp2") ==
        ["C:\\o\\ORTO 2024.j2w", "C:\\o\\ORTO 2024.jp2w", "C:\\o\\ORTO 2024.wld"], f("ORTO:MUNDOS", "C:\\o\\ORTO 2024.jp2"))
    ver("archivos de mundo de .TIF", f("ORTO:MUNDOS", "x.TIF")[0] == "x.tfw", f("ORTO:MUNDOS", "x.TIF"))
    ver("archivos de mundo de .jpeg", f("ORTO:MUNDOS", "x.jpeg")[0] == "x.jgw", f("ORTO:MUNDOS", "x.jpeg"))

    # colocación: archivo de mundo <-> GeoTransform, con giro
    a = math.radians(30)
    gt = [1000.0, 0.4 * math.cos(a), 0.4 * math.sin(a), 2000.0, 0.4 * math.sin(a), -0.4 * math.cos(a)]
    h = 900
    ins, u, v = f("ORTO:DESDE-GT", gt, h)
    ul = f("ORTO:PUNTO", [0, h], ins, u, v)
    ver("GeoTransform -> esquina superior izquierda", cerca(ul, [gt[0], gt[3]]), ul)
    m = f("ORTO:MUNDO", ins, u, v, h)
    ver("archivo de mundo: centro del primer píxel",
        cerca(m[4:], [gt[0] + gt[1] / 2 + gt[2] / 2, gt[3] + gt[4] / 2 + gt[5] / 2]), m)
    ver("archivo de mundo -> misma colocación", cerca(f("ORTO:DESDE-MUNDO", m, h), [ins, u, v]),
        f("ORTO:DESDE-MUNDO", m, h))
    ver("con giro no se guarda georreferencia interna", f("ORTO:NORTE-P", u, v) is None)
    ver("sin giro sí", f("ORTO:NORTE-P", [0.25, 0.0], [0.0, 0.25]) is not None)

    # ventana de píxeles
    ins, u, v, w, h = [575000.0, 2120775.0], [0.25, 0.0], [0.0, 0.25], 1200, 900
    r = f("ORTO:VENTANA", [[575050.3, 2120800.1], [575210.7, 2120790.4], [575150.0, 2120980.5]], ins, u, v, w, h)
    ver("ventana de un triángulo", r[:5] == [201, 78, 642, 761, 61], r[:5])
    r = f("ORTO:VENTANA", [[574990.0, 2120700.0], [575100.0, 2120760.0], [575120.0, 2120850.0]], ins, u, v, w, h)
    ver("polígono que se sale: se recorta al borde", r is not None and min(min(p) for p in r[5]) >= -1e-9, r)
    ver("polígono fuera de la imagen", f("ORTO:VENTANA", [[0, 0], [10, 0], [10, 10]], ins, u, v, w, h) is None)
    r = f("ORTO:VENTANA", [[574000.0, 2120000.0], [576000.0, 2120000.0], [576000.0, 2122000.0], [574000.0, 2122000.0]],
          ins, u, v, w, h)
    ver("polígono que cubre todo = imagen completa", r[:5] == [0, 0, 1200, 900, 0], r[:5])
    ver("polígono exacto en píxeles enteros (sin píxel de más)",
        f("ORTO:VENTANA", [[575000.0 + 0.25 * 10, 2120775.0 + 0.25 * 20], [575000.0 + 0.25 * 30, 2120775.0 + 0.25 * 20],
                           [575000.0 + 0.25 * 30, 2120775.0 + 0.25 * 50]], ins, u, v, w, h)[:5] == [10, 850, 20, 30, 20])
    lin = f("ORTO:CSV", [[0.0, 0.0], [10.5, 0.0], [10.5, 3.25]])
    ver("polígono CSV/WKT", lin == ["id,WKT", '1,"POLYGON ((0 0,10.5 0,10.5 3.25,0 0))"'], lin)


# ---------------------------------------------------------------- con GDAL
# ------------------------------------------------- búsqueda del archivo
# AutoCAD simulado: la imagen del dibujo, qué archivos existen, qué unidades
# de red hay, qué dice AutoCAD de dónde la encontró y un reloj (DATE) que
# avanza 21 s si se consulta la ruta de red que no responde.
RED = "\\\\10.10.3.170\\Pr_ObrasPublicas\\02_Proyectos por ZUZR\\Administracion 2024-2027\\ORTOFOTO GENERAL MANZANILLO 2024.jp2"
NOM = "ORTOFOTO GENERAL MANZANILLO 2024.jp2"
DWG = "D:\\Memo Trabajo\\PUENTES BARRIO 5\\"


def buscar(L, existen=(), autocad=(), unidades=(), proyecto=(), carpetas=(), lenta=False, cargada=1,
           elegido=None, otras=None, guardada=RED, fso=True):
    G, B = L.glob, L.builtins
    consultas, salida, dialogo = [], [], []
    ENV.clear()
    if otras:
        ENV["MEMO_ORTO_OTRAS"] = otras
    G[Sym("*SYSVAR-DWGPREFIX*")] = DWG
    G[Sym("*SYSVAR-DATE*")] = 2461397.5

    def existe(r):
        consultas.append(r)
        if r == guardada and lenta:
            G[Sym("*SYSVAR-DATE*")] += 21.0 / 86400
        return T if r in existen else None

    defs = {"IMG": [("DOT", 0, "IMAGE"), ("DOT", 340, "DEF")],
            "DEF": [("DOT", 0, "IMAGEDEF"), ("DOT", 1, guardada), ("DOT", 280, cargada)]}
    simulado = [
        (G, "ORTO:EXISTE", existe),
        (G, "ORTO:RUTAS-AUTOCAD", lambda img, d, g: list(autocad) or None),
        (G, "ORTO:CARPETAS-PROYECTO", lambda: list(proyecto) or None),
        (G, "ORTO:UNIDADES", lambda: [list(u) for u in unidades] or None),
        (G, "ORTO:CARPETA-EXISTE", lambda r: T if r in carpetas else None),
        (G, "ORTO:HAY-FSO", lambda: T if fso else None),
        (B, "ENTGET", lambda e: defs[e]),
        (B, "FINDFILE", lambda r: ("C:\\Soporte\\" + r) if ("C:\\Soporte\\" + r) in existen else None),
        (B, "GETFILED", lambda *a: dialogo.append(a) or elegido),
        (B, "PRINC", lambda *a: (salida.append(a[0]) or a[0]) if a else None),
    ]
    antes = [(d, n, d.get(Sym(n))) for d, n, _ in simulado]
    try:
        for d, n, fn in simulado:
            d[Sym(n)] = fn
        r = L.llamar("ORTO:RUTA-IMAGEN", "IMG")
    finally:
        for d, n, fn in antes:
            if fn is None:
                d.pop(Sym(n), None)
            else:
                d[Sym(n)] = fn
    return r, consultas, "".join(s for s in salida if isinstance(s, str)), dialogo


def busqueda(L):
    print("Búsqueda del archivo de la ortofoto (RORTO)")
    f = lambda *a: L.llamar(*a)  # noqa: E731
    sub = "\\02_Proyectos por ZUZR\\Administracion 2024-2027\\" + NOM
    ver("ruta de red sin el servidor", f("ORTO:SIN-SERVIDOR", RED) == "\\Pr_ObrasPublicas" + sub,
        f("ORTO:SIN-SERVIDOR", RED))
    ver("ruta local: no es de red", f("ORTO:SIN-SERVIDOR", "D:\\x.jp2") is None)
    ver("carpeta como prefijo (sin distinguir mayúsculas)",
        [f("ORTO:PREFIJO-P", a, b) for a, b in (("\\A", "\\a\\b"), ("\\A", "\\AB\\c"), ("\\A\\b", "\\A"), ("\\A", "\\A"))]
        == [T, None, None, T])
    uni = [["P", "\\Pr_ObrasPublicas"], ["Q", "\\PR_OBRASPUBLICAS\\02_proyectos por zuzr"],
           ["R", "\\Pr_ObrasPublicas2"], ["S", "\\Otro"]]
    ver("unidades mapeadas al recurso o a una subcarpeta (y no a otro parecido)",
        f("ORTO:POR-UNIDADES", RED, uni) == ["P:" + sub, "Q:\\Administracion 2024-2027\\" + NOM],
        f("ORTO:POR-UNIDADES", RED, uni))
    ver("orden de búsqueda: AutoCAD, dibujo, recordadas, proyecto, unidades",
        f("ORTO:CANDIDATOS", RED, ["X:\\a.jp2"], DWG, ["E:\\c\\"], ["F:\\p\\"], [["P", "\\Pr_ObrasPublicas"]]) ==
        ["X:\\a.jp2", DWG + NOM, "E:\\c\\" + NOM, "F:\\p\\" + NOM, "P:" + sub],
        f("ORTO:CANDIDATOS", RED, ["X:\\a.jp2"], DWG, ["E:\\c\\"], ["F:\\p\\"], [["P", "\\Pr_ObrasPublicas"]]))
    ver("ruta guardada relativa: primero junto al dibujo",
        f("ORTO:CANDIDATOS", "ortos\\x.jp2", None, DWG, None, None, None) == [DWG + "ortos\\x.jp2", DWG + "x.jp2"],
        f("ORTO:CANDIDATOS", "ortos\\x.jp2", None, DWG, None, None, None))

    r, c, s, d = buscar(L, existen={"P:\\Ortos\\" + NOM}, autocad=["P:\\Ortos\\" + NOM])
    ver("usa donde AutoCAD encontró la imagen, sin tocar la red", r == "P:\\Ortos\\" + NOM and RED not in c
        and "Se usa el archivo en: P:\\Ortos\\" in s, (r, c, s))
    r, c, s, d = buscar(L, existen={"P:" + sub}, unidades=[["P", "\\Pr_ObrasPublicas"]], lenta=True)
    ver("la encuentra por la unidad mapeada sin esperar a la IP", r == "P:" + sub and RED not in c, (r, c))
    r, c, s, d = buscar(L, existen={DWG + NOM, RED})
    ver("copia en la carpeta del dibujo: no espera a la red", r == DWG + NOM and RED not in c, (r, c))
    r, c, s, d = buscar(L, existen={"C:\\Soporte\\" + NOM})
    ver("en las rutas de búsqueda (findfile)", r == "C:\\Soporte\\" + NOM and RED not in c, (r, c))
    r, c, s, d = buscar(L, existen={RED})
    ver("red que responde: la ruta guardada, sin avisos ni diálogo",
        r == RED and c[-1] == RED and not d and "Se usa" not in s, (r, c, s, d))

    eleg = "E:\\Copias ortos\\" + NOM
    r, c, s, d = buscar(L, lenta=True, elegido=eleg)
    ver("red que no responde: lo dice con el tiempo esperado",
        "La carpeta de red \\\\10.10.3.170\\Pr_ObrasPublicas no respondió (se esperó 21 s)" in s, s)
    ver("y que AutoCAD sí la tiene cargada (Encontrado en)", "AutoCAD sí tiene la imagen cargada" in s
        and "Encontrado en" in s, s)
    ver("el diálogo abre en la carpeta del dibujo, sólo .jp2", d and d[0][1] == DWG + NOM and d[0][2] == "jp2", d)
    ver("devuelve el archivo elegido y recuerda su carpeta",
        r == eleg and ENV.get("MEMO_ORTO_OTRAS") == "E:\\Copias ortos\\", (r, ENV))
    r, c, s, d = buscar(L, existen={eleg}, lenta=True, otras="E:\\Copias ortos\\")
    ver("la siguiente vez la toma de la carpeta recordada, sin esperar ni preguntar",
        r == eleg and RED not in c and not d, (r, c, d))
    r, c, s, d = buscar(L, otras="E:\\Copias ortos\\;F:\\Ortos\\")
    ver("el diálogo abre en la última carpeta recordada", d and d[0][1] == "E:\\Copias ortos\\" + NOM, d)
    r, c, s, d = buscar(L)
    ver("sin acceso al recurso de red: lo dice", r is None and
        "No se puede entrar a \\\\10.10.3.170\\Pr_ObrasPublicas" in s and d, (r, s))
    r, c, s, d = buscar(L, carpetas={"\\\\10.10.3.170\\Pr_ObrasPublicas\\"})
    ver("carpeta que no existe: lo dice",
        "No existe la carpeta \\\\10.10.3.170\\Pr_ObrasPublicas\\02_Proyectos por ZUZR\\Administracion 2024-2027" in s, s)
    r, c, s, d = buscar(L, carpetas={"\\\\10.10.3.170\\Pr_ObrasPublicas\\",
                                     "\\\\10.10.3.170\\Pr_ObrasPublicas\\02_Proyectos por ZUZR\\Administracion 2024-2027"})
    ver("archivo que no está en su carpeta: lo dice", "La carpeta existe, pero el archivo no está ahí" in s, s)
    r, c, s, d = buscar(L, cargada=0, fso=False)
    ver("imagen no cargada y sin FileSystemObject: lo dice",
        "AutoCAD tampoco la tiene cargada" in s and "FileSystemObject" in s, s)
    ver("cancelar el diálogo: no hay archivo", r is None and d)
    loc = "E:\\Ortos\\" + NOM
    r, c, s, d = buscar(L, guardada=loc, existen={loc, DWG + NOM})
    ver("ruta guardada local: se prueba primero y se usa", r == loc and c[0] == loc and "Se usa" not in s, (r, c))
    r, c, s, d = buscar(L, guardada=loc, existen={DWG + NOM})
    ver("ruta guardada local que no existe: se busca la copia", r == DWG + NOM and c.count(loc) == 1, (r, c))
    r, c, s, d = buscar(L, guardada=loc, carpetas={"E:\\Ortos"})
    ver("ruta guardada local que no aparece: se prueba una sola vez y se dice por qué",
        r is None and c.count(loc) == 1 and "no respondió" not in s and "el archivo no está ahí" in s, (r, c, s))
    r, c, s, d = buscar(L, guardada="P:\\Ortos\\" + NOM, unidades=[["P", "\\Pr_ObrasPublicas"]],
                        existen={DWG + NOM, "P:\\Ortos\\" + NOM})
    ver("ruta guardada en unidad de red: va al final", r == DWG + NOM and "P:\\Ortos\\" + NOM not in c, (r, c))
    ver("¿de red?", [f("ORTO:DE-RED-P", x, [["p", "\\A"]]) for x in (RED, "P:\\x", "D:\\x", "x.jp2")]
        == [T, T, None, None])

    ver("misma imagen", f("ORTO:OTRA-IMAGEN-P", 10000, 8000, 10000, 8000) is None)
    ver("misma imagen vista a menor resolución", f("ORTO:OTRA-IMAGEN-P", 2501, 2001, 10001, 8001) is None)
    ver("otra imagen (otro tamaño)", f("ORTO:OTRA-IMAGEN-P", 10000, 8000, 12000, 9000) == T)
    ver("otra imagen (girada)", f("ORTO:OTRA-IMAGEN-P", 8000, 10000, 10000, 8000) == T)


def hay_gdal():
    if not all(shutil.which(x) for x in ("gdal_translate", "gdalwarp", "gdalinfo")):
        return False
    try:
        import numpy  # noqa: F401
        from osgeo import gdal  # noqa: F401
        return True
    except ImportError:
        return False


def bash(linea_windows):
    """La línea que arma el LISP para cmd.exe, corrida en bash (bin = ""): sin
    el título de la ventana, y la hora con date en vez de time /t."""
    linea = linea_windows
    if linea.startswith("title "):
        linea = linea[linea.index(" & ") + 3:]
    for exe in ("gdal_translate", "gdalwarp", "gdalinfo"):
        linea = linea.replace('"%s.exe"' % exe, exe)
    linea = linea.replace(" time /t ", " date +%H:%M ")
    return subprocess.run(["bash", "-c", linea], capture_output=True, text=True)


def con_gdal(L, tmp):
    import numpy as np
    from osgeo import gdal, ogr, osr
    gdal.UseExceptions()
    f = lambda *a: L.llamar(*a)  # noqa: E731
    print("Recorte con GDAL (la línea de comandos del LISP)")
    rng = np.random.default_rng(7)
    W, H = 1200, 900
    srs = osr.SpatialReference()
    srs.ImportFromEPSG(32613)

    def crear(nombre, bandas, alfa=False):
        ruta = os.path.join(tmp, nombre)
        opc = [] if alfa or bandas != 4 else ["ALPHA=UNSPECIFIED"]      # RGBI: la 4a banda NO es transparencia
        d = gdal.GetDriverByName("GTiff").Create(ruta, W, H, bandas, gdal.GDT_Byte, opc)
        d.SetGeoTransform((575000.0, 0.25, 0.0, 2121000.0, 0.0, -0.25))
        d.SetProjection(srs.ExportToWkt())
        for b in range(bandas):
            a = rng.integers(0, 256, (H, W), dtype=np.uint8)
            if alfa and b == bandas - 1:
                a[:] = 255
                a[:200, :] = 0
                d.GetRasterBand(b + 1).SetColorInterpretation(gdal.GCI_AlphaBand)
            d.GetRasterBand(b + 1).WriteArray(a)
        d = None
        return ruta

    src = {"rgb": crear("rgb.tif", 3), "rgba": crear("rgba.tif", 4, alfa=True), "gris": crear("gris.tif", 1),
           "rgbi": crear("rgbi.tif", 4)}
    src["jp2"] = os.path.join(tmp, "ORTOFOTO GENERAL 2024.jp2")      # con espacios, como la de la red
    gdal.Translate(src["jp2"], src["rgb"], format="JP2OpenJPEG", creationOptions=["REVERSIBLE=YES", "QUALITY=100"])

    # la ortofoto original no se toca: mismos bytes, misma fecha y nada nuevo a su lado
    def huella(ruta):
        import hashlib
        return hashlib.sha256(open(ruta, "rb").read()).hexdigest(), os.stat(ruta).st_mtime_ns
    LADOS = (".aux.xml", ".ovr", ".msk")
    originales = {s: (huella(s), [x for x in LADOS if os.path.exists(s + x)]) for s in src.values()}

    # lo que dice gdalinfo, leído por el LISP
    infos = {}
    for k, s in src.items():
        sal = os.path.join(tmp, "info_%s.txt" % k)
        bash(f("ORTO:LINEA-INFO", "", None, s, sal))
        infos[k] = f("ORTO:INFO-DE-LINEAS", open(sal).read().splitlines())
    ver("gdalinfo JP2: tamaño, 3 bandas, georreferencia y el driver que la lee",
        infos["jp2"] == [1200, 900, 3, None, "Byte", [575000.0, 0.25, 0.0, 2121000.0, 0.0, -0.25], "JP2OpenJPEG"],
        infos["jp2"])
    ver("gdalinfo TIF: driver GTiff", infos["rgb"][6] == "GTiff", infos["rgb"])
    ver("gdalinfo RGBA: 3 bandas + transparencia", infos["rgba"][2:5] == [3, Sym("T"), "Byte"], infos["rgba"])
    ver("gdalinfo gris: 1 banda", infos["gris"][2] == 1, infos["gris"])
    ver("gdalinfo RGBI: 4 bandas sin transparencia", infos["rgbi"][2:4] == [4, None], infos["rgbi"])
    girada = os.path.join(tmp, "girada.tif")
    gdal.Translate(girada, src["rgb"], creationOptions=["TFW=YES"])
    d = gdal.Open(girada, gdal.GA_Update)
    gt_g = (575000.123, 0.2165, -0.125, 2121000.0, 0.125, 3.1e-07)
    d.SetGeoTransform(gt_g)
    d = None
    gdal.Translate(os.path.join(tmp, "girada2.tif"), girada, creationOptions=["TFW=YES"])
    sal = os.path.join(tmp, "info_g.txt")
    bash(f("ORTO:LINEA-INFO", "", None, girada, sal))
    ig = f("ORTO:INFO-DE-LINEAS", open(sal).read().splitlines())
    ver("gdalinfo girada (GeoTransform con exponente)", ig and cerca(ig[5], list(gt_g)), ig)
    m = f("ORTO:MUNDO-DE-LINEAS", open(os.path.join(tmp, "girada2.tfw")).read().splitlines())
    ver("archivo .tfw de GDAL = misma colocación que su GeoTransform",
        cerca(f("ORTO:DESDE-MUNDO", m, H), f("ORTO:DESDE-GT", list(gt_g), H)), (m, gt_g))
    png = os.path.join(tmp, "sin_georef.png")
    gdal.Translate(png, src["rgb"], format="PNG", creationOptions=["WORLDFILE=NO"])
    for x in os.listdir(tmp):
        if x.startswith("sin_georef.png.aux"):
            os.remove(os.path.join(tmp, x))
    bash(f("ORTO:LINEA-INFO", "", None, png, sal))
    ver("gdalinfo PNG sin georreferencia", f("ORTO:INFO-DE-LINEAS", open(sal).read().splitlines())[5] is None)

    pent = [[575050.3, 2120800.1], [575210.7, 2120790.4], [575260.2, 2120900.9], [575150.0, 2120980.5], [575020.0, 2120920.0]]
    borde = [[574990.0, 2120700.0], [575100.0, 2120760.0], [575120.0, 2120850.0]]
    norte = ([575000.0, 2120775.0], [0.25, 0.0], [0.0, 0.25])
    a = math.radians(30)
    s = 0.4
    gir = ([1000.0, 2000.0], [s * math.cos(a), s * math.sin(a)], [-s * math.sin(a), s * math.cos(a)])

    def dib(c, b):
        return f("ORTO:PUNTO", [c, b], *gir)
    pgir = [dib(100.2, 100.7), dib(700.4, 150.1), dib(900.9, 600.3), dib(300.5, 800.8)]
    casos = [
        ("JP2 -> TIF sin pérdida", "jp2", norte, pent, ".tif", None),
        ("JP2 -> JP2 sin pérdida", "jp2", norte, pent, ".jp2", None),
        ("JP2 -> JP2 comprimido", "jp2", norte, pent, ".jp2", Sym("T")),
        ("JP2 -> PNG", "jp2", norte, pent, ".png", None),
        ("JP2 -> JPG", "jp2", norte, pent, ".jpg", None),
        ("TIF que se sale del borde", "rgb", norte, borde, ".tif", None),
        ("TIF RGBA (transparencia de origen)", "rgba", norte, pent, ".tif", None),
        ("TIF gris -> TIF", "gris", norte, pent, ".tif", None),
        ("TIF gris -> PNG", "gris", norte, pent, ".png", None),
        ("TIF RGBI -> TIF (sólo RGB)", "rgbi", norte, pent, ".tif", None),
        ("girada 30° -> TIF", "rgb", gir, pgir, ".tif", None),
        ("girada 30° -> JP2", "jp2", gir, pgir, ".jp2", None),
    ]
    bit_prob = []
    for n, (nombre, k, (ins, u, v), pts, ext, cmp) in enumerate(casos):
        inf = infos[k]
        win = f("ORTO:VENTANA", pts, ins, u, v, inf[0], inf[1])
        c0, r0, xs, ys, b0, loc = win
        trab = os.path.join(tmp, "t%d" % n) + "/"
        os.makedirs(trab)
        with open(trab + "poligono.csv", "w") as fh:
            fh.write("\n".join(f("ORTO:CSV", loc)) + "\n")
        ni = f("ORTO:PUNTO", [c0, b0], ins, u, v)
        ullr = f("ORTO:ULLR", ni, u, v, xs, ys) if f("ORTO:NORTE-P", u, v) else None
        out = trab + "SALIDA RECORTE" + ext
        linea = f("ORTO:LINEA-RECORTE", "", None, src[k], trab, win, f("ORTO:OPCIONES", ext, inf[2], cmp, ullr),
                  out, trab + "gdal.log")
        r = bash(linea)
        if not os.path.exists(out):
            ver(nombre, False, r.stderr[-600:] + open(trab + "gdal.log").read()[-600:])
            continue
        log = open(trab + "gdal.log").read()
        res = f("ORTO:BITACORA", log.splitlines())
        horas = res[4] or []
        if not (res[0] == 3 and res[1] is None and res[2] is None and res[3] is None
                and [h[1] for h in horas] == [1, 2, 3] and all(re.fullmatch(r"\d\d:\d\d", h[2]) for h in horas)):
            bit_prob.append("%s: %r" % (nombre, res))
        if n == 0:
            ver("en la bitácora queda el aviso del SRS del polígono (normal; RORTO no lo muestra)",
                "cutline features" in log, log)
        o = gdal.Open(out)
        A = o.ReadAsArray()
        A = A[None] if A.ndim == 2 else A
        ds = gdal.Open(src[k])
        S = ds.ReadAsArray(c0, r0, xs, ys)
        S = S[None] if S.ndim == 2 else S
        src_alfa = None
        if inf[3]:
            src_alfa, S = S[-1], S[:-1]
        nd = 3 if inf[2] >= 3 else 1
        S = S[:nd]
        if ext == ".tif":
            D, M = A, o.GetRasterBand(1).GetMaskBand().ReadAsArray() > 0
        elif ext == ".png":
            D, M = A[:-1], A[-1] > 0
        else:
            D, M = A, None
        # píxeles cuyo centro cae dentro del polígono recortado
        poly = ogr.CreateGeometryFromWkt(f("ORTO:CSV", loc)[1][3:-1])
        dentro = np.zeros((ys, xs), bool)
        for j in range(ys):
            for i in range(xs):
                dentro[j, i] = poly.Contains(ogr.CreateGeometryFromWkt("POINT (%r %r)" % (i + 0.5, ys - j - 0.5)))
        if src_alfa is not None:
            dentro &= src_alfa > 0
        prob = []
        if (o.RasterXSize, o.RasterYSize, D.shape[0]) != (xs, ys, nd):
            prob.append("tamaño %dx%d bandas %d (esperado %dx%d, %d)" % (o.RasterXSize, o.RasterYSize, D.shape[0], xs, ys, nd))
        else:
            zona = dentro if M is None else M
            if ext == ".jpg" or cmp:
                dif = np.abs(D.astype(int) - S.astype(int))[:, dentro].mean()
                if dif > 60:      # ruido aleatorio: sólo que sea la misma zona (no una corrida)
                    prob.append("diferencia media %.1f" % dif)
            elif not np.all(D[:, zona] == S[:, zona]):
                prob.append("píxeles distintos: %d" % int(np.sum(np.any(D[:, zona] != S[:, zona], axis=0))))
            if M is not None:
                if np.any(dentro & ~M):
                    prob.append("%d píxeles del polígono quedaron transparentes" % int(np.sum(dentro & ~M)))
                lejos = ~dentro
                for dj in (-1, 0, 1):              # los vecinos del borde pueden quedar (ALL_TOUCHED)
                    for di in (-1, 0, 1):
                        lejos &= ~np.roll(np.roll(dentro, dj, 0), di, 1)
                if src_alfa is None and np.any(M & lejos):
                    prob.append("%d píxeles lejos del polígono no son transparentes" % int(np.sum(M & lejos)))
        gt = o.GetGeoTransform(can_return_null=True)
        if ullr:
            esperado = [ullr[0], u[0], 0.0, ullr[1], 0.0, -v[1]]
            if ext in (".tif", ".jp2") and not (gt and cerca(list(gt), esperado)):
                prob.append("georreferencia interna %s (esperada %s)" % (gt, esperado))
        elif gt and ext in (".tif", ".jp2"):
            prob.append("una imagen girada no debe llevar georreferencia interna: %s" % (gt,))
        # archivo de mundo: el centro de cada píxel nuevo cae en el centro del mismo píxel original
        mw = f("ORTO:MUNDO", ni, u, v, ys)
        for (i, j) in ((0, 0), (xs - 1, ys - 1), (xs // 2, 3)):
            pn = (mw[0] * i + mw[2] * j + mw[4], mw[1] * i + mw[3] * j + mw[5])
            po = f("ORTO:PUNTO", [c0 + i + 0.5, inf[1] - r0 - j - 0.5], ins, u, v)
            if not cerca(list(pn), po, 1e-9):
                prob.append("archivo de mundo: píxel %s en %s y no en %s" % ((i, j), pn, po))
        # el contorno del recorte (en el dibujo) queda dentro de la imagen original
        for p in loc:
            q = f("ORTO:PIXEL", f("ORTO:PUNTO", p, ni, u, v), ins, u, v)
            if not (-1e-6 <= q[0] <= inf[0] + 1e-6 and -1e-6 <= q[1] <= inf[1] + 1e-6):
                prob.append("contorno fuera de la imagen: %s" % q)
                break
        ver("%-36s %4dx%-4d %7.0f KB" % (nombre, xs, ys, os.path.getsize(out) / 1024), not prob, "; ".join(prob))
        if ext in (".png", ".jpg", ".jp2") and os.path.exists(out + ".aux.xml"):
            ver(nombre + ": sin .aux.xml", False, "dejó " + out + ".aux.xml")
        if ext == ".tif" and os.path.exists(out + ".msk"):
            ver(nombre + ": máscara dentro del TIF", False, "dejó " + out + ".msk")
    ver("bitácora de cada recorte: los 3 pasos con su hora, sin errores ni avisos que mostrar",
        not bit_prob, "; ".join(bit_prob))

    # recortes que fallan: en qué paso y lo que dice GDAL
    def fallar(nombre, cambiar):
        trab = os.path.join(tmp, nombre) + "/"
        os.makedirs(trab)
        win = f("ORTO:VENTANA", pent, *norte, W, H)
        with open(trab + "poligono.csv", "w") as fh:
            fh.write("\n".join(f("ORTO:CSV", win[5])) + "\n")
        out = trab + "no existe/SALIDA.tif"
        linea = f("ORTO:LINEA-RECORTE", "", None, src["jp2"], trab, win, f("ORTO:OPCIONES", ".tif", 3, None, None),
                  out, trab + "gdal.log")
        r = bash(cambiar(linea, trab))
        res = f("ORTO:BITACORA", open(trab + "gdal.log").read().splitlines())
        return r.returncode, res, f("ORTO:INFORME-FALLO", res, 75.0, r.returncode)
    rc, res, txt = fallar("falla3", lambda l, t: l)
    ver("falla al guardar (carpeta que no existe): paso 3 de 3, con el ERROR de GDAL y sin el aviso del polígono",
        rc != 0 and res[0] == 3 and res[2] and "GDAL se detuvo en el paso 3 de 3 (leer la ortofoto y guardar el recorte)" in txt
        and "después de 75 segundos" in txt and "GDAL dice:" in txt and "ERROR" in txt and "cutline" not in txt
        and "Ctrl+C" not in txt and "Empezó el paso 1 a las " in txt, txt)
    rc, res, txt = fallar("falla2", lambda l, t: l.replace(t + "poligono.csv", t + "no existe.csv"))
    ver("falla en el polígono: paso 2 de 3 y no llega al 3",
        rc != 0 and res[0] == 2 and "en el paso 2 de 3 (el polígono)" in txt and "ERROR" in txt
        and len(res[4]) == 2, txt)

    cambios = []
    for s, (h, lados) in originales.items():
        if huella(s) != h:
            cambios.append(os.path.basename(s) + " cambió")
        cambios += [os.path.basename(s) + x for x in LADOS if x not in lados and os.path.exists(s + x)]
    ver("las ortofotos originales no cambiaron ni tienen archivos nuevos al lado", not cambios, ", ".join(cambios))


def con_stubs(L, simulado, funcion, *args):
    """Llama una función del LISP con algunas funciones cambiadas por las de Python."""
    G = L.glob
    antes = [(n, G.get(Sym(n))) for n, _ in simulado]
    try:
        for n, fn in simulado:
            G[Sym(n)] = fn
        return L.llamar(funcion, *args)
    finally:
        for n, fn in antes:
            if fn is None:
                G.pop(Sym(n), None)
            else:
                G[Sym(n)] = fn


def nombre_salida(L):
    """El nombre del recorte: si se elige la ortofoto original (o un nombre que
    pisaría su archivo de mundo), lo dice y vuelve a preguntar."""
    print("Nombre del archivo recortado (RORTO)")
    B = L.builtins
    src = "D:\\Ortos\\ORTOFOTO GENERAL MANZANILLO 2024.jp2"
    L.glob[Sym("*SYSVAR-DWGTITLED*")] = 0

    def pedir(respuestas, origen=src):
        dialogos, salida = [], []
        viejo = (B.get(Sym("GETFILED")), B.get(Sym("PRINC")))
        B[Sym("GETFILED")] = lambda *a: dialogos.append(a) or (respuestas.pop(0) if respuestas else None)
        B[Sym("PRINC")] = lambda *a: (salida.append(a[0]) or a[0]) if a else None
        try:
            r = con_stubs(L, [("ORTO:EXISTE", lambda r: None), ("ORTO:NORMALIZAR", lambda r: r)],
                          "ORTO:PEDIR-SALIDA", origen)
        finally:
            B[Sym("GETFILED")], B[Sym("PRINC")] = viejo
        return r, dialogos, "".join(x for x in salida if isinstance(x, str))

    nuevo = "D:\\Ortos\\ORTOFOTO GENERAL MANZANILLO 2024_RECORTE.jp2"
    r, d, s = pedir([src, nuevo])
    ver("elige la original: lo dice y vuelve a preguntar (no termina)",
        r == [nuevo, ".jp2"] and len(d) == 2 and s.count("pisaría la ortofoto original") == 1
        and d[0][1] == nuevo and d[1][1] == nuevo, (r, d, s))
    r, d, s = pedir([src.lower().replace("\\", "/"), "E:\\otro.tif"])
    ver("la original escrita con minúsculas y / también", r == ["E:\\otro.tif", ".tif"] and len(d) == 2, (r, d))
    r, d, s = pedir(["D:\\Ortos\\base.tiff", "D:\\Ortos\\base_2.tif"], "D:\\Ortos\\base.tif")
    ver("un nombre que pisaría el archivo de mundo (.tfw) de la original: vuelve a preguntar",
        r == ["D:\\Ortos\\base_2.tif", ".tif"] and len(d) == 2 and "archivo de mundo" in s, (r, d, s))
    r, d, s = pedir(["D:\\Ortos\\nuevo"])
    ver("sin extensión: la del formato de la original", r == ["D:\\Ortos\\nuevo.jp2", ".jp2"] and len(d) == 1, r)
    r, d, s = pedir([None])
    ver("cancelar el cuadro: no hay archivo", r is None and len(d) == 1 and not s, (r, s))


def pwsh():
    for x in ("pwsh", "powershell"):
        if shutil.which(x):
            return shutil.which(x)
    return None


def jp2_bloques(L, tmp):
    """Encabezado del JP2 con PowerShell (el script del LISP) y el aviso de
    RORTO cuando OpenJPEG va a tardar horas."""
    from osgeo import gdal
    print("JP2 guardado en un solo bloque: encabezado (PowerShell) y aviso")
    ps = pwsh()
    rgb = os.path.join(tmp, "rgb.tif")
    casos = {"teselas.jp2": ["BLOCKXSIZE=512", "BLOCKYSIZE=256"], "un bloque.jp2": ["BLOCKXSIZE=1200", "BLOCKYSIZE=900"],
             "crudo.j2k": ["CODEC=J2K"], "normal.jp2": []}
    for nombre, opc in casos.items():
        gdal.Translate(os.path.join(tmp, nombre), rgb, format="JP2OpenJPEG", creationOptions=["QUALITY=20"] + opc)

    def ejecutar(linea, estilo):
        r = subprocess.run(["bash", "-c", linea.replace("powershell.exe", "'%s'" % ps)], capture_output=True, text=True)
        return r.returncode
    escritos = {}

    def escribir(ruta, lineas):
        escritos[ruta] = list(lineas)
        open(ruta, "w").write("\n".join(lineas) + "\n")
        return T
    simulado = [("ORTO:TEMP", lambda: tmp + "/"), ("ORTO:EJECUTAR", ejecutar), ("ORTO:ESCRIBIR-LINEAS", escribir),
                ("ORTO:LEER-LINEAS", lambda r: open(r).read().splitlines() if os.path.exists(r) else None),
                ("ORTO:BORRAR", lambda r: (os.path.exists(r) and os.remove(r)) or T)]
    if ps:
        res = {n: con_stubs(L, simulado, "ORTO:TESELAS", os.path.join(tmp, n)) for n in casos}
        tam = {n: float(os.path.getsize(os.path.join(tmp, n))) for n in casos}
        ver("PowerShell lee el encabezado: JP2 en bloques de 512 x 256",
            res["teselas.jp2"] == [1200.0, 900.0, 512.0, 256.0, tam["teselas.jp2"]], res["teselas.jp2"])
        ver("JP2 en un solo bloque (toda la imagen)",
            res["un bloque.jp2"] == [1200.0, 900.0, 1200.0, 900.0, tam["un bloque.jp2"]], res["un bloque.jp2"])
        ver("J2K sin cajas JP2 y JP2 normal (bloques de 1024, el alto recortado a 900)",
            res["crudo.j2k"][:4] == [1200.0, 900.0, 1024.0, 900.0] and res["normal.jp2"][:4] == [1200.0, 900.0, 1024.0, 900.0],
            (res["crudo.j2k"], res["normal.jp2"]))
        ver("un TIF o un archivo que no existe: nil (se sigue como antes)",
            con_stubs(L, simulado, "ORTO:TESELAS", rgb) is None
            and con_stubs(L, simulado, "ORTO:TESELAS", os.path.join(tmp, "no existe.jp2")) is None)
        guion = [x for x in escritos.values()][0]
        ver("el script de PowerShell no lleva comillas dobles ni acentos",
            all('"' not in x and all(ord(c) < 128 for c in x) for x in guion), guion)
    else:
        print("   (Sin PowerShell: se omite la lectura del encabezado.)")

    # el aviso, con el encabezado simulado
    B = L.builtins

    def revisar(src, inf, xs, ys, teselas, respuesta=None, nucleos="8"):
        llamadas, salida, preguntas = [], [], []
        viejo = {k: B.get(Sym(k)) for k in ("PRINC", "GETKWORD", "INITGET")}
        B[Sym("PRINC")] = lambda *a: (salida.append(a[0]) or a[0]) if a else None
        B[Sym("GETKWORD")] = lambda m: preguntas.append(m) or respuesta
        B[Sym("INITGET")] = lambda *a: None
        ENV["NUMBER_OF_PROCESSORS"] = nucleos
        try:
            r = con_stubs(L, [("ORTO:TESELAS", lambda s: llamadas.append(s) or teselas)], "ORTO:REVISAR-JP2",
                          src, inf, xs, ys)
        finally:
            for k, v in viejo.items():
                B[Sym(k)] = v
            ENV.pop("NUMBER_OF_PROCESSORS", None)
        return r, llamadas, "".join(x for x in salida if isinstance(x, str)), preguntas

    inf = [464488, 390316, 3, T, "Byte", None, "JP2OpenJPEG"]
    grande = [464488.0, 390316.0, 464488.0, 390316.0, 36507222016.0]
    r, ll, s, q = revisar("C:\\x.tif", inf[:6] + ["GTiff"], 74591, 56448, grande)
    ver("TIF: no revisa nada", r == T and not ll and not q)
    r, ll, s, q = revisar("C:\\x.jp2", inf[:6] + ["JP2ECW"], 74591, 56448, grande)
    ver("JP2 que GDAL lee con ECW: no revisa nada", r == T and not ll and not q)
    r, ll, s, q = revisar("C:\\x.jp2", inf, 74591, 56448, [464488.0, 390316.0, 1024.0, 1024.0, 3.6e10])
    ver("JP2 en bloques de 1024 con OpenJPEG: sigue sin preguntar", r == T and ll and not q and not s, s)
    r, ll, s, q = revisar("C:\\x.jp2", inf, 74591, 56448, grande, "Si")
    ver("JP2 de un solo bloque con OpenJPEG: lo dice con el tiempo y pregunta; Si = recortar aunque tarde",
        r == Sym("LENTO") and q and "un solo bloque de 464488 x 390316 píxeles" in s and "4088 pedazos" in s
        and "unas 26 horas" in s and "(34.0 GB)" in s and "gdal-ecw" in s and "se queda en 0" in s, (r, s))
    r, ll, s, q = revisar("C:\\x.jp2", inf, 74591, 56448, grande, None)
    ver("Enter (No) = no recortar", r is None and q, r)
    r, ll, s, q = revisar("C:\\x.J2K", inf, 2000, 1500, [20000.0, 20000.0, 10000.0, 10000.0, 4.0e8], "No", "4")
    ver("bloques de 10000 x 10000 (muy grandes) y un recorte chico: minutos",
        r is None and "en bloques muy grandes, de 10000 x 10000 píxeles" in s and "4 pedazos" in s
        and ("un minuto" in s or "minutos" in s), s)
    r, ll, s, q = revisar("C:\\x.jp2", inf, 74591, 56448, None)
    ver("si PowerShell no pudo leer el encabezado: sigue como antes", r == T and ll and not q)

    ENV["NUMBER_OF_PROCESSORS"] = "8"
    try:
        dur = [L.llamar("ORTO:DURACION", L.llamar("ORTO:SEGUNDOS-RECORTE", x, y))
               for x, y in ((74591, 56448), (20000, 20000), (3000, 2000))]
        ENV["NUMBER_OF_PROCESSORS"] = "no sé"
        dur.append(L.llamar("ORTO:DURACION", L.llamar("ORTO:SEGUNDOS-RECORTE", 10000, 10000)))
    finally:
        ENV.pop("NUMBER_OF_PROCESSORS", None)
    ver("tiempo de un recorte grande que se lee bien (8 núcleos; sin dato, 1)",
        dur == ["unos 9 minutos", "un minuto", "un minuto", "unos 2 minutos"], dur)
    ver("duraciones", [L.llamar("ORTO:DURACION", x) for x in (30, 600, 5400, 7200, 3 * 86400)]
        == ["un minuto", "unos 10 minutos", "unas 2 horas", "unas 2 horas", "unos 3 días"],
        [L.llamar("ORTO:DURACION", x) for x in (30, 600, 5400, 7200, 3 * 86400)])


def informe(L):
    """Lo que dice RORTO cuando el recorte no se hace (bitácora de GDAL)."""
    print("Recorte que no se hizo: qué pasó (bitácora de GDAL)")
    f = lambda *a: L.llamar(*a)  # noqa: E731
    aviso = ["Warning 1: the source raster dataset has a SRS, but the cutline features",
             "not.  We assume that the cutline coordinates are expressed in the destination SRS.",
             "If not, cutline results may be incorrect."]
    # lo que mandó el usuario (v1.3, sin marcas de los pasos)
    res = f("ORTO:BITACORA", aviso + ["^C", ""])
    txt = f("ORTO:INFORME-FALLO", res, 754.0, 1)
    ver("v1.3: aviso del polígono y ^C -> se detuvo con Ctrl+C, sin el aviso",
        res[1] == T and not res[2] and not res[3] and txt ==
        "\nNo se pudo hacer el recorte: se detuvo con Ctrl+C o al cerrar la ventana de GDAL, después de 13 minutos.", txt)
    lineas = ["[Paso 1 de 3] ", "10:02 p. m.", "[Paso 2 de 3] ", "10:02 p. m."] + aviso + \
             ["[Paso 3 de 3] ", "", "10:03 p. m.", "^C"]
    res = f("ORTO:BITACORA", lineas)
    txt = f("ORTO:INFORME-FALLO", res, 3 * 3600 + 20 * 60 + 10, -1073741510)
    ver("v1.4: en qué paso se detuvo y a qué hora empezó cada paso",
        res[0] == 3 and txt == "\nNo se pudo hacer el recorte: se detuvo con Ctrl+C o al cerrar la ventana de GDAL, "
        "en el paso 3 de 3 (leer la ortofoto y guardar el recorte), después de 3 h 20 min.\n  Empezó el paso 1 a las "
        "10:02 p. m., el paso 2 a las 10:02 p. m., el paso 3 a las 10:03 p. m.", txt)
    res = f("ORTO:BITACORA", ["[Paso 1 de 3]", "21:02", "[Paso 2 de 3]", "21:02"])
    txt = f("ORTO:INFORME-FALLO", res, 5, 1)
    ver("hora sin a. m./p. m.: termina con punto", txt.endswith("Empezó el paso 1 a las 21:02, el paso 2 a las 21:02."), txt)
    res = f("ORTO:BITACORA", ["[Paso 1 de 3]", "9:15", "[Paso 2 de 3]", "9:15", "[Paso 3 de 3]", "9:16",
                              "Warning 1: algo que sí importa", "  y sigue",
                              "ERROR 1: ZIncrError: no hay espacio en el disco", "ERROR 1: segundo error"])
    txt = f("ORTO:INFORME-FALLO", res, 0.4, 1)
    ver("errores de GDAL (con los avisos aparte) y sin tiempo si fue enseguida",
        res[2] == ["ERROR 1: ZIncrError: no hay espacio en el disco", "ERROR 1: segundo error"]
        and res[3] == ["Warning 1: algo que sí importa", "y sigue"] and "después" not in txt
        and txt.endswith("GDAL dice:\n    ERROR 1: ZIncrError: no hay espacio en el disco\n    ERROR 1: segundo error"), txt)
    res = f("ORTO:BITACORA", ["[Paso 3 de 3]", "9:16", "Warning 1: algo que sí importa"])
    txt = f("ORTO:INFORME-FALLO", res, 30, 3)
    ver("sin errores: los avisos que no son normales", txt.endswith("GDAL avisó:\n    Warning 1: algo que sí importa"), txt)
    ver("bitácora vacía (no llegó a correr)", f("ORTO:INFORME-FALLO", f("ORTO:BITACORA", None), 0, None)
        == "\nNo se pudo hacer el recorte.", f("ORTO:INFORME-FALLO", f("ORTO:BITACORA", None), 0, None))
    ver("tiempos", [f("ORTO:TIEMPO", x) for x in (0.6, 1.2, 45, 89.4, 90, 754, 5369, 5400, 3 * 3600 + 20 * 60)]
        == ["1 segundo", "1 segundo", "45 segundos", "89 segundos", "2 minutos", "13 minutos", "89 minutos",
            "1 h 30 min", "3 h 20 min"], [f("ORTO:TIEMPO", x) for x in (0.6, 1.2, 45, 89.4, 90, 754, 5369, 5400, 12000)])


def bundle():
    print("Copia del bundle")
    if not os.path.exists(BUNDLE):
        ver("está en el bundle (ejecute herramientas/construir_bundle.py)", False, BUNDLE)
        return
    b = open(BUNDLE, "rb").read()
    v = re.search(r'VERSION = "([^"]+)"', open(os.path.join(AQUI, "construir_bundle.py"), encoding="utf-8").read()).group(1)
    ver("encabezado del generador con la versión %s" % v,
        b.startswith((";;; MemoPRO %s - archivo generado por construir_bundle.py\r\n;;; Origen: @fuente/ORTO_Ortofotos.lsp" % v).encode()),
        b[:120])
    f = open(LSP, encoding="utf-8").read().replace("\r\n", "\n").replace("\n", "\r\n").encode("cp1252")
    ver("igual a fuente/ORTO_Ortofotos.lsp (ANSI, CRLF)", b.endswith(f) and b.count(b"\n") == b.count(b"\r\n"))


def main():
    estructura()
    bundle()
    L = lisp()
    puras(L)
    busqueda(L)
    nombre_salida(L)
    informe(L)
    if hay_gdal():
        tmp = tempfile.mkdtemp(prefix="probar_orto_")
        try:
            con_gdal(L, tmp)
            jp2_bloques(L, tmp)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    else:
        print("(Sin GDAL + python-gdal/numpy: se omite la prueba del recorte real.)")
    print("TODO BIEN" if not FALLAS else "FALLAS: %d" % len(FALLAS))
    return 1 if FALLAS else 0


if __name__ == "__main__":
    sys.exit(main())
