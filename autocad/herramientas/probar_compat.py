# -*- coding: utf-8 -*-
"""
Prueba de compatibilidad AutoCAD / ZWCAD (inglés y español):

  1. Reglas de compat.py sobre ejemplos (lo que se reescribe y cómo).
  2. Funciones nuevas de MEMO_Lib con minilisp (ESC en cualquier idioma...).
  3. El bundle generado: ningún LISP con command-s sin respaldo, funciones
     de Express Tools o comandos sin "_"; el menú de ZWCAD bien formado
     (submenús cerrados, iconos que existen, comandos definidos).

    python herramientas/construir_bundle.py
    python herramientas/probar_compat.py
"""
import os
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import catalogo as cat  # noqa: E402
import compat  # noqa: E402
from minilisp import Lisp  # noqa: E402

CONT = os.path.join(os.path.dirname(AQUI), "GeoMar.bundle", "Contents")
fallos = 0


# GeoMar: el menú usa los nombres GM; para compararlo con el original se
# traducen al comando de antes
ANTES = {n: v for v, n in cat.NOMBRES_GM.items()}


def antes(c):
    return ANTES.get(c, c)


def ver(desc, obtenido, esperado):
    global fallos
    ok = obtenido == esperado
    fallos += not ok
    print("  %s %-58s %s" % ("OK " if ok else "MAL", desc[:58], "" if ok else "\n      obtenido: %r\n      esperado: %r" % (obtenido, esperado)))


def adaptar(t):
    return compat.adaptar(t)[0]


def reglas():
    print("Reglas de compat.py:")
    ver("command-s con respaldo",
        adaptar('(command-s "_.ZOOM" "_E")'), '(if command-s (command-s "_.ZOOM" "_E") (command "_.ZOOM" "_E"))')
    ver("command-s ya protegido no cambia",
        adaptar('(if command-s (command-s "_.ZOOM" "_E") (command "_.ZOOM" "_E"))'),
        '(if command-s (command-s "_.ZOOM" "_E") (command "_.ZOOM" "_E"))')
    ver("command dentro de *error*",
        adaptar('(defun *error* (m) (command "_.UNDO" "_E"))'),
        '(defun *error* (m) (if command-s (command-s "_.UNDO" "_E") (command "_.UNDO" "_E")))')
    ver("LAYER -> -LAYER", adaptar('(command "_.LAYER" "_M" "X" "")'), '(command "_.-LAYER" "_M" "X" "")')
    ver("TILEMODE por setvar", adaptar('(command "_.TILEMODE" "1")'), '(setvar "TILEMODE" 1)')
    ver("-STYLE -> memo:estilo-texto",
        adaptar('(command "_.-STYLE" "TX" "Arial" 0.2 1.0 0 "_N" "_N")'), '(memo:estilo-texto "TX" "Arial" 0.2 1.0)')
    ver("acet-ui-message -> memo:ui-message",
        adaptar('(acet-ui-message "Hola" "T" 4)'), '(memo:ui-message "Hola" "T" 4)')
    ver("ESC en inglés -> cualquier idioma",
        adaptar('(if (/= msg "Function cancelled") (princ msg))'), '(if (not (memo:cancelado-p msg)) (princ msg))')
    ver("member de mensajes de ESC",
        adaptar('(member msg \'("Function cancelled" "quit / exit abort"))'), "(memo:cancelado-p msg)")
    ver("ficha Model por ModelType",
        adaptar('(/= (vla-get-Name lay) "Model")'), "(= (vla-get-ModelType lay) :vlax-false)")
    ver("-VIEW _W: borrar antes y _non",
        adaptar('(command "_.-VIEW" "_W" n p1 p2)'),
        '(progn (memo:borrar-vista n) (command "_.-VIEW" "_W" n "_non" p1 "_non" p2))')
    ver("vl-catch-all-apply 'command-s",
        adaptar('(vl-catch-all-apply \'command-s (list "_.ZOOM" "_E"))'),
        "(if command-s (vl-catch-all-apply 'command-s (list \"_.ZOOM\" \"_E\")) "
        "(vl-catch-all-apply 'memo:comando-lista (list (list \"_.ZOOM\" \"_E\"))))")
    ver("MILLISECS", adaptar('(setq t0 (getvar "MILLISECS"))'), "(setq t0 (memo:millisecs))")
    ver("setvar de variable dudosa", adaptar('(setvar "MODEMACRO" "x")'),
        "(vl-catch-all-apply 'setvar (list \"MODEMACRO\" \"x\"))")
    ver("setvar normal no cambia", adaptar('(setvar "OSMODE" 0)'), '(setvar "OSMODE" 0)')
    ver("vl-exit-with-error -> exit", adaptar('(vl-exit-with-error "")'), "(exit)")
    ver("vl-catch-all-apply con un solo argumento",
        adaptar("(vl-catch-all-apply '(lambda () (f)))"), "(vl-catch-all-apply '(lambda () (f)) nil)")
    ver("vl-catch-all-apply con lista no cambia",
        adaptar("(vl-catch-all-apply 'f (list 1))"), "(vl-catch-all-apply 'f (list 1))")
    ver("comentarios y cadenas no se tocan",
        adaptar(';; (command-s "_.X")\n(princ "(command-s)")'), ';; (command-s "_.X")\n(princ "(command-s)")')
    print("Revisión:")
    ver("comando sin _ es ERROR", [n for _l, n, _m in compat.revisar('(command "LINE" p1 p2 "")')], ["ERROR"])
    ver("opción sin _ es AVISO", [n for _l, n, _m in compat.revisar('(command "_.ZOOM" "E")')], ["AVISO"])
    ver("nombres de capa en -LAYER no son opciones",
        compat.revisar('(command "_.-LAYER" "_M" "CONCEPTOS" "_C" "7" "" "_L" "CONTINUOUS" "" "")'), [])
    ver("acet-* es ERROR", [n for _l, n, _m in compat.revisar('(acet-ui-message "x")')], ["ERROR"])
    ver("lambda que termina en vl-catch-all-apply es ERROR",
        [n for _l, n, _m in compat.revisar("(vl-catch-all-apply '(lambda () (f) (vl-catch-all-apply 'g nil)) nil)")],
        ["ERROR"])
    ver("lambda que termina en T está bien",
        compat.revisar("(vl-catch-all-apply '(lambda () (f) (vl-catch-all-apply 'g nil) T) nil)"), [])
    ver("barra invertida sin duplicar es ERROR",
        [n for _l, n, _m in compat.revisar('(findfile (strcat d "\\MEMO_Cargador.lsp"))')], ["ERROR"])
    ver("barras duplicadas, / y \\n están bien",
        compat.revisar('(princ "C:\\\\Datos\\n") (findfile "C:/Datos/x.lsp") (princ "\\"hola\\"")'), [])
    ver("vl-catch-all-apply sin lista es ERROR",
        [n for _l, n, _m in compat.revisar("(vl-catch-all-apply '(lambda () (f)))")], ["ERROR"])


def biblioteca():
    print("MEMO_Lib (minilisp, sin AutoCAD):")
    L = Lisp()
    L.cargar(os.path.join(CONT, "LISP", "Sistema", "MEMO_Lib.lsp"))
    for msg, esperado in [("Function cancelled", True), ("Función cancelada", True),
                          ("quit / exit abort", True), ("salir / abandonar", True), ("", True),
                          ("bad argument type: numberp: nil", False),
                          ("tipo de argumento erróneo: numberp: nil", False)]:
        ver("ESC: %r" % msg, L.llamar("memo:cancelado-p", msg) is not None, esperado)
    ver("programa sin ActiveX -> AUTOCAD", L.llamar("memo:programa"), "AUTOCAD")
    ver("memo:num texto", L.llamar("memo:num", "2.5", 0.0), 2.5)
    ver("memo:num entero", L.llamar("memo:num", 3, 0.0), 3.0)
    ver("memo:num nil", L.llamar("memo:num", None, 1.0), 1.0)
    ver("memo:reemplazar", L.llamar("memo:reemplazar", "a-b-c", "-", "+"), "a+b+c")


def bundle():
    print("Bundle generado:")
    lisps = []
    for raiz, _d, fs in os.walk(CONT):
        for f in fs:
            if f.lower().endswith((".lsp", ".mnl")):
                lisps.append(os.path.join(raiz, f))
    errores = []
    for p in lisps:
        texto = open(p, encoding="latin-1").read()
        for lin, nivel, msg in compat.revisar(texto):
            if nivel == "ERROR":
                errores.append("%s L%d %s" % (os.path.relpath(p, CONT), lin, msg))
    ver("%d LISP sin errores de compatibilidad" % len(lisps), errores, [])

    mnu = open(os.path.join(CONT, "GeoMar_ZWCAD.mnu"), encoding="cp1252").read().splitlines()
    ver("menú: grupo GeoMar_ZW", "***MENUGROUP=GeoMar_ZW" in mnu, True)
    pop = mnu[mnu.index("***POP1") + 2: mnu.index("***TOOLBARS")]
    nivel, minimo = 0, 0
    for l in pop:
        m = re.search(r"\[(.*?)\]", l)
        if not m:
            continue
        etiqueta = m.group(1)
        if etiqueta.startswith("->"):
            nivel += 1
        while etiqueta.startswith("<-"):
            nivel -= 1
            etiqueta = etiqueta[2:]
        minimo = min(minimo, nivel)
    ver("menú: submenús abiertos y cerrados", (nivel, minimo), (0, 0))
    sec = mnu.index("***HELPSTRINGS")
    definidos = [l.split()[0] for l in mnu[:sec] if re.match(r"^[A-Za-z_][A-Za-z0-9_]* \[", l)]
    repetidos = sorted({i for i in definidos if definidos.count(i) > 1})
    ver("menú: %d identificadores únicos" % len(definidos), repetidos, [])
    sin_def = sorted({l.split()[0] for l in mnu[sec + 1:] if l.strip()} - set(definidos))
    ver("menú: cada texto de ayuda tiene su elemento", sin_def, [])
    iconos = re.findall(r'"(MEMO_[^"]+\.bmp)"', "\n".join(mnu))
    faltan = sorted({i for i in iconos if not os.path.exists(os.path.join(CONT, "Iconos", i))})
    ver("menú: %d iconos existen" % len(iconos), faltan, [])
    cargador = open(os.path.join(CONT, "MEMO_Cargador.lsp"), encoding="cp1252").read()
    registrados = set(re.findall(r'"([A-Z0-9_\-]+)"', " ".join(re.findall(r"\(memo:al [^\n]*", cargador))))
    registrados |= set(cat.COMANDOS_CARGADOR)
    alias = dict(re.findall(r'\(memo:alias "([^"]+)" "([^"]+)"\)', cargador))
    ver("cargador: cada nombre GM es atajo a un comando que existe",
        sorted(n for n, v in alias.items() if v not in registrados), [])
    ver("cargador: todos los nombres GeoMar", sorted(alias), sorted(cat.NOMBRES_GM.values()))
    macros = set(re.findall(r"\^C\^C([^;]+);", "\n".join(mnu)))
    ver("menú: %d comandos existen" % len(macros), sorted(macros - set(alias)), [])
    ver("menú: todos con nombre GeoMar", sorted(m for m in macros if not (m.startswith("GM") or m == "GEOMAR")), [])
    for c in ("c:MEMOPRO", "c:MEMO_MENU", "memo:menu-zwcad", "memo:es-zwcad"):
        ver("cargador define %s" % c, ("(defun %s " % c) in cargador, True)
    inst = open(os.path.join(CONT, "GeoMar_Instalar.lsp"), encoding="cp1252").read()
    ver("instalador: rutas de soporte por ActiveX", "vla-put-SupportPath" in inst, True)
    mnl = open(os.path.join(CONT, "GeoMar_ZWCAD.mnl"), encoding="ascii").read()
    ver("MNL de ZWCAD carga el cargador", "MEMO_Cargador.lsp" in mnl, True)
    mnl_ac = open(os.path.join(CONT, "GeoMar.mnl"), encoding="ascii").read()
    ver("MNL de AutoCAD busca junto al menú", "vla-get-MenuFileName" in mnl_ac and '"GeoMar"' in mnl_ac, True)
    ver("MNL de ZWCAD busca junto al menú", "vla-get-MenuFileName" in mnl and '"GeoMar_ZW"' in mnl, True)
    ver("cargador usa la carpeta desde la que se cargó", "memo:*dir-cargador*" in cargador, True)
    for c in ("(defun memoi:diagnostico", "SECURELOAD", "TRUSTEDPATHS", "(defun memoi:copias"):
        ver("instalador: %s" % c, c in inst, True)
    # fichas de la cinta: sin WorkspaceBehavior, AutoCAD carga el CUIX pero no
    # las agrega al espacio de trabajo (no se ven)
    rib = zipfile.ZipFile(os.path.join(CONT, "GeoMar.cuix")).read("RibbonRoot.cui").decode("utf-8")
    fichas = re.findall(r"<RibbonTabSource\b[^>]*>", rib)
    ver("CUIX: %d fichas que AutoCAD agrega al espacio de trabajo" % len(fichas),
        [f for f in fichas if 'WorkspaceBehavior="AddTabOnly"' not in f], [])
    ver("CUIX: las fichas del catálogo", len(fichas), len(cat.FICHAS))
    # el espacio de trabajo recuerda la ficha por su UID: la ficha MemoPRO
    # usa el de "MemoPRO Estimaciones" de la 3.2.3, que el usuario ya veía
    ver("CUIX: la ficha GeoMar conserva el UID de la 3.2.3",
        bool(re.search(r'Text="GeoMar" UID="RBNU_900_8CA80"', fichas[0])), True)
    n = [f[0] for f in cat.FICHAS]
    nombres_fichas = n[0] if len(n) == 1 else ", ".join(n[:-1]) + " y " + n[-1]
    ver("MEMO_MENU nombra las fichas reales", "Mostrar fichas > marque %s." % nombres_fichas in cargador, True)
    cuix = zipfile.ZipFile(os.path.join(CONT, "GeoMar.cuix"))
    uids = re.findall(r'\bUID="([^"]+)"', "\n".join(cuix.read(x).decode("utf-8") for x in cuix.namelist() if x.endswith(".cui")))
    ver("CUIX: %d UID sin repetir" % len(uids), sorted(u for u, k in Counter(uids).items() if k > 1), [])


# ---------------------------------------------------------------------------
# El menú como el menú Memo original (originales/MEMO_SISTEMA/Memo.cuix)
# ---------------------------------------------------------------------------
def _sin_acentos(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def _arbol_pop(z):
    """Menú desplegable de un CUIX: [comando | (submenú, [...])]."""
    macros = {m.get("UID"): antes(m.find(".//Command").text.replace("^C^C", "").strip())
              for m in ET.fromstring(z.read("MenuGroup.cui")).iter("MenuMacro")}
    pm = ET.fromstring(z.read("PopMenuRoot.cui"))
    menus = {p.get("UID"): p for p in pm.findall("PopMenu")}

    def armar(p):
        out = []
        for h in p:
            if h.tag == "PopMenuItem":
                out.append(macros[h.find("MenuItem/MacroRef").get("MenuMacroID")])
            elif h.tag == "PopMenuRef":
                s = menus[h.get("pUID")]
                out.append((s.find("Name").text, armar(s)))
        return out
    raices = [p for p in menus.values() if p.find("Alias") is not None]
    referidos = [r.get("pUID") for r in pm.iter("PopMenuRef")]
    return armar(raices[0]), len(raices), referidos, set(menus) - {raices[0].get("UID")}


def _arbol_mnu(lineas):
    """Menú desplegable de un MNU (sin la línea del título)."""
    raiz = []
    pila = [raiz]
    for l in lineas:
        m = re.match(r"^\S*\s*\[(.*?)\](.*)$", l)
        if not m or m.group(1) == "--":
            continue
        et, macro = m.group(1), m.group(2)
        if et.startswith("->"):
            pila[-1].append((et[2:], []))
            pila.append(pila[-1][-1][1])
            continue
        cierres = 0
        while et.startswith("<-"):
            cierres, et = cierres + 1, et[2:]
        pila[-1].append(antes(re.match(r"\^C\^C([^;]+);", macro).group(1)))
        for _ in range(cierres):
            pila.pop()
    return raiz, len(pila)


def menu_original():
    """La cinta y el menú desplegable siguen el menú Memo original: mismos
    grupos, en el mismo orden y con los mismos comandos (con su nombre
    actual); lo nuevo, en "Más comandos" o al desplegar el panel."""
    print("Menú como el original (Memo.cuix):")
    nuevo = {v: n for v, (n, _a) in cat.RENOMBRADOS.items()}
    nuevo.update({"MP": "MALLA-PUNTOS", "AM2": "MAREA", "HA2": "MAREA",
                  "CCN": "COLZ"})   # 3.2.15: el botón de CCN es COLZ (CCN sigue de alias)

    def renombrar(nodos):
        out = []
        for n in nodos:
            if isinstance(n, tuple):
                out.append((_sin_acentos(n[0]), renombrar(n[1])))
            elif not out or out[-1] != nuevo.get(n, n):   # AM2 y HA2 -> un MAREA
                out.append(nuevo.get(n, n))
        return out
    orig = renombrar(_arbol_pop(zipfile.ZipFile(os.path.join(os.path.dirname(AQUI), "originales", "MEMO_SISTEMA", "Memo.cuix")))[0])
    ver("Memo.cuix original: 9 grupos", len(orig), 9)
    # 3.2.20 (pedido del usuario): "Nube de Puntos" y "Batimetria" se juntan en
    # "Hidrografia", en el lugar de Batimetria; sus comandos siguen en el grupo
    juntos = [c for n in orig if n[0] in ("Nube de Puntos", "Batimetria") for c in n[1]]
    hidro_it, hidro_mas = next((it, m) for _t, _k, ps in cat.FICHAS for g, it, m in ps if g == "Hidrografía")
    hidro_cmds = [c for it in hidro_it for c in (it if isinstance(it, list) else [it])]
    ver("Hidrografía: tiene los comandos de Nube de Puntos y Batimetría del original",
        [c for c in juntos if c not in hidro_cmds + hidro_mas], [])
    orig = [("Hidrografia", hidro_cmds) if n[0] == "Batimetria" else n for n in orig if n[0] != "Nube de Puntos"]

    # catálogo: lo visible de cada grupo es lo del original
    grupos = [(g, [c for it in items for c in (it if isinstance(it, list) else [it])], mas)
              for _t, _k, ps in cat.FICHAS for g, items, mas in ps]
    planos = []
    for g, cmds in [(n[0], n[1]) for n in orig]:
        planos.append((g, [c for c in cmds if isinstance(c, str)]))
        planos += [(s[0], s[1]) for s in cmds if isinstance(s, tuple)]
    ver("cinta: grupos en el orden del original (y MEMO)", [_sin_acentos(g) for g, _c, _m in grupos],
        [g for g, _c in planos] + ["GeoMar"])
    ver("cinta: botones a la vista = comandos del original", [(_sin_acentos(g), c) for g, c, _m in grupos[:-1]], planos)

    # CUIX generado: paneles, botones a la vista y al desplegar
    z = zipfile.ZipFile(os.path.join(CONT, "GeoMar.cuix"))
    macros = {m.get("UID"): antes(m.find(".//Command").text.replace("^C^C", "").strip())
              for m in ET.fromstring(z.read("MenuGroup.cui")).iter("MenuMacro")}
    rib = ET.fromstring(z.read("RibbonRoot.cui"))
    paneles = {p.get("UID"): p for p in rib.iter("RibbonPanelSource")}
    tab = next(rib.iter("RibbonTabSource"))
    obtenido = []
    for ref in tab.iter("RibbonPanelSourceReference"):
        p = paneles[ref.get("PanelId")]
        hijos = list(p)
        k = [h.tag for h in hijos].index("RibbonPanelBreak")
        bot = [[macros[b.get("MenuMacroID")] for h in parte for b in h.iter("RibbonCommandButton")]
               for parte in (hijos[:k], hijos[k + 1:])]
        obtenido.append((p.get("Text"), bot[0], bot[1]))
    ver("CUIX: paneles y botones (a la vista / al desplegar)", obtenido, [(g, c, m) for g, c, m in grupos])

    # menú desplegable generado = original + "Más comandos" + MEMO y Otros
    arbol, raices, referidos, subs = _arbol_pop(z)
    ver("menú desplegable: una sola raíz", raices, 1)
    ver("menú desplegable: cada submenú se usa una vez", sorted(referidos), sorted(subs))

    def sin_mas(nodos):
        return [(_sin_acentos(n[0]), sin_mas(n[1])) if isinstance(n, tuple) else n
                for n in nodos if not (isinstance(n, tuple) and n[0] == "Más comandos")]
    ver("menú desplegable: grupos extra al final", [n[0] for n in arbol[len(orig):]], ["GeoMar", "Otros comandos"])
    ver("menú desplegable: igual que el original", sin_mas(arbol[:len(orig)]), orig)

    def mas_de(nodos, ruta=""):
        out = {}
        for n in nodos:
            if isinstance(n, tuple):
                if n[0] == "Más comandos":
                    out[ruta] = n[1]
                else:
                    out.update(mas_de(n[1], n[0]))
        return out
    ver("menú desplegable: Más comandos = lo nuevo de cada grupo", mas_de(arbol), {g: m for g, _c, m in grupos if m})

    # ZWCAD: el mismo menú
    mnu = open(os.path.join(CONT, "GeoMar_ZWCAD.mnu"), encoding="cp1252").read().splitlines()
    zw, abiertos = _arbol_mnu(mnu[mnu.index("***POP1") + 3: mnu.index("***TOOLBARS")])
    ver("ZWCAD: submenús cerrados", abiertos, 1)
    ver("ZWCAD: mismo menú que AutoCAD", zw, ["MEMOPRO"] + [n for n in arbol if n[0] != "Otros comandos"])


def mnl():
    """GeoMar.mnl con ActiveX simulado: debe cargar el sistema aunque su
    carpeta no esté en las rutas de soporte (lo busca junto al menú)."""
    from minilisp import Sym, T
    print("GeoMar.mnl (minilisp, ActiveX simulado):")
    texto = open(os.path.join(CONT, "GeoMar.mnl"), encoding="ascii").read()

    def correr(existen=(), soporte=None, menu=None, cargado=False):
        L = Lisp()
        cargados = []
        existen = {e.upper() for e in existen}

        def findfile(ruta):
            q = ruta.replace("/", "\\").upper()
            if q in existen:
                return ruta
            if q == "MEMO_CARGADOR.LSP" and soporte:
                return soporte
            return None

        def item(_coleccion, nombre):
            if menu is None or nombre.upper() != "GEOMAR":
                raise RuntimeError("no existe el grupo")
            return "GRUPO"

        B = L.builtins
        B[Sym("FINDFILE")] = findfile
        B[Sym("VL-FILENAME-DIRECTORY")] = lambda r: r[:max(r.rfind("\\"), r.rfind("/"))]
        B[Sym("VLAX-GET-ACAD-OBJECT")] = lambda: "ACAD"
        B[Sym("VLA-GET-MENUGROUPS")] = lambda _a: "GRUPOS"
        B[Sym("VLA-ITEM")] = item
        B[Sym("VLA-GET-MENUFILENAME")] = lambda _g: menu
        B[Sym("LOAD")] = lambda r: cargados.append(r)
        if cargado:
            L.glob[Sym("MEMO:CARGADO")] = T
        for forma in L.leer(texto):
            L.ev(forma)
        return cargados, L.get(Sym("MEMO:*DIR-CARGADOR*"))

    c, d = correr(existen=[r"C:\B\Contents\MEMO_Cargador.lsp"], menu=r"C:\B\Contents\GeoMar.cuix")
    ver("sin rutas de soporte: lo busca junto al menú", (c, d),
        ([r"C:\B\Contents/MEMO_Cargador.lsp"], r"C:\B\Contents"))
    c, d = correr(soporte=r"C:\S\MEMO_Cargador.lsp", menu=r"C:\B\Contents\GeoMar.cuix")
    ver("sin cargador junto al menú: usa findfile", (c, d), ([r"C:\S\MEMO_Cargador.lsp"], r"C:\S"))
    c, d = correr(existen=[r"C:\B\Contents\MEMO_Cargador.lsp"], soporte=r"C:\VIEJA\MEMO_Cargador.lsp",
                  menu=r"C:\B\Contents\GeoMar.cuix")
    ver("copia vieja en rutas de soporte: usa la del menú", (c, d),
        ([r"C:\B\Contents/MEMO_Cargador.lsp"], r"C:\B\Contents"))
    c, d = correr(soporte=r"C:\S\MEMO_Cargador.lsp")
    ver("sin menú (ActiveX falla): usa findfile", (c, d), ([r"C:\S\MEMO_Cargador.lsp"], r"C:\S"))
    c, _d = correr(soporte=r"C:\S\MEMO_Cargador.lsp", cargado=True)
    ver("ya cargado: no vuelve a cargar", c, [])
    c, _d = correr(menu=r"C:\B\Contents\GeoMar.cuix")
    ver("sin cargador junto al menú: no truena", c, [])
    c, _d = correr()
    ver("sin menú ni rutas: no truena", c, [])


def copias():
    """memo:aviso-copias: sólo avisa de copias de versión anterior y dice qué
    carpeta quitar (el .bundle completo; si no es un bundle, que la mueva)."""
    from minilisp import Sym, T
    print("Aviso de copias anteriores (minilisp):")
    texto = open(os.path.join(CONT, "MEMO_Cargador.lsp"), encoding="cp1252").read()
    nombres = {"MEMO:VER-NUM", "MEMO:CARPETA-A-BORRAR", "MEMO:AVISO-COPIAS"}

    def defuns(formas):
        for f in formas:
            if isinstance(f, list) and f:
                if f[0] == "DEFUN" and f[1] in nombres:
                    yield f
                else:
                    yield from defuns(f)

    def correr(copias, zw=False):
        L = Lisp()
        salida = []

        def princ(*a):
            if a and isinstance(a[0], str):
                salida.append(a[0])
            return a[0] if a else None

        L.builtins[Sym("PRINC")] = princ
        n = 0
        for f in defuns(L.leer(texto)):
            L.ev(f)
            n += 1
        assert n == len(nombres), "faltan funciones del aviso de copias en el cargador"
        lista = [[d.upper(), d, v] for d, v in copias]
        mejor = None
        for c in lista:
            if mejor is None or L.ev(L.leer('(memo:ver-num "%s")' % c[2])[0]) > L.ev(L.leer('(memo:ver-num "%s")' % mejor[2])[0]):
                mejor = c
        L.glob[Sym("MEMO:*COPIAS*")] = lista or None
        L.glob[Sym("MEMO:*MEJOR*")] = mejor
        L.glob[Sym("MEMO:*ZW*")] = T if zw else None
        L.ev(L.leer("(memo:aviso-copias)")[0])
        return "".join(salida)

    pf = "C:/Program Files/Autodesk/ApplicationPlugins/GeoMar.bundle/Contents"
    vieja = "C:/Users/u/AppData/Roaming/Autodesk/ApplicationPlugins/MEMO_SISTEMA.bundle/Contents"
    ver("una sola copia: sin aviso", correr([(pf, "3.2.2")]), "")
    ver("misma versión (copia de %APPDATA%\\MemoPRO): sin aviso",
        correr([(pf, "3.2.2"), ("C:/Users/u/AppData/Roaming/MemoPRO", "3.2.2")]), "")
    s = correr([(vieja, "2.5.2"), (pf, "3.2.2")])
    ver("bundle viejo: dice borrar el .bundle completo",
        ("ATENCIÓN" in s, "borre estas carpetas:" in s,
         s.rstrip().endswith(r"C:\Users\u\AppData\Roaming\Autodesk\ApplicationPlugins\MEMO_SISTEMA.bundle"),
         s.count("\n     ")),             # una sola carpeta a quitar: la vieja
        (True, True, True, 1))
    s = correr([(pf, "3.2.2"), ("C:/Program Files/Autodesk/AutoCAD 2026/Support/MEMO_SISTEMA_bundle/Contents", "2.5.2")])
    ver("bundle copiado a mano en Support: el _bundle completo",
        s.rstrip().endswith(r"\Support\MEMO_SISTEMA_bundle") and "borre estas carpetas:" in s, True)
    s = correr([(pf, "3.2.2"), ("C:/Program Files/Autodesk/AutoCAD 2024/Support/MEMO_SISTEMA", "0")])
    ver("carpeta suelta (puede tener LISP del usuario): que la mueva",
        ("anterior a 2.5.2" in s, "muévalas" in s, s.rstrip().endswith(r"\Support\MEMO_SISTEMA")),
        (True, True, True))
    s = correr([("C:/Users/u/AppData/Roaming/MemoPRO", "3.2.2"), ("D:/MEMO", "3.1.0")], zw=True)
    ver("ZWCAD: dice ZWCAD", "arranque de ZWCAD" in s and s.rstrip().endswith("D:\\MEMO"), True)


def menu():
    """memo:menu-autocad y memo:menu-zwcad con ActiveX y comandos simulados.
    Desde APPLOAD (otro comando activo) no deben usar (command) ni preguntar;
    desde la línea de comandos, sí (CUILOAD/MENULOAD de respaldo)."""
    from minilisp import Sym
    print("MEMO_MENU (minilisp, AutoCAD y ZWCAD simulados):")
    texto = open(os.path.join(CONT, "MEMO_Cargador.lsp"), encoding="cp1252").read()
    nombres = {"MEMO:LINEA-LIBRE", "MEMO:MENU-AUTOCAD", "MEMO:MENU-ZWCAD"}

    def defuns(formas):
        for f in formas:
            if isinstance(f, list) and f:
                if f[0] == "DEFUN" and f[1] in nombres:
                    yield f
                else:
                    yield from defuns(f)

    def correr(zw=False, cargado=False, activex=True, cmdload=True, apploading=False, atascado=False):
        L = Lisp()
        g = "GEOMAR_ZW" if zw else "GEOMAR"
        grupos = {g} if cargado else set()
        r = {"command": [], "getkword": 0, "menu_activex": 0, "barra": [], "vla_load": [], "texto": []}
        L.glob[Sym("MEMO:RAIZ")] = "C:/B/Contents"
        L.glob[Sym("*SYSVAR-CMDACTIVE*")] = 1 if apploading else 0
        L.glob[Sym("*SYSVAR-FILEDIA*")] = 1
        L.glob[Sym(":VLAX-FALSE")] = Sym(":VLAX-FALSE")

        def vla_load(_grupos, archivo):
            r["vla_load"].append(archivo)
            if not activex:
                raise RuntimeError("no se pudo cargar")
            grupos.add(g)

        def command(*a):
            r["command"].append(a)
            if a and a[0] in ("_.CUILOAD", "_.MENULOAD"):
                if cmdload:
                    grupos.add(g)
                if atascado:
                    L.glob[Sym("*SYSVAR-CMDACTIVE*")] = 1

        def item(col, nombre):
            if col == "GRUPOS" and nombre.upper() == g and g in grupos:
                return "GRUPO"
            if col == "MENUS" and nombre.upper() == "GEOMAR":
                return "POP"
            raise RuntimeError("no existe")

        def getkword(_msg):
            r["getkword"] += 1

        def princ(*a):
            if a and isinstance(a[0], str):
                r["texto"].append(a[0])
            return a[0] if a else None

        B = L.builtins
        B[Sym("MENUGROUP")] = lambda n: n if n.upper() in grupos else None
        B[Sym("FINDFILE")] = lambda ruta: ruta
        B[Sym("VLAX-GET-ACAD-OBJECT")] = lambda: "ACAD"
        B[Sym("VLA-GET-MENUGROUPS")] = lambda _a: "GRUPOS"
        B[Sym("VLA-LOAD")] = vla_load
        B[Sym("VLA-ITEM")] = item
        B[Sym("VLA-GET-MENUS")] = lambda _g: "MENUS"
        B[Sym("VLA-GET-ONMENUBAR")] = lambda _m: Sym(":VLAX-FALSE")
        B[Sym("VLA-GET-MENUBAR")] = lambda _a: "BARRA"
        B[Sym("VLA-GET-COUNT")] = lambda _x: 0
        B[Sym("VLA-INSERTINMENUBAR")] = lambda m, _i: r["barra"].append(m)
        B[Sym("COMMAND")] = command
        B[Sym("INITGET")] = lambda *a: None
        B[Sym("GETKWORD")] = getkword
        B[Sym("PRINC")] = princ
        B[Sym("MEMO:MENU-ACTIVEX")] = lambda: r.__setitem__("menu_activex", r["menu_activex"] + 1)
        B[Sym("MEMO:MENU-EN-BARRA")] = lambda grupo: r["barra"].append(grupo)
        n = 0
        for f in defuns(L.leer(texto)):
            L.ev(f)
            n += 1
        assert n == len(nombres), "faltan funciones del menú en el cargador"
        L.ev(L.leer("(memo:menu-zwcad)" if zw else "(memo:menu-autocad)")[0])
        r["texto"] = "".join(r["texto"])
        r["cargado"] = g in grupos
        r["menubar"] = L.glob.get(Sym("*SYSVAR-MENUBAR*"))
        return r

    # AutoCAD
    r = correr(cargado=True, apploading=True)
    ver("AutoCAD, APPLOAD, menú ya cargado: sin command ni preguntas",
        (r["command"], r["getkword"], r["barra"], r["menubar"]), ([], 0, ["POP"], 1))
    r = correr(apploading=True)
    ver("AutoCAD, APPLOAD, menú sin cargar: lo carga con ActiveX",
        (r["vla_load"], r["command"], r["cargado"], r["getkword"]),
        ([r"C:\B\Contents\GeoMar.cuix"], [], True, 0))
    r = correr(apploading=True, activex=False)
    ver("AutoCAD, APPLOAD, ActiveX falla: sin command, pide escribir MEMO_MENU",
        (r["command"], r["menu_activex"], r["cargado"], "MEMO_MENU" in r["texto"]), ([], 0, False, True))
    r = correr(activex=False)
    ver("AutoCAD, línea de comandos, ActiveX falla: CUILOAD, pregunta y cinta",
        ([c[0] for c in r["command"]], r["cargado"], r["getkword"]), (["_.CUILOAD", "_.RIBBON"], True, 1))
    r = correr(activex=False, cmdload=False)
    ver("AutoCAD, línea de comandos, no carga: menú ActiveX de respaldo",
        (r["menu_activex"], r["cargado"]), (1, False))
    r = correr(cargado=True)
    ver("AutoCAD, línea de comandos, ya cargado: pregunta y cinta",
        (r["command"], r["getkword"]), ([("_.RIBBON",)], 1))
    # ZWCAD
    r = correr(zw=True, apploading=True)
    ver("ZWCAD, APPLOAD: carga con ActiveX, sin command",
        (r["command"], r["cargado"], r["barra"]), ([], True, ["GeoMar_ZW"]))
    r = correr(zw=True, apploading=True, activex=False)
    ver("ZWCAD, APPLOAD, ActiveX falla: sin command, pide escribir MEMO_MENU",
        (r["command"], r["menu_activex"], "MEMO_MENU" in r["texto"]), ([], 0, True))
    r = correr(zw=True, activex=False)
    ver("ZWCAD, línea de comandos, ActiveX falla: MENULOAD",
        ([c[0] for c in r["command"]], r["cargado"]), (["_.MENULOAD"], True))
    r = correr(zw=True, activex=False, atascado=True)
    ver("ZWCAD, MENULOAD se queda esperando: termina (máx. 4 Enter)",
        (r["command"].count(("",)), r["cargado"]), (4, True))


def main():
    reglas()
    biblioteca()
    mnl()
    copias()
    menu()
    bundle()
    menu_original()
    print("\n%s" % ("TODO BIEN" if not fallos else "%d FALLO(S)" % fallos))
    sys.exit(1 if fallos else 0)


if __name__ == "__main__":
    main()
