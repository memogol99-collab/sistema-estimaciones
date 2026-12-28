# -*- coding: utf-8 -*-
"""
Prueba automática de XYZ-Tools (sin AutoCAD): el cuadro Procesar (PZ) con la
Fuente de datos "Puntos del dibujo".

Ejecuta el XYZ_Tools.lsp REAL del bundle con el intérprete minilisp.py y un
AutoCAD simulado (cuadros de diálogo, selección, POINT, capas bloqueadas,
deshacer, lotes de XYZ-Tools y archivos):

1. Funciones: xyz:range-of da el mismo rango que xyz:transform; XYZTEST.
2. El cuadro: Fuente de datos, Seleccionar puntos y lo que se apaga.
3. Puntos del dibujo: rangos (el caso de la captura), offset, invertir,
   eliminar rango y analizar; capas bloqueadas; vista previa; validaciones;
   lotes de XYZ-Tools; desde el menú principal de XYZ.
4. Seguridad: DESHACER apagado, falla a medias (se restaura todo), Esc.
5. Archivo: el mismo cuadro con un archivo da las mismas Z que en el dibujo;
   P-Z con Archivo abre Procesar con Fuente Archivo.

    python herramientas/probar_xyz.py
"""
import os
import random
import re
import shutil
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from minilisp import Func, Lisp, Sym, T  # noqa: E402

XYZ = os.path.join(os.path.dirname(AQUI), "MemoPRO.bundle", "Contents", "LISP", "Batimetria", "XYZ_Tools.lsp")

FALLAS = []


def chk(cond, msg):
    print("   %s %s" % ("ok   " if cond else "FALLA", msg))
    if not cond:
        FALLAS.append(msg)


def dot(a, b):
    return ("DOT", a, b)


def es_par(x, k=None):
    return isinstance(x, tuple) and len(x) == 3 and x[0] == "DOT" and (k is None or x[1] == k)


def campo(datos, codigo):
    for e in datos or []:
        if es_par(e, codigo):
            return e[2]
        if isinstance(e, list) and e and e[0] == codigo:
            return e[1:]
    return None


def copia(x):
    return [copia(y) for y in x] if isinstance(x, list) else x


def ruta(p):
    return p.replace("\\", "/") if isinstance(p, str) else p


class Ename:
    def __init__(self, i):
        self.i = i

    def __repr__(self):
        return "<Entity name: %x>" % (0x7ff6a000 + self.i)


class Objeto:
    def __init__(self, nombre):
        self.nombre = nombre


class Abortar(Exception):
    """(exit) fuera de vl-catch-all-apply: AutoLISP llama a *error* y corta el comando."""


class Atrapado:
    def __init__(self, msg):
        self.msg = msg


class Dibujo:
    CLAVES = {"MEMO_CCN_HCF": "RUTA", "MEMO_TABLA_USAR": "USAR", "MEMO_TABLA_Z": "Z"}

    def __init__(self, cad):
        self.cad = cad

    def __setitem__(self, k, v):
        self.cad.dibujo(self.CLAVES.get(k, k), v)

    def get(self, k, defecto=None):
        v = self.cad.dibujo(self.CLAVES.get(k, k))
        return defecto if v is None else v

    __getitem__ = get

    def update(self, d):
        for k, v in d.items():
            self[k] = v


class CAD:
    """Lo que usa XYZ-Tools de AutoCAD, simulado."""

    def __init__(self, carpeta, lsp=None):
        self.L = L = Lisp()
        L.cargar(lsp or XYZ)
        self.carpeta = carpeta
        self.ents = []                  # [Ename, datos sin -1 ni -3, xdata o None, vivo]
        self.capas = {"0": 0}           # NOMBRE -> banderas (4 = bloqueada)
        self.selecciones, self.guion, self.respuestas = [], [], []
        self.vistos, self.salida, self.alertas, self.marcas = [], [], [], []
        self.pedidas = self.regen = self.n_entmod = self.n_entdel = self.ntemp = 0
        self.fallar_entmod = self.fallar_entdel = None
        self.atrapando = 0
        self.atrapados = []             # errores de Python dentro de vl-catch-all-apply
        self.abiertos = []
        self.acad, self.doc, self.nod = Objeto("acad"), Objeto("doc"), Objeto("nod")
        self.raiz, self.lotes = None, {}
        self.dics = {}                  # diccionarios hechos con DICTADD: clave del dueño -> {CLAVE: Ename}
        self.dcl = ""
        self.actual, self.tiles, self.modos, self.acciones, self.listas = None, {}, {}, {}, {}
        self.lista_actual, self.usadas = None, {}
        for k, v in dict(CMDECHO=1, DIMZIN=8, PDSIZE=0.0, UNDOCTL=21, TILEMODE=1, CLAYER="0",
                         DWGPREFIX=carpeta + "\\", DWGNAME="prueba.dwg", CDATE=20261223.12).items():
            L.glob[Sym("*SYSVAR-%s*" % k)] = v
        B = L.builtins
        B.update({
            Sym("ENTGET"): self.entget, Sym("ENTMOD"): self.entmod, Sym("ENTDEL"): self.entdel,
            Sym("SSGET"): self.ssget, Sym("SSLENGTH"): len,
            Sym("SSNAME"): lambda ss, i: ss[int(i)] if 0 <= int(i) < len(ss) else None,
            Sym("TBLSEARCH"): self.tblsearch, Sym("NAMEDOBJDICT"): lambda: self.nod,
            Sym("DICTSEARCH"): self.dictsearch, Sym("DICTADD"): self.dictadd, Sym("DICTREMOVE"): self.dictremove,
            Sym("ENTMAKEX"): self.entmakex, Sym("REGAPP"): lambda n: n, Sym("SNVALID"): lambda *a: T,
            Sym("VLAX-GET-ACAD-OBJECT"): lambda: self.acad,
            Sym("VLA-GET-ACTIVEDOCUMENT"): lambda o: self.doc,
            Sym("VLA-STARTUNDOMARK"): lambda d: self.marcas.append("inicio"),
            Sym("VLA-ENDUNDOMARK"): lambda d: self.marcas.append("fin"),
            Sym("VLA-REGEN"): lambda d, m: setattr(self, "regen", self.regen + 1),
            Sym("VL-CATCH-ALL-APPLY"): self.atrapar,
            Sym("VL-CATCH-ALL-ERROR-P"): lambda x: T if isinstance(x, Atrapado) else None,
            Sym("VL-CATCH-ALL-ERROR-MESSAGE"): lambda x: x.msg,
            Sym("EXIT"): self.salir, Sym("ALERT"): lambda m: self.alertas.append(m),
            Sym("PRINC"): self.princ, Sym("TERPRI"): lambda: None,
            Sym("READ"): lambda s: L.leer(s)[0] if s and s.strip() else None,
            Sym("VL-PRIN1-TO-STRING"): lambda x: repr(x),
            Sym("DISTOF"): self.distof, Sym("GETFILED"): lambda *a: self.respuestas.pop(0),
            Sym("MEMO:MILLISECS"): lambda: 0,
            # archivos
            Sym("VL-FILENAME-MKTEMP"): self.mktemp, Sym("OPEN"): self.abrir,
            Sym("WRITE-LINE"): lambda s, f=None: (f.write(s + "\n") if f else self.salida.append(s)) and s,
            Sym("READ-LINE"): self.leer_linea, Sym("CLOSE"): self.cerrar,
            Sym("FINDFILE"): lambda p: p if p and os.path.exists(ruta(p)) else None,
            Sym("VL-FILE-DELETE"): lambda p: (os.remove(ruta(p)), T)[1] if os.path.exists(ruta(p)) else None,
            Sym("VL-FILE-RENAME"): self.renombrar,
            Sym("VL-FILE-SIZE"): lambda p: os.path.getsize(ruta(p)) if os.path.exists(ruta(p)) else None,
            Sym("VL-FILE-SYSTIME"): lambda p: [os.stat(ruta(p)).st_mtime_ns] if os.path.exists(ruta(p)) else None,
            Sym("VL-FILE-DIRECTORY-P"): lambda p: T if os.path.isdir(ruta(p)) else None,
            Sym("VL-FILENAME-DIRECTORY"): lambda p: os.path.dirname(ruta(p)),
            Sym("VL-FILENAME-BASE"): lambda p: os.path.splitext(os.path.basename(ruta(p)))[0],
            Sym("VL-FILENAME-EXTENSION"): lambda p: os.path.splitext(ruta(p))[1] or None,
            # cuadros de diálogo
            Sym("LOAD_DIALOG"): self.load_dialog, Sym("UNLOAD_DIALOG"): lambda i: None,
            Sym("NEW_DIALOG"): self.new_dialog, Sym("START_DIALOG"): self.start_dialog,
            Sym("DONE_DIALOG"): lambda v=None: setattr(self, "hecho", 1 if v is None else v),
            Sym("SET_TILE"): self.set_tile, Sym("GET_TILE"): self.get_tile,
            Sym("MODE_TILE"): self.mode_tile, Sym("ACTION_TILE"): self.action_tile,
            Sym("START_LIST"): self.start_list, Sym("ADD_LIST"): self.add_list, Sym("END_LIST"): lambda: None,
        })

    # ------------------------------------------------------------ dibujo
    def capa(self, nombre, flags=0):
        self.capas[nombre.upper()] = flags

    def punto(self, capa, x, y, z, lote=None, linea=0):
        datos = [dot(0, "POINT"), dot(5, "%X" % (0x200 + len(self.ents))), dot(100, "AcDbEntity"),
                 dot(8, capa), dot(100, "AcDbPoint"), [10, float(x), float(y), float(z)],
                 [210, 0.0, 0.0, 1.0], dot(50, 0.0)]
        xd = [-3, ["IXYZ7", dot(1000, lote), dot(1071, linea)]] if lote else None
        self.ents.append([Ename(len(self.ents)), datos, xd, True])
        return self.ents[-1][0]

    def linea(self, capa):
        self.ents.append([Ename(len(self.ents)), [dot(0, "LINE"), dot(8, capa), [10, 0.0, 0.0, 0.0],
                                                  [11, 1.0, 1.0, 0.0]], None, True])

    def lote(self, nombre):
        if self.raiz is None:
            self.ents.append([Ename(len(self.ents)), [dot(0, "DICTIONARY"), dot(100, "AcDbDictionary")], None, True])
            self.raiz = self.ents[-1][0]
        self.ents.append([Ename(len(self.ents)), [dot(0, "XRECORD"), dot(100, "AcDbXrecord"), dot(280, 1),
                                                  dot(1, "XYZ-Tools 2.6.2 | " + nombre), dot(1, "FUENTE=c:\\datos.xyz")],
                          None, True])
        self.lotes[nombre] = self.ents[-1][0]

    def puntos(self, capa=None):
        """[(i, x, y, z, capa, vivo)] de los POINT."""
        out = []
        for e, d, _xd, vivo in self.ents:
            if campo(d, 0) == "POINT" and (capa is None or campo(d, 8).upper() == capa.upper()):
                x, y, z = campo(d, 10)
                out.append((e.i, x, y, z, campo(d, 8), vivo))
        return out

    def entget(self, e, apps=None):
        if not isinstance(e, Ename) or not (0 <= e.i < len(self.ents)) or not self.ents[e.i][3]:
            return None
        _, datos, xd, _ = self.ents[e.i]
        out = [dot(-1, e)] + [copia(x) for x in datos]
        if apps and xd and any(str(a).upper() == xd[1][0].upper() for a in apps):
            out.append(copia(xd))
        return out

    def entmod(self, d):
        e = campo(d, -1)
        if not isinstance(e, Ename) or not self.ents[e.i][3]:
            return None
        if self.capas.get(str(campo(d, 8)).upper(), 0) & 4:
            return None                          # capa bloqueada: AutoCAD no lo cambia
        if campo(d, 0) == "POINT":
            p = campo(d, 10)
            if not (isinstance(p, list) and len(p) == 3 and all(isinstance(v, (int, float)) for v in p)):
                return None
            self.n_entmod += 1
            if self.fallar_entmod is not None and self.n_entmod == self.fallar_entmod:
                return None
        nuevo, xd = [], None
        for x in d:
            if es_par(x, -1):
                continue
            if isinstance(x, list) and x and x[0] == -3:
                xd = x
                continue
            nuevo.append(copia(x))
        self.ents[e.i][1] = nuevo
        if xd is not None:
            self.ents[e.i][2] = copia(xd)
        return d

    def entdel(self, e):
        if not isinstance(e, Ename):
            return None
        if self.ents[e.i][3] and self.fallar_entdel is not None:
            self.n_entdel += 1
            if self.n_entdel == self.fallar_entdel:
                return None
        self.ents[e.i][3] = not self.ents[e.i][3]
        return e

    def pasa(self, ent, filtro):
        for p in filtro or []:
            if es_par(p):
                v = campo(ent[1], p[1])
                if v is None or str(v).upper() not in [x.strip().upper() for x in str(p[2]).split(",")]:
                    return False
            elif isinstance(p, list) and p and p[0] == -3:
                if not ent[2] or ent[2][1][0].upper() != str(p[1][0]).upper():
                    return False
        return True

    def ssget(self, *a):
        if a and isinstance(a[0], str):
            if a[0].upper().lstrip("_") == "X":
                filtro = a[1] if len(a) > 1 else None
                return [e[0] for e in self.ents if e[3] and self.pasa(e, filtro)] or None
            return None
        filtro = a[0] if a else None
        self.pedidas += 1
        f = self.selecciones.pop(0) if self.selecciones else None
        if f is None:
            return None                          # Enter o Esc: nada
        return [e[0] for e in self.ents if e[3] and f(e) and self.pasa(e, filtro)] or None

    def tblsearch(self, tabla, nombre):
        if tabla.upper() == "LAYER" and nombre.upper() in self.capas:
            return [dot(0, "LAYER"), dot(2, nombre), dot(70, self.capas[nombre.upper()])]
        return None

    # Diccionarios y XRECORD (la tabla de colores de cada dibujo, MEMO_TCOLOR)
    def _dic(self, d):
        return "NOD" if d is self.nod else (d.i if isinstance(d, Ename) else None)

    def entmakex(self, d):
        if campo(d, 0) in ("DICTIONARY", "XRECORD"):
            self.ents.append([Ename(len(self.ents)), [copia(x) for x in d], None, True])
            return self.ents[-1][0]
        self.entmake(d)
        return self.ents[-1][0]

    def dictadd(self, d, k, e):
        dic = self.dics.setdefault(self._dic(d), {})
        if k.upper() in dic:
            return None
        dic[k.upper()] = e
        return e

    def dictremove(self, d, k):
        return self.dics.get(self._dic(d), {}).pop(k.upper(), None)

    def dibujo(self, k, nuevo=None):
        """Lee (o con nuevo, guarda) una clave de la tabla de colores de este dibujo."""
        dic = self.dics.get("NOD", {}).get("MEMO_TCOLOR")
        if nuevo is None:
            if dic is None or k.upper() not in self.dics.get(dic.i, {}):
                return None
            return campo(self.ents[self.dics[dic.i][k.upper()].i][1], 1)
        if dic is None:
            dic = self.dictadd(self.nod, "MEMO_TCOLOR", self.entmakex([dot(0, "DICTIONARY"), dot(100, "AcDbDictionary")]))
        self.dics.setdefault(dic.i, {}).pop(k.upper(), None)
        self.dictadd(dic, k, self.entmakex([dot(0, "XRECORD"), dot(100, "AcDbXrecord"), dot(1, nuevo)]))

    @property
    def dib(self):
        """La tabla de colores del dibujo como un dict con los nombres viejos (del registro)."""
        return Dibujo(self)

    def dictsearch(self, d, k, *_):
        e = self.dics.get(self._dic(d), {}).get(k.upper())
        if e is not None:
            return self.entget(e)
        if d is self.nod:
            return self.entget(self.raiz) if self.raiz is not None and k.upper() == "IXYZ7_LOTES" else None
        if isinstance(d, Ename) and self.raiz is not None and d.i == self.raiz.i and k in self.lotes:
            return self.entget(self.lotes[k])
        return None

    # ------------------------------------------------------------ errores
    def atrapar(self, f, args=None):
        self.atrapando += 1
        try:
            return self.L.aplicar(f, list(args or []))
        except Abortar:
            return Atrapado("quit / exit abort")
        except Exception as e:                   # noqa: BLE001 - vl-catch-all-apply atrapa todo
            self.atrapados.append(repr(e))
            return Atrapado(str(e))
        finally:
            self.atrapando -= 1

    def salir(self):
        if self.atrapando == 0:
            h = self.L.get(Sym("*ERROR*"))
            if isinstance(h, Func):
                self.L.aplicar(h, ["quit / exit abort"])
        raise Abortar()

    def princ(self, *a):
        if a and isinstance(a[0], str):
            self.salida.append(a[0])
        return a[0] if a else None

    def distof(self, t, modo=2, *_):
        pat = r"\s*[-+]?(\d+\.?\d*|\.\d+)" + (r"([Ee][-+]?\d+)?" if modo == 1 else "") + r"\s*"
        return float(t) if isinstance(t, str) and re.fullmatch(pat, t) else None

    # ------------------------------------------------------------ archivos
    def mktemp(self, patron, carpeta=None, ext=None):
        self.ntemp += 1
        return os.path.join(ruta(carpeta) if carpeta else self.carpeta, "%s%03d%s" % (patron, self.ntemp, ext or ""))

    def abrir(self, p, modo):
        p, modo = ruta(p), modo.lower()
        if modo == "r" and not os.path.exists(p):
            return None
        f = open(p, modo, encoding="latin-1", newline="")
        self.abiertos.append(f)
        return f

    def leer_linea(self, f):
        s = f.readline()
        return s.rstrip("\r\n") if s else None

    def cerrar(self, f):
        f.close()

    def renombrar(self, a, b):
        a, b = ruta(a), ruta(b)
        if os.path.exists(b) or not os.path.exists(a):
            return None
        os.rename(a, b)
        return T

    # ------------------------------------------------------------ cuadros
    def load_dialog(self, p):
        self.dcl = open(ruta(p), encoding="latin-1").read()
        return 7

    def new_dialog(self, nombre, *_):
        self.actual, self.tiles, self.modos, self.acciones, self.listas = nombre, {}, {}, {}, {}
        self.usadas.setdefault(nombre, set())
        return T

    def usar(self, k):
        self.usadas.setdefault(self.actual, set()).add(k)

    def set_tile(self, k, v):
        self.usar(k)
        self.tiles[k] = v
        return v

    def get_tile(self, k):
        self.usar(k)
        return self.tiles.get(k, "")

    def mode_tile(self, k, m):
        self.usar(k)
        self.modos[k] = m

    def action_tile(self, k, x):
        self.usar(k)
        self.acciones[k] = x

    def start_list(self, k, *_):
        self.usar(k)
        self.lista_actual, self.listas[k] = k, []

    def add_list(self, s):
        self.listas[self.lista_actual].append(s)
        return s

    def accion(self, k):
        for forma in self.L.leer(self.acciones[k]):
            self.L.ev(forma)

    def start_dialog(self):
        paso = self.guion.pop(0) if self.guion else {"boton": "cancel", "sin_guion": True}
        if paso.get("cuadro", self.actual) != self.actual:
            raise AssertionError("se abrió %s y el guion esperaba %s" % (self.actual, paso["cuadro"]))
        foto = {"cuadro": self.actual, "tiles": dict(self.tiles), "modos": dict(self.modos),
                "listas": {k: list(v) for k, v in self.listas.items()}, "sin_guion": paso.get("sin_guion")}
        for k, v in paso.get("tiles", {}).items():
            self.tiles[k] = v
        for k in paso.get("acciones", ()):
            self.accion(k)
        foto["despues"] = {"tiles": dict(self.tiles), "modos": dict(self.modos)}
        self.vistos.append(foto)
        self.hecho = None
        self.accion(paso["boton"])
        if self.hecho is None:
            raise AssertionError("el botón %s no cerró %s" % (paso["boton"], self.actual))
        return self.hecho

    # ------------------------------------------------------------ ayudas
    def var(self, nombre):
        return self.L.glob.get(Sym("*SYSVAR-%s*" % nombre))

    def texto(self):
        return "".join(s for s in self.salida if isinstance(s, str))

    def correr(self, comando="c:PZ"):
        try:
            self.L.llamar(comando)
            return "fin"
        except Abortar:
            return "abortado"

    def limpio(self):
        """Sin archivos abiertos, sin DCL temporal y sin errores escondidos."""
        return (all(f.closed for f in self.abiertos) and not [n for n in os.listdir(self.carpeta) if n.endswith(".dcl")]
                and not self.atrapados)

    def claves_dcl(self, cuadro):
        i = self.dcl.find(cuadro + " : dialog")
        j, nivel = self.dcl.index("{", i), 0
        for k in range(j, len(self.dcl)):
            nivel += {"{": 1, "}": -1}.get(self.dcl[k], 0)
            if nivel == 0:
                return re.findall(r'key="([^"]+)"', self.dcl[j:k + 1])
        raise AssertionError("cuadro %s sin cerrar" % cuadro)


# ---------------------------------------------------------------------------
# Datos
# ---------------------------------------------------------------------------
RANGOS = "3.00 3.50 -1.35; 2.50 3.00 -1.25;2.00 2.50 -0.85"      # tal cual la captura
TABLA = [(2.0, 2.5, -0.85), (2.5, 3.0, -1.25), (3.0, 3.5, -1.35)]
ESPECIALES = [1.99, 2.0, 2.25, 2.4999, 2.5, 2.75, 3.0, 3.25, 3.4999, 3.5, 3.5001, -1.0, 4.0, 0.0]


def rango(z, tabla=TABLA):
    for i, (a, b, _d) in enumerate(tabla):
        if z >= a and (z < b or (i == len(tabla) - 1 and z <= b)):
            return i
    return None


def con_rangos(z, tabla=TABLA):
    i = rango(z, tabla)
    return z if i is None else z + tabla[i][2]


def todos(_e):
    return True


def dibujo(carpeta, n=300, semilla=5, lsp=None, bloqueados=10):
    """Puntos en BATI (Z especiales + al azar de 1.5 a 4.0), en una capa bloqueada y una línea."""
    rnd = random.Random(semilla)
    cad = CAD(carpeta, lsp)
    cad.capa("BATI")
    cad.capa("BLOQ", 4)
    zs = ESPECIALES + [round(rnd.uniform(1.5, 4.0), 3) for _ in range(n)]
    for k, z in enumerate(zs):
        cad.punto("BATI", 1000.0 + 3 * (k % 40), 2000.0 + 3 * (k // 40), z)
    for k in range(bloqueados):
        cad.punto("BLOQ", 900.0 + k, 1900.0, 2.6 + 0.01 * k)
    cad.linea("BATI")
    return cad


def originales(cad):
    return {i: (x, y, z, c) for i, x, y, z, c, _v in cad.puntos()}


def cuadro_dibujo(op, boton="accept", **tiles):
    """Un paso del guion: Fuente Puntos del dibujo, la operación y sus casillas."""
    t = {"source": "1", "operation": str(op)}
    t.update(tiles)
    return {"cuadro": "XYZ_PROCESS", "tiles": t, "acciones": ["source"], "boton": boton}


# ---------------------------------------------------------------------------
# 1. Funciones
# ---------------------------------------------------------------------------
def funciones(carpeta):
    print("\n1. FUNCIONES")
    cad = CAD(carpeta)
    rnd = random.Random(3)
    malos = 0
    casos = 0
    for _ in range(40):
        # rangos al azar sin superponer, a veces pegados
        a, tabla = rnd.uniform(-20, 20), []
        for _ in range(rnd.randint(1, 4)):
            a += rnd.choice([0.0, rnd.uniform(0, 2)])
            b = a + rnd.uniform(0.1, 3)
            tabla.append((round(a, 2), round(b, 2), round(rnd.uniform(-2, 2), 2)))
            a = round(b, 2)
        lisp = [[x, y, d] for x, y, d in tabla]
        zs = [v for t in tabla for v in t[:2]] + [rnd.uniform(-25, 30) for _ in range(30)]
        for z in zs:
            casos += 1
            k = cad.L.llamar("xyz:range-of", z, lisp)
            v = cad.L.llamar("xyz:transform", z, 2, 0, lisp, 0, 0)
            if k != rango(z, tabla) or abs(v - con_rangos(z, tabla)) > 1e-12 or (k is None) != (v == z and rango(z, tabla) is None):
                malos += 1
    chk(malos == 0, "xyz:range-of y xyz:transform eligen el mismo rango ([min,max), el último incluye su máximo): %d casos" % casos)
    r = cad.L.llamar("xyz:parse-ranges", RANGOS)
    chk(r == [[2.0, 2.5, -0.85], [2.5, 3.0, -1.25], [3.0, 3.5, -1.35]],
        "los rangos de la captura se leen y se ordenan: %s" % r)
    cad.L.llamar("c:XYZTEST")
    m = re.search(r"XYZTEST: (\d+) correctas; (\d+) fallidas", cad.texto())
    chk(m and int(m.group(2)) == 0 and int(m.group(1)) == 55 + 4 and "Rango de punto: ultimo incluye max" in cad.texto(),
        "XYZTEST (pruebas integradas, con las nuevas de rango): %s" % (m.group(0) if m else "sin resumen"))


# ---------------------------------------------------------------------------
# 2. El cuadro
# ---------------------------------------------------------------------------
ARCHIVO = ["file", "pick_input", "sep", "decimal", "cx", "cy", "cz", "skip", "badrows", "files", "add_file",
           "remove_file", "duplicates", "tol", "suffix", "outdec", "output", "pick_output", "import_after"]


def cuadro(carpeta):
    print("\n2. EL CUADRO PROCESAR")
    cad = dibujo(carpeta)
    antes = originales(cad)
    cad.guion = [{"cuadro": "XYZ_PROCESS", "tiles": {"source": "1"}, "acciones": ["source"], "boton": "cancel"}]
    chk(cad.correr() == "fin", "PZ abre el cuadro y Cancelar termina")
    f = cad.vistos[0]
    chk(f["listas"].get("source") == ["Archivo XYZ / TXT / CSV", "Puntos del dibujo (POINT seleccionados)"]
        and f["tiles"].get("source") == "0",
        "Fuente de datos: Archivo / Puntos del dibujo; la primera vez, Archivo")
    chk(all(f["modos"].get(k) == 0 for k in ARCHIVO) and f["modos"].get("pick_points") == 1,
        "con Archivo: lectura, unión y salida encendidas; Seleccionar puntos apagado")
    d = f["despues"]
    chk(all(d["modos"].get(k) == 1 for k in ARCHIVO) and d["modos"].get("pick_points") == 0
        and d["tiles"].get("points_status") == "Al ejecutar se piden los puntos",
        "al elegir Puntos del dibujo: se apaga lo de archivo, se enciende Seleccionar puntos y avisa")
    chk(f["listas"].get("operation", [])[:4] == ["Invertir Z", "Offset constante Z", "Ajustar Z por rangos", "Eliminar rango Z"],
        "Modo: las mismas operaciones de siempre")
    claves = cad.claves_dcl("XYZ_PROCESS")
    usadas = cad.usadas.get("XYZ_PROCESS", set())
    chk(len(claves) == len(set(claves)) and {"source", "pick_points", "points_status"} <= set(claves)
        and usadas <= set(claves),
        "el DCL tiene source, pick_points y points_status, sin claves repetidas; el programa sólo usa claves del cuadro%s"
        % ("" if usadas <= set(claves) else ": faltan %s" % sorted(usadas - set(claves))))
    chk("Procesar puntos XYZ (archivo o dibujo)" in cad.dcl and "Importar XYZ (IXYZ)" in cad.dcl
        and "process_button" not in cad.dcl and "merge_button" not in cad.dcl and "pointtools_button" not in cad.dcl
        and "export_button" not in cad.dcl and "labels_button" in cad.dcl,
        "el cuadro de Procesar dice que también es del dibujo; el de importar sólo importa (queda Etiquetas...)")
    chk(originales(cad) == antes and not cad.marcas and cad.pedidas == 0 and cad.limpio()
        and cad.var("DIMZIN") == 8 and cad.var("CMDECHO") == 1,
        "Cancelar no toca el dibujo, no pide puntos, borra el DCL temporal y deja las variables")


# ---------------------------------------------------------------------------
# 3. Puntos del dibujo
# ---------------------------------------------------------------------------
def revisar_cambios(cad, antes, nuevo_z, capa="BATI"):
    """Cada punto de 'capa' con su Z nueva (o borrado si nuevo_z da None); el resto igual."""
    malos = []
    for i, x, y, z, c, vivo in cad.puntos():
        x0, y0, z0, c0 = antes[i]
        if c0.upper() == capa:
            esperado = nuevo_z(z0)
            if esperado is None:
                if vivo:
                    malos.append((i, z0, "debía borrarse"))
            elif not vivo or abs(z - esperado) > 1e-12 or (x, y, c) != (x0, y0, c0):
                malos.append((i, z0, z, esperado))
        elif not vivo or (x, y, z, c) != (x0, y0, z0, c0):
            malos.append((i, z0, z, "no debía cambiar"))
    return malos


def puntos_dibujo(carpeta):
    print("\n3. PUNTOS DEL DIBUJO")
    # A) el caso de la captura: Ajustar Z por rangos
    cad = dibujo(carpeta)
    antes = originales(cad)
    cad.guion = [cuadro_dibujo(2, ranges=RANGOS)]
    cad.selecciones = [todos]
    chk(cad.correr() == "fin", "A) rangos con puntos del dibujo: corre completo")
    malos = revisar_cambios(cad, antes, con_rangos)
    bati = [v[2] for v in antes.values() if v[3] == "BATI"]
    cambian = sum(1 for z in bati if con_rangos(z) != z)
    chk(not malos, "A) %d puntos: Z + ajuste de su rango, [min,max) y el último incluye 3.50; X, Y y capa iguales%s"
        % (len(bati), "" if not malos else ": %s" % malos[:4]))
    z = {round(v[2], 4): cad.puntos()[i][3] for i, v in antes.items() if v[3] == "BATI" and round(v[2], 4) in ESPECIALES}
    chk(abs(z[2.0] - 1.15) < 1e-9 and abs(z[2.5] - 1.25) < 1e-9 and abs(z[3.0] - 1.65) < 1e-9
        and abs(z[3.5] - 2.15) < 1e-9 and z[1.99] == 1.99 and z[3.5001] == 3.5001 and abs(z[2.4999] - 1.6499) < 1e-9,
        "A) fronteras: 2.00->1.15, 2.4999->1.6499, 2.50->1.25, 3.00->1.65, 3.50->2.15; 1.99 y 3.5001 no cambian")
    a = cad.alertas[-1] if cad.alertas else ""
    cuentas = [sum(1 for zz in bati if rango(zz) == k) for k in range(3)]
    chk(cad.marcas == ["inicio", "fin"] and cad.pedidas == 1 and "Puntos modificados: %d" % cambian in a
        and all("ajuste %.3f: %d puntos" % (TABLA[k][2], cuentas[k]) in a for k in range(3))
        and "3.000 a 3.500 (incluye el maximo)" in a and "En capas bloqueadas (no se tocan): 10" in a
        and "Fuera de los rangos, sin cambio: %d" % (len(bati) - cambian) in a and "U deshace toda la operacion." in a
        and "Omitidos" not in a,
        "A) un solo deshacer; el resumen da los puntos por rango (%s), los bloqueados y U" % cuentas)
    chk(cad.limpio() and cad.var("DIMZIN") == 8 and cad.var("CMDECHO") == 1 and cad.regen == 1,
        "A) sin archivos abiertos ni DCL temporal; variables restauradas")
    chk(cad.L.llamar("xyzt:get", "source", cad.L.glob[Sym("*XYZ:LAST-PROCESS*")]) == "1"
        and cad.L.glob.get(Sym("*XYZ:DRAW-SEL*")) is None,
        "A) recuerda Fuente Puntos del dibujo para la próxima vez y suelta la selección")
    cad.guion = [{"cuadro": "XYZ_PROCESS", "boton": "cancel"}]
    cad.correr()
    chk(cad.vistos[-1]["tiles"].get("source") == "1" and cad.vistos[-1]["modos"].get("file") == 1
        and cad.vistos[-1]["tiles"].get("points_status") == "Al ejecutar se piden los puntos",
        "A) la segunda vez abre con Puntos del dibujo y sin selección vieja")

    # B) Offset con coma decimal; capa bloqueada
    cad = dibujo(carpeta)
    antes = originales(cad)
    cad.guion = [cuadro_dibujo(1, amount="-0,50")]
    cad.selecciones = [todos]
    chk(cad.correr() == "fin" and not revisar_cambios(cad, antes, lambda z: z - 0.5),
        "B) Offset -0,50: todos los POINT de BATI bajan 0.50; los de la capa bloqueada no")
    a = cad.alertas[-1] if cad.alertas else ""
    chk("Offset Z: -0.500" in a and "Puntos modificados: %d" % len(bati) in a and "En capas bloqueadas (no se tocan): 10" in a,
        "B) resumen del offset")

    # C) Invertir: Z = 0 no cambia
    cad = dibujo(carpeta)
    antes = originales(cad)
    cad.guion = [cuadro_dibujo(0)]
    cad.selecciones = [todos]
    chk(cad.correr() == "fin" and not revisar_cambios(cad, antes, lambda z: -z)
        and "Sin cambio: 1" in (cad.alertas[-1] if cad.alertas else ""),
        "C) Invertir Z: -Z en BATI; el de Z = 0 cuenta como sin cambio")

    # D) Eliminar rango (límites incluidos)
    cad = dibujo(carpeta)
    antes = originales(cad)
    cad.guion = [cuadro_dibujo(3, remove_min="2,5", remove_max="3")]
    cad.selecciones = [todos]
    borrar = sum(1 for zz in bati if 2.5 <= zz <= 3.0)
    chk(cad.correr() == "fin" and not revisar_cambios(cad, antes, lambda z: None if 2.5 <= z <= 3.0 else z)
        and "Puntos eliminados: %d" % borrar in (cad.alertas[-1] if cad.alertas else ""),
        "D) Eliminar rango 2,5 a 3: borra %d POINT de BATI (límites incluidos); los bloqueados quedan" % borrar)

    # E) Analizar: no modifica, cuenta también los de capa bloqueada
    cad = dibujo(carpeta)
    antes = originales(cad)
    cad.guion = [cuadro_dibujo(5)]
    cad.selecciones = [todos]
    zs = [v[2] for v in antes.values()]
    chk(cad.correr() == "fin" and originales(cad) == antes and not cad.marcas
        and "Puntos: %d" % len(zs) in (cad.alertas[-1] if cad.alertas else "")
        and "Z minima: %.8f" % min(zs) in cad.alertas[-1] and "Z maxima: %.8f" % max(zs) in cad.alertas[-1],
        "E) Analizar Z: estadísticas de los %d POINT seleccionados, sin modificar ni marcar deshacer" % len(zs))

    # F) Seleccionar puntos + Vista previa + Ejecutar con la misma selección
    cad = dibujo(carpeta)
    antes = originales(cad)
    parte = lambda e: campo(e[1], 10) and campo(e[1], 10)[0] < 1050.0
    cad.guion = [cuadro_dibujo(2, ranges=RANGOS, boton="pick_points"),
                 {"cuadro": "XYZ_PROCESS", "boton": "preview"},
                 {"cuadro": "XYZ_PROCESS", "boton": "accept"}]
    cad.selecciones = [parte]
    r = cad.correr()
    sub = [v[2] for v in antes.values() if v[3] == "BATI" and v[0] < 1050.0]
    elegidos = sum(1 for v in antes.values() if v[0] < 1050.0)          # incluye los 10 de la capa bloqueada
    cambian_sub = sum(1 for zz in sub if con_rangos(zz) != zz)
    prev = [t for t in cad.alertas if t.startswith("Vista previa")]
    chk(r == "fin" and cad.pedidas == 1 and len(cad.vistos) == 3
        and cad.vistos[1]["tiles"].get("points_status") == "%d puntos seleccionados" % elegidos,
        "F) Seleccionar puntos: el cuadro vuelve con '%d puntos seleccionados' y no los pide otra vez" % elegidos)
    chk(prev and "Cambiarian de Z: %d" % cambian_sub in prev[0] and "Ejemplos:" in prev[0],
        "F) Vista previa: %d cambiarían (con ejemplos), sin tocar el dibujo" % cambian_sub)
    malos = [i for i, x, y, z, c, v in cad.puntos() if c == "BATI" and abs(z - (con_rangos(antes[i][2]) if x < 1050.0 else antes[i][2])) > 1e-12]
    chk(not malos and cad.marcas == ["inicio", "fin"] and "Puntos modificados: %d" % cambian_sub in cad.alertas[-1],
        "F) Ejecutar cambia sólo los seleccionados (%d), con un solo deshacer" % cambian_sub)

    # G) Validaciones: el cuadro vuelve con el aviso y no se toca nada
    cad = dibujo(carpeta)
    antes = originales(cad)
    cad.guion = [cuadro_dibujo(4), cuadro_dibujo(2, ranges="3 2 1"), cuadro_dibujo(2, ranges="1 3 0.1; 2 4 0.2"),
                 cuadro_dibujo(2, ranges="1 2"), cuadro_dibujo(1, amount="abc"),
                 cuadro_dibujo(3, remove_min="3", remove_max="2"), {"cuadro": "XYZ_PROCESS", "boton": "cancel"}]
    cad.selecciones = [todos]
    r = cad.correr()
    esperados = ["Unir archivos XYZ trabaja con archivos", "Rango invalido", "Los rangos se superponen",
                 "Cada rango debe tener", "Offset Z: escriba un numero", "Limites del rango a eliminar invertidos"]
    chk(r == "fin" and len(cad.alertas) == 6 and all(e in t for e, t in zip(esperados, cad.alertas))
        and len(cad.vistos) == 7 and cad.pedidas == 0 and originales(cad) == antes and not cad.marcas and cad.limpio(),
        "G) Unir con dibujo, rango invertido, superpuestos, rango incompleto, offset no numérico y límites invertidos: "
        "avisa y vuelve al cuadro sin pedir puntos")

    # G2) Seleccionar puntos y luego Cancelar: la selección no queda para la próxima vez
    cad = dibujo(carpeta)
    antes = originales(cad)
    cad.guion = [cuadro_dibujo(1, amount="1", boton="pick_points"), {"cuadro": "XYZ_PROCESS", "boton": "cancel"}]
    cad.selecciones = [lambda e: campo(e[1], 10)[0] < 1010.0]
    cad.correr()
    cad.guion = [cuadro_dibujo(1, amount="1")]
    cad.selecciones = [todos]
    r = cad.correr()
    chk(r == "fin" and cad.vistos[-1]["tiles"].get("points_status") == "Al ejecutar se piden los puntos"
        and cad.pedidas == 2 and not revisar_cambios(cad, antes, lambda z: z + 1.0),
        "G2) seleccionar y cancelar: la vez siguiente vuelve a pedir los puntos (no usa la selección vieja)")

    # G3) valor de una sesión anterior sin Fuente de datos; Unir después de usar el dibujo
    cad = dibujo(carpeta)
    viejo = [x for x in cad.L.llamar("xyz:process-defaults", "") if not (es_par(x) and x[1] == "source")]
    cad.L.glob[Sym("*XYZ:LAST-PROCESS*")] = viejo
    cad.guion = [{"cuadro": "XYZ_PROCESS", "boton": "cancel"}]
    cad.correr()
    chk(cad.vistos[-1]["tiles"].get("source") == "0",
        "G3) si lo guardado en la sesión no trae Fuente de datos (versión anterior), abre con Archivo")
    cad.guion = [cuadro_dibujo(5, boton="cancel")]
    cad.correr()
    cad.guion = [{"cuadro": "XYZ_PROCESS", "boton": "cancel"}]
    cad.correr("c:XYZUNIR")
    chk(cad.vistos[-1]["tiles"].get("source") == "0" and cad.vistos[-1]["tiles"].get("operation") == "4",
        "G3) Unir archivos (XYZUNIR) abre con Fuente Archivo aunque la última vez fuera el dibujo")

    # H) Lotes de XYZ-Tools: se marcan; el xdata se conserva
    cad = CAD(carpeta)
    cad.capa("XYZ_L1_01")
    cad.lote("L1")
    cad.lote("L2")
    for k, zz in enumerate([2.1, 2.7, 3.2, 5.0]):
        cad.punto("XYZ_L1_01", k, 0, zz, "L1", k + 1)
    for k in range(3):
        cad.punto("XYZ_L1_01", k, 5, 9.0, "L2", k + 1)          # fuera de rangos: L2 no cambia
    cad.guion = [cuadro_dibujo(2, ranges=RANGOS)]
    cad.selecciones = [todos]
    r = cad.correr()
    rec1, rec2 = cad.entget(cad.lotes["L1"]), cad.entget(cad.lotes["L2"])
    chk(r == "fin" and "EDICION_EN_DIBUJO=RANGOS_Z; revisar etiquetas, clases y leyenda" in [campo([x], 1) for x in rec1 if es_par(x, 1)]
        and not any("EDICION" in str(x) for x in rec2)
        and all(e[2] and e[2][1][1] in (dot(1000, "L1"), dot(1000, "L2")) for e in cad.ents if campo(e[1], 0) == "POINT")
        and "Lotes de XYZ-Tools marcados como editados" in cad.alertas[-1],
        "H) el lote con puntos cambiados queda marcado (revisar etiquetas); el otro no; el xdata de los puntos sigue")

    # I) PZ directo (ya no hay botón Procesar en el cuadro de importar)
    cad = dibujo(carpeta)
    antes = originales(cad)
    cad.guion = [cuadro_dibujo(1, amount="0.25")]
    cad.selecciones = [todos]
    chk(cad.correr("c:PZ") == "fin" and not revisar_cambios(cad, antes, lambda z: z + 0.25)
        and [f["cuadro"] for f in cad.vistos] == ["XYZ_PROCESS"] and cad.limpio(),
        "I) PZ: offset +0.25 en el dibujo, sin pasar por el cuadro de importar")

# ---------------------------------------------------------------------------
# 4. Seguridad
# ---------------------------------------------------------------------------
def seguridad(carpeta):
    print("\n4. SEGURIDAD")
    # DESHACER apagado
    cad = dibujo(carpeta)
    antes = originales(cad)
    cad.L.glob[Sym("*SYSVAR-UNDOCTL*")] = 0
    cad.guion = [cuadro_dibujo(2, ranges=RANGOS)]
    cad.selecciones = [todos]
    r = cad.correr()
    chk(r == "abortado" and originales(cad) == antes and not cad.marcas and "Active DESHACER" in cad.texto()
        and cad.limpio() and cad.var("DIMZIN") == 8 and cad.var("CMDECHO") == 1,
        "DESHACER apagado: avisa, no toca nada, borra el DCL temporal y restaura las variables")

    # falla a medias en rangos -> todo se restaura
    for n in (1, 40, 150):
        cad = dibujo(carpeta)
        antes = originales(cad)
        cad.fallar_entmod = n
        cad.guion = [cuadro_dibujo(2, ranges=RANGOS)]
        cad.selecciones = [todos]
        r = cad.correr()
        chk(r == "abortado" and originales(cad) == antes and cad.marcas == ["inicio", "fin"]
            and ("Se restauraron los puntos modificados." in cad.texto() or n == 1)
            and "No se pudo cambiar un punto" in cad.texto() and cad.limpio() and cad.var("DIMZIN") == 8,
            "falla el cambio número %d: se restauran los %d ya cambiados y se cierra el deshacer" % (n, n - 1))

    # falla a medias al eliminar -> vuelven los borrados
    cad = dibujo(carpeta)
    antes = originales(cad)
    cad.fallar_entdel = 7
    cad.guion = [cuadro_dibujo(3, remove_min="2", remove_max="3")]
    cad.selecciones = [todos]
    r = cad.correr()
    chk(r == "abortado" and originales(cad) == antes and all(p[5] for p in cad.puntos())
        and "Se restauraron los puntos modificados." in cad.texto() and cad.limpio(),
        "falla un borrado: los 6 puntos ya borrados vuelven")

    # falla con lotes: también vuelve el historial del lote
    cad = CAD(carpeta)
    cad.capa("XYZ_L1_01")
    cad.lote("L1")
    for k, zz in enumerate([2.1, 2.7, 3.2]):
        cad.punto("XYZ_L1_01", k, 0, zz, "L1", k + 1)
    rec = cad.entget(cad.lotes["L1"])
    cad.L.llamar("xyz:mark-edited-lots", ["L1"], "RANGOS_Z", None)      # simula marca previa a una falla
    log = cad.L.glob[Sym("*XYZ:SCREEN-LOG*")]
    chk(cad.L.llamar("xyz:draw-restore", log) == 0 and cad.entget(cad.lotes["L1"]) == rec,
        "xyz:draw-restore también regresa el historial del lote")

    # Esc / Enter al seleccionar
    cad = dibujo(carpeta)
    antes = originales(cad)
    cad.guion = [cuadro_dibujo(2, ranges=RANGOS)]
    cad.selecciones = [None]
    chk(cad.correr() == "fin" and originales(cad) == antes and not cad.marcas
        and "No se seleccionaron puntos; no se cambio nada." in cad.texto() and cad.limpio(),
        "sin puntos seleccionados (Enter/Esc): no cambia nada")

    # sólo capas bloqueadas
    cad = dibujo(carpeta)
    antes = originales(cad)
    cad.guion = [cuadro_dibujo(1, amount="1")]
    cad.selecciones = [lambda e: campo(e[1], 8) == "BLOQ"]
    chk(cad.correr() == "fin" and originales(cad) == antes
        and "Puntos modificados: 0" in cad.alertas[-1] and "En capas bloqueadas (no se tocan): 10" in cad.alertas[-1],
        "sólo puntos en capa bloqueada: no cambia ninguno y lo dice")


# ---------------------------------------------------------------------------
# 5. Archivo
# ---------------------------------------------------------------------------
def archivo(carpeta):
    print("\n5. ARCHIVO (el mismo cuadro)")
    cad = dibujo(carpeta)
    antes = originales(cad)
    datos = os.path.join(carpeta, "puntos.xyz")
    with open(datos, "w", newline="\r\n") as f:
        for i, (x, y, z, c) in sorted(antes.items()):
            if c == "BATI":
                f.write("%.3f %.3f %s\n" % (x, y, repr(z)))
    cad.guion = [{"cuadro": "XYZ_PROCESS", "tiles": {"source": "0", "file": datos, "operation": "2", "ranges": RANGOS},
                  "acciones": ["source"], "boton": "accept"}]
    r = cad.correr()
    salida = os.path.join(carpeta, "puntos_MOD.xyz")
    ok = r == "fin" and os.path.exists(salida)
    zf = [float(l.split()[2]) for l in open(salida)] if ok else []
    zd = [con_rangos(v[2]) for _i, v in sorted(antes.items()) if v[3] == "BATI"]
    chk(ok and len(zf) == len(zd) and all(abs(a - b) < 1e-9 for a, b in zip(zf, zd)) and originales(cad) == antes
        and cad.pedidas == 0 and cad.limpio(),
        "Fuente Archivo con los mismos rangos: el archivo nuevo tiene las mismas Z que da el dibujo (%d puntos)" % len(zf))
    for n in os.listdir(carpeta):
        if n.startswith("puntos"):
            os.remove(os.path.join(carpeta, n))

    # P-Z con Fuente Archivo abre Procesar con Fuente Archivo (aunque la última vez fue dibujo)
    cad = dibujo(carpeta)
    open(datos, "w").write("1 2 3\n")
    cad.guion = [cuadro_dibujo(1, amount="0", boton="cancel")]
    cad.correr()
    cad.guion = [{"cuadro": "XYZ_POINTTOOLS", "tiles": {"pt_source": "1", "pt_operation": "1", "pt_offset": "0.5",
                                                        "pt_file": datos}, "boton": "accept"},
                 {"cuadro": "XYZ_PROCESS", "boton": "cancel"}]
    r = cad.correr("c:P-Z")
    chk(r == "fin" and cad.vistos[-1]["cuadro"] == "XYZ_PROCESS" and cad.vistos[-1]["tiles"].get("source") == "0"
        and cad.vistos[-1]["tiles"].get("file") == datos and cad.vistos[-1]["modos"].get("file") == 0,
        "P-Z con Archivo: Procesar abre con Fuente Archivo y el archivo elegido")
    os.remove(datos)


def main():
    if not os.path.exists(XYZ):
        print("No existe %s: ejecute construir_bundle.py" % XYZ)
        return 1
    carpeta = tempfile.mkdtemp(prefix="xyz_")
    try:
        funciones(carpeta)
        cuadro(carpeta)
        puntos_dibujo(carpeta)
        seguridad(carpeta)
        archivo(carpeta)
    finally:
        shutil.rmtree(carpeta, ignore_errors=True)
    print("\nRESULTADO: %s" % ("OK" if not FALLAS else "%d FALLAS" % len(FALLAS)))
    return 1 if FALLAS else 0


if __name__ == "__main__":
    sys.exit(main())
