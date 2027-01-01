# -*- coding: utf-8 -*-
"""Copia la red de triángulos de MALLA-PUNTOS a otro LISP.

La triangulación (Delaunator pasado a AutoLISP) vive en
fuente/MEMO_MallaTIN.lsp con el prefijo mpt: y se agrega a MP_MallaPuntos.lsp.
Un LISP que la necesita sin cargar MALLA-PUNTOS (BNP) lleva su propia copia
con otro prefijo, para no pisar la de MALLA-PUNTOS si los dos están cargados.
Esta herramienta escribe esa copia entre las marcas del archivo de destino:

    ;;; >>> RED DE TRIÁNGULOS ...
    ;;; <<< FIN DE LA RED DE TRIÁNGULOS

    python3 herramientas/copiar_tin.py fuente/BNP_BordesNube.lsp bnt

Después de cambiar MEMO_MallaTIN.lsp hay que volver a ejecutarla: el
generador (construir_bundle.py, con revisar()) y la prueba del comando se
detienen si la copia no es igual.
"""
import os
import re
import sys

from lispparse import arbol, TOK_ATOMO

AQUI = os.path.dirname(os.path.abspath(__file__))
TIN = os.path.join(os.path.dirname(AQUI), "fuente", "MEMO_MallaTIN.lsp")

# Lo que usa una triangulación sola (sin la malla, el relleno ni el cuadro de MLL)
FUNCIONES = ["arreglo", "lista", "px", "py", "pz", "gt", "gh", "sh", "orient", "orient-i", "ilegal",
             "circulo", "d2", "mas-cerca", "clave", "unir", "agregar", "arreglar-casco", "legalizar",
             "insertar", "triangular", "lados"]
ESTADO = ["*x*", "*y*", "*z*", "*u*", "*t*", "*h*", "*nt*", "*hprev*", "*hnext*", "*htri*", "*hhash*",
          "*nh*", "*cx*", "*cy*", "*inicio*", "*saltados*"]
INICIO = ";;; >>> RED DE TRIÁNGULOS"
FIN = ";;; <<< FIN DE LA RED DE TRIÁNGULOS"


def _renombrar(texto, prefijo):
    return re.sub(r"(?<![\w:*\-])mpt:", prefijo + ":", texto)


def _comentario_previo(texto, ini):
    """Líneas de comentario pegadas arriba de la posición ini (sin línea en blanco)."""
    lineas = texto[:ini].split("\n")
    if lineas and lineas[-1].strip() == "":
        lineas.pop()
    r = []
    while lineas and lineas[-1].lstrip().startswith(";") and not lineas[-1].lstrip().startswith(";;; ---"):
        r.insert(0, lineas.pop())
    return "\n".join(r)


def seccion(prefijo="bnt"):
    """Texto de la copia (con las marcas), en UTF-8 con saltos de línea LF."""
    texto = open(TIN, encoding="utf-8").read().replace("\r\n", "\n")
    raiz, _ = arbol(texto)
    formas = {}
    for h in raiz.hijos:
        if h[0] != "list":
            continue
        n = h[1]
        if len(n.hijos) > 1 and n.hijos[0][0] == TOK_ATOMO and n.hijos[0][1].lower() == "defun":
            nombre = n.hijos[1][1].lower()
            if nombre.startswith("mpt:"):
                formas[nombre[4:]] = (n.ini, n.fin)
    faltan = [f for f in FUNCIONES if f not in formas]
    if faltan:
        raise SystemExit("copiar_tin: no están en MEMO_MallaTIN.lsp: " + ", ".join(faltan))
    i = texto.index(";;;  La triangulación es la de Delaunator")
    j = texto.index("PERFORMANCE OF THIS SOFTWARE.", i)
    j = texto.index("\n", j)
    k = texto.index(";;;  MEMO_CONFIG:", j)
    licencia = texto[i:k].rstrip()
    partes = [INICIO + " (copia de fuente/MEMO_MallaTIN.lsp con el prefijo %s:;\n" % prefijo
              + ";;;     la escribe herramientas/copiar_tin.py: no la edite aquí)\n" + licencia,
              "(setq " + "\n      ".join("%s:%s %s" % (prefijo, v, {"*u*": "1.0", "*nt*": "0", "*nh*": "1",
                                                                     "*cx*": "0.0", "*cy*": "0.0", "*inicio*": "0",
                                                                     "*saltados*": "0"}.get(v, "nil"))
                                         for v in ESTADO) + ")"]
    for f in FUNCIONES:
        ini, fin = formas[f]
        com = _comentario_previo(texto, ini)
        partes.append(((com + "\n") if com else "") + texto[ini:fin])
    partes.append(FIN)
    return _renombrar("\n\n".join(partes), prefijo) + "\n"


def revisar(destino, prefijo="bnt"):
    """None si la copia de destino es igual a la de fuente/MEMO_MallaTIN.lsp;
    si no, el mensaje con lo que hay que hacer."""
    t = open(destino, encoding="utf-8").read().replace("\r\n", "\n")
    try:
        i = t.index(INICIO)
        j = t.index("\n", t.index(FIN, i)) + 1
    except ValueError:
        return "%s no tiene las marcas de la red de triángulos" % destino
    if t[i:j] != seccion(prefijo):
        return ("la red de triángulos de %s no es igual a la de fuente/MEMO_MallaTIN.lsp: ejecute\n"
                "  python3 herramientas/copiar_tin.py %s %s" % (destino, os.path.relpath(destino, os.path.dirname(AQUI)), prefijo))
    if re.search(r"(?<![\w:*\-])mpt:", t):
        return "%s usa funciones mpt: (de MALLA-PUNTOS) fuera de su copia" % destino
    return None


def escribir(destino, prefijo="bnt"):
    datos = open(destino, "rb").read().decode("utf-8")
    crlf = "\r\n" in datos
    t = datos.replace("\r\n", "\n")
    i = t.index(INICIO)
    j = t.index(FIN, i)
    j = t.index("\n", j) + 1
    nuevo = t[:i] + seccion(prefijo) + t[j:]
    if crlf:
        nuevo = nuevo.replace("\n", "\r\n")
    open(destino, "wb").write(nuevo.encode("utf-8"))
    return nuevo != datos


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    cambio = escribir(sys.argv[1], sys.argv[2])
    print("%s: %s" % (sys.argv[1], "copia actualizada" if cambio else "la copia ya estaba al día"))
