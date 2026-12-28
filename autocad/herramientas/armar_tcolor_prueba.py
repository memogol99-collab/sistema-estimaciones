# -*- coding: utf-8 -*-
"""Arma en_prueba/TCOLOR_TablaColores.lsp: TCOLOR con lo que necesita de
MEMO_Lib (memo:split, memo:reemplazar y las funciones memo:tc-), para
probarlo solo con APPLOAD.

    python herramientas/armar_tcolor_prueba.py
"""
import os
import re

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERSION = "1.1"


def defun(texto, nombre):
    j = re.search(r"\(defun " + re.escape(nombre) + r" ", texto).start()
    d = 0
    for k in range(j, len(texto)):
        if texto[k] == "(":
            d += 1
        elif texto[k] == ")":
            d -= 1
            if d == 0:
                return texto[j:k + 1]


def main():
    lib = open(os.path.join(RAIZ, "fuente", "MEMO_Lib.lsp"), encoding="utf-8").read()
    i = lib.index(";;; ---------------------------------------------------------------------\n;;; Tabla de colores de MemoPRO")
    tc = lib[i:].rstrip()
    assert tc.endswith("(princ)")
    tc = tc[:-len("(princ)")].rstrip() + "\n"
    aux = "\n".join(";; igual que en MEMO_Lib\n" + defun(lib, n) for n in ("memo:split", "memo:reemplazar"))
    tcol = open(os.path.join(RAIZ, "fuente", "TCOLOR_TablaColores.lsp"), encoding="utf-8").read().rstrip()
    assert tcol.endswith("(princ)")
    tcol = tcol[:-len("(princ)")] + '(princ "\\nTCOLOR v%s (prueba) cargado. Escriba TCOLOR (cuadro) o -TCOLOR (linea de comandos).")\n(princ)\n' % VERSION
    cab = (";;; =====================================================================\n"
           ";;; TCOLOR v%s (PRUEBA, archivo solo): tabla de colores de MemoPRO\n"
           ";;; Generado por herramientas/armar_tcolor_prueba.py desde fuente/.\n"
           ";;; Cárguelo con APPLOAD. Trae lo que necesita de MEMO_Lib (funciones\n"
           ";;; memo:tc-...), así que funciona con o sin MemoPRO cargado.\n"
           ";;; TCOLOR: cuadro de diálogo.  -TCOLOR: [Tabla/Rango/Z/Usar/Lista/Leyenda]\n"
           ";;; =====================================================================\n\n" % VERSION)
    destino = os.path.join(RAIZ, "en_prueba", "TCOLOR_TablaColores.lsp")
    open(destino, "w", encoding="utf-8").write(cab + aux + "\n\n" + tc + "\n" + tcol)
    print(destino)


if __name__ == "__main__":
    main()
