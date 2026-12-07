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

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import catalogo as cat  # noqa: E402
import compat  # noqa: E402
from minilisp import Lisp  # noqa: E402

CONT = os.path.join(os.path.dirname(AQUI), "MemoPRO.bundle", "Contents")
fallos = 0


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

    mnu = open(os.path.join(CONT, "MemoPRO_ZWCAD.mnu"), encoding="cp1252").read().splitlines()
    ver("menú: grupo MemoPRO_ZW", "***MENUGROUP=MemoPRO_ZW" in mnu, True)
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
    macros = set(re.findall(r"\^C\^C([^;]+);", "\n".join(mnu)))
    ver("menú: %d comandos existen" % len(macros), sorted(macros - registrados), [])
    for c in ("c:MEMOPRO", "c:MEMO_MENU", "memo:menu-zwcad", "memo:es-zwcad"):
        ver("cargador define %s" % c, ("(defun %s " % c) in cargador, True)
    inst = open(os.path.join(CONT, "MemoPRO_Instalar.lsp"), encoding="cp1252").read()
    ver("instalador: rutas de soporte por ActiveX", "vla-put-SupportPath" in inst, True)
    mnl = open(os.path.join(CONT, "MemoPRO_ZWCAD.mnl"), encoding="ascii").read()
    ver("MNL de ZWCAD carga el cargador", "MEMO_Cargador.lsp" in mnl, True)
    mnl_ac = open(os.path.join(CONT, "MemoPRO.mnl"), encoding="ascii").read()
    ver("MNL de AutoCAD busca junto al menú", "vla-get-MenuFileName" in mnl_ac and '"MemoPRO"' in mnl_ac, True)
    ver("MNL de ZWCAD busca junto al menú", "vla-get-MenuFileName" in mnl and '"MemoPRO_ZW"' in mnl, True)
    ver("cargador usa la carpeta desde la que se cargó", "memo:*dir-cargador*" in cargador, True)
    for c in ("(defun memoi:diagnostico", "SECURELOAD", "TRUSTEDPATHS", "(defun memoi:copias"):
        ver("instalador: %s" % c, c in inst, True)


def mnl():
    """MemoPRO.mnl con ActiveX simulado: debe cargar el sistema aunque su
    carpeta no esté en las rutas de soporte (lo busca junto al menú)."""
    from minilisp import Sym, T
    print("MemoPRO.mnl (minilisp, ActiveX simulado):")
    texto = open(os.path.join(CONT, "MemoPRO.mnl"), encoding="ascii").read()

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
            if menu is None or nombre.upper() != "MEMOPRO":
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

    c, d = correr(existen=[r"C:\B\Contents\MEMO_Cargador.lsp"], menu=r"C:\B\Contents\MemoPRO.cuix")
    ver("sin rutas de soporte: lo busca junto al menú", (c, d),
        ([r"C:\B\Contents/MEMO_Cargador.lsp"], r"C:\B\Contents"))
    c, d = correr(soporte=r"C:\S\MEMO_Cargador.lsp", menu=r"C:\B\Contents\MemoPRO.cuix")
    ver("con rutas de soporte: usa findfile", (c, d), ([r"C:\S\MEMO_Cargador.lsp"], r"C:\S"))
    c, _d = correr(soporte=r"C:\S\MEMO_Cargador.lsp", cargado=True)
    ver("ya cargado: no vuelve a cargar", c, [])
    c, _d = correr(menu=r"C:\B\Contents\MemoPRO.cuix")
    ver("sin cargador junto al menú: no truena", c, [])
    c, _d = correr()
    ver("sin menú ni rutas: no truena", c, [])


def main():
    reglas()
    biblioteca()
    mnl()
    bundle()
    print("\n%s" % ("TODO BIEN" if not fallos else "%d FALLO(S)" % fallos))
    sys.exit(1 if fallos else 0)


if __name__ == "__main__":
    main()
