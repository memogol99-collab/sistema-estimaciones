# -*- coding: utf-8 -*-
"""Copia de un LISP sólo con caracteres ASCII, para entregarlo suelto.

Un .lsp suelto puede llegar convertido a UTF-8 (al descargarlo o copiarlo) y
AutoCAD lo lee como ANSI: los acentos salen como "Ã¡" y "Â¿". Con sólo ASCII
no hay nada que convertir:
  - en las cadenas, cada carácter con acento va como \\ooo, su código octal
    en Windows-1252, que AutoLISP entiende ("¿Dónde" -> "\\277D\\363nde");
  - en los comentarios se quitan los acentos.

    python3 herramientas/lsp_ascii.py origen.lsp destino.lsp
"""
import sys
import unicodedata

from lispparse import tokens, TOK_CADENA

COMENTARIO = {"¿": "", "¡": "", "°": "o", "º": "o", "ª": "a", "«": '"', "»": '"', "—": "-", "–": "-",
              "“": '"', "”": '"', "‘": "'", "’": "'", "…": "..."}


def _sin_acentos(texto):
    r = []
    for c in texto:
        if ord(c) < 128:
            r.append(c)
        elif c in COMENTARIO:
            r.append(COMENTARIO[c])
        else:
            b = unicodedata.normalize("NFKD", c).encode("ascii", "ignore").decode()
            r.append(b if b else "?")
    return "".join(r)


def _escapar(cadena):
    """Cadena completa con sus comillas; sólo cambia los caracteres no ASCII."""
    r = []
    for i, c in enumerate(cadena):
        if ord(c) < 128:
            r.append(c)
            continue
        b = c.encode("cp1252")[0]
        if b < 0xA0:
            # 0x80-0x9F: en Windows-1252 no es lo mismo que en Unicode
            raise ValueError("carácter %r en una cadena: use uno ASCII" % c)
        if i + 1 < len(cadena) and cadena[i + 1].isdigit():
            raise ValueError("carácter %r seguido de un dígito en una cadena" % c)
        r.append("\\%03o" % b)
    return "".join(r)


def a_ascii(texto):
    partes, i = [], 0
    for tipo, _valor, ini, fin in tokens(texto):
        if tipo == TOK_CADENA:
            partes.append(_sin_acentos(texto[i:ini]))
            partes.append(_escapar(texto[ini:fin]))
            i = fin
    partes.append(_sin_acentos(texto[i:]))
    r = "".join(partes)
    assert all(ord(c) < 128 for c in r)
    return r


def cadenas(texto):
    """Las cadenas del archivo como las ve AutoLISP (escapes resueltos)."""
    r = []
    for tipo, valor, _ini, _fin in tokens(texto):
        if tipo != TOK_CADENA:
            continue
        s, i = [], 0
        while i < len(valor):
            c = valor[i]
            if c == "\\" and i + 1 < len(valor):
                d = valor[i + 1]
                if d.isdigit():
                    j = i + 1
                    while j < len(valor) and j < i + 4 and valor[j] in "01234567":
                        j += 1
                    s.append(bytes([int(valor[i + 1:j], 8)]).decode("cp1252"))
                    i = j
                    continue
                s.append({"n": "\n", "r": "\r", "t": "\t", "e": "\x1b"}.get(d, d))
                i += 2
                continue
            s.append(c)
            i += 1
        r.append("".join(s))
    return r


def main():
    origen, destino = sys.argv[1], sys.argv[2]
    texto = open(origen, encoding="utf-8").read().replace("\r\n", "\n")
    ascii_ = a_ascii(texto)
    assert cadenas(ascii_) == cadenas(texto), "las cadenas no quedaron iguales"
    open(destino, "wb").write(ascii_.replace("\n", "\r\n").encode("ascii"))
    print("%s -> %s (ASCII, CRLF)" % (origen, destino))


if __name__ == "__main__":
    main()
