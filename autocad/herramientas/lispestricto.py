# -*- coding: utf-8 -*-
"""Revisión estricta de un LISP, como lo leería AutoCAD.

minilisp (el intérprete de las pruebas) es tolerante: ignora un ")" de más
y acepta un (if a b c d). AutoCAD no: al cargar el archivo dice "error de
sintaxis" o "paréntesis de cierre adicional". Esto lo revisa antes:

  estructura(texto)  paréntesis, comillas sueltas y formas especiales
                     (setq, if, defun, lambda, foreach, cond, repeat, while);
                     variables con nombre de función de AutoLISP (log, type...).
  llamadas(texto)    número de argumentos de cada llamada (funciones del
                     archivo y de AutoLISP conocidas), funciones desconocidas
                     y variables usadas sin declarar ni asignar.

Cada una devuelve una lista de textos "línea N: problema" (vacía = bien).
"""
import re

from lispparse import tokens, linea_de, TOK_ABRE, TOK_CIERRA, TOK_COMILLA

# Funciones de AutoLISP que no se deben usar como variables
FUNCIONES = set("""abs acad_colordlg acad_strlsort alert alloc and angle angtof angtos append apply arx arxload ascii
assoc atan atof atoi atom atoms-family autoload boole boundp car cdr chr close command command-s cond cons cos cvunit
defun defun-q dictadd dictnext dictremove dictrename dictsearch distance distof entdel entget entlast entmake entmakex
entmod entnext entsel entupd eq equal eval exit exp expand expt findfile fix float foreach function gc gcd getangle
getcfg getcname getcorner getdist getenv getfiled getint getkword getorient getpoint getreal getstring getvar graphscr
grclear grdraw grread grtext grvecs handent help if initget inters itoa lambda last layoutlist length list listp load
log logand logior lsh mapcar max mem member menucmd menugroup min minusp namedobjdict nentsel nentselp not nth null
numberp open or osnap polar prin1 princ print progn prompt quit quote read read-char read-line redraw regapp rem
repeat reverse rtos set setcfg setenv setq setvar setview sin snvalid sqrt ssadd ssdel ssget ssgetfirst sslength
ssmemb ssname ssnamex sssetfirst startapp strcase strcat strlen subst substr tablet tblnext tblobjname tblsearch
terpri textbox textpage textscr trace trans type untrace ver vports wcmatch while write-char write-line xdroom xdsize
zerop t nil pi pause""".split())

N = 99   # sin límite
ARIDAD = {
    # cuadros de diálogo (DCL) y otras de Visual LISP
    "vl-list->string": (1, 1), "vl-string->list": (1, 1), "sssetfirst": (1, 2), "snvalid": (1, 2),
    "load_dialog": (1, 1), "unload_dialog": (1, 1), "new_dialog": (2, 4), "start_dialog": (0, 0), "done_dialog": (0, 1),
    "action_tile": (2, 2), "set_tile": (2, 2), "get_tile": (1, 1), "mode_tile": (2, 2), "start_list": (1, 3),
    "add_list": (1, 1), "end_list": (0, 0), "alert": (1, 1), "vl-filename-mktemp": (0, 3),
    "*": (0, N), "+": (0, N), "-": (0, N), "/": (0, N), "/=": (1, N), "1+": (1, 1), "1-": (1, 1), "<": (1, N),
    "<=": (1, N), "=": (1, N), ">": (1, N), ">=": (1, N), "~": (1, 1), "abs": (1, 1), "and": (0, N),
    "angle": (2, 2), "append": (0, N), "apply": (2, 2), "assoc": (2, 2), "atan": (1, 2), "atof": (1, 1),
    "atoi": (1, 1), "atom": (1, 1), "boundp": (1, 1), "caar": (1, 1), "cadar": (1, 1), "cadddr": (1, 1), "cdddr": (1, 1), "set": (2, 2), "textbox": (1, 1),
    "caddr": (1, 1), "cadr": (1, 1), "car": (1, 1), "cdar": (1, 1), "cddr": (1, 1), "cdr": (1, 1), "chr": (1, 1),
    "close": (1, 1), "command": (0, N), "distof": (1, 2), "regapp": (1, 1), "cons": (2, 2), "cos": (1, 1), "dictsearch": (2, 3), "dictadd": (3, 3), "dictremove": (2, 2), "entmakex": (0, 1), "distance": (2, 2),
    "entdel": (1, 1), "entget": (1, 2), "entlast": (0, 0), "entmake": (0, 1), "entmod": (1, 1), "entnext": (0, 1),
    "entsel": (0, 1), "entupd": (1, 1), "eq": (2, 2), "equal": (2, 3), "eval": (1, 1), "exp": (1, 1),
    "expt": (2, 2), "findfile": (1, 1), "fix": (1, 1), "float": (1, 1), "getangle": (0, 2), "getcorner": (1, 2),
    "getdist": (0, 2), "getenv": (1, 1), "getfiled": (4, 4), "getint": (0, 1), "getkword": (0, 1),
    "getpoint": (0, 2), "getreal": (0, 1), "getstring": (0, 2), "getvar": (1, 1), "grdraw": (3, 4),
    "initget": (0, 2), "inters": (4, 5), "itoa": (1, 1), "last": (1, 1), "length": (1, 1), "list": (0, N),
    "listp": (1, 1), "logand": (0, N), "logior": (0, N), "mapcar": (2, N), "max": (1, N), "member": (2, 2),
    "min": (1, N), "minusp": (1, 1), "namedobjdict": (0, 0), "not": (1, 1), "nth": (2, 2), "null": (1, 1),
    "numberp": (1, 1), "open": (2, 3), "or": (0, N), "polar": (3, 3), "prin1": (0, 2), "princ": (0, 2),
    "print": (0, 2), "progn": (0, N), "prompt": (1, 1), "read": (0, 1), "read-line": (0, 1), "redraw": (0, 2),
    "rem": (1, N), "reverse": (1, 1), "rtos": (1, 3), "setenv": (2, 2), "setvar": (2, 2), "sin": (1, 1),
    "sqrt": (1, 1), "ssadd": (0, 2), "ssget": (0, 4), "sslength": (1, 1), "ssname": (2, 2), "startapp": (1, 2),
    "strcase": (1, 2), "strcat": (0, N), "strlen": (0, N), "subst": (3, 3), "substr": (2, 3), "tblsearch": (2, 3),
    "terpri": (0, 0), "trans": (3, 4), "type": (1, 1), "vl-catch-all-apply": (2, 2),
    "vl-catch-all-error-message": (1, 1), "vl-catch-all-error-p": (1, 1), "vl-cmdf": (0, N),
    "vl-directory-files": (0, 3), "vl-file-delete": (1, 1), "vl-filename-base": (1, 1),
    "vl-filename-directory": (1, 1), "vl-filename-extension": (1, 1), "vl-load-com": (0, 0), "vl-mkdir": (1, 1),
    "vl-position": (2, 2), "vl-remove": (2, 2), "vl-remove-if": (2, 2), "vl-remove-if-not": (2, 2),
    "vl-some": (2, N), "vl-every": (2, N), "vl-sort": (2, 2), "vl-string-left-trim": (2, 2),
    "vl-string-right-trim": (2, 2), "vl-string-search": (2, 3), "vl-string-subst": (3, 4),
    "vl-string-translate": (3, 3), "vl-string-trim": (2, 2), "vla-clipboundary": (2, 2), "vla-endundomark": (1, 1),
    "vla-get-activedocument": (1, 1), "vla-get-blocks": (1, 1), "vla-get-clippingenabled": (1, 1),
    "vla-get-layers": (1, 1), "vla-get-modelspace": (1, 1), "vla-get-paperspace": (1, 1), "vla-item": (2, 2),
    "vla-put-clippingenabled": (2, 2), "vla-put-imageheight": (2, 2), "vla-put-imagewidth": (2, 2),
    "vla-put-origin": (2, 2), "vla-put-rotation": (2, 2), "vla-startundomark": (1, 1), "vlax-3d-point": (1, 3),
    "vlax-create-object": (1, 1), "vlax-curve-getendparam": (1, 1), "vlax-curve-getendpoint": (1, 1),
    "vlax-curve-getpointatparam": (2, 2), "vlax-curve-getstartparam": (1, 1), "vlax-curve-getstartpoint": (1, 1),
    "vlax-ename->vla-object": (1, 1), "vlax-get": (2, 2), "vlax-get-acad-object": (0, 0),
    "vlax-get-property": (2, N), "vlax-invoke": (2, N), "vlax-invoke-method": (2, N), "vlax-make-safearray": (2, N),
    "vlax-make-variant": (0, 2), "vlax-put-property": (3, N), "vlax-release-object": (1, 1),
    "vlax-safearray-fill": (2, 2), "vlax-safearray-get-element": (2, 3),
    "vlax-safearray-put-element": (3, 4), "vl-sort-i": (2, 2), "vlax-variant-value": (1, 1), "vlax-vla-object->ename": (1, 1),
    "wcmatch": (2, 2), "write-line": (1, 2), "zerop": (1, 1), "getpropertyvalue": (2, 5),
    "vl-string-position": (2, 4), "vl-file-directory-p": (1, 1), "vla-get-imagefile": (1, 1),
    "vl-registry-read": (1, 2), "ascii": (1, 1), "vlax-product-key": (0, 0),
}
ESPECIALES = {"setq", "if", "cond", "defun", "lambda", "foreach", "vlax-for", "repeat", "while", "quote",
              "function", "progn", "and", "or"}
CONSTANTES = {"t", "nil", "pi", ":vlax-true", ":vlax-false", "vlax-vbdouble", "vlax-vbobject",
              "vlax-vbvariant", "vlax-vbstring", "vlax-vbinteger", "vlax-vblong", "*error*"}


def _arbol(texto):
    """Lista de formas: ("list", hijos, pos) / ("quote", x, pos) / (tipo, valor, pos).
    Lanza ValueError con la línea si hay paréntesis de más o de menos."""
    toks = list(tokens(texto))

    def leer(i):
        t = toks[i]
        if t[0] == TOK_ABRE:
            hijos, i = [], i + 1
            while i < len(toks) and toks[i][0] != TOK_CIERRA:
                h, i = leer(i)
                hijos.append(h)
            if i >= len(toks):
                raise ValueError("línea %d: falta cerrar este paréntesis" % linea_de(texto, t[2]))
            return ("list", hijos, t[2]), i + 1
        if t[0] == TOK_COMILLA:
            if i + 1 >= len(toks) or toks[i + 1][0] == TOK_CIERRA:
                raise ValueError("línea %d: comilla suelta" % linea_de(texto, t[2]))
            h, j = leer(i + 1)
            return ("quote", h, t[2]), j
        if t[0] == TOK_CIERRA:
            raise ValueError("línea %d: paréntesis de cierre de más" % linea_de(texto, t[2]))
        return (t[0], t[1], t[2]), i + 1

    formas, i = [], 0
    while i < len(toks):
        f, i = leer(i)
        formas.append(f)
    return formas


def _simbolo(n):
    return n[0] == "atom" and n[1] != "." and not re.match(r"^[-+]?(\d|\.\d)", n[1])


def _cabeza(n):
    return n[1][0][1].lower() if n[0] == "list" and n[1] and n[1][0][0] == "atom" else None


def _parametros(lista):
    """(argumentos, locales) de una lista de argumentos de defun/lambda."""
    if lista[0] != "list":
        return [], []
    args, loc, despues = [], [], False
    for a in lista[1]:
        if a[0] == "atom" and a[1] == "/":
            despues = True
        elif a[0] == "atom":
            (loc if despues else args).append(a[1].lower())
    return args, loc


def estructura(texto):
    problemas = []
    try:
        formas = _arbol(texto)
    except ValueError as e:
        return [str(e)]

    def lin(n):
        return "línea %d: " % linea_de(texto, n[2])

    def argumentos(lista, donde, n):
        if lista[0] != "list":
            if not (lista[0] == "atom" and lista[1].lower() == "nil"):
                problemas.append(lin(n) + donde + ": la lista de argumentos no es lista")
            return
        vistos, barras = set(), 0
        for a in lista[1]:
            if a[0] == "atom" and a[1] == "/":
                barras += 1
            elif not _simbolo(a):
                problemas.append(lin(n) + "%s: argumento %r" % (donde, a[1]))
            elif a[1].lower() in vistos:
                problemas.append(lin(n) + "%s: '%s' repetido" % (donde, a[1]))
            elif a[1].lower() in FUNCIONES:
                problemas.append(lin(n) + "%s: '%s' es una función de AutoLISP" % (donde, a[1]))
            else:
                vistos.add(a[1].lower())
        if barras > 1:
            problemas.append(lin(n) + donde + ": dos '/'")

    def revisar(n, citado=False):
        if n[0] == "quote":
            return revisar(n[1], True)
        if n[0] != "list" or not n[1]:
            return
        cab, a = _cabeza(n), n[1][1:]
        if not citado or cab == "lambda":
            if cab == "setq":
                if len(a) % 2:
                    problemas.append(lin(n) + "setq con %d argumentos (impar)" % len(a))
                for k in range(0, len(a), 2):
                    if not _simbolo(a[k]) or a[k][1].lower() in FUNCIONES:
                        problemas.append(lin(n) + "setq de %r" % (a[k][1],))
            elif cab == "if" and not 2 <= len(a) <= 3:
                problemas.append(lin(n) + "if con %d argumentos" % len(a))
            elif cab == "defun":
                if len(a) < 2:
                    problemas.append(lin(n) + "defun incompleto")
                else:
                    argumentos(a[1], "defun " + str(a[0][1]), n)
            elif cab == "lambda":
                if a:
                    argumentos(a[0], "lambda", n)
                else:
                    problemas.append(lin(n) + "lambda sin argumentos")
            elif cab in ("foreach", "vlax-for"):
                if len(a) < 2 or not _simbolo(a[0]):
                    problemas.append(lin(n) + cab + " mal formado")
                elif a[0][1].lower() in FUNCIONES:
                    problemas.append(lin(n) + "foreach con '%s', que es una función de AutoLISP" % a[0][1])
            elif cab in ("repeat", "while") and not a:
                problemas.append(lin(n) + cab + " vacío")
            elif cab == "cond":
                for c in a:
                    if c[0] != "list" or not c[1]:
                        problemas.append(lin(n) + "cláusula de cond que no es lista")
        for x in n[1]:
            revisar(x, citado and cab != "lambda")

    for f in formas:
        revisar(f)
    return problemas


def llamadas(texto, conocidas=()):
    """Aridad de las llamadas y variables sin declarar. conocidas: nombres de
    funciones o variables globales que vienen de otros archivos."""
    formas = _arbol(texto)
    firmas = {}

    def juntar(n):
        if _cabeza(n) == "defun" and len(n[1]) > 2:
            firmas[n[1][1][1].lower()] = len(_parametros(n[1][2])[0])
        if n[0] == "list":
            for x in n[1]:
                juntar(x)
        elif n[0] == "quote":
            juntar(n[1])

    for f in formas:
        juntar(f)
    otras = {c.lower() for c in conocidas}
    problemas = []

    def lin(n):
        return "línea %d: " % linea_de(texto, n[2])

    def cuerpo(formas_, visibles):
        for x in formas_:
            visibles = ev(x, visibles) or visibles

    def ev(n, visibles):
        """Revisa n; devuelve las variables visibles si n era un setq que agregó alguna."""
        if n[0] == "quote":
            q = n[1]
            if _cabeza(q) == "lambda":
                ev(q, visibles)
            return None
        if n[0] == "atom":
            s = n[1].lower()
            if (_simbolo(n) and s not in visibles and s not in CONSTANTES and s not in firmas
                    and s not in ARIDAD and s not in otras):
                problemas.append(lin(n) + "variable sin declarar ni asignar: " + n[1])
            return None
        if n[0] != "list" or not n[1]:
            return None
        cab, a = _cabeza(n), n[1][1:]
        if cab is None:
            for x in n[1]:
                ev(x, visibles)
            return None
        if cab == "setq":
            nuevas = set(visibles)
            for k in range(0, len(a) - 1, 2):
                ev(a[k + 1], nuevas)
                nuevas.add(a[k][1].lower())
            return nuevas
        if cab in ("defun", "lambda"):
            args, loc = _parametros(a[1] if cab == "defun" else a[0])
            cuerpo(a[2:] if cab == "defun" else a[1:], set(visibles) | set(args) | set(loc))
            return None
        if cab in ("foreach", "vlax-for"):
            ev(a[1], visibles)
            cuerpo(a[2:], set(visibles) | {a[0][1].lower()})
            return None
        if cab == "cond":
            for c in a:
                cuerpo(c[1], visibles)
            return None
        if cab in ("if", "repeat", "while", "progn", "and", "or"):
            for x in a:
                ev(x, visibles)
            return None
        if cab in firmas:
            if len(a) != firmas[cab]:
                problemas.append(lin(n) + "%s espera %d argumentos y recibe %d" % (cab, firmas[cab], len(a)))
        elif cab in ARIDAD:
            mn, mx = ARIDAD[cab]
            if not mn <= len(a) <= mx:
                problemas.append(lin(n) + "%s con %d argumentos (acepta de %d a %s)"
                                 % (cab, len(a), mn, mx if mx < N else "n"))
        elif cab not in ESPECIALES and cab not in otras:
            problemas.append(lin(n) + "función desconocida: " + cab)
        # (vl-catch-all-apply 'f (list ...)) y (apply 'f (list ...)): aridad de f
        if cab in ("vl-catch-all-apply", "apply") and len(a) == 2 and a[0][0] == "quote" \
                and a[0][1][0] == "atom" and _cabeza(a[1]) == "list":
            fn, na = a[0][1][1].lower(), len(a[1][1]) - 1
            if fn in firmas and na != firmas[fn]:
                problemas.append(lin(n) + "%s con %d argumentos (espera %d)" % (fn, na, firmas[fn]))
            elif fn in ARIDAD and not ARIDAD[fn][0] <= na <= ARIDAD[fn][1]:
                problemas.append(lin(n) + "%s con %d argumentos" % (fn, na))
        for x in a:
            ev(x, visibles)
        return None

    cuerpo(formas, set())
    return problemas
