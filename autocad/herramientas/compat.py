# -*- coding: utf-8 -*-
"""
Compatibilidad de los LISP con AutoCAD 2018+ y ZWCAD 2018+, en inglés o
en español.  Se aplica a TODOS los archivos al construir el bundle.

1) adaptar(texto)  -> (texto, [cambios])
   Reescribe automáticamente lo que se puede hacer de forma segura:
     - command-s (ZWCAD no lo tiene)  -> (if command-s (command-s ...) (command ...))
     - 'command-s en vl-catch-all-apply -> (if command-s 'command-s 'vl-cmdf)
     - (command ...) dentro de *error*  -> igual que command-s (AutoCAD 2015+
       no permite command en *error*; ZWCAD no tiene command-s)
     - "_.LAYER" sin guion -> "_.-LAYER" (en ZWCAD LAYER abre el cuadro)
     - (command "_.TILEMODE" "1") -> (setvar "TILEMODE" 1)
     - -STYLE -> (memo:estilo-texto ...): sus preguntas cambian según el
       programa y el tipo de fuente (SHX/TTF)
     - acet-ui-message / acet-ui-txted / acet-ui-getfile (Express Tools,
       no existen en ZWCAD ni en AutoCAD sin Express) -> memo:ui-*
     - Mensaje de ESC: "Function cancelled" sólo existe en inglés
       -> (memo:cancelado-p msg)
     - (vla-get-Name lay) = "Model": en otros idiomas la ficha Modelo se
       llama distinto -> vla-get-ModelType

2) revisar(texto) -> [(linea, nivel, mensaje)]
   Lo que queda y podría fallar en otro idioma o en ZWCAD. Nivel "ERROR"
   detiene la construcción del bundle.
"""
import re

from lispparse import arbol, linea_de, TOK_CADENA, TOK_ATOMO, TOK_COMILLA, tokens

CMD_FUNCS = ("command", "command-s", "vl-cmdf")


def _fuente(texto, h):
    """Texto fuente de un hijo de un nodo."""
    if h[0] == "list":
        return texto[h[1].ini:h[1].fin]
    return texto[h[2]:h[3]]


def _args(nodo):
    """Hijos después de la cabeza, uniendo 'x (comilla + elemento)."""
    res, i, hs = [], 1, nodo.hijos
    while i < len(hs):
        h = hs[i]
        if h[0] == TOK_COMILLA and i + 1 < len(hs):
            sig = hs[i + 1]
            fin = sig[1].fin if sig[0] == "list" else sig[3]
            res.append(("quoted", sig, h[2], fin))
            i += 2
        else:
            res.append(h)
            i += 1
    return res


def _src(texto, a):
    if a[0] == "quoted":
        return texto[a[2]:a[3]]
    return _fuente(texto, a)


def _fin(a):
    if a[0] == "list":
        return a[1].fin
    return a[3]


def _aplicar(texto, cambios):
    """cambios: [(ini, fin, nuevo)] sin solaparse."""
    cambios = sorted(cambios, key=lambda c: c[0])
    for a, b in zip(cambios, cambios[1:]):
        if b[0] < a[1]:
            raise ValueError("cambios solapados")
    for ini, fin, nuevo in reversed(cambios):
        texto = texto[:ini] + nuevo + texto[fin:]
    return texto


def _dentro_de_guardia(nodo):
    """¿Está dentro de (if command-s ...)?"""
    p = nodo.padre
    while p is not None:
        if p.cabeza() == "if" and len(p.hijos) > 1 and p.hijos[1][0] == TOK_ATOMO \
                and p.hijos[1][1].lower() == "command-s":
            return True
        p = p.padre
    return False


def _es_error(nodo):
    """¿Está dentro de un (defun ...*error* ...)?"""
    p = nodo.padre
    while p is not None:
        if p.cabeza() == "defun" and len(p.hijos) > 1 and p.hijos[1][0] == TOK_ATOMO \
                and p.hijos[1][1].lower().endswith("*error*"):
            return True
        p = p.padre
    return False


def _guardia(texto, nodo):
    cuerpo = texto[nodo.ini + 1:nodo.fin - 1]          # sin paréntesis externos
    m = re.match(r"\s*(command-s|command)\b", cuerpo, re.I)
    resto = cuerpo[m.end():]
    return "(if command-s (command-s%s) (command%s))" % (resto, resto)


def _nombre_cmd(a):
    """'_.-LAYER' -> '-LAYER' (o None si no es cadena)."""
    if a[0] != TOK_CADENA:
        return None
    return re.sub(r"^[_.']+", "", a[1]).upper()


def _pasada(texto, regla):
    raiz, nodos = arbol(texto)
    cambios, notas = [], []
    for n in nodos:
        r = regla(texto, n)
        if r:
            cambios.append(r[0])
            notas.append((linea_de(texto, n.ini), r[1]))
    # quitar solapados (se quedan los exteriores)
    limpio, ultimo = [], -1
    for c, nota in sorted(zip(cambios, notas), key=lambda x: x[0][0]):
        if c[0] >= ultimo:
            limpio.append((c, nota))
            ultimo = c[1]
    if not limpio:
        return texto, []
    return _aplicar(texto, [c for c, _ in limpio]), [nota for _, nota in limpio]


# --------------------------------------------------------------------------
# Reglas
# --------------------------------------------------------------------------
def r_command_s(texto, n):
    h = n.cabeza()
    if h == "command-s" and not _dentro_de_guardia(n):
        return (n.ini, n.fin, _guardia(texto, n)), "command-s con respaldo para ZWCAD"
    if h == "command" and _es_error(n) and not _dentro_de_guardia(n):
        return (n.ini, n.fin, _guardia(texto, n)), "command dentro de *error* -> command-s / command"


def r_layer_tilemode(texto, n):
    if n.cabeza() not in CMD_FUNCS:
        return None
    a = _args(n)
    nombre = _nombre_cmd(a[0]) if a else None
    if nombre == "LAYER":
        nuevo = texto[n.ini:a[0][2]] + '"_.-LAYER"' + texto[a[0][3]:n.fin]
        return (n.ini, n.fin, nuevo), "LAYER -> -LAYER (sin cuadro de diálogo)"
    if nombre == "TILEMODE" and len(a) == 2 and a[1][0] == TOK_CADENA and a[1][1] in ("0", "1"):
        return (n.ini, n.fin, '(setvar "TILEMODE" %s)' % a[1][1]), "TILEMODE por setvar"


def r_style(texto, n):
    if n.cabeza() not in CMD_FUNCS:
        return None
    a = _args(n)
    if not a or _nombre_cmd(a[0]) != "-STYLE" or len(a) < 5:
        return None
    nuevo = "(memo:estilo-texto %s %s %s %s)" % tuple(_src(texto, x) for x in a[1:5])
    return (n.ini, n.fin, nuevo), "-STYLE -> memo:estilo-texto"


def r_acet(texto, n):
    h = n.cabeza()
    if h in ("acet-ui-message", "acet-ui-txted"):
        cab = n.hijos[0]
        nuevo = texto[n.ini:cab[2]] + h.replace("acet-", "memo:") + texto[cab[3]:n.fin]
        return (n.ini, n.fin, nuevo), "%s -> memo:%s" % (h, h[5:])
    if h == "acet-ui-getfile":
        a = _args(n)
        nuevo = "(memo:ui-getfile %s %s %s)" % tuple(_src(texto, x) for x in a[:3])
        return (n.ini, n.fin, nuevo), "acet-ui-getfile -> memo:ui-getfile"


CANCEL_EN = ("function cancelled", "quit / exit abort", "function ended")


def r_cancel(texto, n):
    h = n.cabeza()
    a = _args(n)
    # (member msg '("Function cancelled" "quit / exit abort" ...))
    if h == "member" and len(a) == 2 and a[0][0] == TOK_ATOMO and a[1][0] == "quoted" \
            and a[1][1][0] == "list":
        cads = [x[1].lower() for x in a[1][1][1].hijos if x[0] == TOK_CADENA]
        if cads and cads[0] in CANCEL_EN:
            return (n.ini, n.fin, "(memo:cancelado-p %s)" % a[0][1]), "mensaje de ESC en cualquier idioma"
    # (/= msg "Function cancelled")  (= S "Function cancelled")
    if h in ("/=", "=") and len(a) == 2 and a[0][0] == TOK_ATOMO and a[1][0] == TOK_CADENA \
            and a[1][1].lower() in CANCEL_EN:
        if a[1][1].lower() == "function cancelled":
            nuevo = "(%smemo:cancelado-p %s)%s" % ("not (" if h == "/=" else "", a[0][1], ")" if h == "/=" else "")
        else:
            nuevo = "T" if h == "/=" else "nil"
        return (n.ini, n.fin, nuevo), "mensaje de ESC en cualquier idioma"


def r_model(texto, n):
    h = n.cabeza()
    a = _args(n)
    if h in ("/=", "=") and len(a) == 2:
        x, y = a
        if y[0] == "list" and x[0] == TOK_CADENA:
            x, y = y, x
        if x[0] == "list" and y[0] == TOK_CADENA and y[1].upper() == "MODEL":
            sub = x[1]
            if sub.cabeza() == "vla-get-name" and len(sub.hijos) == 2:
                obj = _fuente(texto, sub.hijos[1])
                val = ":vlax-false" if h == "/=" else ":vlax-true"
                return (n.ini, n.fin, "(= (vla-get-ModelType %s) %s)" % (obj, val)), \
                    "ficha Modelo por ModelType (no por su nombre)"
            if sub.cabeza() == "strcase" and len(sub.hijos) == 2:
                obj = _fuente(texto, sub.hijos[1])
                nuevo = "(memo:nombre-modelo-p %s)" % obj
                if h == "/=":
                    nuevo = "(not %s)" % nuevo
                return (n.ini, n.fin, nuevo), "nombre de la ficha Modelo en cualquier idioma"


def r_view(texto, n):
    """-VIEW _Window / _Save: si la vista ya existe, -VIEW pregunta (o no,
    según el programa) si se reemplaza; se borra antes con
    memo:borrar-vista.  Los puntos de la ventana llevan "_non" para que
    los OSNAP activos no los muevan."""
    if n.cabeza() not in CMD_FUNCS:
        return None
    a = _args(n)
    if len(a) < 3 or _nombre_cmd(a[0]) != "-VIEW" or a[1][0] != TOK_CADENA:
        return None
    op = a[1][1].upper().lstrip("_")
    if op not in ("W", "WINDOW", "S", "SAVE"):
        return None
    if n.padre is not None and any(h[0] == "list" and h[1].cabeza() == "memo:borrar-vista"
                                   for h in n.padre.hijos):
        return None
    partes = [_src(texto, x) for x in a]
    if op in ("W", "WINDOW"):
        res = partes[:3]
        for x, src in zip(a[3:], partes[3:]):
            if x[0] != TOK_CADENA and res[-1].lower() != '"_non"':
                res.append('"_non"')
            res.append(src)
        partes = res
    nuevo = "(progn (memo:borrar-vista %s) (%s %s))" % (partes[2], texto[n.ini + 1:n.hijos[0][3]], " ".join(partes))
    return (n.ini, n.fin, nuevo), "-VIEW: borra antes la vista existente y usa _non en la ventana"


def r_apply_command_s(texto, n):
    """(vl-catch-all-apply 'command-s ARGS) -> en ZWCAD se pasan los
    argumentos uno a uno a command (command no se puede aplicar)."""
    h = n.cabeza()
    if h not in ("vl-catch-all-apply", "apply") or _dentro_de_guardia(n):
        return None
    a = _args(n)
    if len(a) == 2 and a[0][0] == "quoted" and a[0][1][0] == TOK_ATOMO and a[0][1][1].lower() == "command-s":
        args = _src(texto, a[1])
        nuevo = "(if command-s (%s 'command-s %s) (%s 'memo:comando-lista (list %s)))" % (h, args, h, args)
        return (n.ini, n.fin, nuevo), "%s 'command-s con respaldo para ZWCAD" % h


# Variables de sistema que no existen en todos los programas o versiones:
# un setvar sobre ellas detendría el comando en ZWCAD.
VARS_DUDOSAS = {"MILLISECS", "MODEMACRO", "MENUBAR", "HPANNOTATIVE", "BACKGROUNDPLOT",
                "LOCALROOTPREFIX", "ROAMABLEROOTPREFIX", "TRUSTEDPATHS", "SECURELOAD",
                "RIBBONSTATE", "CMDDIA", "HPLAYER", "HPTRANSPARENCY", "CETRANSPARENCY",
                "DIMLAYER", "SELECTIONPREVIEW", "PEDITACCEPT", "HPASSOC", "HPSEPARATE"}


def r_sysvars(texto, n):
    h = n.cabeza()
    a = _args(n)
    if h == "getvar" and len(a) == 1 and a[0][0] == TOK_CADENA and a[0][1].upper() == "MILLISECS":
        return (n.ini, n.fin, "(memo:millisecs)"), "MILLISECS con respaldo (no existe en todos los programas)"
    if h == "setvar" and len(a) == 2 and a[0][0] == TOK_CADENA and a[0][1].upper() in VARS_DUDOSAS \
            and not (n.padre is not None and n.padre.cabeza() == "vl-catch-all-apply"):
        nuevo = "(vl-catch-all-apply 'setvar (list %s %s))" % (_src(texto, a[0]), _src(texto, a[1]))
        return (n.ini, n.fin, nuevo), "setvar protegido (variable que no existe en todos los programas)"
    if h == "vl-exit-with-error":
        return (n.ini, n.fin, "(exit)"), "vl-exit-with-error -> exit (sólo existe en AutoCAD)"


def r_catch_un_arg(texto, n):
    """(vl-catch-all-apply FN) -> (vl-catch-all-apply FN nil): AutoCAD acepta
    que falte la lista de argumentos; ZWCAD podría exigirla."""
    if n.cabeza() != "vl-catch-all-apply":
        return None
    a = _args(n)
    if len(a) == 1:
        fin = a[0][3] if a[0][0] == "quoted" else _fin(a[0])
        return (fin, fin, " nil"), "vl-catch-all-apply con su lista de argumentos (nil)"


REGLAS = [r_command_s, r_layer_tilemode, r_style, r_acet, r_cancel, r_model, r_view, r_apply_command_s,
          r_sysvars, r_catch_un_arg]


def _comillas_command_s(texto):
    """'command-s suelto (fuera de (if command-s ...)) -> (if command-s 'command-s 'vl-cmdf)"""
    raiz, nodos = arbol(texto)
    cambios = []
    for n in [raiz] + nodos:
        hs = n.hijos
        for a, b in zip(hs, hs[1:]):
            if a[0] == TOK_COMILLA and b[0] == TOK_ATOMO and b[1].lower() == "command-s" \
                    and not (n is not raiz and (_dentro_de_guardia(n) or (n.cabeza() == "if" and hs[1] is b))):
                cambios.append((a[2], b[3], "(if command-s 'command-s 'vl-cmdf)"))
    if not cambios:
        return texto, []
    return _aplicar(texto, cambios), [(linea_de(texto, c[0]), "'command-s con respaldo vl-cmdf") for c in cambios]


def adaptar(texto):
    notas = []
    for regla in REGLAS:
        texto, n = _pasada(texto, regla)
        notas += n
    texto, n = _comillas_command_s(texto)
    notas += n
    return texto, notas


# --------------------------------------------------------------------------
# Revisión (lo que no se puede arreglar solo)
# --------------------------------------------------------------------------
# Palabras que son opciones de comandos: si van sin "_" dependen del idioma
OPCION = re.compile(r"^[A-Za-z]{1,12}$")
NO_SON_OPCIONES = {"", "ON", "OFF"}      # ON/OFF son iguales en ambos idiomas
# Opciones de -LAYER y cuántos datos las siguen (nombre de capa, color...)
VALORES_LAYER = {"M": 1, "MAKE": 1, "N": 1, "NEW": 1, "S": 1, "SET": 1, "ON": 1, "OFF": 1,
                 "F": 1, "FREEZE": 1, "T": 1, "THAW": 1, "LO": 1, "LOCK": 1, "U": 1, "UNLOCK": 1,
                 "C": 2, "COLOR": 2, "L": 2, "LTYPE": 2, "LW": 2, "LWEIGHT": 2, "TR": 2,
                 "TRANSPARENCY": 2, "P": 2, "PLOT": 2, "MAT": 2, "MATERIAL": 2, "D": 2, "DESCRIPTION": 2}


# Escapes válidos de AutoLISP en una cadena: \\ \" \e \n \r \t \nnn
ESCAPES = set('\\"nrte01234567')


def _escapes_malos(texto):
    """Cadenas con una barra invertida sin duplicar ("C:\Datos"): AutoLISP
    la toma como escape y la ruta queda mal."""
    res = []
    for tok in tokens(texto):
        if tok[0] != TOK_CADENA:
            continue
        c, i = tok[1], 0
        while i < len(c):
            if c[i] == "\\":
                if i + 1 < len(c) and c[i + 1] not in ESCAPES:
                    res.append((linea_de(texto, tok[2]), "ERROR",
                                "barra invertida sin duplicar en \"%s\" (escriba \\\\ o /)" % c[:50]))
                    break
                i += 2
            else:
                i += 1
    return res


def revisar(texto, permitidos=()):
    """permitidos: textos de llamadas ya revisadas a mano (se ignoran)."""
    res = _escapes_malos(texto)
    raiz, nodos = arbol(texto)
    for n in nodos:
        h = n.cabeza()
        if h in CMD_FUNCS:
            fuente = " ".join(texto[n.ini:n.fin].split())
            if any(p in fuente for p in permitidos):
                continue
            a = _args(n)
            lin = linea_de(texto, n.ini)
            if a and a[0][0] == TOK_CADENA:
                c = a[0][1]
                if c and not c.startswith(("_", ".")) and not c.startswith("'_"):
                    res.append((lin, "ERROR", "comando sin '_' (falla en otro idioma): %s" % fuente[:90]))
                pendientes = 0          # -LAYER: cuántos datos (nombres, colores) siguen a la opción
                for x in a[1:]:
                    if _nombre_cmd(a[0]) == "-LAYER":
                        if pendientes:
                            pendientes -= 1
                            continue
                        if x[0] == TOK_CADENA and x[1].startswith("_"):
                            pendientes = VALORES_LAYER.get(x[1][1:].upper(), 0)
                            continue
                    if x[0] == TOK_CADENA and OPCION.match(x[1]) and x[1].upper() not in NO_SON_OPCIONES:
                        res.append((lin, "AVISO", "opción '%s' sin '_' (revisar si es opción o nombre): %s"
                                    % (x[1], fuente[:90])))
            if h == "command-s" and not _dentro_de_guardia(n):
                res.append((lin, "ERROR", "command-s sin respaldo (ZWCAD no lo tiene)"))
        elif h and h.startswith("acet-"):
            res.append((linea_de(texto, n.ini), "ERROR", "función de Express Tools: %s" % h))
        elif h == "vlisp-compile":
            res.append((linea_de(texto, n.ini), "AVISO", "vlisp-compile sólo existe en AutoCAD"))
        elif h == "vl-catch-all-apply":
            if len(_args(n)) == 1:
                res.append((linea_de(texto, n.ini), "ERROR",
                            "vl-catch-all-apply sin lista de argumentos (agregue nil; ZWCAD podría exigirla)"))
            # (vl-catch-all-apply '(lambda () ... (vl-catch-all-apply ...))): si el
            # de adentro falla, su error es el resultado del lambda y el de afuera
            # lo toma como fallo de todo el bloque (p. ej. borra lo que se creó).
            for x in n.hijos[1:]:
                if x[0] == "list" and x[1].cabeza() == "lambda":
                    cuerpo = x[1].hijos[2:]
                    if cuerpo and cuerpo[-1][0] == "list" and cuerpo[-1][1].cabeza() == "vl-catch-all-apply":
                        res.append((linea_de(texto, x[1].ini), "ERROR",
                                    "el lambda termina en otro vl-catch-all-apply: si ese falla, todo el "
                                    "bloque cuenta como fallo (termine el lambda con T)"))
    return res
