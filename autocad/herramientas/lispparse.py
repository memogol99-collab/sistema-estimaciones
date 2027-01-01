# -*- coding: utf-8 -*-
"""Lector mínimo de AutoLISP para análisis estático.

Convierte el texto en una lista de tokens con su posición, respetando
cadenas (con escapes), comentarios de línea (;) y de bloque (;| ... |;).
Sirve para encontrar llamadas como (command "_.LINE" ...) y saber
exactamente dónde está cada argumento, para poder parchearlo.
"""
import re

TOK_ABRE, TOK_CIERRA, TOK_CADENA, TOK_ATOMO, TOK_COMILLA = "(", ")", "str", "atom", "'"


def tokens(texto):
    """Genera (tipo, valor, inicio, fin)."""
    i, n = 0, len(texto)
    while i < n:
        c = texto[i]
        if c in " \t\r\n\f":
            i += 1
        elif c == ";":
            if texto.startswith(";|", i):
                j = texto.find("|;", i + 2)
                i = n if j < 0 else j + 2
            else:
                j = texto.find("\n", i)
                i = n if j < 0 else j + 1
        elif c == "(":
            yield (TOK_ABRE, c, i, i + 1)
            i += 1
        elif c == ")":
            yield (TOK_CIERRA, c, i, i + 1)
            i += 1
        elif c == "'":
            yield (TOK_COMILLA, c, i, i + 1)
            i += 1
        elif c == '"':
            j = i + 1
            while j < n and texto[j] != '"':
                j += 2 if texto[j] == "\\" else 1
            yield (TOK_CADENA, texto[i + 1:j], i, j + 1)
            i = j + 1
        else:
            m = re.compile(r'[^\s()\'";]+').match(texto, i)
            yield (TOK_ATOMO, m.group(0), i, m.end())
            i = m.end()


class Nodo(object):
    __slots__ = ("hijos", "ini", "fin", "padre")

    def __init__(self, ini, padre=None):
        self.hijos, self.ini, self.fin, self.padre = [], ini, None, padre

    def cabeza(self):
        if self.hijos and self.hijos[0][0] == TOK_ATOMO:
            return self.hijos[0][1].lower()
        return None


def arbol(texto):
    """Devuelve la lista de nodos (listas) en orden de aparición."""
    raiz = Nodo(0)
    pila, todos = [raiz], []
    for t in tokens(texto):
        if t[0] == TOK_ABRE:
            nodo = Nodo(t[2], pila[-1])
            pila[-1].hijos.append(("list", nodo, t[2], None))
            pila.append(nodo)
            todos.append(nodo)
        elif t[0] == TOK_CIERRA:
            if len(pila) > 1:
                pila[-1].fin = t[3]
                pila.pop()
        else:
            pila[-1].hijos.append(t)
    return raiz, todos


def linea_de(texto, pos):
    return texto.count("\n", 0, pos) + 1
