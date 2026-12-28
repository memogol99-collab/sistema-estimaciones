# -*- coding: utf-8 -*-
"""
Prueba automática de la tabla de colores de MemoPRO (TCOLOR, 3.2.19), sin
AutoCAD: los LISP del bundle en minilisp y un AutoCAD simulado.

1. MEMO_Lib: leer la tabla .HCF, banda de cada Z (profundidad o cota) contra
   una referencia en Python, también en los límites.
2. TCOLOR: elegir la tabla, Z, Usar, Lista y Leyenda.
3. Cada comando colorea con la tabla: XYZ-Tools (clases), MALLA-PUNTOS
   (rangos), CPEC (puntos), ECN (curvas) y COLZ (abre con la tabla).

    python herramientas/probar_tcolor.py
"""
import ntpath
import os
import random
import shutil
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import lispestricto as E  # noqa: E402
import probar_hyp as PH  # noqa: E402
from minilisp import Sym  # noqa: E402
from probar_ccn import tabla_sintetica  # noqa: E402
from probar_xyz import Ename, campo, dot  # noqa: E402

RAIZ = os.path.dirname(AQUI)
LISP = os.path.join(RAIZ, "MemoPRO.bundle", "Contents", "LISP")
LIB = os.path.join(LISP, "Sistema", "MEMO_Lib.lsp")
ARCH = {
    "TCOLOR": os.path.join(LISP, "Batimetria", "TCOLOR_TablaColores.lsp"),
    "XYZ": os.path.join(LISP, "Batimetria", "XYZ_Tools.lsp"),
    "MALLA": os.path.join(LISP, "Topografia", "MP_MallaPuntos.lsp"),
    "CPEC": os.path.join(LISP, "Topografia", "CPEC_ColorearPorElevacion.lsp"),
    "ECN": os.path.join(LISP, "Topografia", "ECN_ElevacionCurvas.lsp"),
    "COLZ": os.path.join(LISP, "Topografia", "CCN_CurvasNivel.lsp"),
}
FALLAS = []
ZONAS = [(255, 0, 255), (0, 0, 255), (0, 255, 0), (255, 255, 0), (255, 0, 0)]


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


def escribir_tabla(carpeta, nombre, vmin, vmax, paso):
    ruta = os.path.join(carpeta, nombre + ".hcf")
    renglones = tabla_sintetica(vmin, vmax, paso, ZONAS)
    open(ruta, "w", newline="\r\n").write("\n".join(renglones) + "\n")
    n = int(renglones[0])
    bandas = []
    for s in renglones[4:4 + n]:
        v, c = s.split()
        c = int(c)
        bandas.append((float(v), (c % 256, c // 256 % 256, c // 65536)))
    return ruta, bandas


def banda_py(bandas, z, profundidad):
    """Número de banda (1 = la de abajo) como en HYPACK."""
    d = -z if profundidad else z
    if d < bandas[0][0]:
        return 1
    for i in range(1, len(bandas) - 1):
        if d < bandas[i][0]:
            return i + 1
    return len(bandas)


def sim(carpeta, *otros):
    cad = PH.CAD(carpeta, LIB)
    B = cad.L.builtins
    B[Sym("VL-FILENAME-BASE")] = lambda r: ntpath.splitext(ntpath.basename(r))[0]
    B[Sym("ENTUPD")] = lambda e: e
    B[Sym("REDRAW")] = lambda *a: None
    B[Sym("VL-SYMBOL-NAME")] = lambda x: str(x).upper()
    B[Sym("GETPOINT")] = lambda *a: cad.pedir(a[-1] if a else "", (list,))
    B[Sym("VLAX-ENAME->VLA-OBJECT")] = lambda e: e
    B[Sym("GETDIST")] = lambda *a: cad.pedir(a[-1] if a and isinstance(a[-1], str) else "", (int, float))
    B[Sym("VLA-PUT-COLOR")] = lambda o, c: cad.quitar_tc(o, c)
    for o in otros:
        cad.L.cargar(ARCH[o])
    return cad


def f(cad, nombre, *a):
    return cad.L.aplicar(cad.L.get(Sym(nombre.upper())), list(a))


def quitar_tc(self, e, c):
    d = [x for x in self.ents[e.i][1] if not (isinstance(x, tuple) and x[0] == "DOT" and x[1] in (62, 420))]
    self.ents[e.i][1] = d + [dot(62, c)]


PH.CAD.quitar_tc = quitar_tc


def tc(cad, e):
    v = campo(cad.ents[e.i][1], 420)
    return None if v is None else (v // 65536, v // 256 % 256, v % 256)


def zs_prueba(bandas, rnd):
    """Z al azar y justo en los límites, como cota y como profundidad."""
    out = [rnd.uniform(-bandas[-1][0] - 3, bandas[-1][0] + 3) for _ in range(150)]
    for v, _ in bandas:
        out += [v, -v, v + 1e-4, -v - 1e-4, v - 1e-4, -v + 1e-4]
    return out


# ----------------------------------------------------------------------- 1
def lib(carpeta):
    print("1. MEMO_Lib: la tabla")
    t = open(os.path.join(RAIZ, "fuente", "TCOLOR_TablaColores.lsp"), encoding="utf-8").read()
    chk(E.estructura(t) == [] and E.estructura(open(os.path.join(RAIZ, "fuente", "MEMO_Lib.lsp"), encoding="utf-8").read()) == [],
        "paréntesis de MEMO_Lib y TCOLOR")
    cad = sim(carpeta)
    ruta, bandas = escribir_tabla(carpeta, "Default", -1.0, 6.0, 0.2)
    chk(f(cad, "memo:tc-bandas") is None and not f(cad, "memo:tc-usar-p"), "sin tabla elegida: no hay bandas y no se usa")
    cad.dib["MEMO_CCN_HCF"] = ruta
    b = py(f(cad, "memo:tc-bandas"))
    chk(len(b) == 37 and all(abs(x[0] - y[0]) < 1e-9 and tuple(x[1]) == y[1] for x, y in zip(b, bandas)),
        "lee las 37 bandas de -1 a 6 con sus colores (r g b)")
    chk(not f(cad, "memo:tc-usar-p"), "elegida pero sin Usar = Si: los comandos no la usan")
    cad.dib["MEMO_TABLA_USAR"] = "Si"
    chk(f(cad, "memo:tc-usar-p"), "con Usar = Si: la usan")
    rnd = random.Random(3)
    for modo, prof in (("Profundidad", True), ("Cota", False)):
        cad.dib["MEMO_TABLA_Z"] = modo
        malos = [z for z in zs_prueba(bandas, rnd)
                 if f(cad, "memo:tc-banda", z) != banda_py(bandas, z, prof)
                 or tuple(py(f(cad, "memo:tc-rgb", z))) != bandas[banda_py(bandas, z, prof) - 1][1]]
        chk(not malos, "%s: banda y color de %d valores de Z, también en los límites, igual que HYPACK%s"
            % (modo, len(zs_prueba(bandas, rnd)), "" if not malos else " (mal: %r)" % malos[:3]))
        clases = py(f(cad, "memo:tc-clases", "P"))
        orden = all(clases[i][1] <= clases[i + 1][1] for i in range(len(clases) - 1))
        indice = all(tuple(clases[f(cad, "memo:tc-indice-z", z) - 1][3]) == tuple(py(f(cad, "memo:tc-rgb", z)))
                     for z in zs_prueba(bandas, rnd))
        chk(orden and indice and clases[0][4] == Sym("UNDER") and clases[-1][4] == Sym("OVER"),
            "%s: clases de la Z menor a la mayor, abiertas abajo y arriba; el lugar de cada Z da su color" % modo)
    chk(f(cad, "memo:tc-420", [1, 2, 3]) == 65536 + 512 + 3, "color verdadero = rojo*65536 + verde*256 + azul")
    # cambios
    chk(f(cad, "memo:tc-nuevo-p", "XYZ") and not f(cad, "memo:tc-nuevo-p", "XYZ"), "un comando ve la tabla nueva una sola vez")
    cad.dib["MEMO_TABLA_Z"] = "Profundidad"
    chk(f(cad, "memo:tc-nuevo-p", "XYZ"), "y otra vez si cambia la Z")
    malo = os.path.join(carpeta, "malo.hcf")
    open(malo, "w").write("hola\n")
    cad.dib["MEMO_CCN_HCF"] = malo
    chk(f(cad, "memo:tc-bandas") is None and not f(cad, "memo:tc-usar-p") and "número de bandas" in f(cad, "memo:tc-leer-archivo", malo),
        "un archivo que no es tabla: no se usa y dice por qué")
    s = f(cad, "memo:tc-resumen")
    cad.dib["MEMO_CCN_HCF"] = ruta
    chk(s == "ninguna" and f(cad, "memo:tc-resumen") == "Default (37 bandas de -1.00 a 6.00, profundidad) - propia de este dibujo", "resumen: " + f(cad, "memo:tc-resumen"))


# ----------------------------------------------------------------------- 2
def tcolor(carpeta):
    print("\n2. TCOLOR")
    ruta, bandas = escribir_tabla(carpeta, "PUERTO", 1.0, 25.0, 1.0)
    cad = sim(carpeta, "TCOLOR")
    cad.responder("Usar", ruta, "Z", "Cota", "Lista", "Leyenda", [0.0, 0.0, 0.0], 2.0, None)
    cad.comando("-TCOLOR")
    chk(cad.dib.get("MEMO_CCN_HCF") == ruta and cad.dib.get("MEMO_TABLA_USAR") == "Si" and cad.dib.get("MEMO_TABLA_Z") == "Cota",
        "Usar sin tabla pide el .HCF; queda elegida, en uso y con Z = Cota")
    salida = "".join(s for s in cad.salida if isinstance(s, str))
    chk("26 bandas" in salida and "24.00 a 25.00" in salida and "25.00 o más" in salida and "menos de 1.00" in salida, "Lista: las 26 bandas con su rango")
    ley = [e for e in cad.ents if campo(e[1], 8) == "LEYENDA_TABLA"]
    cuadros = [e for e in ley if campo(e[1], 0) == "LWPOLYLINE"]
    chk(len(cuadros) == 26 and [campo(e[1], 420) for e in cuadros] == [c[0] * 65536 + c[1] * 256 + c[2] for _, c in bandas],
        "Leyenda: 26 cuadros con el color de cada banda")
    chk(any(campo(e[1], 1) == "TABLA PUERTO (COTA)" for e in ley) and any(campo(e[1], 1) == ">= 25.00" for e in ley), "con título y rangos")
    cad.responder("Usar", None)
    cad.comando("-TCOLOR")
    chk(cad.dib.get("MEMO_TABLA_USAR") == "No", "Usar otra vez: los comandos dejan de usarla")


def estirar_py(bandas, valores):
    n, m = len(bandas), len(valores)
    out = []
    for j, v in enumerate(valores):
        u = j * (n - 1) / (m - 1)
        k = min(int(u), n - 2)
        fr = u - k
        a, b = bandas[k][1], bandas[k + 1][1]
        out.append((v, tuple(int(0.5 + x + fr * (y - x)) for x, y in zip(a, b))))
    return out


def leer_hcf(ruta):
    r = open(ruta, newline="").read().split("\n")
    r = [x.rstrip("\r") for x in r if x != ""]
    n = int(r[0])
    bandas = []
    for x in r[4:4 + n]:
        v, c = x.split()
        c = int(c)
        bandas.append((float(v), (c % 256, c // 256 % 256, c // 65536)))
    return r[:4], bandas, r[4 + n:]


def rango(carpeta):
    print("\n2a. TCOLOR, Rango: el mismo estilo de colores con otro rango")
    ruta, bandas = escribir_tabla(carpeta, "Default", -1.0, 6.0, 0.2)
    cola = leer_hcf(ruta)[2]
    nueva = os.path.join(carpeta, "Puerto 0 a 25.hcf")
    cad = sim(carpeta, "TCOLOR")
    cad.dib.update({"MEMO_CCN_HCF": ruta, "MEMO_TABLA_USAR": "Si"})
    cad.responder("Rango", 0.0, 25.0, 1.0, nueva, None)
    cad.comando("-TCOLOR")
    cab, nb, cola2 = leer_hcf(nueva)
    vals = [0.0] + [float(k) for k in range(1, 26)] + [25.01]
    ref = estirar_py(bandas, vals)
    chk(cab == ["27", "0.00", "25.00", "1.00"] and [round(v, 2) for v, _ in nb] == vals,
        "de 0 a 25 cada 1: 27 bandas (con las de abajo y arriba), valores como HYPACK")
    chk([c for _, c in nb] == [c for _, c in ref] and nb[0][1] == bandas[0][1] and nb[-1][1] == bandas[-1][1],
        "los colores de la tabla se reparten: el primero y el último iguales, los de en medio pasan igual que en la original")
    chk(cola2 == cola, "las 5 zonas y los colores personales de HYPACK se conservan")
    chk(cad.dib.get("MEMO_CCN_HCF") == nueva and len(py(f(cad, "memo:tc-bandas"))) == 27,
        "la tabla nueva queda en uso para todos los comandos")
    chk(cad.archivos[-1][1].endswith("Default 0.00 a 25.00.hcf") and cad.archivos[-1][3] == 1,
        "propone guardarla junto a la original como 'Default 0.00 a 25.00.hcf'")
    # mismo rango: misma tabla
    cad = sim(carpeta, "TCOLOR")
    cad.dib.update({"MEMO_CCN_HCF": ruta, "MEMO_TABLA_USAR": "Si"})
    igual = os.path.join(carpeta, "igual.hcf")
    cad.responder("Rango", None, None, None, igual, None)
    cad.comando("-TCOLOR")
    if open(igual).read() != open(ruta).read():
        import difflib
        print("".join(list(difflib.unified_diff(open(ruta).readlines(), open(igual).readlines()))[:12]))
    chk(open(igual).read() == open(ruta).read(), "Enter a todo (mismo rango): sale la misma tabla, idéntica")
    # máximo que no es múltiplo; intervalo con más decimales
    cad = sim(carpeta, "TCOLOR")
    cad.dib.update({"MEMO_CCN_HCF": ruta, "MEMO_TABLA_USAR": "Si"})
    otra = os.path.join(carpeta, "otra.hcf")
    cad.responder("Rango", 2.0, 10.1, 0.25, otra, None)
    cad.comando("-TCOLOR")
    cab, nb, _ = leer_hcf(otra)
    salida = "".join(x for x in cad.salida if isinstance(x, str))
    chk(cab == ["34", "2.00", "10.00", "0.25"] and "El máximo queda en 10.00" in salida,
        "máximo 10.1 cada 0.25: queda en 10.00 y avisa; 34 bandas")
    # errores y cancelar
    cad = sim(carpeta, "TCOLOR")
    cad.dib.update({"MEMO_CCN_HCF": ruta, "MEMO_TABLA_USAR": "Si"})
    cad.responder("Rango", 0.0, 100.0, 0.1, "Rango", 5.0, 1.0, 0.5, "Rango", 0.0, 10.0, 1.0, None, None)
    cad.comando("-TCOLOR")
    salida = "".join(x for x in cad.salida if isinstance(x, str))
    chk("más de 256 bandas" in salida and "máximo debe ser mayor" in salida and cad.dib.get("MEMO_CCN_HCF") == ruta,
        "más de 256 bandas o máximo menor: no cambia nada y dice por qué; cancelar al guardar tampoco")


def cuadro(carpeta):
    print("\n2b. TCOLOR: el cuadro de diálogo")
    ruta, bandas = escribir_tabla(carpeta, "Default", -1.0, 6.0, 0.2)
    nueva = os.path.join(carpeta, "Default 0 a 25.hcf")
    # sin tabla: elegir desde el cuadro
    cad = sim(carpeta, "TCOLOR")
    cad.responder(ruta, nueva, [0.0, 0.0, 0.0], None)
    cad.guion.append({"cuadro": "tcolor", "boton": "elegir"})
    cad.guion.append({"cuadro": "tcolor", "tiles": {"vmin": "0", "vmax": "25", "paso": "1"}, "acciones": ["paso"], "boton": "rango"})
    cad.guion.append({"cuadro": "tcolor", "boton": "leyenda"})
    cad.guion.append({"cuadro": "tcolor", "tiles": {"zmode": "1"}, "boton": "accept"})
    r = cad.correr("c:TCOLOR")
    v = cad.vistos
    chk(r == "fin" and not cad.kw and not cad.guion, "TCOLOR abre el cuadro; Elegir, Guardar rango, Leyenda y Aceptar")
    chk("ninguna" in v[0]["tiles"].get("tabla", "") and v[0]["modos"].get("rango") == 1 and v[0]["listas"].get("bandas") == [],
        "sin tabla: dice ninguna, sin bandas, y el rango apagado")
    chk("37 bandas" in v[1]["tiles"].get("tabla", "") and len(v[1]["listas"]["bandas"]) == 37
        and (v[1]["tiles"]["vmin"], v[1]["tiles"]["vmax"], v[1]["tiles"]["paso"]) == ("-1.00", "6.00", "0.20")
        and v[1]["tiles"].get("usar") == "1",
        "con Default: 37 bandas en la lista, rango -1.00 a 6.00 cada 0.20, y Usar marcado")
    chk(v[1]["despues"]["tiles"].get("info") == "27 bandas de 0.00 a 25.00 cada 1.00", "al escribir el rango dice cuántas bandas saldrían")
    chk(cad.dib.get("MEMO_CCN_HCF") == nueva and len(v[2]["listas"]["bandas"]) == 27
        and leer_hcf(nueva)[1][-1][1] == bandas[-1][1], "Guardar como tabla nueva: queda en uso y la lista muestra sus 27 bandas")
    chk(sum(1 for e in cad.ents if campo(e[1], 8) == "LEYENDA_TABLA" and campo(e[1], 0) == "LWPOLYLINE") == 27, "Leyenda: 27 cuadros")
    chk(cad.dib.get("MEMO_TABLA_Z") == "Cota" and cad.dib.get("MEMO_TABLA_USAR") == "Si", "Aceptar guarda Z = Cota y Usar = Si")
    # Cancelar no cambia Z ni Usar
    cad.guion.append({"cuadro": "tcolor", "tiles": {"zmode": "0", "usar": "0"}, "boton": "cancel"})
    cad.correr("c:TCOLOR")
    chk(cad.dib.get("MEMO_TABLA_Z") == "Cota" and cad.dib.get("MEMO_TABLA_USAR") == "Si", "Cancelar no cambia Z ni Usar")
    cad.guion.append({"cuadro": "tcolor", "tiles": {"vmin": "5", "vmax": "1"}, "acciones": ["vmax"], "boton": "accept"})
    cad.correr("c:TCOLOR")
    chk("máximo debe ser mayor" in cad.vistos[-1]["despues"]["tiles"].get("info", ""), "un rango malo: el cuadro dice por qué")


def por_dibujo(carpeta):
    print("\n2c. Cada dibujo con su tabla; los que no tienen, la de por defecto")
    defecto, _b = escribir_tabla(carpeta, "Default", -1.0, 6.0, 0.2)
    otra, _b = escribir_tabla(carpeta, "Bahia", 0.0, 12.0, 1.0)
    puerto = os.path.join(carpeta, "Puerto 0 a 25.hcf")
    reg = {"MEMO_CCN_HCF": defecto, "MEMO_TABLA_USAR": "Si", "MEMO_TABLA_Z": "Profundidad"}

    def dibujo():
        cad = sim(carpeta, "TCOLOR")
        cad.env.update(reg)
        return cad

    def leer(cad):
        reg.update({k: v for k, v in cad.env.items() if k in reg})
    a, b = dibujo(), dibujo()
    chk(f(a, "memo:tc-ruta") == defecto and f(a, "memo:tc-propia-p") is None and len(py(f(a, "memo:tc-bandas"))) == 37
        and "la de por defecto" in f(a, "memo:tc-resumen"), "un dibujo sin tabla propia usa la de por defecto")
    # en A se edita el rango y se guarda: es de A, no de B ni del registro
    a.responder("Rango", 0.0, 25.0, 1.0, puerto, None)
    a.comando("-TCOLOR")
    leer(a)
    chk(a.dib.get("MEMO_CCN_HCF") == puerto and f(a, "memo:tc-propia-p") and a.env.get("MEMO_CCN_HCF") == defecto
        and "propia de este dibujo" in f(a, "memo:tc-resumen"), "la tabla editada y guardada queda en ese dibujo; la de por defecto no cambia")
    b = dibujo()
    chk(f(b, "memo:tc-ruta") == defecto and len(py(f(b, "memo:tc-bandas"))) == 37, "otro dibujo abierto sigue con la de por defecto")
    # A reconoce su tabla aunque el .HCF ya no esté (copia en el dibujo)
    os.rename(puerto, puerto + ".x")
    f(a, "memo:tc-olvidar")
    chk(len(py(f(a, "memo:tc-bandas"))) == 27, "si el .HCF ya no está, el dibujo usa la copia que guardó")
    os.rename(puerto + ".x", puerto)
    # B: abrir TCOLOR y Aceptar sin cambiar nada no le pone tabla propia
    b.guion.append({"cuadro": "tcolor", "boton": "accept"})
    b.correr("c:TCOLOR")
    chk(f(b, "memo:tc-propia-p") is None and "Por defecto (dibujos sin tabla propia): Default" in b.vistos[0]["tiles"].get("pordefecto", "")
        and b.vistos[0]["modos"].get("volver") == 1, "Aceptar sin cambios: sigue con la de por defecto (y lo dice)")
    # B: cambiar Z sólo cambia B
    b.responder("Z", "Cota", None)
    b.comando("-TCOLOR")
    leer(b)
    chk(f(b, "memo:tc-propia-p") and f(b, "memo:tc-ruta") == defecto and b.dib.get("MEMO_TABLA_Z") == "Cota"
        and reg["MEMO_TABLA_Z"] == "Profundidad", "cambiar Z en un dibujo: queda en ese dibujo, con la misma tabla")
    # A: Asignar por defecto (cuadro)
    a.guion.append({"cuadro": "tcolor", "boton": "defecto"})
    a.guion.append({"cuadro": "tcolor", "boton": "accept"})
    a.correr("c:TCOLOR")
    leer(a)
    c = dibujo()
    b.env.update(reg)
    chk(reg["MEMO_CCN_HCF"] == puerto and f(c, "memo:tc-ruta") == puerto and f(b, "memo:tc-ruta") == defecto,
        "Asignarla por defecto: los dibujos sin tabla propia usan la de A; B conserva la suya")
    # C elige otra tabla; luego vuelve a la de por defecto
    c.responder("Tabla", otra, None)
    c.comando("-TCOLOR")
    chk(f(c, "memo:tc-ruta") == otra and c.env.get("MEMO_CCN_HCF") == puerto, "elegir otra tabla en C: sólo C")
    c.guion.append({"cuadro": "tcolor", "boton": "volver"})
    c.guion.append({"cuadro": "tcolor", "boton": "accept"})
    c.correr("c:TCOLOR")
    chk(f(c, "memo:tc-propia-p") is None and f(c, "memo:tc-ruta") == puerto and "usa la tabla por defecto" in c.texto(),
        "Usar la de por defecto: C deja su tabla")
    b.env.update(reg)                   # el registro es uno para todos los dibujos
    b.responder("Defecto", "Volver", None)
    b.comando("-TCOLOR")
    chk(f(b, "memo:tc-propia-p") is None and f(b, "memo:tc-ruta") == puerto, "-TCOLOR Defecto Volver: igual")


# ----------------------------------------------------------------------- 3
def preparar(carpeta, *archivos, z="Profundidad"):
    ruta, bandas = escribir_tabla(carpeta, "Default", -1.0, 6.0, 0.2)
    cad = sim(carpeta, *archivos)
    cad.dib.update({"MEMO_CCN_HCF": ruta, "MEMO_TABLA_USAR": "Si", "MEMO_TABLA_Z": z})
    return cad, bandas


def comandos(carpeta):
    print("\n3. Los comandos usan la tabla")
    rnd = random.Random(11)
    # XYZ-Tools
    for modo, prof in (("Profundidad", True), ("Cota", False)):
        cad, bandas = preparar(carpeta, "XYZ", z=modo)
        cfg = f(cad, "xyzt:put", "palette", "2", f(cad, "xyzt:put", "prefix", "XYZ", f(cad, "xyzt:defaults")))
        clases = f(cad, "xyzt:classes", cfg, None, "L01")
        malos = []
        for z in zs_prueba(bandas, rnd):
            i = f(cad, "xyzt:class-index", z, clases, "0")
            if i is None or tuple(py(clases)[i][3]) != bandas[banda_py(bandas, z, prof) - 1][1]:
                malos.append(z)
        chk(not malos, "XYZ-Tools, %s: cada Z en la clase con el color de su banda, también fuera de los límites comunes" % modo)
        nombres = [c[0] for c in py(clases)]
        chk(nombres[0] == "XYZ_L01_BAJO" and nombres[1] == "XYZ_L01_01" and nombres[-1] == "XYZ_L01_ALTO" and len(nombres) == 37,
            "XYZ-Tools: 37 clases, capas XYZ_L01_BAJO, _01... _ALTO de la Z menor a la mayor")
    # profundidad en positivo con la tabla en Z = Profundidad: todo en la banda de arriba -> avisa
    for modo, zs, aviso in [("Profundidad", [2.0, 3.5, 4.0, 5.5], True), ("Profundidad", [-0.8, -2.5, -4.0, -5.5], False),
                            ("Cota", [-2.0, -3.5, -4.0, -5.5], True)]:
        cad, bandas = preparar(carpeta, "XYZ", z=modo)
        cfg = f(cad, "xyzt:put", "palette", "2", f(cad, "xyzt:put", "prefix", "XYZ", f(cad, "xyzt:defaults")))
        clases = f(cad, "xyzt:classes", cfg, None, "L01")
        cuenta = {}
        for z in zs:
            k = py(f(cad, "xyzt:class-index", z, clases, "0"))
            cuenta[k] = cuenta.get(k, 0) + 1
        nombres = [py(c)[0] for c in py(clases)]
        cad.L.glob[Sym("*XYZT:IMPORTED*")] = len(zs)
        cad.L.glob[Sym("*XYZT:CLASSCOUNTS*")] = cad.L.leer("(%s)" % " ".join('("%s" . %d)' % (nombres[k], n) for k, n in cuenta.items()))[0]
        cad.alertas.clear()
        f(cad, "xyzt:revisar-tabla", clases)
        ok = (bool(cad.alertas) == aviso) and (not aviso or ("Cota (Z tal cual)" if modo == "Profundidad" else "= Profundidad") in cad.alertas[0])
        chk(ok, "IXYZ con la tabla en %s y Z %s: %s" % (modo, zs[:2], "avisa que la Z no cae en la tabla y qué cambiar" if aviso else "sin aviso"))
    cad, bandas = preparar(carpeta, "XYZ")
    cad.dib["MEMO_TABLA_USAR"] = "No"
    cfg = f(cad, "xyzt:put", "palette", "0", f(cad, "xyzt:defaults"))
    # MALLA-PUNTOS
    cad, bandas = preparar(carpeta, "MALLA")
    res = py(f(cad, "mp-generar-capas", -4.0, -0.5, 10, None, "MALLA"))
    capas = res[0]
    ok = all(tuple(capas[f(cad, "memo:tc-indice-z", z) - 1][3]) == bandas[banda_py(bandas, z, True) - 1][1]
             for z in [rnd.uniform(-7, 2) for _ in range(200)])
    chk(len(capas) == 37 and ok and -1e9 < capas[0][1] <= -4.0 and -0.5 <= capas[-1][2] < 1e9,
        "MALLA-PUNTOS: 37 rangos de la tabla; cada Z con el color de su banda; la leyenda dentro del rango de los puntos")
    cad.dib["MEMO_TABLA_USAR"] = "No"
    chk(len(py(f(cad, "mp-generar-capas", -4.0, -0.5, 10, None, "MALLA"))[0]) == 10, "sin tabla: los 10 rangos de siempre")
    # CPEC
    cad, bandas = preparar(carpeta, "CPEC")
    pts = [(cad.punto("P", float(i), 0.0, -rnd.uniform(-1.5, 7)), None) for i in range(40)]
    cad.selecciones.append(lambda e: True)
    cad.comando("CPEC")
    malos = [p for p, _ in pts if tc(cad, p) != bandas[banda_py(bandas, campo(cad.ents[p.i][1], 10)[2], True) - 1][1]
             or campo(cad.ents[p.i][1], 62) != 256]
    chk(not malos and not cad.kw, "CPEC: 40 puntos con el color verdadero de su banda, sin preguntar la escala")
    # ECN
    cad, bandas = preparar(carpeta, "ECN", z="Cota")
    curva = cad.ent([dot(0, "LWPOLYLINE"), dot(8, "CURVAS"), dot(62, 3), dot(38, 2.3)]) if hasattr(cad, "ent") else None
    if curva is None:
        cad.ents.append([Ename(len(cad.ents)), [dot(0, "LWPOLYLINE"), dot(8, "CURVAS"), dot(62, 3), dot(38, 2.3)], None, True])
        curva = cad.ents[-1][0]
    color = py(f(cad, "elev-to-color", 2.3, 0.0, 5.0))
    f(cad, "set-entity-color", curva, f(cad, "elev-to-color", 2.3, 0.0, 5.0))
    chk(tuple(color) == bandas[banda_py(bandas, 2.3, False) - 1][1] and tc(cad, curva) == tuple(color),
        "ECN: la curva de cota 2.3 toma el color de su banda")
    chk(py(f(cad, "ecn:color-de", curva, 1)) == (420, cad.ents[curva.i][1] and campo(cad.ents[curva.i][1], 420)),
        "ECN: una etiqueta nueva toma el color verdadero de su curva")
    f(cad, "c:ECN-LIMPIA")
    chk(campo(cad.ents[curva.i][1], 62) == 3 and campo(cad.ents[curva.i][1], 420) is None, "ECN-LIMPIA le regresa su color 3, sin color verdadero")
    cad.dib["MEMO_TABLA_USAR"] = "No"
    chk(f(cad, "elev-to-color", 2.3, 0.0, 5.0) == 4, "sin tabla: los colores de siempre de ECN")
    # COLZ
    cad, bandas = preparar(carpeta, "COLZ")
    ui = f(cad, "ccnh:con-tabla", f(cad, "ccn:defaults"))
    chk(f(cad, "ccn:get", "palette", ui) == "2" and f(cad, "ccn:get", "zmode", ui) == "1", "COLZ abre con la tabla y Z = profundidad")
    ui2 = f(cad, "ccn:put", "palette", "0", ui)
    chk(f(cad, "ccnh:con-tabla", ui2) == ui2, "si el usuario escoge otra paleta en COLZ, no se le cambia mientras la tabla siga igual")
    f(cad, "ccnh:sincronizar", f(cad, "ccn:put", "zmode", "0", ui))
    chk(cad.dib.get("MEMO_TABLA_Z") == "Cota" and cad.dib.get("MEMO_TABLA_USAR") == "Si",
        "colorear en COLZ con la tabla y Z = cota: los demás comandos usan la misma Z")


def solo(carpeta):
    """El archivo de prueba en_prueba/TCOLOR_TablaColores.lsp, cargado solo (sin MEMO_Lib)."""
    global LIB
    print("\n0. TCOLOR solo (en_prueba, con APPLOAD y sin MemoPRO)")
    fuente = os.path.join(RAIZ, "en_prueba", "TCOLOR_TablaColores.lsp")
    if not os.path.exists(fuente):
        print("   (no está en en_prueba)")
        return
    copia = os.path.join(carpeta, "TCOLOR_solo.lsp")
    open(copia, "wb").write(open(fuente, encoding="utf-8").read().replace("\n", "\r\n").encode("cp1252"))
    t = open(fuente, encoding="utf-8").read()
    chk(E.estructura(t) == [] and E.llamadas(t) == [], "paréntesis y llamadas: no le falta ninguna función")
    lib0, arch0 = LIB, ARCH["TCOLOR"]
    LIB, ARCH["TCOLOR"] = copia, copia
    try:
        cad = sim(carpeta)
        chk(cad.L.get(Sym("C:TCOLOR")) is not None, "TCOLOR definido con sólo este archivo")
        tcolor(carpeta)
        rango(carpeta)
        cuadro(carpeta)
    finally:
        LIB, ARCH["TCOLOR"] = lib0, arch0


def main():
    carpeta = tempfile.mkdtemp(prefix="tcolor_")
    try:
        solo(carpeta)
        lib(carpeta)
        tcolor(carpeta)
        rango(carpeta)
        cuadro(carpeta)
        por_dibujo(carpeta)
        comandos(carpeta)
    finally:
        shutil.rmtree(carpeta, ignore_errors=True)
    print("\n" + ("TODO BIEN" if not FALLAS else "%d FALLAS:\n  - " % len(FALLAS) + "\n  - ".join(FALLAS)))
    return 1 if FALLAS else 0


if __name__ == "__main__":
    sys.exit(main())
