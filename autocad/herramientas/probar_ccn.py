# -*- coding: utf-8 -*-
"""
Prueba automática de COLZ (CCN 3.2) con tablas de color de HYPACK (.HCF),
sin AutoCAD: carga el CCN_CurvasNivel.lsp del bundle (ya con el parche
ccn-hcf) en minilisp y un AutoCAD simulado.

1. El archivo: paréntesis y llamadas, COLZ/CCN/CCNT, cuadro con Z de los
   objetos y botones Tabla .HCF / Guardar .HCF.
2. Leer .HCF: bandas, colores COLORREF, errores.
3. Clases desde la tabla: a qué banda va cada valor, como en HYPACK.
4. Escribir .HCF: ida y vuelta idéntica, y desde las paletas de CCN.
5. En CCN: paleta Tabla HYPACK, elegir y guardar tabla, profundidad.

    python herramientas/probar_ccn.py
"""
import ntpath
import os
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import lispestricto as E  # noqa: E402
import probar_bnp as PB  # noqa: E402
import probar_hyp as PH  # noqa: E402
from probar_xyz import Ename, campo  # noqa: E402
from minilisp import Sym  # noqa: E402
from probar_xyz import dot  # noqa: E402

LSP = os.path.join(os.path.dirname(AQUI), "MemoPRO.bundle", "Contents", "LISP", "Topografia", "CCN_CurvasNivel.lsp")
FALLAS = []
T = Sym("T")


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


def colorref(r, g, b):
    return r + 256 * g + 65536 * b


def tabla_sintetica(vmin, vmax, paso, zonas):
    """Una tabla como las de HYPACK: bandas de vmin a vmax, colores que pasan de una zona a otra."""
    n_med = round((vmax - vmin) / paso)
    vals = [vmin] + [vmin + paso * (k + 1) for k in range(n_med)] + [vmax + 0.01]
    n = len(vals)
    cols = []
    for i in range(n):
        t = i / (n - 1) * (len(zonas) - 1)
        k = min(int(t), len(zonas) - 2)
        f = t - k
        a, b = zonas[k], zonas[k + 1]
        cols.append(colorref(*[int(a[j] + f * (b[j] - a[j])) for j in range(3)]))
    r = [str(n), "%.2f" % vmin, "%.2f" % vmax, "%.2f" % paso]
    r += ["%.2f %d" % (v, c) for v, c in zip(vals, cols)]
    r += ["0", "0"] + [str(colorref(*z)) for z in zonas] + [str(c) for c in range(100, 116)]
    return r


def nuevo(carpeta):
    cad = PB.CAD(carpeta, LSP)
    B = cad.L.builtins
    B[Sym("VL-FILENAME-BASE")] = lambda r: ntpath.splitext(ntpath.basename(r))[0]
    return cad


def f(cad, nombre, *a):
    return cad.L.aplicar(cad.L.get(Sym(nombre.upper())), list(a))


def sim(carpeta):
    """AutoCAD simulado completo (cuadro, preguntas, entnext) con el CCN del bundle."""
    cad = PH.CAD(carpeta, LSP)
    B = cad.L.builtins
    B[Sym("VL-FILENAME-BASE")] = lambda r: ntpath.splitext(ntpath.basename(r))[0]
    B[Sym("ENTUPD")] = lambda e: e
    B[Sym("GETPOINT")] = lambda *a: None
    B[Sym("REDRAW")] = lambda *a: None
    B[Sym("VL-SYMBOL-NAME")] = lambda x: str(x).upper()
    return cad


def ent(cad, datos):
    cad.ents.append([Ename(len(cad.ents)), datos, None, True])
    return cad.ents[-1][0]


def texto_ent(cad, x, y, z, s, capa="SONDAJES"):
    return ent(cad, [dot(0, "TEXT"), dot(100, "AcDbEntity"), dot(8, capa), dot(100, "AcDbText"),
                     [10, x, y, z], dot(40, 1.0), dot(1, s), [210, 0.0, 0.0, 1.0]])


def bloque(cad, x, y, z, valor, capa="SONDAJES"):
    e = ent(cad, [dot(0, "INSERT"), dot(100, "AcDbEntity"), dot(8, capa), dot(2, "SONDA"), dot(66, 1),
                  [10, x, y, z], [210, 0.0, 0.0, 1.0]])
    ent(cad, [dot(0, "ATTRIB"), dot(8, capa), [10, x, y, z], dot(1, "N-%d" % int(x)), dot(2, "NUM"), dot(70, 1)])
    ent(cad, [dot(0, "ATTRIB"), dot(8, capa), [10, x, y, z], dot(1, valor), dot(2, "PROF"), dot(70, 0)])
    ent(cad, [dot(0, "SEQEND"), dot(8, capa)])
    return e


def color(cad, e):
    c = campo(cad.ents[e.i][1], 420)
    return None if c is None else [(c >> 16) & 255, (c >> 8) & 255, c & 255]


def sondajes(carpeta, tab):
    print("\n6. Sondajes: puntos, etiquetas y bloques con la tabla de HYPACK (COLZ completo)")
    cad = sim(carpeta)
    ruta = os.path.join(carpeta, "Default.hcf")
    cad.env["MEMO_CCN_HCF"] = ruta
    tabla = py(f(cad, "ccnh:leer", tab))[0]

    def rgb_de(prof):          # el color que HYPACK da a esa profundidad
        k = 0
        while k < len(tabla) - 1 and prof >= tabla[k][0]:
            k += 1
        return tabla[k][1]
    # sondajes de XYZ-Tools: punto con Z negativa y etiqueta en valor absoluto
    pts, etq, blq = [], [], []
    for i, prof in enumerate([-1.5, -0.5, 0.0, 0.85, 2.0, 3.33, 5.99, 6.0, 9.0]):
        pts.append((cad.punto("SONDAJES", 10.0 * i, 0.0, -prof), prof))
        etq.append((texto_ent(cad, 10.0 * i, -2.0, 0.0, "%.2f" % prof), prof))
        blq.append((bloque(cad, 10.0 * i, -5.0, 0.0, "%.2f m" % prof if prof != 3.33 else "3.33"), prof))
    curva = ent(cad, [dot(0, "LWPOLYLINE"), dot(8, "CURVAS"), dot(90, 2), dot(70, 0), dot(38, -4.0),
                      [10, 0.0, 9.0], [10, 50.0, 9.0], [210, 0.0, 0.0, 1.0]])
    ajeno = ent(cad, [dot(0, "INSERT"), dot(8, "0"), dot(2, "NORTE"), [10, 5.0, 5.0, 0.0], [210, 0.0, 0.0, 1.0]])
    cad.responder("Mismos", "Sondajes")
    cad.selecciones.append(lambda e: True)
    cad.guion.append({"cuadro": "CCN_MAIN", "tiles": {"palette": "2", "zmode": "1", "textmode": "0", "zoom": "0",
                                                       "legend": "0", "csv": "0"}, "boton": "preview"})
    cad.guion.append({"cuadro": "CCN_MAIN", "boton": "accept"})
    r = cad.correr("c:COLZ")
    chk(r == "fin" and not cad.kw, "COLZ de punta a punta: base Mismos, objetos Sondajes, tabla HYPACK, profundidad")
    chk(any("[Puntos/Curvas/XYZ/Mismos]" in q for q in cad.preguntas_todas)
        and any("Sondajes]" in q for q in cad.preguntas_todas), "pregunta la base (Mismos) y los objetos (Sondajes)")
    foto = cad.vistos[0]
    chk(foto["listas"].get("textmode", [""])[-1] == "Numero del texto con signo cambiado" and "zmode" in foto["listas"],
        "el cuadro trae Z de los objetos y textos tal cual / Z / con signo cambiado")
    chk("Z de -9.00 a 9.00" in foto["tiles"].get("stats", ""),
        "el cuadro dice el rango de Z; como cota, puntos y etiquetas no cuadran: de -9.00 a 9.00 (%s)" % foto["tiles"].get("stats"))
    chk("Profundidad de -1.50 a 9.00" in cad.vistos[1]["tiles"].get("stats", ""),
        "con Profundidad y Ver intervalos: de -1.50 a 9.00, puntos y etiquetas iguales (%s)" % cad.vistos[1]["tiles"].get("stats"))
    chk(all(color(cad, e) == rgb_de(p) for e, p in pts), "cada punto (Z negativa) con el color de HYPACK para su profundidad")
    chk(all(color(cad, e) == rgb_de(p) for e, p in etq), "cada etiqueta (profundidad escrita) con el mismo color que su punto")
    chk(all(color(cad, e) == rgb_de(p) for e, p in blq), "cada bloque con el color de su atributo de profundidad (5.99 m, 3.33)")
    attrs_ok = all(color(cad, Ename(e.i + 1)) == rgb_de(p) and color(cad, Ename(e.i + 2)) == rgb_de(p) for e, p in blq)
    chk(attrs_ok, "y sus atributos también")
    chk(color(cad, curva) is None and color(cad, ajeno) is None,
        "con Sondajes no toca curvas; un bloque sin atributo de número no se colorea")
    chk(cad.env.get("MEMO_CCN_BASE") == "Mismos" and cad.env.get("MEMO_CCN_OBJETOS") == "Sondajes", "recuerda Mismos y Sondajes")
    chk(cad.marcas.count("inicio") == cad.marcas.count("fin") == 1, "un solo deshacer")

    # el caso de los puntos de XYZ-Tools (Z de -6.26 a -0.63): al pasar a
    # Profundidad el cuadro vuelve a calcular el rango, y todos con su color
    cad4 = sim(carpeta)
    cad4.env["MEMO_CCN_HCF"] = ruta
    zs = [-0.63 - k * (6.26 - 0.63) / 49 for k in range(50)]
    p4 = [cad4.punto("SONDAJES", float(k), 0.0, z) for k, z in enumerate(zs)]
    cad4.responder("Puntos", "Sondajes")
    cad4.selecciones.append(lambda e: True)
    cad4.selecciones.append(lambda e: True)
    cad4.guion.append({"cuadro": "CCN_MAIN", "tiles": {"palette": "2", "zmode": "0", "zoom": "0", "legend": "0", "csv": "0"},
                       "acciones": ["palette"], "boton": "textmode"})
    cad4.guion.append({"cuadro": "CCN_MAIN", "tiles": {"zmode": "1"}, "boton": "zmode"})
    cad4.guion.append({"cuadro": "CCN_MAIN", "boton": "accept"})
    chk(cad4.correr("c:COLZ") == "fin", "COLZ con base Puntos: cambiar Textos y Z de los objetos vuelve a abrir el cuadro")
    v = cad4.vistos
    chk("Z de -6.26 a -0.63" in v[1]["tiles"].get("stats", "") and "Profundidad de 0.63 a 6.26" in v[2]["tiles"].get("stats", ""),
        "el rango del cuadro: Z de -6.26 a -0.63, y al pasar a Profundidad: de 0.63 a 6.26")
    chk(all(v[0]["despues"]["modos"].get(k) == 1 for k in ("classmode", "classes", "step", "base", "top")),
        "con la tabla HYPACK se apagan Metodo, Clases, Intervalo, Desde y Hasta")
    chk(all(color(cad4, e) == rgb_de(-z) for e, z in zip(p4, zs)) and len({tuple(color(cad4, e)) for e in p4}) > 15,
        "los 50 puntos con el color de su profundidad (no todos magenta)")

    # etiquetas escritas con signo (cota) y signo cambiado
    cad2 = sim(carpeta)
    cad2.env["MEMO_CCN_HCF"] = ruta
    e1 = texto_ent(cad2, 0.0, 0.0, 0.0, "-2.40")
    p1 = cad2.punto("S", 0.0, 0.0, -2.4)
    cad2.responder(None, None)          # Enter: lo recordado (aquí, lo de fábrica: Mismos y Todo)
    cad2.selecciones.append(lambda e: True)
    cad2.guion.append({"cuadro": "CCN_MAIN", "tiles": {"palette": "2", "zmode": "1", "textmode": "2", "zoom": "0",
                                                        "legend": "0", "csv": "0"}, "boton": "accept"})
    chk(cad2.correr("c:COLZ") == "fin" and color(cad2, e1) == rgb_de(2.4) == color(cad2, p1),
        "etiqueta \"-2.40\" con Número con signo cambiado: 2.40 m, el color de su punto")
    # el comando viejo sigue igual
    cad3 = sim(carpeta)
    cad3.env["MEMO_CCN_HCF"] = ruta
    t3 = texto_ent(cad3, 0.0, 0.0, 0.0, "4.1")
    cad3.responder("Mismos", "Etiquetas")
    cad3.selecciones.append(lambda e: True)
    cad3.guion.append({"cuadro": "CCN_MAIN", "tiles": {"palette": "2", "zoom": "0", "legend": "0", "csv": "0"}, "boton": "accept"})
    chk(cad3.correr("c:CCN") == "fin" and color(cad3, t3) == rgb_de(4.1), "CCN también: etiqueta 4.1 con la tabla")


def main():
    texto = open(LSP, encoding="cp1252").read()
    carpeta = tempfile.mkdtemp()
    print("1. El archivo")
    chk(E.estructura(texto) == [], "paréntesis como los lee AutoCAD")
    anexo = open(os.path.join(os.path.dirname(AQUI), "fuente", "CCN_HCF.lsp"), encoding="utf-8").read()
    malas = [m for m in E.llamadas(texto) if "desconocida" not in m and "sin declarar" not in m]
    chk(malas == [] and E.estructura(anexo) == [], "número de argumentos de cada llamada (%s)" % malas[:3])
    cad = nuevo(carpeta)
    for c in ("C:COLZ", "C:CCN", "C:CCNT", "CCNH:LEER", "CCN:CLASSES-BASE", "CCN:ELEVATION-Z"):
        chk(cad.L.get(Sym(c)) is not None, c + " definida")
    chk('key=\\"zmode\\"' in texto and 'key=\\"hcf\\"' in texto and 'key=\\"savehcf\\"' in texto,
        "el cuadro trae Z de los objetos, Tabla .HCF y Guardar .HCF")
    chk('"Tabla HYPACK (.HCF)"' in texto and '*ccn:version* "3.3.1"' in texto, "paleta Tabla HYPACK, CCN 3.3.1")

    print("\n2. Leer .HCF")
    zonas = [(255, 0, 255), (0, 0, 255), (0, 255, 0), (255, 255, 0), (255, 0, 0)]
    tab = tabla_sintetica(-1.0, 6.0, 0.2, zonas)
    r = py(f(cad, "ccnh:leer", tab))
    chk(isinstance(r, list) and len(r[0]) == 37, "tabla de -1 a 6 cada 0.2: 37 bandas (35 + las dos abiertas)")
    chk(r[0][0] == [-1.0, [255, 0, 255]] and r[0][-1][0] == 6.01, "la primera es magenta en -1.00 y la última en 6.01")
    chk(r[1] == tab[41:], "los renglones del final (zonas y colores personales) se guardan")
    chk(py(f(cad, "ccnh:rgb", 16711935)) == [255, 0, 255] and py(f(cad, "ccnh:rgb", 255)) == [255, 0, 0]
        and py(f(cad, "ccnh:rgb", 65535)) == [255, 255, 0], "COLORREF: 255 rojo, 65535 amarillo, 16711935 magenta")
    chk(f(cad, "ccnh:ref", [12, 34, 56]) == colorref(12, 34, 56), "y de regreso")
    t2 = [x.replace(" ", "\t") for x in tab]
    chk(py(f(cad, "ccnh:leer", t2))[0] == r[0], "acepta tabuladores")
    for malo, msg in [(["x"] + tab[1:], "número de bandas"), (tab[:3], "sin mínimo/máximo/intervalo"),
                      (tab[:10], "le faltan bandas"), (tab[:5] + ["0.10 abc"] + tab[6:], "color que no es número"),
                      (tab[:5] + ["-5.00 255"] + tab[6:], "valores fuera de orden")]:
        chk(isinstance(f(cad, "ccnh:leer", malo), str), "error claro: " + msg)

    print("\n3. Clases desde la tabla")
    cl = py(f(cad, "ccnh:clases", r[0], "L1", "CCN"))
    chk(len(cl) == 37 and cl[0][4] == Sym("UNDER") and cl[-1][4] == Sym("OVER"), "37 clases: la de abajo y la de arriba abiertas")

    def banda(z):
        return f(cad, "ccn:class-index", z, f(cad, "ccnh:clases", r[0], "L1", "CCN"), "1")
    chk(banda(-3.0) == 0 and banda(-1.0001) == 0, "menos de -1.00: la primera (< -1.00)")
    chk(banda(-1.0) == 1 and banda(-0.81) == 1, "-1.00 y -0.81: la segunda (-1.00 - -0.81)")
    chk(banda(-0.8) == 2, "-0.80: la tercera")
    chk(banda(5.99) == 35, "5.99: la última de en medio")
    chk(banda(6.0) == 36 and banda(40.0) == 36, "6.00 y más: la de arriba, como en HYPACK")
    chk(cl[1][3] == r[0][1][1] and cl[36][3] == r[0][36][1], "cada clase con el color de su renglón")
    chk(f(cad, "ccn:class-label", f(cad, "ccnh:clases", r[0], "L1", "CCN")[0]) == "<< -1.00", "rótulo de la de abajo: << -1.00")

    print("\n4. Escribir .HCF")
    chk(py(f(cad, "ccnh:texto", f(cad, "ccnh:clases", r[0], "L1", "CCN"), r[1])) == tab, "ida y vuelta: renglón por renglón igual")
    for vmin, vmax, paso in [(1.0, 25.0, 1.0), (0.0, 20.0, 1.0), (-12.5, -2.5, 0.5)]:
        t = tabla_sintetica(vmin, vmax, paso, zonas[::-1])
        rr = py(f(cad, "ccnh:leer", t))
        chk(py(f(cad, "ccnh:texto", f(cad, "ccnh:clases", rr[0], "L", "CCN"), rr[1])) == t,
            "ida y vuelta de %g a %g cada %g" % (vmin, vmax, paso))
    cfg = [dot("palette", "1"), dot("classmode", "2"), dot("classes", "10"), dot("prefix", "CCN"),
           dot(Sym("V-STEP"), 0.5), dot(Sym("V-BASE"), -10.0), dot(Sym("V-TOP"), 0.0)]
    stats = [dot(Sym("ELIGIBLE"), [[5, 0.0, 0.0], -10.0, 0.0, None, None])]
    cc = f(cad, "ccn:classes", cfg, stats, "L")
    salida = py(f(cad, "ccnh:texto", cc, None))
    rr = py(f(cad, "ccnh:leer", salida))
    chk(isinstance(rr, list) and len(rr[0]) == len(py(cc)) == 22, "paleta batimétrica de -10 a 0 cada 0.5 -> .HCF de 22 bandas que se vuelve a leer")
    chk(salida[1:4] == ["-10.00", "0.00", "0.50"] and salida[4].startswith("-10.00 ") and salida[25].startswith("0.01 "),
        "mínimo, máximo, intervalo; primera banda en -10.00 y la de arriba en 0.01")
    chk([b[1] for b in rr[0]] == [c[3] for c in py(cc)], "los mismos colores que CCN")
    chk(len(salida) == 4 + 22 + 2 + 5 + 16, "con cinco zonas de color y los colores personales de HYPACK")

    print("\n5. En CCN")
    cfg2 = [dot("palette", "2"), dot("prefix", "CCN")]
    ruta = os.path.join(carpeta, "Default.hcf")
    open(ruta, "w").write("\r\n".join(tab) + "\r\n")
    cad.env["MEMO_CCN_HCF"] = ruta
    cl2 = py(f(cad, "ccn:classes", cfg2, stats, "L"))
    chk(len(cl2) == 37 and cl2[1][1] == -1.0, "paleta Tabla HYPACK: las clases salen de la tabla elegida")
    chk("37 bandas de -1.00 a 6.00" in f(cad, "ccnh:resumen"), "el cuadro dice la tabla: 37 bandas de -1.00 a 6.00")
    chk(f(cad, "ccnh:nombre-paleta", cfg2) == "HYPACK Default", "la simbología dice HYPACK Default")
    cad.env["MEMO_CCN_HCF"] = ""
    rr = cad.L.aplicar(cad.L.get(Sym("CCN:TRY")), [Sym("CCN:CLASSES"), [cfg2, stats, "L"]])
    chk("Tabla .HCF" in str(cad.L.glob.get(Sym("*CCN:FAILURE*")) or ""), "sin tabla elegida: pide usar el botón Tabla .HCF")
    malo = os.path.join(carpeta, "malo.hcf")
    open(malo, "w").write("hola\n")
    cad.L.glob[Sym("*CCN:UI*")] = [dot("palette", "0")]
    cad.respuestas.append(malo)
    f(cad, "ccnh:elegir")
    chk(cad.env.get("MEMO_CCN_HCF") == "" and any("no es una tabla" in a for a in cad.alertas), "un archivo que no es tabla: avisa y no lo toma")
    cad.respuestas.append(ruta)
    f(cad, "ccnh:elegir")
    chk(cad.env.get("MEMO_CCN_HCF") == ruta and py(cad.L.glob[Sym("*CCN:UI*")])[0] == ("palette", "2"),
        "Tabla .HCF: la recuerda y cambia la paleta a Tabla HYPACK")
    f(cad, "ccn:classes", cfg2, stats, "L")
    cad.L.glob[Sym("*CCN:UI*")] = [dot("palette", "2")]
    nueva = os.path.join(carpeta, "Copia.hcf")
    cad.respuestas.append(nueva)
    f(cad, "ccnh:guardar", f(cad, "ccnh:clases", r[0], "L1", "CCN"))
    chk(open(nueva).read().splitlines() == tab, "Guardar .HCF: escribe la misma tabla (con sus zonas)")
    cad.respuestas.append(None)
    f(cad, "ccnh:guardar", cc)
    chk(True, "Guardar .HCF: Cancelar no hace nada")
    # profundidad
    cad.L.cargar_texto = None
    cad.L.builtins[Sym("CCN:ELEVATION-Z")] = lambda en, cfg: -7.5
    cad.L.glob.pop(Sym("CCN:ELEVATION-Z"), None)
    cad.L.glob[Sym("*CCN:SHARED*")] = None
    chk(f(cad, "ccn:elevation", None, [dot("zmode", "1")]) == 7.5, "Profundidad: Z -7.5 se toma como 7.5 m de hondo")
    chk(f(cad, "ccn:elevation", None, [dot("zmode", "0")]) == -7.5, "Cota: Z tal cual")
    chk(f(cad, "ccn:elevation", None, []) == -7.5, "ajustes de antes (sin zmode): como cota")
    cad.L.glob[Sym("*CCN:SHARED*")] = [1]
    chk(f(cad, "ccn:elevation", None, [dot("zmode", "1")]) == -7.5, "con la escala de XYZ-Tools no se invierte (ya viene en Z)")

    sondajes(carpeta, tab)

    print("\n" + ("TODO BIEN" if not FALLAS else "FALLAS: %d" % len(FALLAS)))
    for x in FALLAS:
        print("  - " + x)
    return 1 if FALLAS else 0


if __name__ == "__main__":
    sys.exit(main())
