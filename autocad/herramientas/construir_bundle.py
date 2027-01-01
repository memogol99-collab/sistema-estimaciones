# -*- coding: utf-8 -*-
"""
Genera el paquete GeoMar.bundle a partir de autocad/originales.

    python construir_bundle.py

Produce:
  autocad/GeoMar.bundle/
      PackageContents.xml           -> lo lee AutoCAD al arrancar (Autoloader)
      Contents/MEMO_Cargador.lsp    -> UN solo cargador con carga bajo demanda
      Contents/GeoMar.cuix         -> ficha GeoMar (Ribbon) + menú desplegable
      Contents/GeoMar.mnl          -> se carga junto con el CUIX (respaldo)
      Contents/Iconos/*.png         -> iconos 16 y 32 px
      Contents/LISP/<categoría>/*.lsp
  autocad/GeoMar_bundle.zip   -> todo lo anterior + instaladores .bat

Requiere Python 3.8+ y Pillow (pip install pillow).
"""
import hashlib
import io
import os
import re
import shutil
import sys
import uuid
import zipfile
from xml.sax.saxutils import escape, quoteattr

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import catalogo as cat  # noqa: E402
import iconos
import compat  # noqa: E402
import copiar_tin  # noqa: E402

VERSION = "4.0.0"
AQUI = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(AQUI)                       # autocad/
ORIG = os.path.join(BASE, "originales", "MEMO_SISTEMA")
BUNDLE = os.path.join(BASE, "GeoMar.bundle")
CONT = os.path.join(BUNDLE, "Contents")
MENU = "GeoMar"
MENU_ZW = "GeoMar_ZWCAD"        # menú clásico (MNU) para ZWCAD
GRUPO_ZW = "GeoMar_ZW"          # su grupo de menú (distinto del CUIX de AutoCAD)

MAX_SIMBOLO = 32
SIMB = r"[\w\-*:!?.$&]"   # caracteres válidos en un símbolo AutoLISP


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def sin_comentarios_ni_cadenas(s):
    s = re.sub(r";\|.*?\|;", "", s, flags=re.S)
    s = re.sub(r'"(?:[^"\\]|\\.)*"', '""', s)
    return re.sub(r";[^\n]*", "", s)


def comandos_definidos(texto):
    codigo = sin_comentarios_ni_cadenas(texto)
    vistos = []
    for m in re.finditer(r"\(defun\s+c:([^\s()]+)", codigo, re.I):
        c = m.group(1).upper()
        if c not in vistos:
            vistos.append(c)
    return vistos


def funciones_auxiliares(texto):
    codigo = sin_comentarios_ni_cadenas(texto)
    out = []
    for m in re.finditer(r"\(defun\s+([^\s()]+)", codigo, re.I):
        n = m.group(1)
        if n.lower().startswith("c:") or n.lower() == "*error*":
            continue
        if n.lower() not in [x.lower() for x in out]:
            out.append(n)
    return out


def renombrar_simbolo(texto, viejo, nuevo):
    patron = r"(?<!" + SIMB + r")" + re.escape(viejo) + r"(?!" + SIMB + r")"
    return re.subn(patron, nuevo, texto, flags=re.I)


def reemplazar(texto, viejo, nuevo, nombre, minimo=1):
    n = texto.count(viejo)
    if n < minimo:
        raise SystemExit("Parche fallido en %s: no se encontró %r" % (nombre, viejo))
    return texto.replace(viejo, nuevo)


def parentesis_balanceados(s):
    d = 0
    i = 0
    n = len(s)
    en_cad = False
    while i < n:
        c = s[i]
        if en_cad:
            if c == "\\":
                i += 2
                continue
            if c == '"':
                en_cad = False
        elif c == '"':
            en_cad = True
        elif c == ";":
            if s.startswith(";|", i):
                j = s.find("|;", i + 2)
                i = j + 2 if j >= 0 else n
                continue
            j = s.find("\n", i)
            i = j if j >= 0 else n
            continue
        elif c == "(":
            d += 1
        elif c == ")":
            d -= 1
            if d < 0:
                return False
        i += 1
    return d == 0 and not en_cad


# ---------------------------------------------------------------------------
# Parches (correcciones mínimas y documentadas)
# ---------------------------------------------------------------------------
def ansi_crlf(t):
    """Texto de un parche como queda en el archivo: CRLF y Windows-1252 visto como latin-1."""
    return t.replace("\n", "\r\n").encode("cp1252").decode("latin-1")


# MALLA-PUNTOS: interpolar desde PUNTOS (red de triángulos) o desde CURVAS.
# Cada texto viejo debe aparecer exactamente una vez (después de los parches
# quitar-mp y malla-entrecurvas).
MALLA_PUNTOS_TIN = [
    # opción recordada mientras el dibujo esté abierto
    ('(setq *mp-def-csv-nom*     "MALLA_PUNTOS")\n',
     '(setq *mp-def-csv-nom*     "MALLA_PUNTOS")\n'
     '(setq *mp-def-datos*      "PUNTOS")    ; PUNTOS o CURVAS (recuerda la última mientras el dibujo esté abierto)\n'
     '(setq *mp-def-arroyo*     "0")         ; 1 = desde puntos, seguir un arroyo (polígono a lo largo del cauce)\n'
     '(setq *mp-def-relleno*    "0")         ; 1 = desde puntos, rellenar hasta el borde del polígono con talud\n'),
    # cuadro: Interpolar desde (o) Puntos con elevación ( ) Curvas de nivel
    ('  (write-line "      label = \\"Malla de Puntos\\";" f)\n',
     '  (write-line "      label = \\"Malla de Puntos\\";" f)\n'
     '  (write-line "      : row {" f)\n'
     '  (write-line "        : text { label = \\"Interpolar desde:\\"; width = 18; fixed_width = true; }" f)\n'
     '  (write-line "        : radio_row { key = \\"rr_datos\\";" f)\n'
     '  (write-line "          : radio_button { key = \\"rb_puntos\\"; label = \\"Puntos con elevacion\\"; }" f)\n'
     '  (write-line "          : radio_button { key = \\"rb_curvas\\"; label = \\"Curvas de nivel\\"; }" f)\n'
     '  (write-line "        }" f)\n'
     '  (write-line "      }" f)\n'
     '  (write-line "      : row {" f)\n'
     '  (write-line "        : text { label = \\"\\"; width = 18; fixed_width = true; }" f)\n'
     '  (write-line "        : toggle { key = \\"tgl_relleno\\"; label = \\"Rellenar hasta el borde del poligono con talud (con Puntos)\\"; }" f)\n'
     '  (write-line "      }" f)\n'
     '  (write-line "      : row {" f)\n'
     '  (write-line "        : text { label = \\"\\"; width = 22; fixed_width = true; }" f)\n'
     '  (write-line "        : text { label = \\"Porcentaje en talud:\\"; width = 42; fixed_width = true; }" f)\n'
     '  (write-line "        : edit_box { key = \\"eb_talud\\"; edit_width = 6; fixed_width = true; }" f)\n'
     '  (write-line "        : text { label = \\"%\\"; }" f)\n'
     '  (write-line "      }" f)\n'
     '  (write-line "      : row {" f)\n'
     '  (write-line "        : text { label = \\"\\"; width = 18; fixed_width = true; }" f)\n'
     '  (write-line "        : toggle { key = \\"tgl_arroyo\\"; label = \\"Seguir un arroyo (poligono a lo largo del cauce; con Puntos)\\"; }" f)\n'
     '  (write-line "      }" f)\n'
     '  (write-line "      : row {" f)\n'
     '  (write-line "        : text { label = \\"\\"; width = 22; fixed_width = true; }" f)\n'
     '  (write-line "        : text { label = \\"De orilla a orilla baja hacia el centro:\\"; width = 42; fixed_width = true; }" f)\n'
     '  (write-line "        : edit_box { key = \\"eb_fondo\\"; edit_width = 6; fixed_width = true; }" f)\n'
     '  (write-line "        : text { label = \\"%\\"; }" f)\n'
     '  (write-line "      }" f)\n'),
    # aviso de un porcentaje mal escrito, debajo de los botones
    ('  (write-line "      : button { key = \\"btn_ok\\"; label = \\"Aceptar\\"; is_default = true; width = 12; }" f)\n'
     '  (write-line "    }" f)\n',
     '  (write-line "      : button { key = \\"btn_ok\\"; label = \\"Aceptar\\"; is_default = true; width = 12; }" f)\n'
     '  (write-line "    }" f)\n'
     '  (write-line "    errtile;" f)\n'),
    ('    (if (= (get_tile "eb_csv_nom") "") "MALLA_PUNTOS" (get_tile "eb_csv_nom"))\n',
     '    (if (= (get_tile "eb_csv_nom") "") "MALLA_PUNTOS" (get_tile "eb_csv_nom"))\n'
     '    (if (= (get_tile "rb_curvas") "1") "CURVAS" "PUNTOS")\n'
     '    (get_tile "tgl_arroyo")\n'
     '    (get_tile "tgl_relleno")\n'
     '    (mpt:pct (get_tile "eb_talud"))\n'
     '    (mpt:pct (get_tile "eb_fondo"))\n'),
    ('(defun mp:dlg-inicializar ()\n',
     '(defun mp:dlg-inicializar ()\n'
     '  (set_tile (if (= *mp-def-datos* "CURVAS") "rb_curvas" "rb_puntos") "1")\n'
     '  (set_tile "tgl_arroyo" (if (= *mp-def-arroyo* "1") "1" "0"))\n'
     '  (set_tile "tgl_relleno" (if (= *mp-def-relleno* "1") "1" "0"))\n'
     '  (set_tile "eb_talud" (mpt:pct-txt (mp:pct-inicial "MALLA_RELLENO_TALUD" 50.0)))\n'
     '  (set_tile "eb_fondo" (mpt:pct-txt (mp:pct-inicial "MALLA_ARROYO_FONDO" 10.0)))\n'
     '  (mp:dlg-toggle-pct)\n'),
    # cada porcentaje se puede escribir sólo con su casilla marcada; al
    # aceptar, si no es un número, avisa y el cuadro sigue abierto
    ('(defun mp:dlg-guardar-y-cerrar ()\n'
     '  (setq *mp:cfg* (mp:dlg-leer-config))\n'
     '  (done_dialog 1)\n'
     ')\n',
     ';; Porcentaje para el cuadro: el de MEMO_CONFIG; sin él, el de la vez\n'
     ';; anterior; si no, el de omisión\n'
     '(defun mp:pct-inicial (k omision)\n'
     '  (cond ((mpt:pct (if memo:cfg (memo:cfg k)))) ((mpt:pct (cdr (assoc k mpt:*cuadro*)))) (omision)))\n'
     '\n'
     ';; Cada porcentaje se escribe sólo con su casilla marcada\n'
     '(defun mp:dlg-toggle-pct ()\n'
     '  (mode_tile "eb_talud" (if (= (get_tile "tgl_relleno") "1") 0 1))\n'
     '  (mode_tile "eb_fondo" (if (= (get_tile "tgl_arroyo") "1") 0 1)))\n'
     '\n'
     '(defun mp:dlg-guardar-y-cerrar (/ c)\n'
     '  (setq c (mp:dlg-leer-config))\n'
     '  (cond\n'
     '    ((null (nth 20 c))\n'
     '     (set_tile "error" "Porcentaje en talud: escriba un numero entre -1000 y 1000 (por ejemplo 50).")\n'
     '     (mode_tile "eb_talud" 2))\n'
     '    ((null (nth 21 c))\n'
     '     (set_tile "error" "De orilla a orilla baja hacia el centro: escriba un numero entre -1000 y 1000 (por ejemplo 10).")\n'
     '     (mode_tile "eb_fondo" 2))\n'
     '    (T (setq *mp:cfg* c) (done_dialog 1))))\n'),
    ('  (action_tile "btn_ok"          "(mp:dlg-guardar-y-cerrar)")\n',
     '  (action_tile "tgl_relleno"     "(mp:dlg-toggle-pct)")\n'
     '  (action_tile "tgl_arroyo"      "(mp:dlg-toggle-pct)")\n'
     '  (action_tile "btn_ok"          "(mp:dlg-guardar-y-cerrar)")\n'),
    # ayuda
    ('      "1. Configure las distancias de la malla (X/Y).\\n"\n',
     '      "1. Elija de donde interpolar:\\n"\n'
     '      "   - PUNTOS con elevacion: red de triangulos (TIN), como\\n"\n'
     '      "     CivilCAD. La malla pasa por los puntos medidos.\\n"\n'
     '      "   - Rellenar hasta el borde (con PUNTOS): interpola y,\\n"\n'
     '      "     donde termina la interpolacion, sigue hasta el borde\\n"\n'
     '      "     del poligono (orilla del canal) subiendo con el\\n"\n'
     '      "     Porcentaje en talud (50%).\\n"\n'
     '      "   - Seguir un arroyo (con PUNTOS): seleccione un poligono\\n"\n'
     '      "     cerrado a lo largo del cauce. Donde falta levantar,\\n"\n'
     '      "     proyecta entre los puntos levantados a lo ancho del\\n"\n'
     '      "     cauce en los extremos, siguiendo su camino; de\\n"\n'
     '      "     orilla a orilla baja hacia el centro (10%).\\n"\n'
     '      "   Los dos porcentajes quedan guardados en MEMO_CONFIG.\\n"\n'
     '      "   - CURVAS de nivel: entre la curva cercana y la siguiente.\\n"\n'
     '      "   Configure las distancias de la malla (X/Y).\\n"\n'),
    ('      "  - O indicar el area de la malla (No).\\n\\n"\n',
     '      "  - O indicar el area de la malla (No).\\n"\n'
     '      "  - Con PUNTOS, al final seleccione los puntos\\n"\n'
     '      "    (Enter = todos los puntos visibles).\\n\\n"\n'),
    ('      "  MP / MLL       -> alias\\n"\n',
     '      "  MLL            -> alias\\n"\n'),
    ('      "NOTAS:\\n"\n',
     '      "NOTAS:\\n"\n'
     '      "  - PUNTOS: objetos PUNTO con Z (de ICE o IXYZ). Fuera del\\n"\n'
     '      "    contorno de los puntos no se pone malla (salvo con\\n"\n'
     '      "    Rellenar hasta el borde). MEMO_CONFIG >\\n"\n'
     '      "    lado maximo quita triangulos largos sobre huecos.\\n"\n'),
    # comando
    ('  resp-poly resp-poly-ok old-pdmode old-pdsize)\n',
     '  resp-poly resp-poly-ok old-pdmode old-pdsize\n'
     '  datos-modo red-info caja i0 i1 j0 j1 arroyo-on relleno-on)\n'),
    ('    (if old-pdsize (setvar "PDSIZE" old-pdsize))\n    (if (not (wcmatch (strcase msg)',
     '    (if old-pdsize (setvar "PDSIZE" old-pdsize))\n    (mpt:liberar)\n    (if (not (wcmatch (strcase msg)'),
    ('  (setq csv-nom          (nth 16 cfg))\n',
     '  (setq csv-nom          (nth 16 cfg))\n'
     '  (setq datos-modo (if (= (nth 17 cfg) "CURVAS") "CURVAS" "PUNTOS"))\n'
     '  (setq *mp-def-datos* datos-modo)\n'
     '  (setq *mp-def-arroyo* (if (= (nth 18 cfg) "1") "1" "0")\n'
     '        arroyo-on (and (= datos-modo "PUNTOS") (= *mp-def-arroyo* "1")))\n'
     '  (setq *mp-def-relleno* (if (= (nth 19 cfg) "1") "1" "0")\n'
     '        relleno-on (and (= datos-modo "PUNTOS") (= *mp-def-relleno* "1")))\n'
     '  ;; porcentajes del cuadro: se usan en esta corrida y quedan en MEMO_CONFIG\n'
     '  (setq mpt:*cuadro* (list (cons "MALLA_RELLENO_TALUD" (mpt:pct-txt (nth 20 cfg)))\n'
     '                           (cons "MALLA_ARROYO_FONDO" (mpt:pct-txt (nth 21 cfg)))))\n'
     '  (if memo:cfg-set\n'
     '    (foreach p mpt:*cuadro*\n'
     '      (if (not (equal (mpt:pct (memo:cfg (car p))) (mpt:pct (cdr p)) 1e-9))\n'
     '        (memo:cfg-set (car p) (cdr p)))))\n'),
    ('MALLA DE PUNTOS v4.7 + MEMO (entre curvas)', 'MALLA DE PUNTOS v4.7 + GeoMar ' + VERSION + ' (puntos o curvas)'),
    ('  (princ (strcat "\\n  Distancia X: " (rtos mp-dx 2 2) "  Y: " (rtos mp-dy 2 2)))\n',
     '  (princ (strcat "\\n  Distancia X: " (rtos mp-dx 2 2) "  Y: " (rtos mp-dy 2 2)))\n'
     '  (princ (strcat "\\n  Interpolar desde: "\n'
     '    (cond ((= datos-modo "CURVAS") "CURVAS DE NIVEL")\n'
     '          (arroyo-on "PUNTOS con elevación, siguiendo un arroyo")\n'
     '          (T "PUNTOS con elevación (red de triángulos)"))\n'
     '    (if relleno-on "; relleno hasta el borde con talud" "")))\n'),
    # 5) puntos: red de triángulos; curvas: como antes
    (';; 5) Buscar curvas y preparar capas\n', ';; 5) Puntos o curvas, y capas de color\n'),
    ('  (if ok\n    (progn\n      (princ "\\nBuscando curvas con elevacion...")\n',
     '  (if (and ok (= datos-modo "PUNTOS"))\n'
     '    (progn\n'
     '      (setq red-info (mpt:desde-dibujo pt-layer (if arroyo-on (list mp-dx mp-dy))))\n'
     '      (if (not red-info)\n'
     '        (setq ok nil)\n'
     '        (progn\n'
     '          (if relleno-on (mpr:preparar))\n'
     '          (setq contour-count (- (car red-info) mpt:*proyectados*))\n'
     '          (if color-on\n'
     '            (progn\n'
     '              (setq min-z (cadr red-info) max-z (caddr red-info))\n'
     '              (princ (strcat "\\nRango cotas: " (rtos min-z 2 2) " a " (rtos max-z 2 2)))\n'
     '              (princ (strcat "\\nCalculando " (itoa num-capas) " rangos de color..."))\n'
     '              (setq capas-resultado\n'
     '                (mp-generar-capas min-z max-z num-capas batimetria color-prefijo))\n'
     '              (setq capas-info (car capas-resultado))\n'
     '              (setq color-intervalo (cadr capas-resultado))\n'
     '              (princ (strcat "  Intervalo/rango: " (rtos color-intervalo 2 3)))\n'
     '            )\n'
     '          )\n'
     '        )\n'
     '      )\n'
     '    )\n'
     '  )\n'
     '  (if (and ok (= datos-modo "CURVAS"))\n'
     '    (progn\n'
     '      (princ "\\nBuscando curvas con elevacion...")\n'),
    # BATIMETRIA: sólo la escala de colores (mp-rgb-ccn) se invierte
    ('                  (if batimetria\n'
     '                    (progn\n'
     '                      (setq tmp-z min-z)\n'
     '                      (setq min-z (- max-z))\n'
     '                      (setq max-z (- tmp-z))\n'
     '                    )\n'
     '                  )\n',
     '                  ;; MemoPRO: BATIMETRIA sólo invierte la escala de colores; antes invertía\n'
     '                  ;; también este rango (no la Z de cada punto) y todo salía de un color\n'),
    # 6) Z de cada punto de la malla
    # 6) desde puntos, la malla sólo cubre la zona de los puntos (mismos nodos)
    ('      (if (< mp-ny 1) (setq mp-ny 1))\n'
     '      (setq total (* (1+ mp-nx) (1+ mp-ny)))\n'
     '      (if (and use-poly (not (= use-poly "N")))\n'
     '        (princ (strcat\n'
     '          "\\nMalla: " (itoa (1+ mp-nx)) " x " (itoa (1+ mp-ny))\n'
     '          " = " (itoa total) " pts (poligono)."\n'
     '        ))\n'
     '        (princ (strcat\n'
     '          "\\nMalla: " (itoa (1+ mp-nx)) " x " (itoa (1+ mp-ny))\n'
     '          " = " (itoa total) " pts."\n'
     '        ))\n'
     '      )\n'
     '      (if (> total *mp-max-pts*)\n',
     '      (if (< mp-ny 1) (setq mp-ny 1))\n'
     '      ;; MemoPRO: desde puntos, sólo las filas y columnas de la zona de los\n'
     '      ;; puntos (fuera de ella no hay malla). Con un polígono mucho más grande\n'
     '      ;; salían millones de nodos vacíos y tardaba horas. Los nodos son los mismos.\n'
     '      ;; Al rellenar hasta el borde, toda el área.\n'
     '      (if red-info\n'
     '        (progn\n'
     '          (setq caja (nth 6 red-info))\n'
     '          (if (or (> (car caja) xmax) (< (caddr caja) xmin)\n'
     '                  (> (cadr caja) ymax) (< (cadddr caja) ymin))\n'
     '            (progn\n'
     '              (princ "\\nLos puntos con elevación quedan fuera del área de la malla: no se crea nada.")\n'
     '              (setq ok nil))\n'
     '            (progn\n'
     '              (setq i0 (max 0 (fix (/ (- (car caja) xmin) mp-dx)))\n'
     '                    i1 (min mp-nx (1+ (fix (/ (- (caddr caja) xmin) mp-dx))))\n'
     '                    j0 (max 0 (fix (/ (- (cadr caja) ymin) mp-dy)))\n'
     '                    j1 (min mp-ny (1+ (fix (/ (- (cadddr caja) ymin) mp-dy)))))\n'
     '              (if (and (not relleno-on) (or (> i0 0) (< i1 mp-nx) (> j0 0) (< j1 mp-ny)))\n'
     '                (progn\n'
     '                  (princ (strcat "\\nMalla ajustada a la zona de los puntos (el área completa daba "\n'
     '                                 (itoa (1+ mp-nx)) " x " (itoa (1+ mp-ny)) ")."))\n'
     '                  (setq xmin (+ xmin (* i0 mp-dx)) ymin (+ ymin (* j0 mp-dy))\n'
     '                        mp-nx (- i1 i0) mp-ny (- j1 j0))))))))\n'
     '      (setq total (* (1+ mp-nx) (1+ mp-ny)))\n'
     '      (if ok\n'
     '        (princ (strcat\n'
     '          "\\nMalla: " (itoa (1+ mp-nx)) " x " (itoa (1+ mp-ny))\n'
     '          " = " (itoa total) " pts"\n'
     '          (if (and use-poly (not (= use-poly "N"))) " (poligono)." ".")\n'
     '        ))\n'
     '      )\n'
     '      (if (and ok (> total *mp-max-pts*))\n'),
    ('(setq gz (mpi:elevacion pt prepared-curves power))',
     '(setq gz (if red-info (cond ((mpt:z pt)) (relleno-on (mpr:z pt))) (mpi:elevacion pt prepared-curves power)))'),
    # al rellenar: cuántos puntos fuera de la interpolación
    ('      (if (and export-file (> count 0))\n',
     '      (if (and relleno-on (> mpr:*n* 0))\n'
     '        (princ (strcat "\\n  Relleno hasta el borde: " (itoa mpr:*n*) " puntos fuera de la interpolación, con talud de "\n'
     '                       (mpt:pct-txt (* 100.0 mpr:*talud*)) "% (hasta " (rtos mpr:*dmax* 2 2) " m del borde de los puntos).")))\n'
     '      (if (and export-file (> count 0))\n'),
    # No a la advertencia de muchos puntos: no generar
    ('      (princ "\\nGenerando puntos...")\n',
     '      (if ok (progn\n'
     '      (princ "\\nGenerando puntos...")\n'),
    ('        (if color-on capas-info nil)\n      )\n',
     '        (if color-on capas-info nil)\n'
     '        datos-modo\n'
     '      )\n'
     '      ))\n'),
    ('      (princ (strcat "\\n  Curvas utilizadas: " (itoa contour-count)))\n',
     '      (if red-info\n'
     '        (princ (strcat "\\n  Puntos utilizados: " (itoa contour-count)\n'
     '                       (if (> mpt:*proyectados* 0)\n'
     '                         (strcat " + " (itoa mpt:*proyectados*) " proyectados en el arroyo") "")\n'
     '                       " (" (itoa (nth 3 red-info)) " triángulos)"))\n'
     '        (princ (strcat "\\n  Curvas utilizadas: " (itoa contour-count)))\n'
     '      )\n'),
    ('  (setq *mp:cfg* nil)\n  (setvar "CMDECHO" old-cmdecho)\n',
     '  (setq *mp:cfg* nil)\n  (mpt:liberar)\n  (setvar "CMDECHO" old-cmdecho)\n'),
    # cuadro de resultados
    ('                       export-file color-on num-capas capas-info\n',
     '                       export-file color-on num-capas capas-info datos-modo\n'),
    ('      (write-line "      : text { label = \\"Curvas utilizadas:\\"; width = 25; }" file)\n',
     '      (write-line (strcat "      : text { label = \\""\n'
     '                          (if (= datos-modo "CURVAS") "Curvas utilizadas:" "Puntos utilizados:")\n'
     '                          "\\"; width = 25; }") file)\n'),
]


# XYZ-Tools: el cuadro Procesar (PZ) también trabaja con PUNTOS DEL DIBUJO.
# El código nuevo está en fuente/XYZ_PuntosDibujo.lsp; estos pares conectan el
# cuadro y el flujo de Procesar. Cada texto viejo debe aparecer una sola vez.
# 3.2.19: todos los comandos que colorean por elevación usan la tabla de TCOLOR
TABLA_COLOR = {
    "Batimetria/XYZ_Tools.lsp": ([
        ("""(xyzt:fill-popup "palette" '("CCN topografica" "CCN batimetrica"))""",
         """(xyzt:fill-popup "palette" '("CCN topografica" "CCN batimetrica" "Tabla de colores (TCOLOR)"))"""),
        ("(foreach key xyzt:keys (set_tile key (xyzt:get key *xyzt:ui*)))",
         """(if (and memo:tc-nuevo-p (memo:tc-nuevo-p "XYZ")) (setq *xyzt:ui* (xyzt:put "palette" "2" *xyzt:ui*)))\n"""
         "  (foreach key xyzt:keys (set_tile key (xyzt:get key *xyzt:ui*)))"),
        ("(defun xyzt:classes (cfg stats lot / s lo hi step count mode i out upper)",
         "(defun xyzt:classes-base (cfg stats lot / s lo hi step count mode i out upper)"),
        ("(defun xyzt:class-index (z classes outside / i found info kind next)\n  (setq i 0 found nil)",
         "(defun xyzt:class-index (z classes outside / i found info kind next)\n  (setq i 0 found nil)\n"
         "  (if *xyzt:tabla* (setq outside \"1\"))"),
        ("""        *xyzt:counts* (xyzt:put "IMPORTADOS" *xyzt:imported* *xyzt:counts*)))""",
         """        *xyzt:counts* (xyzt:put "IMPORTADOS" *xyzt:imported* *xyzt:counts*))
  (xyzt:revisar-tabla classes))"""),
    ], """
;;; MemoPRO 3.2.19: Colores = Tabla de colores (TCOLOR): las bandas de la tabla
;;; .HCF elegida (memo:tc-clases), con sus bandas abiertas de abajo y de arriba.
(setq *xyzt:tabla* nil)
(defun xyzt:classes (cfg stats lot)
  (setq *xyzt:tabla* (= (xyzt:get "palette" cfg) "2"))
  (cond
    ((not *xyzt:tabla*) (xyzt:classes-base cfg stats lot))
    ((and memo:tc-bandas (memo:tc-bandas)) (memo:tc-clases (strcat (xyzt:get "prefix" cfg) "_" lot)))
    (T (xyzt:fail "Colores = Tabla de colores, pero no hay tabla elegida o no se puede leer. Elijala con TCOLOR."))))

;;; MemoPRO 3.2.20: si casi todos los puntos caen en la banda abierta de abajo
;;; o de arriba, la Z del archivo no está en el rango de la tabla: casi
;;; siempre es la profundidad en positivo con Z = Profundidad (o al revés).
(defun xyzt:revisar-tabla (classes / ext n pct)
  (if (and *xyzt:tabla* classes (> *xyzt:imported* 0))
    (foreach ext (list (car classes) (last classes))
      (setq n (cond ((xyzt:get (car ext) *xyzt:classcounts*)) (0)) pct (xyzt:percent n *xyzt:imported*))
      (if (>= pct 90.0)
        (progn
          (princ (strcat "\n  AVISO: " (rtos pct 2 0) "% de los puntos quedó en la banda " (xyzt:class-label ext)
                         ": la Z del archivo no cae en el rango de la tabla."))
          (alert (strcat "El " (rtos pct 2 0) "% de los puntos quedó en una sola banda (" (xyzt:class-label ext) "):\n"
                         "la Z del archivo no cae en el rango de la tabla " (memo:tc-nombre) ".\n\n"
                         (if (memo:tc-profundidad-p)
                           "La tabla está en Z = Profundidad (Z negativa = hondo).\nSi el archivo trae la profundidad en positivo, en TCOLOR ponga\nZ de los objetos = Cota (Z tal cual) y vuelva a importar."
                           "La tabla está en Z = Cota (Z tal cual).\nSi el archivo trae la profundidad en negativo, en TCOLOR ponga\nZ de los objetos = Profundidad y vuelva a importar.")
                         "\nO ajuste el Rango de la tabla a las Z del archivo.")))))))
""", "Colores: Tabla de colores (TCOLOR), las bandas de la tabla .HCF elegida"),
    "Topografia/MP_MallaPuntos.lsp": ([
        ("(defun mp-generar-capas (min-z max-z num-capas batimetria prefijo",
         "(defun mp-generar-capas-base (min-z max-z num-capas batimetria prefijo"),
        ("""                      (if (> (- max-z min-z) 0.0)
                        (setq capa-indice
                          (1+ (fix (/ (- gz min-z) color-intervalo))))
                        (setq capa-indice 1)
                      )""",
         """                      (cond
                        ((and memo:tc-usar-p (memo:tc-usar-p)) (setq capa-indice (memo:tc-indice-z gz)))
                        ((> (- max-z min-z) 0.0)
                          (setq capa-indice
                            (1+ (fix (/ (- gz min-z) color-intervalo)))))
                        (T (setq capa-indice 1))
                      )"""),
    ], """
;;; MemoPRO 3.2.19: con la tabla de colores activa (TCOLOR), los rangos de color
;;; son las bandas de la tabla (las abiertas, recortadas al rango de los puntos
;;; para la leyenda).
(defun mp-generar-capas (min-z max-z num-capas batimetria prefijo)
  (if (and memo:tc-usar-p (memo:tc-usar-p))
    (progn
      (princ (strcat "\\n  Colores: tabla " (memo:tc-resumen)))
      (list
        (mapcar '(lambda (c) (list (car c) (max (cadr c) (min min-z (caddr c))) (min (caddr c) (max max-z (cadr c))) (cadddr c) 0))
                (memo:tc-clases prefijo))
        0.0))
    (mp-generar-capas-base min-z max-z num-capas batimetria prefijo)))
""", "colores con la tabla de TCOLOR cuando está activa"),
    "Topografia/CPEC_ColorearPorElevacion.lsp": ([
        ('(setq modo (getint "\\nEscala [1=Topografica / 2=Batimetrica]: "))',
         '(if (and memo:tc-usar-p (memo:tc-usar-p))\n'
         '    (progn (setq modo 0) (princ (strcat "\\nColores: tabla " (memo:tc-resumen))))\n'
         '    (setq modo (getint "\\nEscala [1=Topografica / 2=Batimetrica]: ")))'),
        ("(CPEC-SETCOLOR e (CPEC-COLOR z zmin zmax modo))",
         "(if (= modo 0) (memo:tc-colorear e (memo:tc-rgb z)) (CPEC-SETCOLOR e (CPEC-COLOR z zmin zmax modo)))"),
    ], "", "colores con la tabla de TCOLOR cuando está activa"),
    "Topografia/ECN_ElevacionCurvas.lsp": ([
        ("(defun set-entity-color (ent color / edata new)", "(defun ecn:color-aci (ent color / edata new)"),
        ("(defun elev-to-color (elev e-min e-max / ratio)", "(defun ecn:elev-aci (elev e-min e-max / ratio)"),
        # las etiquetas nuevas toman el color de su curva, también el verdadero
        (r"re:\(cons 62 color\)(\s+\(cons 7 \*label-text-style\*\))", r"(ecn:color-de ent color)\1", 3),
    ], """
(defun ecn:color-de (curva color / tc)
  (if (and curva (setq tc (cdr (assoc 420 (entget curva))))) (cons 420 tc) (cons 62 color)))
;;; MemoPRO 3.2.19: con la tabla de colores activa (TCOLOR), curvas y etiquetas
;;; toman el color de la banda de su elevación (color verdadero).
(defun elev-to-color (elev e-min e-max)
  (if (and memo:tc-usar-p (memo:tc-usar-p)) (memo:tc-rgb elev) (ecn:elev-aci elev e-min e-max)))
(defun set-entity-color (ent color / edata)
  (if (and color (listp color))
    (progn
      (setq edata (entget ent))
      (if (not (assoc ent *colored-ents*))
        (setq *colored-ents* (cons (cons ent (assoc 62 edata)) *colored-ents*)))
      (memo:tc-colorear ent color))
    (progn
      (if memo:tc-quitar-420 (memo:tc-quitar-420 ent color))
      (ecn:color-aci ent color))))
""", "curvas y etiquetas con la tabla de TCOLOR cuando está activa"),
}

# Parches sencillos: nombre -> (pares (viejo, nuevo) que deben salir una vez, anexo, notas)
PARCHES_SIMPLES = {
    # 3.2.20: el cuadro de importar queda sólo para importar; Procesar (PZ),
    # Unir (XYZU), Exportar (EXYZ) y P-Z se abren desde el menú Hidrografía
    "xyz-separar": ([
        (r'XYZ_MAIN : dialog { label=\"XYZ-Tools 2.7.0 - Importar, Procesar y Unir\";:row {:button {key=\"process_button\";label=\"Procesar Z (archivo o dibujo)...\";}:button {key=\"merge_button\";label=\"Unir archivos...\";}:button {key=\"export_button\";label=\"Exportar puntos...\";}:button {key=\"labels_button\";label=\"Etiquetas...\";}:button {key=\"pointtools_button\";label=\"Operaciones en dibujo / P-Z...\";}}:row {:edit_box {key=\"file\";label=\"Archivo\";edit_width=85;edit_limit=1024;}:button {key=\"file_button\";label=\"Buscar...\";}}',
         r'XYZ_MAIN : dialog { label=\"Importar XYZ (IXYZ) - XYZ-Tools 2.8\";:row {:edit_box {key=\"file\";label=\"Archivo\";edit_width=85;edit_limit=1024;}:button {key=\"file_button\";label=\"Buscar...\";}:button {key=\"labels_button\";label=\"Etiquetas...\";}}'),
        ("""  (action_tile "process_button" "(xyzt:ui-exit 9)")
  (action_tile "merge_button" "(xyzt:ui-exit 10)")
  (action_tile "labels_button" "(xyzt:ui-exit 11)")
  (action_tile "pointtools_button" "(xyzt:ui-exit 12)")
  (action_tile "export_button" "(xyzt:ui-exit 13)")""",
         """  (action_tile "labels_button" "(xyzt:ui-exit 11)")"""),
     ], None, ["Importar XYZ: el cuadro queda sólo para importar (sin los botones Procesar, Unir, Exportar y P-Z; están en el menú Hidrografía)"]),
}

# 3.2.19: exportar la malla de MALLA-PUNTOS en XYZ (HYPACK), CSV o TXT
MALLA_EXPORTAR = [
    (r'(write-line "        : text { label = \"Exportar CSV:\"; width = 18; fixed_width = true; }" f)',
     r'(write-line "        : text { label = \"Exportar malla:\"; width = 18; fixed_width = true; }" f)'),
    ("""  (if (and csv-on csv-nom)
    (setq export-file (strcat (getvar "DWGPREFIX") csv-nom ".csv"))
    (setq export-file nil)
  )""", """  ;; MemoPRO: pregunta carpeta y formato (XYZ para HYPACK, CSV o TXT)
  (setq export-file (if (and csv-on csv-nom) (mpx:pedir-archivo csv-nom)))
  (if (and csv-on (not export-file)) (setq csv-on nil *mpx:solo* nil))
  (if (not csv-on) (setq *mpx:solo* nil))
  (if *mpx:solo* (princ "\\n  Solo exportar: la malla no se dibuja."))"""),
    (r'(write-line "        : edit_box { key = \"eb_csv_nom\"; edit_width = 20; }" f)',
     r'(write-line "        : edit_box { key = \"eb_csv_nom\"; edit_width = 20; }" f)' + "\n" +
     r'  (write-line "      }" f)' + "\n" +
     r'  (write-line "      : row {" f)' + "\n" +
     r'  (write-line "        : toggle { key = \"tgl_solo\"; label = \"Solo exportar (no dibujar la malla)\"; }" f)'),
    ("""  (mode_tile "eb_csv_nom" (if val 0 1))""",
     """  (mode_tile "eb_csv_nom" (if val 0 1))
  (mode_tile "tgl_solo" (if val 0 1))"""),
    ("""  (set_tile "eb_csv_nom" *mp-def-csv-nom*)""",
     """  (set_tile "eb_csv_nom" *mp-def-csv-nom*)
  (set_tile "tgl_solo" (if (= (getenv "MEMO_MALLA_SOLO") "1") "1" "0"))"""),
    ("""    (= (get_tile "tgl_csv") "1")
    (if (= (get_tile "eb_csv_nom") "")""",
     """    (progn
      (setenv "MEMO_MALLA_SOLO" (get_tile "tgl_solo"))
      (setq *mpx:solo* (and (= (get_tile "tgl_csv") "1") (= (get_tile "tgl_solo") "1")))
      (= (get_tile "tgl_csv") "1"))
    (if (= (get_tile "eb_csv_nom") "")"""),
    ("""(setq ss-old (ssget "X" (list (cons 0 "POINT") (cons 8 pt-layer))))""",
     """(setq ss-old (if (not *mpx:solo*) (ssget "X" (list (cons 0 "POINT") (cons 8 pt-layer)))))"""),
    ("""                      (entmake (list
                        '(0 . "POINT") (cons 8 pt-layer)""",
     """                      (mpx:dibujar (list
                        '(0 . "POINT") (cons 8 pt-layer)"""),
    ("""                        (entmake (list
                          '(0 . "TEXT")
                          (cons 8 (if etiq-capa-uni etiq-capa-nombre pt-layer))""",
     """                        (mpx:dibujar (list
                          '(0 . "TEXT")
                          (cons 8 (if etiq-capa-uni etiq-capa-nombre pt-layer))"""),
    ("""                    (entmake (list
                      (cons 0 "POINT")
                      (cons 10 (list gx gy gz))
                      (cons 8 pt-layer) (cons 62 2)""",
     """                    (mpx:dibujar (list
                      (cons 0 "POINT")
                      (cons 10 (list gx gy gz))
                      (cons 8 pt-layer) (cons 62 2)"""),
    ("""      (if (and color-on leyenda-on)
        (mp-crear-leyenda capas-info)""",
     """      (if (and color-on leyenda-on (not *mpx:solo*))
        (mp-crear-leyenda capas-info)"""),
    ("""        (princ (strcat "\\n  CSV: " export-file))""",
     """        (princ (strcat "\\n  Exportado: " export-file (if *mpx:solo* " (solo exportar: sin dibujar)" "")))"""),
    ("""(princ (strcat "\\n  Exportar CSV: " export-file))""", """(princ (strcat "\\n  Exportar malla: " export-file))"""),
    ("""          (setq file (open export-file "w"))
          (write-line "X,Y,Z" file)
          (foreach pt point-list
            (write-line
              (strcat
                (rtos (car pt) 2 decimals) ","
                (rtos (cadr pt) 2 decimals) ","
                (rtos (caddr pt) 2 decimals)
              )
              file
            )
          )
          (close file)
          (princ (strcat "\\nExportado a: " export-file))""",
     """          (mpx:escribir export-file (reverse point-list) decimals)"""),
    ("(defun c:EXPORTAR-PUNTOS (/ pt-layer filename)", "(defun mpx:exportar-anterior (/ pt-layer filename)"),
]
MALLA_EXPORTAR_ANEXO = r"""
;;; MemoPRO 3.2.19: exportar la malla en XYZ (x y z con espacios, como lo lee
;;; HYPACK), CSV (X,Y,Z con encabezado) o TXT (con tabulador), eligiendo la
;;; carpeta. Recuerda la carpeta y el formato (MEMO_MALLA_CARPETA, _EXT).
(defun mpx:pedir-archivo (nombre / ext dir ruta)
  (setq ext (cond ((getenv "MEMO_MALLA_EXT")) ("xyz"))
        dir (cond ((getenv "MEMO_MALLA_CARPETA")) ((getvar "DWGPREFIX"))))
  (if (not (member ext '("xyz" "csv" "txt"))) (setq ext "xyz"))
  (setq ruta (getfiled "Exportar malla (XYZ para HYPACK, CSV o TXT)" (strcat dir nombre "." ext)
                       (cond ((= ext "csv") "csv;xyz;txt") ((= ext "txt") "txt;xyz;csv") ("xyz;csv;txt")) 1))
  (if ruta
    (progn
      (setq ext (strcase (vl-filename-extension ruta) T))
      (if (member ext '(".xyz" ".csv" ".txt")) (setenv "MEMO_MALLA_EXT" (substr ext 2)))
      (setenv "MEMO_MALLA_CARPETA" (strcat (vl-filename-directory ruta) "\\"))
      ruta)
    (progn (princ "\nNo se exporta la malla.") nil)))

;; Con "Solo exportar" los puntos y etiquetas de la malla no se dibujan
(setq *mpx:solo* nil)
(defun mpx:dibujar (d) (if *mpx:solo* d (entmake d)))

;; Escribe los puntos ((x y z) ...) según la extensión del archivo
(defun mpx:escribir (ruta pts dec / f ext sep n)
  (setq ext (strcase (cond ((vl-filename-extension ruta)) ("")) T)
        sep (cond ((= ext ".csv") ",") ((= ext ".txt") "\t") (" ")) n 0)
  (if (setq f (open ruta "w"))
    (progn
      (if (= ext ".csv") (write-line "X,Y,Z" f))
      (foreach p pts
        (write-line (strcat (rtos (car p) 2 dec) sep (rtos (cadr p) 2 dec) sep (rtos (caddr p) 2 dec)) f)
        (setq n (1+ n)))
      (close f)
      (princ (strcat "\nMalla exportada: " (itoa n) " puntos en " ruta
                     (cond ((= ext ".csv") " (CSV)") ((= ext ".txt") " (TXT con tabulador)") (" (XYZ con espacios, para HYPACK)"))))
      n)
    (progn (princ (strcat "\nNo se pudo escribir " ruta)) nil)))

;; EXPORTAR-PUNTOS: los puntos seleccionados (Enter = los de la capa de la
;; malla), en XYZ, CSV o TXT
(defun c:EXPORTAR-PUNTOS (/ capa ss ruta pts i)
  (setq capa (if *mp-pt-layer* *mp-pt-layer* "MALLA_PUNTOS"))
  (princ (strcat "\nPuntos a exportar (Enter = todos los de la capa " capa "): "))
  (setq ss (ssget '((0 . "POINT"))))
  (if (null ss) (setq ss (ssget "_X" (list '(0 . "POINT") (cons 8 capa)))))
  (cond
    ((null ss) (princ (strcat "\nNo hay puntos para exportar (capa " capa ").")))
    ((setq ruta (mpx:pedir-archivo capa))
      (setq i 0)
      (repeat (sslength ss)
        (setq pts (cons (cdr (assoc 10 (entget (ssname ss i)))) pts) i (1+ i)))
      (mpx:escribir ruta (reverse pts) (if (numberp *mp-decimals*) *mp-decimals* 3))))
  (princ))
"""

XYZ_DIBUJO = [
    # versión de XYZ-Tools
    (";;; XYZ-Tools 2.6.2 | 2026-11-05 | MEJORA DE COMANDOS",
     ";;; XYZ-Tools 2.7.0 | 2026-12-23 | MEJORA DE COMANDOS"),
    (";;; 2.6.2: corrige LAST en clases extremas, filtros por poligono y rangos Z.\n",
     ";;; 2.7.0: Procesar trabaja tambien con PUNTOS DEL DIBUJO (Fuente de datos).\n"
     ";;; 2.6.2: corrige LAST en clases extremas, filtros por poligono y rangos Z.\n"),
    ('(setq *xyzt:version* "2.6.2")', '(setq *xyzt:version* "2.7.0")'),
    ('label=\\"XYZ-Tools 2.6.2 - Importar, Procesar y Unir\\";',
     'label=\\"XYZ-Tools 2.7.0 - Importar, Procesar y Unir\\";'),
    ('label=\\"Procesar archivo Z...\\";', 'label=\\"Procesar Z (archivo o dibujo)...\\";'),
    # cuadro Procesar: Fuente de datos + Seleccionar puntos
    ('XYZ_PROCESS : dialog {label=\\"XYZ-Tools - Procesar archivo / Unir XYZ\\";:row {:edit_box {key=\\"file\\";',
     'XYZ_PROCESS : dialog {label=\\"XYZ-Tools - Procesar puntos XYZ (archivo o dibujo) / Unir XYZ\\";'
     ':row {:popup_list {key=\\"source\\";label=\\"Fuente de datos\\";width=50;}'
     ':button {key=\\"pick_points\\";label=\\"Seleccionar puntos...\\";}'
     ':text {key=\\"points_status\\";width=34;}}'
     ':row {:edit_box {key=\\"file\\";'),
    (':text {label=\\"IZ y ZM: puntos POINT. OZ: desplazamiento en Z mundial.\\";}',
     ':text {label=\\"IZ y ZM: puntos POINT. OZ: desplazamiento en Z mundial.\\";}'
     ':text {label=\\"Offset o rangos Z en el dibujo: PZ, Fuente Puntos del dibujo.\\";}'),
    ("(setq xyz:process-keys '(\"file\" \"sep\"", "(setq xyz:process-keys '(\"source\" \"file\" \"sep\""),
    ("(foreach pair '((\"operation\" . \"0\") (\"amount\" . \"0\")",
     "(foreach pair '((\"source\" . \"0\") (\"operation\" . \"0\") (\"amount\" . \"0\")"),
    ("  (xyzt:fill-popup \"operation\" '(\"Invertir Z\"",
     "  (xyzt:fill-popup \"source\" xyz:draw-sources)\n  (xyzt:fill-popup \"operation\" '(\"Invertir Z\""),
    ("  (action_tile \"cancel\" \"(xyz:process-exit 0)\")\n  (start_dialog))",
     "  (action_tile \"cancel\" \"(xyz:process-exit 0)\")\n"
     "  (action_tile \"pick_points\" \"(xyz:process-exit 7)\")\n"
     "  (action_tile \"source\" \"(xyz:process-state)\")\n"
     "  (xyz:process-state)\n"
     "  (start_dialog))"),
    # flujo de Procesar
    ("  (setq *xyz:process-ui* *xyz:last-process* *xyz:files* nil code -1 result nil)\n",
     "  (setq *xyz:process-ui* *xyz:last-process* *xyz:files* nil code -1 result nil *xyz:draw-sel* nil)\n"
     "  (if (not (xyzt:get \"source\" *xyz:process-ui*)) (setq *xyz:process-ui* (xyzt:put \"source\" \"0\" *xyz:process-ui*)))\n"),
    ("      (setq *xyz:process-ui* (xyzt:put \"operation\" \"4\" *xyz:process-ui*))\n",
     "      (setq *xyz:process-ui* (xyzt:put \"operation\" \"4\" *xyz:process-ui*)\n"
     "            *xyz:process-ui* (xyzt:put \"source\" \"0\" *xyz:process-ui*))\n"),
    ("      ((member code '(1 6))\n        (setq validated (xyzt:try 'xyz:validate-process",
     "      ((= code 7) (xyzt:try 'xyz:draw-select nil))\n"
     "      ((and (member code '(1 6)) (= (xyzt:get \"source\" *xyz:process-ui*) \"1\"))\n"
     "        (setq cfg (xyzt:try 'xyz:validate-draw (list *xyz:process-ui*)))\n"
     "        (cond\n"
     "          ((vl-catch-all-error-p cfg) (alert (xyzt:errmsg cfg)) (setq cfg nil code -1))\n"
     "          ((= code 6)\n"
     "            (setq validated (xyzt:try 'xyz:draw-preview (list cfg)))\n"
     "            (if (vl-catch-all-error-p validated) (alert (xyzt:errmsg validated))))))\n"
     "      ((member code '(1 6))\n        (setq validated (xyzt:try 'xyz:validate-process"),
    ("  (setq *xyz:last-process* *xyz:process-ui*)\n  (if (= code 1)\n",
     "  (setq *xyz:last-process* *xyz:process-ui*)\n"
     "  (if (and (= code 1) (xyzt:get 'draw cfg)) (progn (xyz:draw-process cfg) (setq code 0)))\n"
     "  (if (= code 1)\n"),
    # P-Z con Fuente Archivo abre Procesar con Fuente Archivo
    ("          (setq *xyz:last-process* (xyzt:put \"file\" path *xyz:last-process*)\n",
     "          (setq *xyz:last-process* (xyzt:put \"file\" path *xyz:last-process*)\n"
     "                *xyz:last-process* (xyzt:put \"source\" \"0\" *xyz:last-process*)\n"),
    # ayuda y pruebas integradas
    ("    \"Procesar: invierte Z, offset, rangos o elimina un rango.\\n\"\n",
     "    \"Procesar: invierte Z, offset, rangos o elimina un rango.\\n\"\n"
     "    \"Fuente Puntos del dibujo: lo mismo sobre POINT seleccionados (U deshace).\\n\"\n"),
    ("  (princ (strcat \"\\nXYZTEST: \"",
     "  (xyzt:test-check \"Rango de punto del dibujo\" (xyz:range-of -5 '((-10 0 1) (0 10 2))) 0 nil)\n"
     "  (xyzt:test-check \"Rango de punto: frontera\" (xyz:range-of 0 '((-10 0 1) (0 10 2))) 1 nil)\n"
     "  (xyzt:test-check \"Rango de punto: ultimo incluye max\" (xyz:range-of 10 '((-10 0 1) (0 10 2))) 1 nil)\n"
     "  (xyzt:test-check \"Rango de punto: fuera\" (xyz:range-of 11 '((-10 0 1) (0 10 2))) nil nil)\n"
     "  (princ (strcat \"\\nXYZTEST: \""),
]


# CCN 3.2 (COLZ): tablas de color de HYPACK (.HCF) y Z como profundidad.
# Cada texto viejo debe aparecer exactamente una vez.
CCN_HCF = [
    ('(setq *ccn:ui* *ccn:lastcfg*)\n', '(setq *ccn:ui* (ccnh:con-tabla *ccn:lastcfg*))\n'),
    ('(setq *ccn:lastcfg* *ccn:ui*)', '(setq *ccn:lastcfg* *ccn:ui*) (ccnh:sincronizar *ccn:ui*)'),
    ('(setq *ccn:version* "3.1.1")', '(setq *ccn:version* "3.3.1")'),
    ('("prefix" . "CCN")))', '("prefix" . "CCN") ("zmode" . "0")))'),
    ('"textmode" "tol" "csv" "zoom"))', '"textmode" "tol" "csv" "zoom" "zmode"))'),
    ('(defun ccn:elevation (en cfg /', '(defun ccn:elevation-z (en cfg /'),
    ('(defun ccn:classes (cfg stats lot /', '(defun ccn:classes-base (cfg stats lot /'),
    ('(ccn:fill "palette" \'("CCN topografica" "CCN batimetrica"))',
     '(ccn:fill "palette" \'("CCN topografica" "CCN batimetrica" "Tabla HYPACK (.HCF)"))'),
    ('(ccn:fill "textmode" \'("Contenido numerico de textos" "Z geometrica de textos"))',
     '(ccn:fill "textmode" \'("Numero del texto tal cual" "Z geometrica de textos" "Numero del texto con signo cambiado"))\n'
     '  (ccn:fill "zmode" \'("Cota: Z tal cual" "Profundidad: Z negativa = hondo"))'),
    ('(foreach key ccn:keys (set_tile key (ccn:get key *ccn:ui*)))',
     '(foreach key ccn:keys (set_tile key (cond ((ccn:get key *ccn:ui*)) ("0"))))'),
    ('(foreach key \'("palette" "classmode" "classes" "step" "base" "top") (mode_tile key 1)))',
     '(foreach key \'("palette" "classmode" "classes" "step" "base" "top" "zmode" "hcf") (mode_tile key 1)))'),
    ('(action_tile "accept" "(ccn:save-ui)(done_dialog 1)")',
     '(if (and (not *ccn:shared*) (= (ccn:get "palette" *ccn:ui*) "2"))\n'
     '    (set_tile "stats" (strcat (get_tile "stats") " " (ccnh:resumen))))\n'
     '  (ccnh:modos)\n'
     '  (action_tile "palette" "(ccnh:modos)")\n'
     '  (action_tile "zmode" "(ccn:save-ui)(done_dialog 6)")\n'
     '  (action_tile "textmode" "(ccn:save-ui)(done_dialog 6)")\n'
     '  (action_tile "hcf" "(ccn:save-ui)(done_dialog 4)")\n'
     '  (action_tile "savehcf" "(ccn:save-ui)(done_dialog 5)")\n'
     '  (action_tile "accept" "(ccn:save-ui)(done_dialog 1)")'),
    ("((member code '(1 2))", "((= code 4) (ccnh:elegir))\n          ((= code 6) (setq stats (ccnh:recalcular stats)))\n          ((member code '(1 2 5))"),
    ('(progn (setq classes result) (if (= code 2) (ccn:preview classes)))',
     '(progn (setq classes result) (cond ((= code 2) (ccn:preview classes)) ((= code 5) (ccnh:guardar classes))))'),
    ('(if (= (ccn:get "palette" cfg) "1") "BATIMETRICO" "TOPOGRAFICO")', '(ccnh:nombre-paleta cfg)'),
    (':popup_list {key=\\"textmode\\";',
     ':popup_list {key=\\"zmode\\";label=\\"Z de los objetos\\";width=35;}:popup_list {key=\\"textmode\\";'),
    (':row {:button {key=\\"preview\\";',
     ':row {:button {key=\\"hcf\\";label=\\"Tabla .HCF...\\";}:button {key=\\"savehcf\\";label=\\"Guardar .HCF...\\";}:button {key=\\"preview\\";'),
    ('label=\\"CCN 3.1 - Curvas, puntos y textos por elevacion\\";',
     'label=\\"COLZ (CCN 3.3) - Curvas, sondajes y etiquetas por elevacion o profundidad\\";'),
    # sondajes: base = los mismos objetos, puntos con sus etiquetas y bloques con atributo
    ('(defun ccn:choose-reference (cfg /', '(defun ccn:choose-reference-base (cfg /'),
    ('(initget "Puntos Curvas XYZ")\n  (setq option (getkword "\\nBase para la escala de colores [Puntos/Curvas/XYZ] <Puntos>: "))\n  (if (null option) (setq option "Puntos"))',
     '(setq option *ccnh:base*)'),
    ('(defun ccn:choose-target (/ option)', '(defun ccn:choose-target-orig (/ option)'),
    ('(setq ss (if (ccn:choose-reference cfg) (ccn:choose-target) nil))',
     '(setq ss (if (ccn:choose-reference cfg) (ccn:choose-target) nil))\n  (if (and ss (= *ccn:refkind* "Mismos")) (setq *ccn:refss* ss))'),
    ('(if (not (entmod (ccn:color-data data (nth 3 (nth index classes)))))',
     '(if (not (ccnh:colorear en data (nth 3 (nth index classes))))'),
    ('" ambiguos/variables.")))', '" ambiguos/variables." (ccnh:rango stats))))'),
    ('(defun c:CCNT () (c:CCN))', '(defun c:CCNT () (c:CCN))\n(defun c:COLZ () (c:CCN))'),
]


def aplicar_parches(texto, parches, nombre, bitacora):
    for p in parches:
        if p.startswith("prefijo:"):
            pref = p.split(":", 1)[1] + ":"
            usados = set()
            for f in funciones_auxiliares(texto):
                nuevo_ = pref + f
                if len(nuevo_) > MAX_SIMBOLO:
                    # nombres largos: AutoLISP dio "error de sintaxis" con 37 caracteres
                    h = hashlib.md5(f.lower().encode()).hexdigest()[:3]
                    nuevo_ = pref + f[:MAX_SIMBOLO - len(pref) - 4] + "_" + h
                if nuevo_.lower() in usados:
                    raise SystemExit("Nombre repetido al acortar: " + nuevo_)
                usados.add(nuevo_.lower())
                texto, n = renombrar_simbolo(texto, f, nuevo_)
                bitacora.append("  - función interna %s -> %s (%d usos)" % (f, nuevo_, n))
        elif p == "bpol-error":
            texto = reemplazar(texto, "(defun *error* (msg)", "(defun bpol:*error* (msg)", nombre)
            texto = reemplazar(texto, "(setq old_error *error*)",
                               "(setq old_error *error* *error* bpol:*error*)", nombre)
            bitacora.append("  - el *error* global que se definía AL CARGAR ahora es bpol:*error* y sólo se activa dentro de BPOL")
        elif p == "ea-ha":
            texto = reemplazar(texto, "(defun c:HA (", "(defun c:EA-HA (", nombre)
            texto = reemplazar(texto, '"\\n  HA          -> Etiquetado manual"',
                               '"\\n  EA-HA       -> Etiquetado manual"', nombre)
            bitacora.append("  - comando HA de EA renombrado a EA-HA (chocaba con HA de 'Area Pref')")
        elif p == "msg-hr":
            texto = reemplazar(texto, "Escribe HATCHRECTANGULOS para ejecutar", "Escribe HR para ejecutar", nombre)
            bitacora.append("  - mensaje de carga corregido: el comando es HR")
        elif p == "getfiled-c":
            texto, n = re.subn(r'\(getfiled ("[^"]*") "C:/"', r'(getfiled \1 (getvar "DWGPREFIX")', texto)
            if not n:
                raise SystemExit("Parche getfiled-c fallido en " + nombre)
            bitacora.append('  - getfiled abre en la carpeta del dibujo en lugar de "C:/"')
        elif p.startswith("portapapeles:"):
            ncols = p.split(":")[1]
            patron = (r'\(setq entradaCompleta ""\)\s*\(setq linea \(getstring T "\\n>>> "\)\)\s*'
                      r'\(while \(and linea \(/= linea ""\)\)\s*'
                      r'\(setq entradaCompleta \(strcat entradaCompleta linea "\\n"\)\)\s*'
                      r'\(setq linea \(getstring T "[^"]*"\)\)\s*\)')
            texto, n = re.subn(patron, '(setq entradaCompleta (memo:leer-datos-tabla %s))' % ncols, texto)
            if n != 1:
                raise SystemExit("Parche portapapeles fallido en %s (%d)" % (nombre, n))
            texto, n = re.subn(r'\(princ "\\n\(?Pega los datos[^"]*"\)', '', texto)
            if n < 1:
                raise SystemExit("Parche portapapeles (mensaje) fallido en " + nombre)
            bitacora.append("  - toma los datos del PORTAPAPELES (%s columnas); si no hay, se pegan a mano" % ncols)
        elif p == "ctx-portapapeles":
            texto = reemplazar(texto, '(setq texto_nuevo (getstring T "\\nNuevo texto: "))',
                               '(setq texto_nuevo (memo:pedir-texto "\\nNuevo texto"))', nombre)
            bitacora.append("  - propone como nuevo texto lo copiado en el portapapeles (Enter = usarlo)")
        elif p in COMPAT_PARCHES:
            for desc, patron, nuevo_, veces in COMPAT_PARCHES[p]:
                texto, n = re.subn(patron, nuevo_, texto)
                if n != veces:
                    raise SystemExit("Parche %s fallido en %s: %r (%d de %d)" % (p, nombre, desc, n, veces))
                bitacora.append("  - " + desc)
                COMPAT_PARCHES_HECHOS.setdefault(nombre, []).append(desc)
        elif p in CFG_PARCHES:
            for viejo, nuevo_ in CFG_PARCHES[p]:
                texto = reemplazar(texto, viejo, nuevo_, nombre)
            bitacora.append("  - valores configurables con MEMO_CONFIG (%s)" % p)
        elif p.startswith("renombrar:"):
            viejo, nuevo_ = p.split(":", 1)[1].split("=")
            texto, n = renombrar_simbolo(texto, "c:" + viejo, "c:" + nuevo_)
            if n < 1:
                raise SystemExit("Parche %s fallido en %s" % (p, nombre))
            bitacora.append("  - comando %s renombrado a %s (chocaba con tu acad.pgp)" % (viejo, nuevo_))
        elif p == "corm-princ":
            texto, n = re.subn(r'\(princ "\\n"(\s*\r?\n(?:\s*"(?:[^"\\]|\\.)*"\s*\r?\n)+)\)',
                               r'(princ (strcat "\\n"\1))', texto)
            if n != 1:
                raise SystemExit("Parche corm-princ fallido")
            bitacora.append("  - mensaje de carga: princ con varios textos (error al cargar) -> princ + strcat")
        elif p == "malla-entrecurvas":
            anexo, _ = leer_fuente("@fuente/MEMO_MallaInterp.lsp")
            texto = anexo + "\r\n" + texto
            texto, n = re.subn(r'\(setq sum_w 0\.0 sum_we 0\.0 pt \(list gx gy\)\).*?\(setq gz \(/ sum_we sum_w\)\)',
                               '(setq pt (list gx gy))\r\n              (setq gz (mpi:elevacion pt prepared-curves power))\r\n'
                               '              (if gz\r\n                (progn', texto, count=1, flags=re.S)
            if n != 1:
                raise SystemExit("Parche malla-entrecurvas (bucle) fallido")
            texto = reemplazar(texto, "(setq prepared-curves (mp-prepare-curves contour-data))",
                               "(setq prepared-curves (mp-prepare-curves contour-data))\r\n"
                               "              (princ (strcat \"\\nMetodo: \" (mpi:metodo) \" (cambiar con MEMO_CONFIG)\"))\r\n"
                               "              (mpi:preparar contour-data)", nombre)
            texto = reemplazar(texto, "(/= (cdr (assoc 38 edata-cont)) 0.0)",
                               '(or (/= (cdr (assoc 38 edata-cont)) 0.0) (= (strcase (memo:cfg "MALLA_CURVA_CERO")) "SI"))', nombre)
            texto, n = re.subn(r'\(\* \(fix \(\+ \(\* gz \(expt 10\.0 decimals\)\) 0\.5\)\)\s*\(/ 1\.0 \(expt 10\.0 decimals\)\)\)',
                               '(/ (fix (+ (* gz (expt 10.0 decimals)) (if (< gz 0.0) -0.5 0.5))) (expt 10.0 decimals))', texto)
            if n != 1:
                raise SystemExit("Parche malla-entrecurvas (redondeo) fallido")
            texto = reemplazar(texto, "MALLA DE PUNTOS POR INTERPOLACION IDW - v4.7", "MALLA DE PUNTOS v4.7 + MEMO (entre curvas)", nombre)
            bitacora.append("  - interpolación ENTRE CURVAS (lineal entre la curva más cercana y la del otro lado) con índice espacial; IDW opcional")
            bitacora.append("  - redondeo correcto de elevaciones negativas (batimetría)")
        elif p == "malla-puntos-tin":
            # MALLA-PUNTOS también desde PUNTOS con elevación (red de triángulos)
            anexo, _ = leer_fuente("@fuente/MEMO_MallaTIN.lsp")
            arroyo, _ = leer_fuente("@fuente/MEMO_MallaArroyo.lsp")
            texto = anexo + "\r\n" + arroyo + "\r\n" + texto
            for viejo, nuevo_ in MALLA_PUNTOS_TIN:
                v, w = ansi_crlf(viejo), ansi_crlf(nuevo_)
                if texto.count(v) != 1:
                    raise SystemExit("Parche malla-puntos-tin fallido (%d veces): %r" % (texto.count(v), viejo[:70]))
                texto = texto.replace(v, w)
            bitacora.append("  - interpola también desde PUNTOS con elevación: red de triángulos (TIN de Delaunay) y plano de cada triángulo; opción Puntos / Curvas en el cuadro")
            bitacora.append("  - BATIMETRIA sólo invierte la escala de colores (antes invertía también el rango y todos los puntos salían de un color)")
            bitacora.append("  - al responder No a la advertencia de muchos puntos ya no genera la malla")
            bitacora.append("  - desde puntos, la malla sólo cubre la zona de los puntos (con un polígono mucho mayor salían millones de nodos vacíos)")
            bitacora.append("  - opción Rellenar hasta el borde: donde termina la interpolación, la malla sigue hasta el borde del polígono subiendo con talud (50%)")
            bitacora.append("  - opción Seguir un arroyo: polígono a lo largo del cauce; en los tramos sin levantar proyecta cortes entre los puntos levantados a lo ancho del cauce, siguiendo su camino, con fondo 10% hacia el centro")
            bitacora.append("  - en el cuadro, el Porcentaje en talud y De orilla a orilla baja hacia el centro (%), guardados en MEMO_CONFIG")
        elif p == "ccn-hcf":
            anexo, _ = leer_fuente("@fuente/CCN_HCF.lsp")
            for viejo, nuevo_ in CCN_HCF:
                v, w = ansi_crlf(viejo), ansi_crlf(nuevo_)
                if texto.count(v) != 1:
                    raise SystemExit("Parche ccn-hcf fallido (%d veces): %r" % (texto.count(v), viejo[:70]))
                texto = texto.replace(v, w)
            texto = texto + "\r\n" + anexo
            bitacora.append("  - comando COLZ (CCN y CCNT siguen funcionando): paleta Tabla HYPACK (.HCF), botones Tabla .HCF y Guardar .HCF, y Z de los objetos como cota o profundidad (Z negativa = hondo)")
            bitacora.append("  - sondajes: opción Sondajes (puntos, textos y bloques con atributo), base Mismos (el rango de los objetos a colorear), textos con el número tal cual o con el signo cambiado, y el rango de Z en el cuadro")
            bitacora.append("  - al cambiar Z de los objetos o Textos, el cuadro vuelve a calcular el rango; con la tabla HYPACK se apagan Método, Clases, Intervalo, Desde y Hasta")
            bitacora.append("  - CCN 3.3.1")
        elif p == "tabla-color":
            # 3.2.19: la tabla de colores de MemoPRO (TCOLOR, funciones memo:tc- de MEMO_Lib)
            pares, anexo, nota = TABLA_COLOR[nombre]
            for par in pares:
                viejo, nuevo_, veces = par if len(par) == 3 else par + (1,)
                if viejo.startswith("re:"):
                    texto, n = re.subn(viejo[3:], nuevo_, texto)
                    if n != veces:
                        raise SystemExit("Parche tabla-color fallido en %s (%d veces): %r" % (nombre, n, viejo[:70]))
                    continue
                v, w = ansi_crlf(viejo), ansi_crlf(nuevo_)
                if texto.count(v) != veces:
                    raise SystemExit("Parche tabla-color fallido en %s (%d veces): %r" % (nombre, texto.count(v), viejo[:70]))
                texto = texto.replace(v, w)
            texto = texto + "\r\n" + ansi_crlf(anexo)
            bitacora.append("  - " + nota)
        elif p in PARCHES_SIMPLES:
            pares, anexo, notas = PARCHES_SIMPLES[p]
            for viejo, nuevo_ in pares:
                v, w = ansi_crlf(viejo), ansi_crlf(nuevo_)
                if texto.count(v) != 1:
                    raise SystemExit("Parche %s fallido (%d veces): %r" % (p, texto.count(v), viejo[:70]))
                texto = texto.replace(v, w)
            if anexo:
                texto = texto + "\r\n" + ansi_crlf(anexo)
            bitacora.extend("  - " + n for n in notas)
        elif p == "malla-exportar":
            # 3.2.19: exportar la malla en XYZ (HYPACK), CSV o TXT, eligiendo carpeta
            for viejo, nuevo_ in MALLA_EXPORTAR:
                v, w = ansi_crlf(viejo), ansi_crlf(nuevo_)
                if texto.count(v) != 1:
                    raise SystemExit("Parche malla-exportar fallido (%d veces): %r" % (texto.count(v), viejo[:70]))
                texto = texto.replace(v, w)
            texto = texto + "\r\n" + ansi_crlf(MALLA_EXPORTAR_ANEXO)
            bitacora.append("  - Exportar malla: pregunta carpeta y formato (XYZ con espacios para HYPACK, CSV o TXT), en el orden en que se generan los puntos")
            bitacora.append("  - Opción 'Solo exportar (no dibujar la malla)': calcula y exporta sin dibujar puntos, etiquetas ni leyenda")
            bitacora.append("  - EXPORTAR-PUNTOS: selecciona los puntos (Enter = la capa de la malla) y pregunta carpeta y formato")
        elif p == "xyz-dibujo":
            # Procesar (PZ): Fuente de datos Archivo o Puntos del dibujo
            anexo, _ = leer_fuente("@fuente/XYZ_PuntosDibujo.lsp")
            for viejo, nuevo_ in XYZ_DIBUJO:
                v, w = ansi_crlf(viejo), ansi_crlf(nuevo_)
                if texto.count(v) != 1:
                    raise SystemExit("Parche xyz-dibujo fallido (%d veces): %r" % (texto.count(v), viejo[:70]))
                texto = texto.replace(v, w)
            prueba = ";;; Pruebas integradas SIN modificar el dibujo. Ejecute XYZTEST."
            if texto.count(prueba) != 1:
                raise SystemExit("Parche xyz-dibujo fallido: no se encontró la sección de pruebas")
            texto = texto.replace(prueba, anexo + "\r\n" + prueba)
            bitacora.append("  - Procesar (PZ): nueva Fuente de datos Archivo / Puntos del dibujo; con Puntos del dibujo, Invertir Z, Offset, Ajustar Z por rangos, Eliminar rango Z y Analizar Z trabajan sobre los POINT seleccionados (misma regla que en archivos, un solo deshacer, capas bloqueadas sin tocar, vista previa)")
            bitacora.append("  - XYZ-Tools 2.7.0")
        elif p == "rs-libre":
            # RS: sin rejilla de 0.1 m; largo y ancho exactos (al centímetro)
            texto = reemplazar(texto, "(setvar \"SNAPUNIT\" '(0.1 0.1))",
                               ";; MemoPRO: ya no se fuerza la rejilla de 0.1 m", nombre)
            texto, n = re.subn(r'\(setq pt2-snap \(list \(\* \(fix \(/ \(\+ \(car pt2\) 0\.05\) 0\.1\)\) 0\.1\)\s*'
                               r'\(\* \(fix \(/ \(\+ \(cadr pt2\) 0\.05\) 0\.1\)\) 0\.1\)\s*0\.0\)\)',
                               '(setq pt2-snap (list (car pt2) (cadr pt2) 0.0))   ; MemoPRO: punto exacto', texto)
            if n != 1:
                raise SystemExit("Parche rs-libre (punto) fallido")
            # Ancho: UN punto (distancia perpendicular y lado) o el valor tecleado
            texto = reemplazar(texto, '(setq ancho (getreal "\\nAncho (m): "))',
                               '(setq ancho (rs:pedir-ancho pt1 pt2-snap))', nombre)
            texto = reemplazar(texto, "(setq p2 (polar pt1 (+ angulo (/ pi 2)) ancho-redondo))",
                               "(setq p2 (polar pt1 (+ angulo (* rs:lado (/ pi 2))) ancho-redondo))", nombre)
            texto = reemplazar(texto, "(setq pos-cota-largo (polar pt1 (- angulo (/ pi 2)) offset-cota))",
                               "(setq pos-cota-largo (polar pt1 (- angulo (* rs:lado (/ pi 2))) offset-cota))", nombre)
            texto = RS_ANCHO + "\r\n" + texto
            texto = reemplazar(texto, "(if (and ancho (> ancho 0.09))", "(if (and ancho (> ancho 0.0001))", nombre)
            texto = reemplazar(texto, "(setq ancho (* (fix (/ (+ ancho 0.05) 0.1)) 0.1))",
                               ";; MemoPRO: el ancho ya no se redondea a 0.1 m", nombre)
            texto = reemplazar(texto, '"\\nAncho invalido (debe ser > 0.1m)."', '"\\nAncho invalido (debe ser mayor que 0)."', nombre)
            bitacora.append("  - RS: sin rejilla de 0.1 m; largo y ancho exactos (al cm); ancho tecleado o con UN punto (perpendicular, y define el lado)")
        elif p == "quitar-mp":
            texto = reemplazar(texto, "(defun c:MP  () (c:MALLA-PUNTOS))", ";; MP eliminado: chocaba con EMPALME (acad.pgp). Use MLL.", nombre)
            bitacora.append("  - alias MP eliminado (era EMPALME en tu acad.pgp); queda MLL")
        else:
            raise SystemExit("Parche desconocido: " + p)
    for viejo, nuevo_ in cat.MENSAJES.get(nombre, []):
        # el texto está en bytes Windows-1252 vistos como latin-1
        a_ = lambda t: t.encode("cp1252").decode("latin-1")
        texto = reemplazar(texto, a_(viejo), a_(nuevo_), nombre)
    return texto


def _cfg(clave):
    return '(memo:cfg-num "%s")' % clave


RS_ANCHO = r""";;; MemoPRO: ancho de RS con UN solo punto o el valor tecleado.
;;; Con un punto: el ancho es la distancia PERPENDICULAR del punto a la línea
;;; del largo, y el rectángulo se dibuja hacia ese lado (rs:lado = 1 izquierda,
;;; -1 derecha). Con un valor tecleado se dibuja hacia la izquierda, como antes.
(setq rs:lado 1)
(defun rs:pedir-ancho (a b / r cruz largo)
  (setq rs:lado 1)
  (initget 128)
  (setq r (getpoint "\nAncho (m) <teclea el valor o señala un punto del lado del bache>: "))
  (cond
    ((= (type r) 'STR) (distof r 2))
    ((= (type r) 'LIST)
     (setq largo (distance (list (car a) (cadr a)) (list (car b) (cadr b)))
           cruz (- (* (- (car b) (car a)) (- (cadr r) (cadr a)))
                   (* (- (cadr b) (cadr a)) (- (car r) (car a)))))
     (if (< cruz 0.0) (setq rs:lado -1))
     (if (> largo 0.0) (/ (abs cruz) largo)))))
"""


# Arreglos puntuales para AutoCAD 2018+ / ZWCAD 2018+ en inglés o español
# (lo general lo hace compat.py en todos los archivos).
#   (descripción, patrón regex, reemplazo, veces que debe aparecer)
COMPAT_PARCHES = {
    "compat-rs": [
        ("RS/RSHATCH: hatch de cada bache sin -HATCH (SOLID no pide escala ni ángulo; ZWCAD pregunta distinto)",
         r"\(vl-catch-all-apply\s+'\(lambda \(\)\s+\(command \"\._-HATCH\"\s+\"_P\" RS:HATCH_PATTERN RS:HATCH_SCALE RS:HATCH_ANGLE\s+\"_S\" (ent(?:-plinea)?) \"\" \"\"\)\)\)",
         r"(memo:sombrear \1 RS:HATCH_PATTERN RS:HATCH_SCALE RS:HATCH_ANGLE RS:HATCH_LAYER)", 2),
        ("RS: número del bache sin el comando TEXT (falla si el estilo ARIAL tiene altura fija)",
         re.escape('(command "._TEXT" "_S" "ARIAL" "_J" "_MC" centro 0.6 "0" (itoa contador))'),
         '(memo:texto centro 0.6 0.0 (itoa contador) "MC" "ARIAL")', 1),
        ("RS: opción Cerrar de PLINE con nombre internacional (_C)",
         re.escape('(command "._PLINE" pt1 p2 p3-calc p4 "C")'),
         '(command "._PLINE" pt1 p2 p3-calc p4 "_C")', 1),
    ],
    "compat-pte": [
        ("PTE: rótulo sin el comando TEXT (opción 'c' en inglés y altura fija del estilo)",
         re.escape('(command "_text" "c" punto_texto_desfasado "" angulo_txt texto_pte)'),
         '(memo:texto punto_texto_desfasado altura_texto (* angulo_txt (/ pi 180.0)) texto_pte "C" nil)', 1),
    ],
    "compat-ijpg": [
        ("IJPG-EMF: sin -COLOR (el rectángulo blanco se crea ya con su color)",
         re.escape('(command-s "_.-COLOR" "255,255,255" "")'),
         ";; MemoPRO: sin -COLOR; el rectángulo se crea blanco", 1),
        ("IJPG-EMF: rectángulo del borde con entmake (RECTANG recibía puntos universales y usaba OSNAP)",
         re.escape('(command-s "_.RECTANG" pt1W pt2W)'),
         "(entmake (append (list '(0 . \"LWPOLYLINE\") '(100 . \"AcDbEntity\") (cons 8 (getvar \"CLAYER\")) "
         "'(62 . 7) '(420 . 16777215) '(100 . \"AcDbPolyline\") '(90 . 4) '(70 . 1)) "
         "(mapcar '(lambda (p / w) (setq w (trans p 1 0)) (list 10 (car w) (cadr w))) "
         "(list pt1 (list (car pt2) (cadr pt1) (caddr pt1)) pt2 (list (car pt1) (cadr pt2) (caddr pt1))))))", 1),
        ("IJPG-EMF: la ventana de selección usa los puntos del SCP actual (ssget no recibe puntos universales)",
         r'\(ssget "_(W|C)" pt1W pt2W\)', r'(ssget "_\1" pt1 pt2)', 2),
        ("IJPG-EMF: EXPORT sólo en AutoCAD (en ZWCAD sus preguntas son otras); si el archivo ya existía se reemplaza",
         r"(\s*)" + re.escape(r"""(setq ok (vl-catch-all-apply '(lambda () (command-s "_.EXPORT" "_EMF" filepath ss ""))))"""),
         lambda m: m.group(1) + r"(if (findfile filepath) (vl-file-delete filepath))" + m.group(1)
         + r"""(setq ok (if command-s (vl-catch-all-apply '(lambda () (command-s "_.EXPORT" "_EMF" filepath ss ""))) "ZWCAD"))""", 1),
        ("IJPG-EMF: WMFOUT guarda con extensión .wmf (antes quedaba un WMF llamado .emf) y avisa si no se generó",
         re.escape(r'(command-s "_.WMFOUT" filepath ss "")') + r"(\s*)"
         + re.escape(r'(princ (strcat "\n*** WMF generado con exito: " filepath " ***"))'),
         lambda m: r'(setq filepath (strcat (vl-filename-directory filepath) "\\" (vl-filename-base filepath) ".wmf"))'
         + m.group(1) + r"(if (findfile filepath) (vl-file-delete filepath))"
         + m.group(1) + r'(command-s "_.WMFOUT" filepath ss "")'
         + m.group(1) + r'(princ (if (findfile filepath) (strcat "\n*** WMF generado con exito: " filepath " ***") "\n*** No se pudo generar el WMF. ***"))', 1),
    ],
    "compat-av": [
        ("AV: comprueba que la vista exista antes de restaurarla (antes decía 'restaurada' aunque no existiera)",
         re.escape(r"""(command "_.-view" "_restore" num)""") + r"(\s*)"
         + re.escape(r"""(princ (strcat "\nVista '" num "' restaurada"))"""),
         lambda m: r"""(if (tblsearch "VIEW" num)""" + m.group(1)
         + r"""  (progn (command "_.-view" "_restore" num) (princ (strcat "\nVista '" num "' restaurada")))""" + m.group(1)
         + r"""  (princ (strcat "\nNo existe la vista '" num "'")))""", 1),
    ],
    "compat-sph": [
        ("SPH: el color de fondo del sombreado es opcional (BackgroundColor no existe en todos los programas)",
         r"\(vla-get-backgroundcolor (hatchObj|\(vlax-ename->vla-object hentinfo\))\)",
         r"(vl-catch-all-apply 'vla-get-backgroundcolor (list \1))", 2),
        ("FH: restaurar el color de fondo sólo si el programa lo admite",
         re.escape("(vla-put-backgroundcolor (vlax-ename->vla-object ent) BGColor)"),
         "(vl-catch-all-apply 'vla-put-backgroundcolor (list (vlax-ename->vla-object ent) BGColor))", 1),
    ],
    "compat-upp": [
        ("UPP: al cerrar la polilínea basta con _C (el Enter de más podía repetir PLINE)",
         re.escape('(command "_C" "")'), '(command "_C")', 1),
    ],
    "compat-chs": [
        ("CHS: HPANNOTATIVE no existe en ZWCAD (ya no detiene el comando)",
         re.escape('(setvar "HPANNOTATIVE" 0)'),
         '(vl-catch-all-apply (quote setvar) (list "HPANNOTATIVE" 0))', 1),
        ("CHS: -HATCH en lugar de BHATCH (BHATCH no existe en todos los programas)",
         re.escape('(command "._BHATCH")'), '(command "_.-HATCH")', 1),
    ],
    "compat-ibc": [
        ("IBC: inserción sin -INSERT (preguntas distintas con atributos o escala uniforme); "
         "corrige el giro, que se pasaba en radianes donde -INSERT espera grados",
         re.escape('(command "_-INSERT" blk_name pt escala_x escala_y angulo)'),
         '(memo:insertar-bloque blk_name pt escala_x escala_y angulo nil)', 1),
    ],
    "compat-ibcz": [
        ("IBCZ: inserción sin -INSERT (preguntas distintas con atributos o escala uniforme)",
         re.escape('(command "_-INSERT" blk_name pt escala_x escala_y angulo)'),
         '(memo:insertar-bloque blk_name pt escala_x escala_y (* pi (/ angulo 180.0)) nil)', 2),
    ],
}


CFG_PARCHES = {
    "cfg-cop": [
        ("(setq ancho_no 0.5)", "(setq ancho_no %s)" % _cfg("COP_ANCHO_NO")),
        ("(setq ancho_codigo_original 4.6641)", "(setq ancho_codigo_original %s)" % _cfg("COP_ANCHO_CODIGO")),
        ("(setq ancho_concepto 21.1083)", "(setq ancho_concepto %s)" % _cfg("COP_ANCHO_CONCEPTO")),
        ("(setq ancho_unidad 2.0596)", "(setq ancho_unidad %s)" % _cfg("COP_ANCHO_UNIDAD")),
        ("(setq ancho_precio 2.0596)", "(setq ancho_precio %s)" % _cfg("COP_ANCHO_PRECIO")),
    ],
    "cfg-asi": [
        (a, b) for k, v, g in [
            ("NO", "0.9841", "no"), ("CODIGO", "1.7887", "codigo"), ("DESCRIPCION", "14.8620", "descripcion"),
            ("UNIDAD", "1.1700", "unidad"), ("PU", "1.7250", "pu"), ("CANTIDAD", "1.6997", "cantidad"),
            ("IMPORTE", "1.9849", "importe")]
        for a, b in [
            ("(setq *mp-ancho-%s* %s)" % (g, v), "(setq *mp-ancho-%s* %s)" % (g, _cfg("ASI_ANCHO_" + k))),
            ("(setq ancho_%s *mp-ancho-%s*)" % (g, g),
             "(setq ancho_%s (setq *mp-ancho-%s* %s))" % (g, g, _cfg("ASI_ANCHO_" + k))),
        ]
    ],
    "cfg-cssa": [("(setq ancho_total 24.0964)", "(setq ancho_total %s)" % _cfg("CSSA_ANCHO_TOTAL"))],
    "cfg-espesor": [("(* area 0.10)", "(* area %s)" % _cfg("BACHEO_ESPESOR"))],
}


# ---------------------------------------------------------------------------
# 1. LISP
# ---------------------------------------------------------------------------
FUENTE = os.path.join(BASE, "fuente")


def leer_fuente(origen):
    """Devuelve el texto (bytes Windows-1252 vistos como latin-1) con CRLF.
    Los archivos UTF-8 se convierten a Windows-1252 (ANSI): así TODOS los
    LISP quedan en la misma codificación, la que ya funcionaba en AutoCAD."""
    ruta = os.path.join(FUENTE, origen[8:]) if origen.startswith("@fuente/") else os.path.join(ORIG, origen)
    crudo = open(ruta, "rb").read()
    convertido = False
    if any(b > 127 for b in crudo):
        try:
            crudo = crudo.decode("utf-8").encode("cp1252")
            convertido = True
        except UnicodeDecodeError:
            pass   # ya es ANSI
    texto = crudo.decode("latin-1").replace("\r\n", "\n").replace("\n", "\r\n")
    return texto, convertido


def escribir_lisp(destino, texto, origen, parches):
    nl = "\r\n"
    cab = (";;; GeoMar %s - archivo generado por construir_bundle.py%s"
           ";;; Origen: %s%s" % (VERSION, nl, origen.encode("ascii", "replace").decode(), nl))
    if parches:
        cab += ";;; Parches aplicados: %s%s" % (", ".join(parches), nl)
    texto = (cab + nl + texto).replace("\r\n", "\n").replace("\n", "\r\n")   # siempre CRLF
    salida = os.path.join(CONT, "LISP", destino)
    os.makedirs(os.path.dirname(salida), exist_ok=True)
    open(salida, "wb").write(texto.encode("latin-1"))
    return texto


def formas_superiores(texto):
    """Devuelve [(inicio, fin)] de cada forma (...) de nivel superior."""
    res, d, i, n, ins, ini = [], 0, 0, len(texto), False, None
    while i < n:
        c = texto[i]
        if ins:
            if c == "\\":
                i += 2
                continue
            if c == '"':
                ins = False
        elif c == '"':
            ins = True
        elif c == ";":
            if texto.startswith(";|", i):
                j = texto.find("|;", i + 2)
                i = j + 2 if j >= 0 else n
                continue
            j = texto.find("\n", i)
            i = j if j >= 0 else n
            continue
        elif c == "(":
            if d == 0:
                ini = i
            d += 1
        elif c == ")":
            d -= 1
            if d == 0:
                res.append((ini, i + 1))
        i += 1
    return res


def quitar_mensajes_carga(texto):
    """Quita los (princ ...) / (prompt ...) sueltos de nivel superior."""
    for a, b in reversed(formas_superiores(texto)):
        if re.match(r"\((princ|prompt)\b", texto[a:b], re.I):
            texto = texto[:a] + texto[b:]
    return texto


def combinar(partes, destino, bitacora):
    """Une varios LISP en uno solo (cada parte con sus parches)."""
    textos, defs = [], {}
    for origen, nombre_viejo, parches in partes:
        t, conv = leer_fuente(origen)
        if parches or nombre_viejo in cat.MENSAJES:
            bitacora.append("%s <- %s:" % (destino, nombre_viejo))
            t = aplicar_parches(t, parches, nombre_viejo, bitacora)
        t = quitar_mensajes_carga(t)
        for f in re.findall(r"\(defun\s+([^\s()]+)", sin_comentarios_ni_cadenas(t), re.I):
            k = f.lower()
            if k != "*error*" and k in defs and defs[k] != origen:
                raise SystemExit("Al combinar %s: la funcion %s esta en %s y en %s" % (destino, f, defs[k], origen))
            defs[k] = origen
        textos.append(";;; ==================================================================\r\n"
                      ";;; PARTE: %s\r\n"
                      ";;; ==================================================================\r\n%s" % (origen.encode("ascii", "replace").decode(), t))
    return "\r\n\r\n".join(textos)


COMPAT_INFORME = []      # (destino, cambios automáticos, avisos pendientes)
COMPAT_PARCHES_HECHOS = {}   # destino -> [descripción de cada parche compat-* aplicado]


def construir_lisp():
    mapa = []          # (destino, [comandos])
    bitacora = []
    dueño = {}
    bases = set()
    origen, destino = cat.BIBLIOTECA
    texto, _ = leer_fuente(origen)
    if not parentesis_balanceados(texto):
        raise SystemExit("Paréntesis desbalanceados en " + destino)
    escribir_lisp(destino, texto, origen, [])
    COMPAT_INFORME.append((destino, [], compat.revisar(texto)))
    for origen, prefijo in cat.COPIAS_TIN.items():
        m = copiar_tin.revisar(os.path.join(FUENTE, origen[8:]), prefijo)
        if m:
            raise SystemExit(m)
    for origen, destino, parches in cat.ARCHIVOS:
        base = os.path.splitext(os.path.basename(destino))[0].lower()
        if base in bases:
            raise SystemExit("Nombre de archivo repetido: " + destino)
        bases.add(base)
        if origen == "@combinar":
            texto = combinar(parches, destino, bitacora)
            enc = cat.ENCABEZADO_COMBINADO.get(destino)
            if enc:
                enc = enc.encode("cp1252").decode("latin-1")    # mismo trato que leer_fuente
                texto = "".join(";;; " + l + "\r\n" if l else ";;;\r\n" for l in enc.rstrip("\n").split("\n")) + "\r\n" + texto
            texto += "\r\n(princ \"\\n%s cargado: %s\")\r\n(princ)\r\n" % (
                os.path.splitext(os.path.basename(destino))[0], cat.MENSAJE_COMBINADO.get(destino, ""))
            parches = ["combinado de %d archivos" % len(parches)]
            convertido = False
        else:
            texto, convertido = leer_fuente(origen)
        if convertido:
            bitacora.append("%s: convertido de UTF-8 a ANSI (Windows-1252)" % destino)
        if origen != "@combinar" and (parches or destino in cat.MENSAJES):
            bitacora.append("%s:" % destino)
            texto = aplicar_parches(texto, parches, destino, bitacora)
        texto, notas = compat.adaptar(texto)
        if notas:
            bitacora.append("%s: compatibilidad AutoCAD/ZWCAD, inglés/español:" % destino)
            for m in sorted(set(m for _, m in notas)):
                bitacora.append("  - %s (%d)" % (m, sum(1 for _, x in notas if x == m)))
        COMPAT_INFORME.append((destino, notas, compat.revisar(texto, cat.COMPAT_REVISADO.get(destino, ()))))
        if not parentesis_balanceados(texto):
            raise SystemExit("Paréntesis desbalanceados en " + destino)
        texto = escribir_lisp(destino, texto, origen, parches)

        cmds = comandos_definidos(texto)
        propios = []
        for c in cmds:
            if c in dueño:
                permitido = cat.DUPLICADOS_PERMITIDOS.get(c)
                if not permitido:
                    raise SystemExit("Comando %s duplicado en %s y %s" % (c, dueño[c], destino))
                if permitido == destino:
                    mapa = [(d, [x for x in cs if x != c]) for d, cs in mapa]
                    dueño[c] = destino
                    propios.append(c)
                continue
            dueño[c] = destino
            propios.append(c)
        mapa.append((destino, propios))
    for viejo, (nuevo_, _alias) in cat.RENOMBRADOS.items():
        if viejo in dueño:
            raise SystemExit("El comando %s debía renombrarse pero sigue definido en %s" % (viejo, dueño[viejo]))
    return mapa, dueño, bitacora


# ---------------------------------------------------------------------------
# 2. Cargador
# ---------------------------------------------------------------------------
def lisp_str(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def ascii_lisp(s):
    """Antes se quitaban acentos; ahora todo el sistema está en Windows-1252."""
    return s


CARGADOR = r""";;; =====================================================================
;;;  MEMO_Cargador.lsp  -  GeoMar @VERSION@
;;;  ARCHIVO GENERADO: no editar a mano; edite herramientas/catalogo.py
;;;
;;;  Un solo cargador para todos los LISP. NO carga los @NARCH@ archivos al
;;;  abrir cada dibujo: define cada comando como "stub" y el archivo real
;;;  se carga la primera vez que se usa el comando (carga bajo demanda).
;;;  Si existen versiones compiladas (MEMO_COMPILAR) de esta misma versión,
;;;  carga los .fas en lugar de los .lsp (sólo AutoCAD).
;;;  Funciona en AutoCAD 2018+ y ZWCAD 2018+, en inglés o en español.
;;; =====================================================================
(vl-load-com)

;;; ---------------------------------------------------------------------
;;; Programa: AutoCAD o ZWCAD
;;; ---------------------------------------------------------------------
(defun memo:es-zwcad (/ app nombre)
  (setq app (vl-catch-all-apply 'vlax-get-acad-object nil)
        nombre (if (vl-catch-all-error-p app) nil (vl-catch-all-apply 'vla-get-FullName (list app))))
  (wcmatch (strcase (strcat (vl-princ-to-string (getvar "PRODUCT")) " "
                            (vl-princ-to-string (getvar "PROGRAM")) " "
                            (if (= (type nombre) 'STR) nombre "")))
           "*ZWCAD*,*ZWSOFT*"))
(setq memo:*zw* (memo:es-zwcad))
(setq memo:*programa* (if memo:*zw* "ZWCAD" "AUTOCAD"))

;;; ---------------------------------------------------------------------
;;; Copias instaladas: si hay más de una (por ejemplo, una vieja en el
;;; perfil del usuario y otra nueva en Program Files), se usa SIEMPRE la
;;; de versión más alta, aunque la vieja se haya cargado antes.
;;; ---------------------------------------------------------------------
(defun memo:ver-num (v / n p r)
  ;; "2.5.2" -> 20502 ; sin versión -> 0
  (setq n 0 r 0)
  (if (and v (/= v ""))
    (progn
      (setq v (strcat v "."))
      (repeat 3
        (if (setq p (vl-string-search "." v))
          (setq r (+ (* r 100) (atoi (substr v 1 p))) v (substr v (+ p 2)))
          (setq r (* r 100))))))
  r)

(defun memo:leer-version (dir / f v)
  (if (and (setq f (findfile (strcat dir "/MEMO_VERSION.txt"))) (setq f (open f "r")))
    (progn (setq v (read-line f)) (close f)))
  (if v v "0"))

(defun memo:ruta-soporte (/ sp pre)
  (setq sp (vl-catch-all-apply
             '(lambda () (vla-get-SupportPath (vla-get-Files (vla-get-Preferences (vlax-get-acad-object))))) nil)
        pre (getvar "ACADPREFIX"))
  (strcat (if (= (type pre) 'STR) pre "") ";" (if (= (type sp) 'STR) sp "")))

(defun memo:copias (/ dirs pos txt d res)
  (setq dirs nil txt (memo:ruta-soporte))
  (while (and txt (/= txt ""))
    (if (setq pos (vl-string-search ";" txt))
      (setq dirs (cons (substr txt 1 pos) dirs) txt (substr txt (+ pos 2)))
      (setq dirs (cons txt dirs) txt "")))
  ;; carpeta desde la que se cargó este archivo (GeoMar.mnl o GeoMar_Instalar.lsp)
  (if (= (type memo:*dir-cargador*) 'STR) (setq dirs (cons memo:*dir-cargador* dirs)))
  (if memo:*zw*
    ;; ZWCAD: la copia que deja INSTALAR.bat en %APPDATA%\GeoMar
    (if (getenv "APPDATA")
      (foreach b '("/GeoMar" "/MemoPRO")        ; la actual y la de MemoPRO (anterior)
        (setq dirs (cons (strcat (getenv "APPDATA") b) dirs))))
    ;; AutoCAD: los bundles del Autoloader
    (foreach e '("APPDATA" "ProgramFiles" "ProgramData")
      (if (getenv e)
        (foreach b '("GeoMar.bundle" "MemoPRO.bundle" "MEMO_SISTEMA.bundle")   ; nombre actual y los anteriores
          (setq dirs (cons (strcat (getenv e) "/Autodesk/ApplicationPlugins/" b "/Contents") dirs))))))
  (foreach d dirs
    (setq d (vl-string-right-trim "/" (vl-string-translate "\\" "/" d)))
    (if (and (/= d "") (findfile (strcat d "/MEMO_Cargador.lsp")) (not (assoc (strcase d) res)))
      (setq res (cons (list (strcase d) d (memo:leer-version d)) res))))
  (reverse res))

;; Carpeta que hay que borrar para quitar una copia: el .bundle completo si
;; la copia es la carpeta Contents de un bundle.
;; El "." de wcmatch es cualquier signo: también reconoce un bundle copiado a
;; mano con otro nombre (por ejemplo MEMO_SISTEMA_bundle dentro de Support).
(defun memo:carpeta-a-borrar (d)
  (if (wcmatch (strcase d) "*.BUNDLE/CONTENTS")
    (setq d (substr d 1 (- (strlen d) 9))))
  (vl-string-translate "/" "\\" d))

;; Copias de versión anterior: pueden trabar el arranque del programa. Se
;; avisa cuáles son y qué carpeta quitar. Las de la misma versión (la copia
;; de %APPDATA%\GeoMar que deja INSTALAR.bat) no se avisan: no estorban.
(defun memo:aviso-copias (/ viejas)
  (setq viejas (vl-remove-if-not
                 '(lambda (c) (< (memo:ver-num (caddr c)) (memo:ver-num (caddr memo:*mejor*))))
                 memo:*copias*))
  (if viejas
    (progn
      (princ "\nMEMO: ATENCIÓN, hay copias anteriores de GeoMar instaladas:")
      (foreach c memo:*copias*
        (princ (strcat "\n   versión " (if (= (caddr c) "0") "anterior a 2.5.2" (caddr c)) "  " (cadr c))))
      (princ (strcat "\n   Se usa la " (caddr memo:*mejor*) ". Las anteriores pueden trabar el arranque de "
                     (if memo:*zw* "ZWCAD" "AutoCAD") ".\n   Cierre el programa y "
                     (if (vl-some '(lambda (c) (not (wcmatch (car c) "*.BUNDLE/CONTENTS"))) viejas)
                       "quite estas carpetas (si guardó ahí LISP suyos, muévalas a otro lugar en vez de borrarlas):"
                       "borre estas carpetas:")))
      (foreach c viejas (princ (strcat "\n     " (memo:carpeta-a-borrar (cadr c))))))))

(setq memo:*copias* (memo:copias))
(setq memo:*mejor* nil)
(foreach c memo:*copias*
  (if (or (null memo:*mejor*) (> (memo:ver-num (caddr c)) (memo:ver-num (caddr memo:*mejor*))))
    (setq memo:*mejor* c)))

;;; Registrar si no hay nada cargado o si lo cargado es una versión anterior
(if (or (not memo:cargado) (< (memo:ver-num memo:version) (memo:ver-num "@VERSION@")))
  (progn
    (setq memo:*reemplazando* (if memo:cargado memo:version))
    (setq memo:version "@VERSION@" memo:cargado nil)
    (setq memo:raiz (if memo:*mejor* (cadr memo:*mejor*)))
    (if (not memo:raiz)
      (progn
        (setq memo:raiz (findfile "MEMO_Cargador.lsp"))
        (if memo:raiz
          (setq memo:raiz (vl-string-translate "\\" "/" (vl-filename-directory memo:raiz))))))
    (setq memo:archivos-cargados nil memo:num-comandos 0 memo:*mapa* nil memo:*stubs* nil memo:*alias* nil memo:*ya-definidos* nil
          memo:*envueltos* nil memo:*marca-abierta* nil)
    (setq memo:dir-fas (strcat (vl-string-translate "\\" "/" (cond ((getenv "APPDATA")) ((getvar "TEMPPREFIX")) ("C:/")))
                               "/MEMO_SISTEMA/FAS/"))

    ;; Valores configurables: (CLAVE "defecto" "descripción" "NUM|TXT" "opciones")
    (setq memo:*cfg-def* '(
@CFG@
    ))

    ;; ¿Hay FAS compilados para ESTA versión?
    (defun memo:fas-vigente-p (/ f v)
      (if (and (setq f (findfile (strcat memo:dir-fas "version.txt")))
               (setq f (open f "r")))
        (progn (setq v (read-line f)) (close f) (= v memo:version))))
    (setq memo:usar-fas (and (not memo:*zw*) (memo:fas-vigente-p)))   ; ZWCAD: siempre los .lsp

    ;; Ruta real a cargar (.fas compilado o .lsp)
    (defun memo:ruta (rel / fas)
      (setq fas (strcat memo:dir-fas (vl-filename-base rel) ".fas"))
      (if (and memo:usar-fas (findfile fas))
        fas
        (strcat memo:raiz "/LISP/" rel ".lsp")))

    ;; Carga el archivo real y ejecuta el comando solicitado
    (defun memo:cargar (rel cmd / ruta res)
      (setq ruta (memo:ruta rel))
      (cond
        ((member rel memo:archivos-cargados)
         (princ (strcat "\nMEMO: " rel " se cargó pero no define el comando " cmd)))
        ((not (findfile ruta))
         (princ (strcat "\nMEMO: no se encuentra " ruta)))
        (T
         (setq memo:archivos-cargados (cons rel memo:archivos-cargados))
         (setq res (vl-catch-all-apply 'load (list ruta)))
         (if (vl-catch-all-error-p res)
           (princ (strcat "\nMEMO: error al cargar " rel ": " (vl-catch-all-error-message res)))
           (progn
             (memo:envolver (cadr (assoc rel memo:*mapa*)))
             (eval (list (read (strcat "C:" cmd))))))))
      (princ))

    ;; Define los comandos de un archivo como stubs que lo cargan al primer uso
    (defun memo:al (rel cmds / sym)
      (setq memo:*mapa* (cons (list rel cmds) memo:*mapa*))
      (foreach cmd cmds
        (setq sym (read (strcat "C:" cmd)))
        ;; Si otro LISP cargado antes ya definía el comando, se reemplaza por
        ;; la versión MEMO (la que esperan los botones) y se avisa.
        (if (and (eval sym) (not memo:*reemplazando*))
          (setq memo:*ya-definidos* (cons cmd memo:*ya-definidos*)))
        (eval (list 'defun sym nil (list 'memo:cargar rel cmd)))
        (setq memo:*stubs* (cons (cons cmd (vl-princ-to-string (eval sym))) memo:*stubs*))
        (setq memo:num-comandos (1+ memo:num-comandos))))

;; Nombre GeoMar (GM + dos letras) como atajo al comando de antes: se
    ;; resuelve al usarse, así sirve igual con el stub o con el comando ya
    ;; cargado y envuelto
    (defun memo:alias (nuevo viejo)
      (eval (list 'defun (read (strcat "C:" nuevo)) nil (list (read (strcat "C:" viejo)))))
      (setq memo:*alias* (cons (cons nuevo viejo) memo:*alias*)))

    ;; T si el comando todavía es el stub (su archivo no lo definió)
    (defun memo:es-stub-p (cmd / s)
      (and (setq s (assoc cmd memo:*stubs*))
           (= (cdr s) (vl-princ-to-string (eval (read (strcat "C:" cmd)))))))

    (if memo:raiz
      (progn
        ;; Biblioteca común (siempre)
        (if (vl-catch-all-error-p (vl-catch-all-apply 'load (list (memo:ruta "@LIB@"))))
          (princ "\nMEMO: no se pudo cargar la biblioteca MEMO_Lib."))
@AUTOLOADS@
@ALIAS@
        (setq memo:*mapa* (reverse memo:*mapa*))
        (if memo:*reemplazando*
          (princ (strcat "\nMEMO: se reemplazó la versión " memo:*reemplazando* " cargada antes por la " memo:version ".")))
        (memo:aviso-copias)
        ;; 4.0: el menú MemoPRO (el de antes de GeoMar) se descarga solo, con
        ;; ActiveX (sin comandos: esto corre al cargar el menú)
        (foreach g '("MemoPRO" "MemoPRO_ZW")
          (if (and (menugroup g)
                   (not (vl-catch-all-error-p
                          (vl-catch-all-apply
                            '(lambda () (vla-Unload (vla-Item (vla-get-MenuGroups (vlax-get-acad-object)) g)))
                            nil))))
            (princ (strcat "\nGeoMar: se quitó el menú anterior " g "."))))
        ;; menús de versiones anteriores cargados con CUILOAD (quedan guardados)
        (if (vl-some 'menugroup '("MEMO" "MEMO_SISTEMA" "MemoPRO" "MemoPRO_ZW"))
          (princ "\nGeoMar: sigue cargado un menú anterior (MemoPRO, MEMO o MEMO_SISTEMA). Para quitarlo escriba una vez GMQM."))
        (if memo:*ya-definidos*
          (progn
            (princ "\nMEMO: otro LISP cargado antes ya definía estos comandos; se usa la versión MEMO:")
            (princ "\n      ")
            (foreach c (reverse memo:*ya-definidos*) (princ (strcat c " ")))
            (princ "\n      (revise APPLOAD > Conjunto de inicio y quite los LISP viejos)")))
        (setq memo:cargado T)
        (princ (strcat "\nGeoMar " memo:version " listo en " (if memo:*zw* "ZWCAD" "AutoCAD") ": " (itoa memo:num-comandos)
                       " comandos" (if memo:usar-fas " (compilados)" "")
                       ". Escriba GEOMAR para elegir un comando o GMAY para ver la lista.")))
      (princ "\nMEMO: no se encontró MEMO_Cargador.lsp en las rutas de soporte."))))

;;; ---------------------------------------------------------------------
;;; Comandos propios del sistema
;;; ---------------------------------------------------------------------
(defun c:MEMO_AYUDA ()
  (textscr)
  (princ (strcat "\n========== GeoMar " memo:version " =========="))
@AYUDA@
  (princ "\n\nComandos renombrados por chocar con tu acad.pgp:")
@RENOMBRES@
  (princ "\n\nTip: pase el cursor sobre los botones de GeoMar en la cinta para ver la descripción.")
  (princ))

(defun c:MEMO_INFO ()
  (princ (strcat "\nGeoMar " memo:version "  en " (if memo:*zw* "ZWCAD" "AutoCAD")
                 " (" (vl-princ-to-string (getvar "ACADVER")) ")"))
  (princ (strcat "\nCarpeta: " (if memo:raiz memo:raiz "(no encontrada)")))
  (princ "\nCopias instaladas:")
  (foreach c (memo:copias)
    (princ (strcat "\n   versión " (if (= (caddr c) "0") "anterior a 2.5.2" (caddr c)) "  " (cadr c))))
  (princ (strcat "\nComandos registrados: " (itoa memo:num-comandos)))
  (if memo:*ya-definidos*
    (progn
      (princ "\nYa los definía otro LISP (ahora usan la versión MEMO):")
      (foreach c (reverse memo:*ya-definidos*) (princ (strcat " " c)))))
  (princ (strcat "\nCompilados (FAS): " (if memo:usar-fas (strcat "SÍ, en " memo:dir-fas) "no (se usan los .lsp)")))
  (princ (strcat "\nBiblioteca MEMO_Lib: " (if memo:portapapeles "cargada" "NO cargada")))
  (princ (strcat "\nDeshacer agrupado y ESC seguro: "
                 (if (= (strcase (memo:cfg "DESHACER_AGRUPADO")) "NO") "desactivado" "activo")
                 "  |  Portapapeles en tablas: " (memo:cfg "TABLA_PORTAPAPELES")))
  (princ "\nArchivos ya cargados en este dibujo:")
  (if memo:archivos-cargados
    (foreach a (reverse memo:archivos-cargados) (princ (strcat "\n  " a)))
    (princ "\n  (ninguno todavía: se cargan al usar cada comando)"))
  (princ (strcat "\nMenú " (memo:grupo-menu) ": " (if (menugroup (memo:grupo-menu)) "cargado" "NO cargado (escriba MEMO_MENU)")))
  (princ))

(defun c:MEMO_QUITAR_ANTERIOR (/ old n)
  ;; Descarga el menú viejo 'MEMO' (Memo.cuix con rutas fijas a AutoCAD 2024/2026)
  (setq old (getvar "CMDECHO"))
  (setvar "CMDECHO" 0)
  (setq n 0)
  (foreach g '("MEMO" "MEMO_SISTEMA" "MemoPRO" "MemoPRO_ZW")      ; menús de versiones anteriores
    (if (menugroup g)
      (progn (command (if memo:*zw* "_.MENUUNLOAD" "_.CUIUNLOAD") g) (setq n (1+ n))
             (princ (strcat "\nMenú anterior " g " descargado.")))))
  (setvar "CMDECHO" old)
  (if (= n 0) (princ "\nNo hay menús anteriores cargados. Nada que hacer."))
  (princ))

;;; Menú desplegable MEMO creado con ActiveX (no necesita el CUIX)
(setq memo:*menu-def* '(
@MENUDEF@
))

(defun memo:menu-activex (/ acad menus menu sub r)
  (setq r (vl-catch-all-apply
    '(lambda ()
       (setq acad (vlax-get-acad-object)
             menus (vla-get-Menus (vla-Item (vla-get-MenuGroups acad) 0)))
       (if (vl-catch-all-error-p (setq menu (vl-catch-all-apply 'vla-Item (list menus "GeoMar"))))
         (progn
           (setq menu (vla-Add menus "GeoMar"))
           (foreach sec memo:*menu-def*
             (setq sub (vla-AddSubMenu menu (vla-get-Count menu) (car sec)))
             (foreach it (cdr sec)
               (vla-AddMenuItem sub (vla-get-Count sub) (car it) (strcat "^C^C" (cadr it) " "))))))
       (if (= (vla-get-OnMenuBar menu) :vlax-false)
         (vla-InsertInMenuBar menu (vla-get-Count (vla-get-MenuBar acad))))
       (vl-catch-all-apply 'setvar '("MENUBAR" 1))
       T)
    nil))
  (if (vl-catch-all-error-p r)
    (princ (strcat "\nNo se pudo crear el menú desplegable: " (vl-catch-all-error-message r)))
    (princ "\nMenú desplegable MEMO creado en la barra de menús (arriba)."))
  (princ))

;;; Grupo del menú: AutoCAD usa el CUIX (fichas), ZWCAD el menú clásico MNU
(defun memo:grupo-menu () (if memo:*zw* "@GRUPOZW@" "@MENU@"))

;;; Pone en la barra de menús los menús desplegables de un grupo
(defun memo:menu-en-barra (grupo)
  (vl-catch-all-apply
    '(lambda (/ acad m)
       (setq acad (vlax-get-acad-object))
       (vlax-for m (vla-get-Menus (vla-Item (vla-get-MenuGroups acad) grupo))
         (if (= (vla-get-OnMenuBar m) :vlax-false)
           (vla-InsertInMenuBar m (vla-get-Count (vla-get-MenuBar acad))))))
    nil))

;;; ¿Se puede usar (command) y preguntar? No mientras hay otro comando
;;; activo: por ejemplo, cuando GeoMar_Instalar.lsp se carga con APPLOAD
;;; y su ventana sigue abierta. Entonces el menú se carga sólo con ActiveX.
(defun memo:linea-libre () (= 0 (getvar "CMDACTIVE")))

;;; ZWCAD: menú clásico GeoMar_ZWCAD.mnu (menú desplegable y barras de
;;; herramientas con iconos). Con el menú se carga GeoMar_ZWCAD.mnl, que
;;; carga este sistema en cada dibujo.
(defun memo:menu-zwcad (/ mnu old libre n)
  (setq mnu (vl-string-translate "/" "\\" (strcat memo:raiz "/@MENUZW@.mnu"))
        libre (memo:linea-libre))
  (princ "\n=== MEMO_MENU (ZWCAD) ===")
  (cond
    ((menugroup "@GRUPOZW@")
     (princ "\nEl menú @GRUPOZW@ ya está cargado."))
    ((not (findfile mnu))
     (princ (strcat "\nNo se encuentra " mnu ". Vuelva a ejecutar INSTALAR.bat.")))
    (T
     (princ (strcat "\nCargando " mnu " ..."))
     (vl-catch-all-apply
       '(lambda () (vla-Load (vla-get-MenuGroups (vlax-get-acad-object)) mnu) T)
       nil)
     (if (and libre (not (menugroup "@GRUPOZW@")))
       (progn
         (setq old (getvar "FILEDIA") n 0)
         (setvar "FILEDIA" 0)
         (command "_.MENULOAD" mnu)
         (while (and (> (getvar "CMDACTIVE") 0) (< (setq n (1+ n)) 5)) (command ""))
         (setvar "FILEDIA" old)))
     (cond
       ((menugroup "@GRUPOZW@")
        (princ "\nMenú cargado."))
       ((not libre)
        (princ "\nPara cargar el menú: cierre esta ventana (APPLOAD) y escriba MEMO_MENU."))
       (T
        (princ "\n*** ZWCAD no pudo cargar el menú. Se crea el menú desplegable GeoMar con ActiveX. ***")
        (memo:menu-activex)))))
  (if (menugroup "@GRUPOZW@")
    (progn
      (memo:menu-en-barra "@GRUPOZW@")
      (vl-catch-all-apply 'setvar '("MENUBAR" 1))
      (princ "\nArriba, en la barra de menús, está el menú GeoMar.")
      (princ "\nBarras de herramientas: clic derecho sobre cualquier barra > @GRUPOZW@ >")
      (princ "\n  GeoMar y una barra por grupo del menú (@BARRASZW@).")
      (princ "\nEl comando GEOMAR abre un cuadro con todos los comandos.")))
  (princ))

;;; Carga y muestra el menú MEMO (fichas y menú desplegable)
(defun c:MEMO_MENU ()
  (if memo:*zw* (memo:menu-zwcad) (memo:menu-autocad))
  (princ))

(defun memo:menu-autocad (/ cuix old libre)
  (setq cuix (vl-string-translate "/" "\\" (strcat memo:raiz "/@MENU@.cuix"))
        libre (memo:linea-libre))
  (princ "\n=== MEMO_MENU ===")
  (if (not (menugroup "@MENU@"))
    (progn
      (princ (strcat "\nEl menú @MENU@ no está cargado. Cargando " cuix " ..."))
      (if (not (findfile cuix))
        (princ "\nNO se encuentra el archivo del menú. Reinstale con INSTALAR.bat.")
        (progn
          ;; primero con ActiveX (funciona también dentro de otro comando)
          (vl-catch-all-apply
            '(lambda () (vla-Load (vla-get-MenuGroups (vlax-get-acad-object)) cuix) T)
            nil)
          (if (and libre (not (menugroup "@MENU@")))
            (progn
              (setq old (getvar "FILEDIA"))
              (setvar "FILEDIA" 0)
              ;; command no se puede usar con apply/vl-catch-all-apply: se llama directo
              (command "_.CUILOAD" cuix)
              (setvar "FILEDIA" old)))
          (cond
            ((menugroup "@MENU@")
             (princ "\nMenú cargado correctamente."))
            ((not libre)
             (princ "\nPara cargar el menú: cierre esta ventana (APPLOAD) y escriba MEMO_MENU."))
            (T
             (princ "\n*** AutoCAD NO pudo cargar el archivo del menú. ***")
             (princ "\nCopie el mensaje de error que aparece arriba y envíelo.")
             (princ "\nMientras tanto se crea el menú desplegable MEMO en la barra de menús:")
             (memo:menu-activex)))))))
  (if (menugroup "@MENU@")
    (progn
      ;; el menú desplegable @MENU@ en la barra de menús clásica (sólo ése:
      ;; los demás menús del CUIX son sus submenús)
      (vl-catch-all-apply
        '(lambda (/ acad m)
           (setq acad (vlax-get-acad-object)
                 m (vla-Item (vla-get-Menus (vla-Item (vla-get-MenuGroups acad) "@MENU@")) "@MENU@"))
           (if (= (vla-get-OnMenuBar m) :vlax-false)
             (vla-InsertInMenuBar m (vla-get-Count (vla-get-MenuBar acad))))
           T)
        nil)
      (if libre
        (progn
          (initget "Si No")
          (if (/= (getkword "\n¿Mostrar también la barra de menús clásica con el menú MEMO? [Si/No] <Si>: ") "No")
            (vl-catch-all-apply 'setvar '("MENUBAR" 1)))
          (command "_.RIBBON"))
        (progn
          (vl-catch-all-apply 'setvar '("MENUBAR" 1))
          (princ "\nSe activó la barra de menús clásica (para quitarla: MENUBAR y 0).")))
      (princ "\nMenú GeoMar cargado. Arriba, en la barra de menús, debe verse el menú GeoMar.")
      (princ "\nSi @LAS_FICHAS@ no @APARECE@ en la cinta:")
      (princ "\n  1. Clic derecho sobre la cinta > Mostrar fichas > marque @FICHAS@.")
      (princ "\n  2. Si no @ESTA@ en esa lista: escriba _CUI > a la izquierda, Espacios de trabajo > su espacio actual >")
      (princ "\n     Personalizar espacio de trabajo > en Archivos de personalización parcial: @MENU@ > Cinta de opciones >")
      (princ "\n     Fichas > marque @FICHAS@ > Hecho > Aceptar.")))
  (princ))

;;; Carga TODOS los archivos y comprueba que cada comando quede definido.
(defun c:MEMO_VERIFICAR (/ ok n res err faltan)
  (princ "\nMEMO_VERIFICAR carga TODOS los archivos en este dibujo")
  (princ "\n(algunos crean estilos o capas al cargarse): úselo en un dibujo nuevo.")
  (initget "Si No")
  (if (/= (getkword "\n¿Continuar? [Si/No] <Si>: ") "No")
    (progn
      (setq ok 0 n 0)
      (foreach par memo:*mapa*
        (setq res nil)
        (if (not (member (car par) memo:archivos-cargados))
          (progn
            (setq res (vl-catch-all-apply 'load (list (memo:ruta (car par)))))
            (setq memo:archivos-cargados (cons (car par) memo:archivos-cargados))
            (if (not (vl-catch-all-error-p res)) (memo:envolver (cadr par)))))
        (if (vl-catch-all-error-p res)
          (setq err (cons (strcat (car par) " -> " (vl-catch-all-error-message res)) err))
          (foreach c (cadr par)
            (setq n (1+ n))
            (if (memo:es-stub-p c)
              (setq faltan (cons (strcat c "  (" (car par) ")") faltan))
              (setq ok (1+ ok))))))
      (textscr)
      (princ "\n\n=========== RESULTADO MEMO_VERIFICAR ===========")
      (princ (strcat "\nArchivos: " (itoa (length memo:*mapa*))
                     "    Comandos correctos: " (itoa ok) " de " (itoa n)))
      (princ (strcat "\nBiblioteca MEMO_Lib: " (if memo:portapapeles "OK" "NO CARGADA")))
      (foreach e (reverse err) (princ (strcat "\n  ERROR AL CARGAR: " e)))
      (foreach f (reverse faltan) (princ (strcat "\n  NO DEFINIDO:     " f)))
      (if (and (not err) (not faltan)) (princ "\n  Todo correcto."))
      (princ "\n================================================")))
  (princ))

;;; ---------------------------------------------------------------------
;;; MEMOPRO: cuadro con TODOS los comandos por grupo y con buscador.
;;; Sirve en AutoCAD y en ZWCAD (que no tiene las fichas de la cinta).
;;; ---------------------------------------------------------------------
(setq memo:*lz-grupo* 0 memo:*lz-cmd* 0 memo:*lz-buscar* "" memo:*lz-vista* nil)

;; Comandos a mostrar: los del grupo elegido o, si hay texto en Buscar,
;; todos los que lo contienen (nombre, comando o descripción)
(defun memo:lz-lista (/ txt res)
  (setq txt (strcase memo:*lz-buscar*))
  (if (= txt "")
    (cdr (nth memo:*lz-grupo* memo:*menu-def*))
    (progn
      (foreach sec memo:*menu-def*
        (foreach it (cdr sec)
          (if (and (vl-string-search txt (strcase (strcat (car it) " " (caddr it))))
                   (not (assoc (car it) res)))
            (setq res (cons it res)))))
      (reverse res))))

(defun memo:lz-desc (/ it)
  (setq it (nth memo:*lz-cmd* memo:*lz-vista*))
  (set_tile "desc" (if it (caddr it) "")))

(defun memo:lz-llenar ()
  (setq memo:*lz-vista* (memo:lz-lista))
  (start_list "cmds")
  (foreach it memo:*lz-vista* (add_list (car it)))
  (end_list)
  (if (>= memo:*lz-cmd* (length memo:*lz-vista*)) (setq memo:*lz-cmd* 0))
  (if memo:*lz-vista* (set_tile "cmds" (itoa memo:*lz-cmd*)))
  (memo:lz-desc))

(defun c:MEMOPRO (/ dcl r it)
  (setq dcl (memo:dcl-abrir
              (list "memopro : dialog {"
                    (strcat "  label = \"GeoMar " memo:version " - Todos los comandos\";")
                    "  : row {"
                    "    : list_box { key = \"grupos\"; label = \"Grupo\"; width = 24; height = 20; }"
                    "    : column {"
                    "      : edit_box { key = \"buscar\"; label = \"Buscar (Enter):\"; edit_width = 30; }"
                    "      : list_box { key = \"cmds\"; label = \"Comando (doble clic = ejecutar)\"; width = 58; height = 18; }"
                    "    }"
                    "  }"
                    "  : text { key = \"desc\"; width = 84; }"
                    "  : row { alignment = centered; fixed_width = true;"
                    "    : button { key = \"accept\"; label = \"Ejecutar\"; width = 12; is_default = true; }"
                    "    : button { key = \"cancel\"; label = \"Cancelar\"; width = 12; is_cancel = true; }"
                    "  }"
                    "}")))
  (cond
    ((not dcl) (princ "\nNo se pudo crear el cuadro de GeoMar (carpeta temporal)."))
    ((not (new_dialog "memopro" (car dcl)))
     (memo:dcl-cerrar dcl)
     (princ "\nNo se pudo abrir el cuadro de GeoMar."))
    (T
     (start_list "grupos")
     (foreach sec memo:*menu-def* (add_list (car sec)))
     (end_list)
     (if (>= memo:*lz-grupo* (length memo:*menu-def*)) (setq memo:*lz-grupo* 0))
     (set_tile "grupos" (itoa memo:*lz-grupo*))
     (set_tile "buscar" memo:*lz-buscar*)
     (memo:lz-llenar)
     (action_tile "grupos" "(setq memo:*lz-grupo* (atoi $value) memo:*lz-cmd* 0 memo:*lz-buscar* \"\") (set_tile \"buscar\" \"\") (memo:lz-llenar)")
     (action_tile "buscar" "(setq memo:*lz-buscar* $value memo:*lz-cmd* 0) (memo:lz-llenar)")
     (action_tile "cmds" "(setq memo:*lz-cmd* (atoi $value)) (memo:lz-desc) (if (= $reason 4) (done_dialog 1))")
     (action_tile "accept" "(done_dialog 1)")
     (setq r (start_dialog))
     (memo:dcl-cerrar dcl)
     (if (and (= r 1) (setq it (nth memo:*lz-cmd* memo:*lz-vista*)))
       (progn
         (princ (strcat "\nGeoMar: " (cadr it)))
         (memo:llamar (cadr it))))))
  (princ))

;;; Compila todos los LISP a FAS (carga más rápida, código protegido).
(defun c:MEMO_COMPILAR (/ base ok mal res f lista)
  (if (or memo:*zw* (not vlisp-compile))
    (princ (strcat "\n" (if memo:*zw* "ZWCAD" "Esta versión de AutoCAD")
                   " no tiene vlisp-compile: se siguen usando los .lsp (funcionan igual)."))
    (progn
      (setq base (vl-string-right-trim "/" (vl-filename-directory (vl-string-right-trim "/" memo:dir-fas))))
      (vl-mkdir base)
      (vl-mkdir (strcat base "/FAS"))
      (setq ok 0 lista (cons "@LIB@" (mapcar 'car memo:*mapa*)))
      (foreach rel lista
        (princ (strcat "\nCompilando " rel "..."))
        (setq res (vl-catch-all-apply 'vlisp-compile
                    (list 'st (strcat memo:raiz "/LISP/" rel ".lsp")
                              (strcat memo:dir-fas (vl-filename-base rel) ".fas"))))
        (if (and res (not (vl-catch-all-error-p res)))
          (setq ok (1+ ok))
          (setq mal (cons rel mal))))
      (if (and (> ok 0) (setq f (open (strcat memo:dir-fas "version.txt") "w")))
        (progn (write-line memo:version f) (close f)))
      (textscr)
      (princ (strcat "\n\nCompilados: " (itoa ok) " de " (itoa (length lista)) " en " memo:dir-fas))
      (foreach m (reverse mal) (princ (strcat "\n  No se compiló (se usará el .lsp): " m)))
      (princ "\nLos FAS se usan desde el próximo dibujo que abras.")
      (princ "\nPara volver a los .lsp, borre la carpeta FAS. Al actualizar el sistema se ignoran solos.")))
  (princ))

(princ)
"""


INSTALADOR = r""";;; =====================================================================
;;;  GeoMar_Instalar.lsp  -  GeoMar @VERSION@
;;;  Instala, revisa y repara GeoMar desde dentro del programa:
;;;   - ZWCAD 2018 o posterior: instalación (una sola vez);
;;;   - AutoCAD 2018 o posterior: si el menú o los comandos no cargan.
;;;  Uso:
;;;   1. Ejecute INSTALAR.bat.
;;;   2. Escriba APPLOAD y cargue este archivo (está en %APPDATA%\GeoMar
;;;      y en el bundle), o arrástrelo a la ventana del dibujo.
;;;  Muestra qué hay instalado y qué está cargado, agrega la carpeta a las
;;;  rutas de soporte (y, en AutoCAD, a las de confianza, para que no pida
;;;  permiso al cargar), carga los comandos y el menú.
;;;  Se puede repetir sin problema (por ejemplo, después de actualizar).
;;; =====================================================================
(vl-load-com)

(defun memoi:zwcad-p (/ app nombre)
  (setq app (vl-catch-all-apply 'vlax-get-acad-object nil)
        nombre (if (vl-catch-all-error-p app) nil (vl-catch-all-apply 'vla-get-FullName (list app))))
  (wcmatch (strcase (strcat (vl-princ-to-string (getvar "PRODUCT")) " "
                            (vl-princ-to-string (getvar "PROGRAM")) " "
                            (if (= (type nombre) 'STR) nombre "")))
           "*ZWCAD*,*ZWSOFT*"))

;; Versión de una copia (MEMO_VERSION.txt)
(defun memoi:version (d / f v)
  (if (and (setq f (findfile (strcat d "\\MEMO_VERSION.txt"))) (setq f (open f "r")))
    (progn (setq v (read-line f)) (close f)))
  (if v v "?"))

;; Copias que deja INSTALAR.bat, de la preferida a la última.
;;  AutoCAD: el bundle en Program Files (ubicación de confianza), en
;;  ProgramData y en el perfil del usuario; después %APPDATA%\GeoMar.
;;  ZWCAD: %APPDATA%\GeoMar.
(defun memoi:copias (zw / res)
  (foreach d (append
               (if (not zw)
                 (mapcar '(lambda (e)
                            (if (getenv e)
                              (strcat (getenv e) "\\Autodesk\\ApplicationPlugins\\GeoMar.bundle\\Contents")))
                         '("ProgramFiles" "ProgramData" "APPDATA")))
               (list (if (getenv "APPDATA") (strcat (getenv "APPDATA") "\\GeoMar"))))
    (if (and d (findfile (strcat d "\\MEMO_Cargador.lsp")))
      (setq res (cons d res))))
  (reverse res))

;; Si no hay copias de INSTALAR.bat: la que esté en las rutas de soporte o
;; la que indique el usuario
(defun memoi:otra-carpeta (/ f)
  (cond
    ((setq f (findfile "MEMO_Cargador.lsp"))
     (vl-filename-directory f))
    ((setq f (getfiled "GeoMar: indique dónde está MEMO_Cargador.lsp" "" "lsp" 0))
     (if (= (strcase (vl-filename-base f)) "MEMO_CARGADOR") (vl-filename-directory f)))))

;; Agrega carpetas al final de las rutas de soporte (sin repetirlas)
(defun memoi:rutas (dirs / r)
  (setq r (vl-catch-all-apply
    '(lambda (/ files sp nuevo)
       (setq files (vla-get-Files (vla-get-Preferences (vlax-get-acad-object)))
             sp (vla-get-SupportPath files)
             nuevo sp)
       (foreach d dirs
         (if (not (vl-string-search (strcat ";" (strcase d) ";") (strcat ";" (strcase nuevo) ";")))
           (setq nuevo (strcat nuevo (if (= nuevo "") "" ";") d))))
       (if (/= nuevo sp) (vla-put-SupportPath files nuevo))
       T)
    nil))
  (not (vl-catch-all-error-p r)))

;; AutoCAD: carpeta de confianza (sin avisos de seguridad al cargar)
(defun memoi:confianza (d / tp)
  (setq tp (getvar "TRUSTEDPATHS"))
  (if (and (= (type tp) 'STR)
           (not (vl-string-search (strcase (strcat d "\\...")) (strcase tp))))
    (vl-catch-all-apply 'setvar (list "TRUSTEDPATHS" (strcat tp (if (= tp "") "" ";") d "\\...")))))

;; Diagnóstico: qué hay instalado y qué está cargado
(defun memoi:diagnostico (zw copias / g f v)
  (princ (strcat "\nPrograma: " (if zw "ZWCAD" "AutoCAD") " (versión interna "
                 (vl-princ-to-string (getvar "ACADVER")) ")"))
  (if (not zw)
    (progn
      (setq v (getvar "SECURELOAD"))
      (princ (strcat "\nSECURELOAD = " (vl-princ-to-string v)
                     (if (eq v 2) "  (sólo carga LISP de carpetas de confianza)" "")))
      (setq v (getvar "APPAUTOLOAD"))
      (princ (strcat "\nAPPAUTOLOAD = " (vl-princ-to-string v)
                     (if (and (numberp v) (= 0 (logand v 2)))
                       "  (AutoCAD no carga los bundles al iniciar: escriba APPAUTOLOAD y ponga 14)"
                       "")))))
  (princ "\nCopias de GeoMar:")
  (if copias
    (foreach d copias (princ (strcat "\n   " (memoi:version d) "  " d)))
    (princ "\n   ninguna en las carpetas de INSTALAR.bat"))
  (setq g (if zw "GeoMar_ZW" "GeoMar")
        f (vl-catch-all-apply
            '(lambda () (vla-get-MenuFileName (vla-Item (vla-get-MenuGroups (vlax-get-acad-object)) g)))
            nil))
  (princ (strcat "\nMenú " g ": " (if (= (type f) 'STR) (strcat "cargado desde " f) "NO cargado")))
  (princ (strcat "\nComandos (MEMO_Cargador): "
                 (if memo:cargado
                   (strcat "cargados, versión " (vl-princ-to-string memo:version)
                           ", carpeta " (vl-princ-to-string memo:raiz))
                   "NO cargados"))))

(defun c:GEOMAR_INSTALAR (/ zw copias d res)
  (setq zw (memoi:zwcad-p)
        copias (memoi:copias zw))
  (princ (strcat "\n=== GeoMar @VERSION@: instalación y revisión en " (if zw "ZWCAD" "AutoCAD") " ==="))
  (memoi:diagnostico zw copias)
  (setq d (if copias (car copias) (memoi:otra-carpeta)))
  (if (not d)
    (princ "\n\nNo se encontró GeoMar. Ejecute primero INSTALAR.bat.")
    (progn
      (princ (strcat "\n\nSe usa la copia de: " d))
      (if (memoi:rutas (list d (strcat d "\\Iconos") (strcat d "\\Plantillas")))
        (princ "\nRutas de soporte: listas.")
        (princ (strcat "\n*** No se pudieron agregar las rutas de soporte. Agréguelas a mano en"
                       "\n    OPCIONES > Archivos > Rutas de búsqueda de archivos de soporte:"
                       "\n    " d "\n    " d "\\Iconos\n    " d "\\Plantillas")))
      (if (not zw)
        (progn
          (foreach c (if copias copias (list d)) (memoi:confianza c))
          (princ "\nCarpetas de confianza: listas (AutoCAD ya no pide permiso para cargar GeoMar).")))
      (if (or (not memo:cargado) (/= memo:version "@VERSION@"))
        (progn
          (setq memo:cargado nil memo:*dir-cargador* d)
          (setq res (vl-catch-all-apply 'load (list (strcat d "\\MEMO_Cargador.lsp"))))
          (if (vl-catch-all-error-p res)
            (princ (strcat "\n*** Error al cargar MEMO_Cargador.lsp: " (vl-catch-all-error-message res))))))
      (if memo:cargado
        (progn
          (c:MEMO_MENU)
          (princ "\n\nListo. Escriba GEOMAR para ver todos los comandos.")
          (if zw
            (progn
              (princ "\nGeoMar se cargará solo al abrir cada dibujo (lo carga el menú).")
              (princ "\nSi al abrir otro dibujo no aparece 'GeoMar listo', agregue MEMO_Cargador.lsp")
              (princ "\nal Conjunto de inicio (APPLOAD > Conjunto de inicio > Contenido)."))
            (princ "\nAl volver a abrir AutoCAD debe aparecer 'GeoMar @VERSION@ listo en AutoCAD'.")))
        (princ "\n*** No se pudieron cargar los comandos. Presione F2 y envíe una captura de este texto. ***"))))
  (princ))

(c:GEOMAR_INSTALAR)
"""


def construir_instalador():
    texto = INSTALADOR.replace("@VERSION@", VERSION)
    if not parentesis_balanceados(texto):
        raise SystemExit("Instalador desbalanceado")
    texto = texto.replace("\r\n", "\n").replace("\n", "\r\n")
    open(os.path.join(CONT, "GeoMar_Instalar.lsp"), "wb").write(texto.encode("cp1252"))


def construir_cargador(mapa):
    definidos = {c for _d, cmds in mapa for c in cmds} | set(cat.COMANDOS_CARGADOR) | {"MEMO_CONFIG"}
    alias = ["        (memo:alias %s %s)" % (lisp_str(n), lisp_str(v)) for v, n in cat.NOMBRES_GM.items() if v in definidos]
    faltan = sorted(v for v in cat.NOMBRES_GM if v not in definidos)
    if faltan:
        raise SystemExit("nombres_gm: estos comandos no existen: %s" % faltan)
    autoloads = []
    for destino, cmds in mapa:
        if cmds:
            autoloads.append("        (memo:al %s '(%s))" % (lisp_str(destino[:-4]), " ".join(lisp_str(c) for c in cmds)))
    cfg = ["      (%s)" % " ".join(lisp_str(x) for x in e) for e in cat.CONFIG]
    ayuda = []
    for tab, _kt, paneles in cat.FICHAS:
        ayuda.append("  (princ %s)" % lisp_str("\n\n### " + tab.upper()))
        for panel, items, mas in paneles:
            ayuda.append("  (princ %s)" % lisp_str("\n  -- " + panel))
            for c in cmds_de(items) + mas:
                desc = cat.COMANDOS[c][1]
                ayuda.append("  (princ %s)" % lisp_str("\n   %-8s %s" % (cat.gm(c), desc)))
    ren = ["  (princ %s)" % lisp_str("\n   %-5s -> %-22s (tu alias %s)" % (v, n, a))
           for v, (n, a) in cat.RENOMBRADOS.items()]
    menudef = []
    for _t, panel, items, mas in grupos():
        menudef.append("  (%s %s)" % (lisp_str(panel), " ".join(
            "(%s %s %s)" % (lisp_str(con_comando(cat.COMANDOS[c][0], c)), lisp_str(cat.gm(c)), lisp_str(cat.COMANDOS[c][1]))
            for c in cmds_de(items) + mas)))
    texto = (CARGADOR.replace("@VERSION@", VERSION).replace("@MENUDEF@", "\n".join(menudef)).replace("@NARCH@", str(len(mapa)))
             .replace("@CFG@", "\n".join(cfg)).replace("@AUTOLOADS@", "\n".join(autoloads)).replace("@ALIAS@", "\n".join(alias))
             .replace("@AYUDA@", "\n".join(ayuda)).replace("@RENOMBRES@", "\n".join(ren))
             .replace("@LIB@", cat.BIBLIOTECA[1][:-4]).replace("@MENU@", MENU)
             .replace("@FICHAS@", nombres_fichas())
             .replace("@LAS_FICHAS@", ("la ficha " if len(cat.FICHAS) == 1 else "las fichas ") + nombres_fichas())
             .replace("@APARECE@", "aparece" if len(cat.FICHAS) == 1 else "aparecen")
             .replace("@ESTA@", "está" if len(cat.FICHAS) == 1 else "están")
             .replace("@BARRASZW@", ", ".join(g for g, _c in barras_zwcad()))
             .replace("@GRUPOZW@", GRUPO_ZW).replace("@MENUZW@", MENU_ZW))
    if not parentesis_balanceados(texto):
        raise SystemExit("Cargador desbalanceado")
    texto = texto.replace("\r\n", "\n").replace("\n", "\r\n")
    open(os.path.join(CONT, "MEMO_Cargador.lsp"), "wb").write(texto.encode("cp1252"))
    open(os.path.join(CONT, "MEMO_VERSION.txt"), "w").write(VERSION + "\n")

    open(os.path.join(CONT, MENU + ".mnl"), "wb").write(texto_mnl(MENU, "cuix", "AutoCAD", MENU).encode("ascii"))


MNL = r""";;; @ARCHIVO@.mnl - @PROGRAMA@ lo carga junto con @ARCHIVO@.@EXT@ (en cada dibujo).
;;; Carga el MEMO_Cargador.lsp que esta junto al archivo del menu
;;; (MenuFileName del grupo @GRUPO@): es el de la misma version, aunque esa
;;; carpeta no este en las rutas de soporte y aunque en ellas haya una copia
;;; vieja. Si ahi no esta, usa el de las rutas de soporte (findfile).
(vl-load-com)
(if (not memo:cargado)
  (progn
    (setq memo:*mnl-f*
      (vl-catch-all-apply
        '(lambda ()
           (vla-get-MenuFileName (vla-Item (vla-get-MenuGroups (vlax-get-acad-object)) "@GRUPO@")))
        nil))
    (setq memo:*mnl-f*
      (if (= (type memo:*mnl-f*) 'STR)
        (findfile (strcat (vl-filename-directory memo:*mnl-f*) "/MEMO_Cargador.lsp"))))
    (if (not memo:*mnl-f*) (setq memo:*mnl-f* (findfile "MEMO_Cargador.lsp")))
    (if memo:*mnl-f*
      (progn
        (setq memo:*dir-cargador* (vl-filename-directory memo:*mnl-f*))
        (setq memo:*mnl-f* (vl-catch-all-apply 'load (list memo:*mnl-f*)))
        (if (vl-catch-all-error-p memo:*mnl-f*)
          (princ (strcat "\nGeoMar: error al cargar MEMO_Cargador.lsp: "
                         (vl-catch-all-error-message memo:*mnl-f*)))))
      (princ "\nGeoMar: no se encuentra MEMO_Cargador.lsp junto al menu @GRUPO@."))
    (setq memo:*mnl-f* nil)))
(princ)
"""


def texto_mnl(archivo, ext, programa, grupo):
    t = (MNL.replace("@ARCHIVO@", archivo).replace("@EXT@", ext)
         .replace("@PROGRAMA@", programa).replace("@GRUPO@", grupo))
    if not parentesis_balanceados(t):
        raise SystemExit("MNL desbalanceado")
    errores = [(l, m) for l, nivel, m in compat.revisar(t) if nivel == "ERROR"]
    if errores:
        raise SystemExit("%s.mnl:\n" % archivo + "\n".join("  L%d: %s" % e for e in errores))
    return t.replace("\r\n", "\n").replace("\n", "\r\n")


# ---------------------------------------------------------------------------
# 2b. Menú clásico para ZWCAD (MNU + MNL)
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# Menú: grupos del catálogo (cinta, menú desplegable y barras de ZWCAD)
# ---------------------------------------------------------------------------
def cmds_de(items):
    """Comandos de los elementos de un panel (botones y columnas), en orden."""
    return [c for it in items for c in (it if isinstance(it, list) else [it])]


def grupos():
    """(ficha, grupo, visibles, mas) de cada panel de la cinta, en orden."""
    return [(tab, panel, items, mas) for tab, _k, paneles in cat.FICHAS for panel, items, mas in paneles]


def nombres_fichas():
    """Nombres de las fichas para los mensajes: 'A', 'A y B' o 'A, B y C'."""
    n = [f[0] for f in cat.FICHAS]
    return n[0] if len(n) == 1 else ", ".join(n[:-1]) + " y " + n[-1]


def barras_zwcad():
    """(grupo, comandos) de las barras de herramientas de ZWCAD: una por
    grupo, con los botones que el panel muestra en la cinta. Los de MEMO ya
    están en la barra GeoMar."""
    return [(panel, cmds_de(items)) for _t, panel, items, _m in grupos() if panel != "GeoMar"]


def arbol_menu():
    """Menú desplegable como el menú Memo original: lista de submenús
    (nombre, clave, elementos); cada elemento es un comando o un submenú.
    Los grupos de SUBMENUS van al final de su grupo padre y los comandos
    nuevos de cada grupo en su submenú "Más comandos"."""
    paneles = [(panel, cmds_de(items), mas) for _t, panel, items, mas in grupos()]

    def nodo(panel, clave, cmds, mas):
        hijos = list(cmds)
        hijos += [nodo(h, clave + "/" + h, c, m) for h, c, m in paneles if cat.SUBMENUS.get(h) == panel]
        if mas:
            hijos.append(("Más comandos", clave + "/+", list(mas)))
        return (panel, clave, hijos)
    return [nodo(p, p, c, m) for p, c, m in paneles if p not in cat.SUBMENUS]


def cmds_del_arbol(nodos):
    """Comandos de un árbol de menús, en orden y sin repetir."""
    vistos = []
    for _n, _k, hijos in nodos:
        for h in hijos:
            for c in ([h] if isinstance(h, str) else cmds_del_arbol([h])):
                if c not in vistos:
                    vistos.append(c)
    return vistos


def revisar_fichas():
    """Detiene el generador si FICHAS o SUBMENUS están mal escritos."""
    nombres = [g[1] for g in grupos()]
    if len(set(nombres)) != len(nombres):
        raise SystemExit("FICHAS: hay dos grupos con el mismo nombre")
    for hijo, padre in cat.SUBMENUS.items():
        if hijo not in nombres or padre not in nombres or padre in cat.SUBMENUS:
            raise SystemExit("SUBMENUS: %s -> %s no es un grupo de FICHAS de primer nivel" % (hijo, padre))
    for _t, panel, items, mas in grupos():
        if not items:
            raise SystemExit("FICHAS: el grupo %s no tiene botones a la vista" % panel)
        for it in items:
            if isinstance(it, list) and not 1 <= len(it) <= 3:
                raise SystemExit("FICHAS: %s tiene una columna con %d botones (1 a 3)" % (panel, len(it)))
        for c in mas:
            if not isinstance(c, str):
                raise SystemExit("FICHAS: en 'mas' de %s van sólo comandos, sin columnas" % panel)


def con_comando(et, c):
    """'Etiqueta (GMxx)' para menús, con el nombre GeoMar del comando (sin
    repetir el comando de antes si la etiqueta lo trae, como 'Áreas (MAREA)')."""
    if et.rstrip().endswith("(%s)" % c):
        et = et.rstrip()[:-len(c) - 2].rstrip()
    return "%s (%s)" % (et, cat.gm(c))


def _mnu_texto(t):
    """Etiqueta segura dentro de [ ] en un MNU."""
    return t.replace("[", "(").replace("]", ")").replace("&", "y").replace('"', "'")


def _mnu_id(prefijo, cmd):
    return "%s_%s" % (prefijo, re.sub(r"[^A-Za-z0-9]", "_", cmd))


def construir_mnu_zwcad(dueño):
    """GeoMar_ZWCAD.mnu: el menú desplegable GeoMar (el mismo que el de
    AutoCAD, como el menú Memo original), la barra GeoMar visible y una
    barra oculta por grupo. ZWCAD carga GeoMar_ZWCAD.mnl junto con el menú."""
    validos = set(dueño) | set(cat.COMANDOS_CARGADOR)
    t = ["//  %s.mnu - GeoMar %s para ZWCAD (menú clásico)" % (MENU_ZW, VERSION),
         "//  Archivo generado por construir_bundle.py: no editar a mano.",
         "//  Se carga con MEMO_MENU (o con GeoMar_Instalar.lsp).",
         "***MENUGROUP=%s" % GRUPO_ZW, "", "***POP1", "**MEMOPRO_POP",
         "ID_ZW_MEMOPRO [Geo&Mar]",
         "ID_ZP_MEMOPRO [Todos los comandos... (GEOMAR)]^C^CGEOMAR;",
         "              [--]"]
    ayudas, usados = [("ID_ZP_MEMOPRO", cat.COMANDOS["MEMOPRO"][1])], {"ID_ZP_MEMOPRO"}
    lineas = []  # [identificador, prefijo, etiqueta, macro]

    def submenu(nombre, hijos):
        # "->" abre el submenú; su último elemento lleva "<-" (uno por cada
        # submenú que cierra)
        lineas.append(["ID_ZW_M%d" % len(lineas), "->", nombre, ""])
        for h in hijos:
            if not isinstance(h, str):
                submenu(h[0], h[2])
            elif h in validos:
                ident = base = _mnu_id("ID_ZP", h)
                n = 2
                while ident in usados:  # mismo comando en dos grupos (AH, CCN)
                    ident = "%s_%d" % (base, n)
                    n += 1
                usados.add(ident)
                lineas.append([ident, "", con_comando(cat.COMANDOS[h][0], h), "^C^C%s;" % cat.gm(h)])
                ayudas.append((ident, cat.COMANDOS[h][1]))
        lineas[-1][1] += "<-"

    for nombre, _clave, hijos in arbol_menu():
        submenu(nombre, hijos)
    for ident, prefijo, etiqueta, macro in lineas:
        t.append("%s [%s%s]%s" % (ident, prefijo, _mnu_texto(etiqueta), macro))
    t += ["", "***TOOLBARS"]

    def barra(nombre, ident, visible, y, cmds):
        t.append("**%s" % ident)
        t.append('%s [_Toolbar("%s", _Floating, %s, 200, %d, 1)]' % (ident, _mnu_texto(nombre), visible, y))
        for c in cmds:
            if c == "--":
                t.append("            [--]")
                continue
            ib = _mnu_id(ident.replace("TB_", "TBB_"), c)
            t.append('%s [_Button("%s", "%s", "%s")]^C^C%s;' % (
                ib, _mnu_texto(con_comando(cat.COMANDOS[c][0], c)), nombre_icono(c, 16), nombre_icono(c, 32), cat.gm(c)))
            ayudas.append((ib, cat.COMANDOS[c][1]))

    barra("GeoMar", "TB_MEMOPRO", "_Show", 120, ["MEMOPRO", "MEMO_AYUDA", "MEMO_CONFIG", "MEMO_INFO"])
    for i, (grupo, cmds) in enumerate(barras_zwcad()):
        barra("GeoMar " + grupo, "TB_MEMOPRO_%d" % i, "_Hide", 160 + 30 * i, [c for c in cmds if c in validos])
    t += ["", "***HELPSTRINGS"]
    for ident, desc in ayudas:
        t.append("%s [%s]" % (ident, _mnu_texto(desc)))
    texto = "\r\n".join(t) + "\r\n"
    open(os.path.join(CONT, MENU_ZW + ".mnu"), "wb").write(texto.encode("cp1252"))
    open(os.path.join(CONT, MENU_ZW + ".mnl"), "wb").write(texto_mnl(MENU_ZW, "mnu", "ZWCAD", GRUPO_ZW).encode("ascii"))


# ---------------------------------------------------------------------------
# 3. CUIX
# ---------------------------------------------------------------------------
AVISO = """<?xml version="1.0" encoding="utf-8"?>
<!--
Archivo generado por construir_bundle.py (GeoMar %s).
Para cambiar el menu edite autocad/herramientas/catalogo.py y vuelva a generar.
-->
""" % VERSION
NS = 'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xmlns:xsd="http://www.w3.org/2001/XMLSchema"'
REV = '<ModifiedRev MajorVersion="24" MinorVersion="3" UserVersion="1" />'


_UIDS = {}


def uid(prefijo, clave):
    """UID con el formato que usa AutoCAD (PREFIJO_900_XXXXX), estable y único."""
    k = (prefijo, clave)
    if k in _UIDS:
        return _UIDS[k]
    sal = 0
    while True:
        h = hashlib.md5(("%s|%s|%d" % (prefijo, clave, sal)).encode("utf-8")).hexdigest()[:5].upper()
        v = "%s_900_%s" % (prefijo, h)
        if v not in _UIDS.values():
            _UIDS[k] = v
            return v
        sal += 1


def nombre_icono(cmd, tam):
    limpio = re.sub(r"[^A-Za-z0-9]", "_", cmd)
    return "MEMO_%s_%d.bmp" % (limpio, tam)


def raiz_vacia(nombre):
    return AVISO + "<%s %s />\n" % (nombre, NS)


# La ficha GeoMar conserva el UID de la ficha "GeoMar Estimaciones" de la
# 3.2.3: en un espacio de trabajo donde ya estaba, sigue apareciendo.
UID_FICHA = {"GeoMar": "MemoPRO Estimaciones"}


def construir_cuix(dueño):
    revisar_fichas()
    usados = []
    for _t, _p, items, mas in grupos():
        for c in cmds_de(items) + mas:
            if c not in usados:
                usados.append(c)
    disponibles = set(dueño) | set(cat.COMANDOS_CARGADOR)
    for c in usados:
        if c not in disponibles:
            raise SystemExit("El menú usa %s pero ningún archivo lo define" % c)
        if c not in cat.COMANDOS:
            raise SystemExit("Falta describir %s en COMANDOS" % c)
    # Todos los comandos (para el menú desplegable), aunque no estén en Ribbon
    todos = list(usados) + sorted(c for c in disponibles if c not in usados and c not in cat.OCULTOS)
    for c in todos:
        if c not in cat.COMANDOS:
            raise SystemExit("Falta describir %s en COMANDOS" % c)

    # --- MenuGroup (macros) ---
    mg = [AVISO, '<MenuGroup %s Name="%s" DisplayName="GeoMar">' % (NS, MENU), '  <MacroGroup Name="MEMO">']
    for c in todos:
        et, desc, _g, _cat = cat.COMANDOS[c]
        mg.append('    <MenuMacro UID="%s">' % uid("MMU", c))
        mg.append('      <Macro type="Any">')
        mg.append('        <Revision MajorVersion="16" MinorVersion="2" UserVersion="1" />')
        mg.append("        " + REV)
        mg.append('        <Name xlate="true" UID="%s">%s</Name>' % (uid("XLS", "n" + c), escape(con_comando(et, c))))
        mg.append("        <Command>^C^C%s</Command>" % escape(cat.gm(c)))
        mg.append('        <HelpString xlate="true" UID="%s">%s</HelpString>' % (uid("XLS", "h" + c), escape(desc)))
        mg.append('        <SmallImage Name=%s />' % quoteattr(nombre_icono(c, 16)))
        mg.append('        <LargeImage Name=%s />' % quoteattr(nombre_icono(c, 32)))
        mg.append("      </Macro>")
        mg.append("    </MenuMacro>")
    mg.append("  </MacroGroup>")
    mg.append("</MenuGroup>")

    # --- Ribbon (mismo formato que un RibbonRoot.cui guardado por AutoCAD) ---
    rb = [AVISO, "<RibbonRoot>", "  <RibbonPanelSourceCollection %s>" % NS]
    tabs = ["  <RibbonTabSourceCollection>"]

    def boton(c, estilo, ind, clave):
        et = cat.COMANDOS[c][0]
        return ['%s<RibbonCommandButton UID="%s" Id="AcRibbonCommandButton" Text=%s ButtonStyle="%s" MenuMacroID="%s" KeyTip="">'
                % (ind, uid("RBNU", "b%s|%s%s" % (clave, c, estilo)), quoteattr(et), estilo, uid("MMU", c)),
                '%s  <TooltipTitle xlate="true" UID="%s">%s</TooltipTitle>' % (ind, uid("XLS", "tt%s|%s%s" % (clave, c, estilo)), escape(et)),
                "%s  %s" % (ind, REV),
                "%s</RibbonCommandButton>" % ind]

    def fila(clave, items):
        """Una fila del panel: botones grandes y columnas de botones pequeños."""
        out = ['      <RibbonRow UID="%s">' % uid("RBNU", "row" + clave), "        " + REV]
        for k, it in enumerate(items):
            if isinstance(it, list):
                rp = uid("RBNU", "rp%s%d" % (clave, k))
                out.append('        <RibbonRowPanel UID="%s" ResizeStyle="None" ResizePriority="100" TopJustify="True">' % rp)
                out.append("          " + REV)
                for j, c in enumerate(it):
                    out.append('          <RibbonRow UID="%s">' % uid("RBNU", "rr%s%d" % (rp, j)))
                    out.append("            " + REV)
                    out += boton(c, "SmallWithText", "            ", clave)
                    out.append("          </RibbonRow>")
                out.append("        </RibbonRowPanel>")
            else:
                out += boton(it, "LargeWithText", "        ", clave)
        out.append("      </RibbonRow>")
        return out

    for tab, keytip, paneles in cat.FICHAS:
        tid = uid("RBNU", "tab" + UID_FICHA.get(tab, tab))
        # WorkspaceBehavior="AddTabOnly": al cargar el CUIX como parcial (bundle o
        # CUILOAD), AutoCAD agrega la ficha a los espacios de trabajo. Sin ese
        # atributo la ficha queda cargada pero no se ve (así lo guarda el editor
        # CUI de AutoCAD 2025 en una ficha de un CUIX parcial).
        tabs.append('    <RibbonTabSource Text=%s UID="%s" WorkspaceBehavior="AddTabOnly">' % (quoteattr(tab), tid))
        tabs.append("      " + REV)
        tabs.append('      <Name xlate="true" UID="%s">%s</Name>' % (uid("XLS", "tab" + tab), escape(tab)))
        for panel, items, mas in paneles:
            pid = uid("RBNU", "pan" + tab + panel)
            rb.append('    <RibbonPanelSource UID="%s" Text=%s HiddenInEditor="false">' % (pid, quoteattr(panel)))
            rb.append("      " + REV)
            rb.append('      <Name xlate="true" UID="%s">%s</Name>' % (uid("XLS", "pan" + tab + panel), escape(panel)))
            rb += fila(tab + panel, items)
            # lo que sigue al RibbonPanelBreak (los comandos nuevos) se ve al
            # desplegar el panel con la flecha de abajo
            rb.append('      <RibbonPanelBreak UID="%s" Id="AcRibbonPanelBreak">' % uid("RBNU", "brk" + tab + panel))
            rb.append("        " + REV)
            rb.append("      </RibbonPanelBreak>")
            if mas:
                rb += fila(tab + panel + "+", [mas[i:i + 3] for i in range(0, len(mas), 3)])
            rb.append("    </RibbonPanelSource>")
            tabs.append('      <RibbonPanelSourceReference UID="%s" PanelId="%s" ResizeStyle="Default">' % (uid("RBNU", "ref" + tab + panel), pid))
            tabs.append("        " + REV)
            tabs.append("      </RibbonPanelSourceReference>")
        tabs.append("    </RibbonTabSource>")
    rb.append("  </RibbonPanelSourceCollection>")
    tabs.append("  </RibbonTabSourceCollection>")
    rb += tabs
    rb.append("</RibbonRoot>")

    # --- Menú desplegable clásico (MENUBAR=1), como el menú Memo original ---
    arbol = arbol_menu()
    extra = [c for c in todos if c not in cmds_del_arbol(arbol) and c not in cat.REPETIDOS]
    if extra:
        arbol.append(("Otros comandos", "Otros comandos", extra))

    def ref_submenu(clave):
        return ['    <PopMenuRef pUID="%s" UID="%s">' % (uid("PMU", clave), uid("PMRU", clave)),
                "      " + REV,
                "    </PopMenuRef>"]

    def submenu(nombre, clave, hijos):
        """El PopMenu del submenú y, después, los de sus submenús (todos los
        PopMenu van al mismo nivel, como los guarda AutoCAD)."""
        out = ['  <PopMenu hasDiesel="false" UID="%s">' % uid("PMU", clave),
               "    " + REV,
               '    <Name xlate="true" UID="%s">%s</Name>' % (uid("XLS", "pm" + clave), escape(nombre))]
        despues = []
        for h in hijos:
            if not isinstance(h, str):
                out += ref_submenu(h[1])
                despues += submenu(*h)
                continue
            out.append('    <PopMenuItem IsSeparator="false" hasDiesel="false" UID="%s">' % uid("PMIU", clave + "|" + h))
            out.append("      " + REV)
            out.append('      <NameRef UID="%s" xlate="true">%s</NameRef>' % (uid("XLS", "pmi" + clave + "|" + h), escape(con_comando(cat.COMANDOS[h][0], h))))
            out.append("      <MenuItem>")
            out.append('        <MacroRef MenuMacroID="%s" />' % uid("MMU", h))
            out.append("      </MenuItem>")
            out.append("    </PopMenuItem>")
        out.append("  </PopMenu>")
        return out + despues

    pm = [AVISO, "<PopMenuRoot %s>" % NS]
    pm.append('  <PopMenu hasDiesel="false" UID="%s">' % uid("PMU", "raiz"))
    pm.append("    " + REV)
    pm.append("    <Alias>POP901</Alias>")
    # mismo nombre que el grupo: memo:menu-autocad lo busca así
    pm.append('    <Name xlate="true" UID="%s">%s</Name>' % (uid("XLS", "raiz"), MENU))
    for _n, clave, _h in arbol:
        pm += ref_submenu(clave)
    pm.append("  </PopMenu>")
    for n in arbol:
        pm += submenu(*n)
    pm.append("</PopMenuRoot>")

    header = AVISO + """<CustSection %s>
  <FileVersion MajorVersion="0" MinorVersion="6" IncrementalVersion="1" UserVersion="1" />
  <Header>
    <CommonConfiguration>
      <CommonItems>
        %s
      </CommonItems>
    </CommonConfiguration>
  </Header>
</CustSection>
""" % (NS, REV)

    partes = [
        ("Header.cui", header),
        ("WorkspaceRoot.cui", AVISO + "<WorkspaceRoot %s>\n  <WorkspaceConfigRoot />\n</WorkspaceRoot>\n" % NS),
        ("MenuGroup.cui", "\n".join(mg) + "\n"),
        ("AcceleratorRoot.cui", raiz_vacia("AcceleratorRoot")),
        ("OverrideRoot.cui", raiz_vacia("OverrideRoot")),
        ("MouseButtonRoot.cui", raiz_vacia("MouseButtonRoot")),
        ("PopMenuRoot.cui", "\n".join(pm) + "\n"),
        ("ToolbarRoot.cui", raiz_vacia("ToolbarRoot")),
        ("DoubleClickRoot.cui", raiz_vacia("DoubleClickRoot")),
        ("QuickPropertiesRoot.cui", raiz_vacia("QuickPropertiesRoot")),
        ("RolloverTooltipRoot.cui", raiz_vacia("RolloverTooltipRoot")),
        ("RibbonRoot.cui", "\n".join(rb) + "\n"),
        ("QuickAccessToolbarRoot.cui", raiz_vacia("QuickAccessToolbarRoot")),
        ("ToolPanelRoot.cui", raiz_vacia("ToolPanelRoot")),
        ("PanelSetRoot.cui", raiz_vacia("PanelSetRoot")),
        ("ScreenMenuRoot.cui", raiz_vacia("ScreenMenuRoot")),
        ("ImageMenuRoot.cui", raiz_vacia("ImageMenuRoot")),
        ("TabletMenuRoot.cui", raiz_vacia("TabletMenuRoot")),
        ("DigitizerButtonRoot.cui", raiz_vacia("DigitizerButtonRoot")),
        ("LSPFiles.cui", AVISO + "<LSPFiles %s />\n" % NS),
    ]
    # Validar XML
    import xml.dom.minidom
    for n, x in partes:
        xml.dom.minidom.parseString(x.encode("utf-8"))

    bom = "\ufeff"
    ctypes = (bom + '<?xml version="1.0" encoding="utf-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
              '<Default Extension="cui" ContentType="text/xml" /><Default Extension="xml" ContentType="text/xml" />'
              '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml" />'
              '<Default Extension="bmp" ContentType="image/bmp" /></Types>')
    imagenes = [nombre_icono(c, t) for c in todos for t in (16, 32)]
    rels = bom + '<?xml version="1.0" encoding="utf-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    for n, _x in partes:
        rels += '<Relationship Type="CUI" Target="/%s" Id="R%s" />' % (n, hashlib.md5(n.encode()).hexdigest()[:16])
    for n in imagenes:
        rels += '<Relationship Type="Image" Target="/%s" Id="R%s" />' % (n, hashlib.md5(n.encode()).hexdigest()[:16])
    rels += "</Relationships>"
    info = ['<?xml version="1.0" encoding="utf-8"?>', "<MenuPackageParts>"]
    for n, _x in partes:
        info.append('  <PartData PartData_Name="/%s" PartData_Modified="2026-11-11T12:00:00.0000000-06:00" />' % n)
    info.append('  <PartData PartData_Name="/VirtualMNRRoot" PartData_Modified="2026-11-11T12:00:00.0000000-06:00" />')
    info.append('  <PartData PartData_Name="/Menu_Package_Info.xml" PartData_Modified="2026-11-11T12:00:00.0000000-06:00" />')
    for n in imagenes:
        info.append('  <PartData PartData_Name="/%s" PartData_Modified="2026-11-11T12:00:00.0000000-06:00" />' % n)
    info.append("</MenuPackageParts>")

    ruta = os.path.join(CONT, MENU + ".cuix")
    with zipfile.ZipFile(ruta, "w", zipfile.ZIP_DEFLATED) as z:
        for n, x in partes:
            z.writestr(n, x.encode("utf-8"))
        z.writestr("Menu_Package_Info.xml", "\n".join(info).encode("utf-8"))
        z.writestr("_rels/.rels", rels.encode("utf-8"))
        # Iconos BMP incrustados (relación "Image", como en un CUIX real)
        for n in imagenes:
            z.write(os.path.join(CONT, "Iconos", n), n)
        z.writestr("[Content_Types].xml", ctypes.encode("utf-8"))
    return todos


# ---------------------------------------------------------------------------
# 4. PackageContents.xml
# ---------------------------------------------------------------------------
def construir_package():
    pc = """<?xml version="1.0" encoding="utf-8"?>
<!-- GeoMar %(v)s - Autoloader de AutoCAD 2018 o posterior (R22.0 en adelante).
     En ZWCAD no se usa este archivo: vea LEEME.txt (GeoMar_Instalar.lsp).
     Copie la carpeta GeoMar.bundle a:
       %%ProgramFiles%%\\Autodesk\\ApplicationPlugins   (recomendado, ubicación de confianza)
       o %%APPDATA%%\\Autodesk\\ApplicationPlugins       (sin permisos de administrador)
     y reinicie AutoCAD. No hace falta APPLOAD, CUILOAD ni Startup Suite. -->
<ApplicationPackage SchemaVersion="1.0" AutodeskProduct="AutoCAD" ProductType="Application"
    Name="GeoMar" AppVersion="%(v)s" Author="MEMO"
    Description="Rutinas LISP para estimaciones, secciones, topografía y batimetría con menú de fichas."
    AppNameSpace="memo.sistema" HelpFile="./Contents/LEEME.txt"
    ProductCode="{%(pc)s}" UpgradeCode="{%(uc)s}">
  <CompanyDetails Name="MEMO" />
  <RuntimeRequirements OS="Win64" Platform="AutoCAD*" SeriesMin="R22.0"
      SupportPath="./Contents;./Contents/Iconos;./Contents/Plantillas" />
  <Components Description="GeoMar">
    <RuntimeRequirements OS="Win64" Platform="AutoCAD*" SeriesMin="R22.0" />
    <ComponentEntry AppName="MEMO_Menu" Version="%(v)s" ModuleName="./Contents/%(m)s.cuix"
        AppDescription="Menú MEMO con fichas e iconos" LoadOnAutoCADStartup="True" />
    <ComponentEntry AppName="MEMO_Cargador" Version="%(v)s" ModuleName="./Contents/MEMO_Cargador.lsp"
        AppDescription="Cargador bajo demanda de los comandos MEMO" LoadOnAutoCADStartup="True" PerDocument="True" />
  </Components>
</ApplicationPackage>
""" % {"v": VERSION, "m": MENU,
       "pc": str(uuid.uuid5(uuid.NAMESPACE_URL, "geomar-product-" + VERSION)).upper(),
       "uc": str(uuid.uuid5(uuid.NAMESPACE_URL, "geomar-upgrade")).upper()}
    import xml.dom.minidom
    xml.dom.minidom.parseString(pc.encode("utf-8"))
    open(os.path.join(BUNDLE, "PackageContents.xml"), "wb").write(pc.encode("utf-8"))


def construir_leeme(mapa):
    t = ["GeoMar %s" % VERSION, "=" * 40, "",
         "AutoCAD 2018 o posterior y ZWCAD 2018 o posterior, en inglés o en español.", "",
         "Escriba GEOMAR para elegir cualquier comando en un cuadro con buscador (GMAY: la lista).",
         "Escriba MEMO_AYUDA para ver todos los comandos en la línea de comandos.",
         "Escriba MEMO_INFO para ver el programa, la carpeta y los archivos cargados.", "",
         "AutoCAD: INSTALAR.bat copia esta carpeta como bundle y se carga sola.",
         "  Si los comandos o el menú no cargan: APPLOAD > cargue GeoMar_Instalar.lsp",
         "  (revisa, repara y muestra un diagnóstico).",
         "ZWCAD (sólo la primera vez): APPLOAD > cargue %APPDATA%\\GeoMar\\GeoMar_Instalar.lsp",
         "  (INSTALAR.bat copia ahí esta carpeta). Agrega las rutas de soporte, carga el",
         "  menú GeoMar y las barras de herramientas; después se carga solo en cada dibujo.", "",
         "Archivos LISP incluidos y sus comandos:", ""]
    for d, cs in mapa:
        t.append("  %-45s %s" % (d, " ".join(cs)))
    open(os.path.join(CONT, "LEEME.txt"), "wb").write("\r\n".join(t).encode("utf-8-sig"))


PRUEBAS_CABECERA = """# Lista de pruebas - GeoMar @VERSION@

> Archivo generado por `herramientas/construir_bundle.py`, a partir de `catalogo.py`.
> Imprime esta lista o cópiala a Excel y marca cada prueba.

## 0. Prueba automática (2 minutos, en cada programa)

1. Abre un **dibujo nuevo** (con plantilla vacía) en AutoCAD o en ZWCAD.
2. Escribe `GMIN`: debe decir *GeoMar @VERSION@ en AutoCAD* (o *en ZWCAD*), la carpeta, *Biblioteca MEMO_Lib: cargada* y *Menú GeoMar: cargado* (en ZWCAD, *Menú GeoMar_ZW: cargado*).
3. Escribe `GMVR` y presiona Enter: al final debe decir **Todo correcto**.
   Si aparece *ERROR AL CARGAR* o *NO DEFINIDO*, copia ese texto y envíamelo.

## 1. Lo nuevo en 4.0: GeoMar (probar primero)

MemoPRO ahora se llama **GeoMar** y cada comando tiene un nombre nuevo: `GM` + dos letras (la lista completa, con el nombre de antes, está en `docs/GeoMar_Comandos.md`). Los nombres de antes siguen funcionando escritos.

| # | Qué hacer | Qué debe pasar | ¿Bien? |
|---|---|---|---|
| G1 | Cierra AutoCAD y ZWCAD. Doble clic en `INSTALAR.bat` | Borra `MemoPRO.bundle` y `%APPDATA%\\MemoPRO` (*Borrada: ...*) e instala `GeoMar.bundle` | |
| G2 | Abre AutoCAD | *GeoMar 4.0.0 listo en AutoCAD*; si seguía el menú MemoPRO, *se quitó el menú anterior MemoPRO*. En la cinta, la ficha **GeoMar** (y ya no la de MemoPRO) | |
| G3 | Pasa el cursor sobre un botón, por ejemplo *Bacheo* → *Bacheo RS* | La etiqueta termina en el nombre nuevo, por ejemplo *(GMBD)* | |
| G4 | Escribe `GMBD`, y después `RS` | Los dos hacen lo mismo | |
| G5 | `GEOMAR` | El cuadro de todos los comandos; *Ejecutar* corre el comando con su nombre GM | |
| G6 | `GMAY` | La ayuda lista los comandos con su nombre GM | |
| G7 | `GMTC` y `-GMTC` | Lo mismo que `TCOLOR` y `-TCOLOR` | |
| G7b | Ficha *GeoMar* de la cinta (y menú desplegable *GeoMar*) | Grupos por lo que hacen: Textos, Secciones y áreas, Hatch, Estimaciones, Bacheo, Vistas / Layout, Topografía, **Curvas de nivel**, **Colores**, Hidrografía, **HYPACK**, Bloques y GeoMar; sin *Nube de Puntos* ni *Batimetría*, y cada comando en un solo grupo | |
| G7c | Flecha de abajo de *Curvas de nivel*, *Hidrografía* y *Textos* | Ahí están los comandos que antes no tenían botón (`GMNQ`, `GMNS`, `GMXR`, `GMAO`, `GMFA`...) | |
| G8 | ZWCAD: `APPLOAD` → `%APPDATA%\\GeoMar\\GeoMar_Instalar.lsp` | Menú **GeoMar** y barra **GeoMar**; el menú MemoPRO_ZW ya no está | |

## 1a. Versión 3.2.20: grupo Hidrografía, PIT 6.0 e Importar XYZ sólo para importar

| # | Qué hacer | Qué debe pasar | ¿Bien? |
|---|---|---|---|
| H1 | Ficha *GeoMar* de la cinta y menú *GeoMar* | Ya no están *Nube de Puntos* ni *Batimetría*: en su lugar, **Hidrografía** con *Importar XYZ*, *Procesar Z*, *Unir XYZ*, *Exportar XYZ*, *PIT*, *PERFIL*, *Reducir sondajes*, *Tabla de colores*, *Color por Z*, *Bordes de nube*, las líneas .LNW y los bordes .BRD; *Coord. polígono* (X-Y), los lotes y los comandos viejos de XYZ en *Más comandos* | |
| H2 | `IXYZ` (o `XYZ`) | Cuadro *Importar XYZ (IXYZ)*: sólo importar; arriba quedó sólo *Etiquetas...* junto a *Buscar...* | |
| H3 | `PZ` con *Fuente: Puntos del dibujo* → *Offset* | Cambia la Z de los puntos, sin pasar por el cuadro de importar | |
| H4 | `PIT` → cuadro → *Signo: Profundidad* → selecciona textos de un plano de sondas | Un punto por cifra con Z negativa, en el lugar del texto (ninguno en 0,0); el reporte dice cuántos y la Z mínima y máxima | |
| H5 | `PIT` con un entero y su decimal escrito aparte, más chico | Una sola cifra (12.5), no dos puntos | |
| H6 | `PIT` otra vez sobre los mismos textos | *ya tenían un punto en el mismo lugar*: no duplica | |
| H7 | `PIT` con textos que no son cifra (nombres) | Quedan seleccionados al terminar | |
| H8 | `PIT` con *Exportar* | Pregunta dónde guardar el .xyz; HYPACK lo abre | |

## 1a. Lo nuevo en 3.2.19: una tabla de colores para todos (TCOLOR)

| # | Qué hacer | Qué debe pasar | ¿Bien? |
|---|---|---|---|
| T1 | Grupo *Batimetría*, flecha de abajo: *Tabla de colores*. `TCOLOR` → *Tabla* → tu `Default.hcf` → *Lista* | Dice *Default (37 bandas de -1.00 a 6.00, profundidad)*, que los comandos la usan, y lista las bandas | |
| T2 | `TCOLOR` → *Leyenda* → un punto → Enter | Leyenda con 37 cuadros de los colores de HYPACK | |
| T3 | `IXYZ` con un archivo de sondajes | *Colores* ya dice *Tabla de colores (TCOLOR)*; los puntos salen con los mismos colores que en HYPACK | |
| T4 | `COLZ` → Sondajes | Abre con *Tabla HYPACK (.HCF)* y *Profundidad*; mismos colores que T3 | |
| T5 | `CPEC` con puntos; `MALLA-PUNTOS` con color; `ECN` | Todos con los colores de la tabla; `ECN-LIMPIA` regresa los de antes | |
| T7 | `TCOLOR` → *Rango* → 0, 25, 1 → guardar como *Default 0.00 a 25.00.hcf* | Dice *27 bandas de 0.00 a 25.00*; mismos colores de Default repartidos de 0 a 25; la tabla nueva se abre igual en HYPACK y la original no cambia | |
| T6 | `TCOLOR` → *Usar* (queda No) → `CPEC` | Vuelve a preguntar la escala Topográfica/Batimétrica, como antes | |

## 1b. Lo nuevo en 3.2.18: Reducir sondajes (RSON) en Batimetría

| # | Qué hacer | Qué debe pasar | ¿Bien? |
|---|---|---|---|
| R1 | Si cargabas `RSON_ReducirSondajes.lsp` con `APPLOAD` o en el *Conjunto de inicio*, quítalo de ahí. Grupo *Batimetría*: flecha de abajo del panel | Aparece *Reducir sondajes*, después de *Bordes de nube* | |
| R2 | Sondajes de XYZ-Tools (puntos y etiquetas): `RSON` → Enter (todos) | Dice cuántos sondajes, cuántos puntos con etiqueta y que las etiquetas dicen la profundidad | |
| R3 | Enter (*Plano*, *Somero*) → *Si* | Ninguna etiqueta queda encimada; los quitados (punto y etiqueta) pasan a capas *_ELIMINADOS* apagadas; `U` lo deshace todo | |
| R4 | `RSON` → *Metodo* *Celda* → *Celda* 10 → Enter → *Si* | Queda un sondaje por celda de 10 m, el más somero | |
| R5 | ZWCAD: menú *MemoPRO* → *Batimetría* → *Más comandos* → *Reducir sondajes* | Funciona igual que en AutoCAD | |

## 1c. Lo nuevo en 3.2.17: COLZ colorea sondajes (puntos, etiquetas y bloques) con tablas de HYPACK

| # | Qué hacer | Qué debe pasar | ¿Bien? |
|---|---|---|---|
| S1 | Sondajes de XYZ-Tools (puntos con Z negativa y etiquetas en profundidad): `COLZ` → *Base* Enter (*Mismos*) → *Objetos* `Sondajes` → seleccionar todo | Abre el cuadro; abajo dice el rango de Z de puntos y etiquetas | |
| S2 | Paleta *Tabla HYPACK (.HCF)*, *Z de los objetos* = *Profundidad*, *Textos* = *Numero del texto tal cual* → *Ver intervalos* | El rango de Z queda todo en profundidad (por ejemplo de 0.50 a 12.30), sin negativos de los puntos | |
| S3 | *Colorear* | Cada punto y su etiqueta salen del mismo color, el de HYPACK para esa profundidad | |
| S4 | Bloques de sondaje con atributo de profundidad: `COLZ` → *Sondajes* | El bloque y sus atributos toman el color de su profundidad; un bloque sin número (norte, cuadro) no cambia | |
| S5 | Etiquetas escritas como cota (`-2.40`): *Textos* = *Numero del texto con signo cambiado* | Se colorean como 2.40 m de profundidad | |

## 1d. Lo nuevo en 3.2.16: líneas planeadas y bordes de HYPACK

En la parte que se despliega del grupo *Batimetría* (en el menú desplegable, *Batimetría* → *Más comandos*) están `LNWP`, `LNWT`, `RLNW`, `ILNW`, `ELNW`, `IBRD` y `EBRD`. Es el mismo `HYP_LineasBordes.lsp` v1.2 que se probó aparte.

| # | Qué hacer | Qué debe pasar | ¿Bien? |
|---|---|---|---|
| L1 | Si cargabas `HYP_LineasBordes.lsp` con `APPLOAD` o en el *Conjunto de inicio*, quítalo de ahí. Ficha *MemoPRO*, grupo *Batimetría*: flecha de abajo del panel | Aparecen *Líneas paralelas*, *Transversales*, *Recortar líneas*, *Importar .LNW*, *Exportar .LNW*, *Importar borde* y *Exportar borde*, después de *Bordes de nube* | |
| L2 | *Transversales* (`LNWT`) sobre un eje → `Recortar` → elegir un polígono → *Dentro* → *Si* (alargar) → Enter | Las transversales quedan de borde a borde del polígono, con el cadenamiento en su nuevo inicio; ofrece exportar el .LNW | |
| L3 | `ILNW` con un .LNW de HYPACK, luego `ELNW` | Se dibujan con su nombre; el archivo exportado abre igual en HYPACK | |
| L4 | `IBRD` con un borde Outside (isla) y luego `EBRD` | Queda en la capa *HYP_BORDE_OUTSIDE*; al exportarlo propone *Fuera* y HYPACK lo abre como Outside | |
| L5 | ZWCAD: menú *MemoPRO* → *Batimetría* → *Más comandos* → *Transversales* | Funciona igual que en AutoCAD | |

## 1e. Lo nuevo en 3.2.15: COLZ, colores por Z con tablas de HYPACK

El comando para colorear curvas, puntos y textos por elevación ahora se llama `COLZ` (el botón de *Topografía* y de *Batimetría*). `CCN` y `CCNT` siguen funcionando igual. En el cuadro hay tres cosas nuevas:

* Paleta **Tabla HYPACK (.HCF)**: colorea con una tabla de color de HYPACK (la del proyecto o la *Default*), con las mismas bandas y colores que en HYPACK, incluidas la banda de abajo (`<< min`) y la de arriba (`>> max`).
* Botón **Tabla .HCF...**: elige la tabla (se recuerda para la próxima vez). Botón **Guardar .HCF...**: guarda las bandas de ahora (de cualquier paleta) como tabla de HYPACK, para abrirla en el *Editor Tabla Color* de HYPACK.
* **Z de los objetos**: *Cota* (Z tal cual) o *Profundidad* (Z negativa = hondo), para usar tablas de HYPACK, que van en profundidad, con curvas de cota negativa.

| # | Qué hacer | Qué debe pasar | ¿Bien? |
|---|---|---|---|
| H1 | Ficha *MemoPRO*, grupo *Batimetría*: botón *Color por Z* (o escribir `COLZ`) | Abre el cuadro *COLZ (CCN 3.2)* con *Z de los objetos* y los botones *Tabla .HCF...* y *Guardar .HCF...* | |
| H2 | *Tabla .HCF...* → elegir `PUERTO INTERIOR.hcf` (o `Default.hcf`) | Vuelve al cuadro con la paleta *Tabla HYPACK (.HCF)* y abajo dice la tabla: *26 bandas de 1.00 a 25.00* | |
| H3 | Curvas de batimetría con cota negativa: *Z de los objetos* = *Profundidad* → *Ver intervalos* → *Colorear* | Las curvas salen con los colores de HYPACK (la curva de 5 m de hondo con el color de la banda 5.00–5.99 de HYPACK); la simbología dice *HYPACK PUERTO INTERIOR \| PROFUNDIDAD* | |
| H4 | *Guardar .HCF...* con la paleta batimétrica → abrir el archivo en HYPACK (*Editor Tabla Color* → *File* → *Open*) | Se ve la misma escala de colores e intervalos que en AutoCAD | |
| H5 | Escribir `CCN` | Hace lo mismo que `COLZ` | |

## 1b. Lo nuevo en 3.2.13 y 3.2.14: ortofotos, y Bordes de nube en Batimetría

En 3.2.14 *Bordes de nube* (`BNP`) pasa al grupo *Batimetría*: ver la prueba B1 de la sección 1a.

`IORTO` inserta una ortofoto en su lugar y a su escala y `RORTO` la recorta con un polígono y guarda un archivo nuevo sólo con lo recortado. Están en la parte que se despliega del grupo *Topografía* (en el menú desplegable, *Topografía* → *Más comandos*). Es el mismo `ORTO_Ortofotos.lsp` v1.4 que se probó aparte, ahora dentro de MemoPRO. Para recortar se necesita GDAL (viene con QGIS u OSGeo4W).

| # | Prueba | Resultado esperado | OK |
|---|---|---|---|
| O1 | Ficha *MemoPRO*, grupo *Topografía*: flecha de abajo del panel | Se despliegan *Importar ortofoto* y *Recortar ortofoto*. En el menú desplegable: *MemoPRO* → *Topografía* → *Más comandos* | |
| O2 | Si cargabas `ORTO_Ortofotos.lsp` con `APPLOAD` o en el *Conjunto de inicio*, quítalo de ahí. `IORTO` → una ortofoto con su archivo de mundo | Queda en su lugar, en la capa *ORTOFOTO*, al fondo; ofrece recortarla | |
| O3 | `RORTO` → la ortofoto → un polígono → guardar como JP2 sin pérdida | La ventana de GDAL dice *Paso 1 de 3*... y se cierra sola; dice *Listo en ...* y el recorte queda en el mismo lugar. La original no cambia | |
| O4 | `RORTO` y en el cuadro para guardar elegir el nombre de la ortofoto original | Dice que pisaría la original y vuelve a abrir el cuadro | |
| O5 | `MEMO_VERIFICAR` en un dibujo nuevo | Sigue diciendo *Todo correcto* (ya revisa `IORTO` y `RORTO`) | |

## 1a. Versión 3.2.12: bordes de una nube de puntos

`BNP` (o *Bordes de nube*, en la parte que se despliega del grupo *Batimetría*; en 3.2.12 y 3.2.13 estaba en *Nube de Puntos*) dibuja el borde exterior y las islas de una nube de puntos, como los de una superficie de Civil 3D: quita los triángulos con algún lado más largo que la *Longitud maxima de lado* y dibuja el contorno de lo que queda. Es el mismo `BNP_BordesNube.lsp` que se probó aparte, ahora dentro de MemoPRO.

Para probar: una nube de POINT (por ejemplo, importada con `IXYZ`) con un hueco sin puntos adentro.

| # | Prueba | Resultado esperado | OK |
|---|---|---|---|
| B1 | Ficha *MemoPRO*, grupo *Batimetría*: flecha de abajo del panel (3.2.14) | Se despliega *Bordes de nube*, primero, antes de los de XYZ-Tools (los botones a la vista siguen siendo *X-Y* y *CCN*, como en el original; desde 3.2.15 *CCN* es *Color por Z*, `COLZ`). En el menú desplegable: *MemoPRO* → *Batimetría* → *Más comandos* → *Bordes de nube*. *Nube de Puntos* vuelve a tener sólo *PIT* y *PERFIL* | |
| B2 | Si cargabas `BNP_BordesNube.lsp` con `APPLOAD` o en el *Conjunto de inicio*, quítalo de ahí. Abre AutoCAD, `BNP` (o *Bordes de nube*) → Enter (todos los puntos) | Dice cuántos puntos y triángulos hay y abre el cuadro *Bordes de nube de puntos (BNP)* con la longitud sugerida | |
| B3 | *Aceptar* | El borde exterior en rojo (capa *BORDE_EXTERIOR*) y el del hueco en azul (*BORDE_ISLAS*); dice perímetro, área, islas y área con puntos | |
| B4 | *Cambiar* → otra longitud → *Aceptar* → *Si*; luego `U` | Borra los bordes de antes y dibuja los nuevos; un solo `U` los quita | |
| B5 | `MEMO_VERIFICAR` en un dibujo nuevo | Sigue diciendo *Todo correcto* (ya revisa `BNP` y `BORDESNUBE`) | |
| B6 | ZWCAD: menú *MemoPRO* → *Batimetría* → *Más comandos* → *Bordes de nube* (o escribir `BNP`) | Funciona igual que en AutoCAD | |

## 1b. Versión 3.2.11: Procesar Z con puntos del dibujo

En el cuadro *Procesar* de XYZ-Tools (`PZ`, o el botón *Procesar Z (archivo o dibujo)* de `XYZ`), la *Fuente de datos* puede ser un archivo (como antes) o **Puntos del dibujo**: el offset, los rangos, invertir, eliminar un rango y analizar se aplican a los POINT seleccionados.

Para probar: unos POINT dibujados (por ejemplo, importados con `IXYZ`) con Z entre 1.5 y 4, y algunos justo en 2.00, 2.50, 3.00 y 3.50.

| # | Prueba | Resultado esperado | OK |
|---|---|---|---|
| X1 | `PZ` | Arriba del cuadro está *Fuente de datos*. Con *Puntos del dibujo* se apagan Archivo, Lectura, Unión y Salida, y se enciende *Seleccionar puntos...* | |
| X2 | *Puntos del dibujo*, Modo *Ajustar Z por rangos*, Rangos `3.00 3.50 -1.35; 2.50 3.00 -1.25;2.00 2.50 -0.85` → *Ejecutar* → selecciona los puntos → Enter | Dice cuántos puntos cambiaron en cada rango. El de 3.00 queda en 1.65, el de 3.50 en 2.15, el de 2.50 en 1.25 y el de 2.00 en 1.15; los que están fuera de los rangos no cambian | |
| X3 | `U` | Todos los puntos regresan a su Z con un solo `U` | |
| X4 | *Seleccionar puntos...* → selecciona → *Vista previa* | Dice cuántos cambiarían en cada rango, con ejemplos, y el dibujo no cambia. Luego *Ejecutar* ya no vuelve a pedir los puntos | |
| X5 | Modo *Offset constante Z*, Offset `-0.50` → *Ejecutar* → selecciona, incluyendo puntos de una capa bloqueada | Los puntos bajan 0.50; los de la capa bloqueada no, y el resumen lo dice | |
| X6 | *Fuente de datos: Archivo* con los mismos rangos sobre un archivo XYZ | Igual que antes: genera el archivo *_MOD* con las mismas Z que en X2 | |
| X7 | Modo *Unir archivos XYZ* con *Puntos del dibujo* → *Ejecutar* | Avisa que Unir trabaja con archivos y vuelve al cuadro | |

## 1c. Versión 3.2.9 y 3.2.10: rellenar hasta el borde y seguir un arroyo

En el cuadro de `MLL`, con *Puntos con elevacion*, hay dos casillas aparte, para usos distintos, y debajo de cada una su porcentaje (3.2.10):

* **Rellenar hasta el borde del poligono con talud** → *Porcentaje en talud* (50): primero interpola entre los puntos (como la 3.2.6) y luego, desde donde termina la interpolación, llena hasta el borde del polígono subiendo con ese porcentaje (orilla del canal).
* **Seguir un arroyo** → *De orilla a orilla baja hacia el centro* (10): para el tramo de un arroyo que no se pudo levantar, con puntos levantados a todo lo ancho del cauce en los dos extremos. Proyecta siguiendo el cauce, llenando todo el polígono, con ese porcentaje transversal hacia el centro.

### Los porcentajes en el cuadro (3.2.10)

| # | Prueba | Resultado esperado | OK |
|---|---|---|---|
| P1 | `MLL` | Debajo de *Rellenar hasta el borde* dice *Porcentaje en talud: 50 %* y debajo de *Seguir un arroyo*, *De orilla a orilla baja hacia el centro: 10 %*. Cada porcentaje sólo se puede escribir con su casilla marcada | |
| P2 | Marca *Rellenar hasta el borde*, escribe 30 en *Porcentaje en talud* y haz la malla | Dice *talud de 30%* y sube 0.30 m por cada metro | |
| P3 | Vuelve a abrir `MLL`; cierra AutoCAD, ábrelo y abre `MLL` otra vez | Las dos veces trae 30. En `MEMO_CONFIG`, *Malla rellenando hasta el borde: porcentaje en talud* también dice 30 | |
| P4 | Escribe `abc` (o 12,5 con coma) en un porcentaje y da Aceptar | Con `abc`: abajo del cuadro dice *escriba un numero...* y el cuadro no se cierra. Con 12,5: lo toma como 12.5 | |

### Rellenar hasta el borde

Una polilínea cerrada en la orilla del canal y los puntos levantados dentro (sin llegar a la orilla).

| # | Prueba | Resultado esperado | OK |
|---|---|---|---|
| R1 | `MLL` → *Puntos con elevacion* + *Rellenar hasta el borde* → *Usar poligono de recorte*: Si → selecciona la polilínea → Enter (todos los puntos) | Dice *Relleno hasta el borde: N puntos fuera de la interpolación, con talud de 50%*; la malla cubre todo el polígono (no sale *Malla ajustada a la zona de los puntos*) | |
| R2 | Revisa la malla en la zona de los puntos | Igual que sin la casilla: interpola entre los puntos | |
| R3 | Revisa la malla de la zona de los puntos al borde del polígono | Desde el último punto interpolado sube al 50% (0.50 m por cada metro) hasta el borde | |
| R4 | `MLL` igual que R1 con *Porcentaje en talud* = 100 | Sube 1 m por cada metro | |
| R5 | Vuelve a abrir `MLL` | El cuadro trae marcada la casilla *Rellenar hasta el borde* | |

### Seguir un arroyo

Una **polilínea cerrada a lo largo del cauce** (sus lados largos son las orillas) y los puntos levantados a todo lo ancho del cauce, dentro del polígono, en los dos extremos del tramo que falta.

| # | Prueba | Resultado esperado | OK |
|---|---|---|---|
| A1 | `MLL` → *Puntos con elevacion* + *Seguir un arroyo* → polígono o esquinas → Enter (todos los puntos) → selecciona el polígono del arroyo | Marca las orillas en amarillo y azul y 25 cortes en verde que cruzan el arroyo de una orilla a la otra, y pregunta *¿Están bien?* | |
| A2 | Enter (Sí) | Dice *Puntos levantados en el cauce: N dentro del polígono*, *Tramos sin levantar: ...*, *Cauce: ... puntos proyectados siguiendo el arroyo* y *Fondo con 10% de cada orilla hacia el centro* | |
| A3 | Revisa la malla en el tramo sin levantar | Llena todo el polígono y sigue las curvas del arroyo: cada orilla va en línea recta, a lo largo del arroyo, de la Z de los puntos de un extremo a la de los del otro | |
| A4 | Revisa un corte de lado a lado en ese tramo | De cada orilla baja al 10% hacia el centro (ya sin el talud de 50%) | |
| A4b | Revisa donde sí hay puntos levantados | Ahí la malla es la de los puntos, igual que sin la casilla | |
| A5 | Responde *No* a *¿Están bien?* y haz clic junto a cada extremo del arroyo | Vuelve a mostrar los cortes y a preguntar; con Enter sale lo mismo que con los extremos que encontró solo | |
| A5b | Igual, pero haz los clics en las dos orillas (no en los extremos) | Avisa *Ojo: los cortes miden ... parece que los extremos no son los correctos*; con *No* se vuelven a marcar | |
| A6 | `MLL` igual que A1 con *De orilla a orilla baja hacia el centro* = 0 | De orilla a orilla el cauce queda en línea recta (sin canal) | |
| A7 | Un arroyo sin puntos dentro del polígono ni junto a las orillas | Avisa *no hay puntos levantados en el cauce* y no crea la malla | |
| A7b | Puntos sólo junto a una orilla | Dice *Sólo una orilla tiene puntos: la otra toma su Z* | |
| A7c | El polígono del arroyo es una polilínea 3D (`3DPOLY`) | Lo acepta y sale igual que con una polilínea normal | |
| A8 | Enter en lugar de seleccionar el polígono del arroyo | Dice *Sin arroyo (no se seleccionó una polilínea)* y hace la malla normal | |
| A9 | `MLL` | El encabezado dice *MALLA DE PUNTOS v4.7 + GeoMar @VERSION@* | |

## 1d. Versión 3.2.5 y 3.2.6: malla de puntos desde PUNTOS

`MALLA-PUNTOS` (`MLL`) ahora interpola también desde **puntos con elevación**, con una red de triángulos como la de CivilCAD.

| # | Prueba | Resultado esperado | OK |
|---|---|---|---|
| 1 | Dibujo con puntos topográficos (de `ICE` o `IXYZ`): `MLL` → *Interpolar desde: Puntos con elevacion* → No (polígono) → 2 esquinas → Enter (todos los puntos) | Dice *Triangulando...* y *Red: ... triángulos con ... puntos*; la malla queda sólo dentro del contorno de los puntos | |
| 2 | Revisa 3 o 4 puntos de la malla junto a puntos medidos | Su Z es casi la del punto medido; entre puntos la Z cambia en línea recta | |
| 3 | Compara con la superficie de CivilCAD o Civil 3D hecha con los mismos puntos | Las Z coinciden (1 o 2 cm de diferencia por el redondeo) | |
| 4 | Puntos con un hueco grande sin datos: `MEMO_CONFIG` → *Malla desde puntos: lado máximo de los triángulos* = 20 → `MLL` | Ya no hay malla sobre el hueco | |
| 5 | Batimetría con Z negativas: *Coloreo* + *Batimetria* | Varios colores, lo más hondo azul oscuro; la leyenda muestra las cotas reales (antes todo salía de un color) | |
| 6 | `MLL` → *Curvas de nivel* | Igual que en la 3.2.4 (*Metodo: ENTRECURVAS*) | |
| 7 | Vuelve a abrir `MLL` en el mismo dibujo | El cuadro trae marcada la última opción (Puntos o Curvas) | |
| 8 | Malla de más de 50000 puntos: responde N a la advertencia | Dice *Cancelado* y no crea puntos (antes los creaba igual) | |
| 9 | Una nube grande (10 000 puntos o más) | Anota cuánto tarda en tu equipo | |
| 10 | Pocos puntos y un polígono (o 2 esquinas) mucho más grande que la zona de los puntos, con separación 0.50 | Dice *Malla ajustada a la zona de los puntos* y termina en segundos, sin la advertencia de millones de puntos | |
| 11 | `MLL` con pocos puntos | Termina en segundos y la malla sale sólo en la zona de los puntos | |

## 1e. Versión 3.2: AutoCAD y ZWCAD, en inglés y en español

Haz estas pruebas en cada programa que uses, 2018 o posterior: **AutoCAD en español**, **AutoCAD en inglés**, **ZWCAD en español** y **ZWCAD en inglés**. En la columna OK anota cuál probaste (por ejemplo *ACAD-ES, ZW-EN*).

### Instalación y menú

| # | Prueba | Resultado esperado | OK |
|---|---|---|---|
| Z1 | Doble clic en `INSTALAR.bat` | Windows pide permiso de administrador (responde Sí). Dice *Instalado para AutoCAD en: C:\\Program Files\\...* y *Copia para ZWCAD en: ...\\AppData\\Roaming\\GeoMar* | |
| Z1b | `INSTALAR.bat` con AutoCAD abierto | Avisa que AutoCAD está abierto y espera a que lo cierres | |
| Z1c | Con una copia vieja en `%APPDATA%\\Autodesk\\ApplicationPlugins\\MEMO_SISTEMA.bundle` (o `GeoMar.bundle`): `INSTALAR.bat` | La borra antes de pedir permiso de administrador. Al abrir AutoCAD ya no sale *MEMO SISTEMA 2.5.2 listo* ni *se reemplazó la versión...* | |
| Z1d | Con una carpeta vieja que tenga `MEMO_Cargador.lsp` dentro de `C:\\Program Files\\Autodesk\\AutoCAD 20xx\\Support`: `INSTALAR.bat` | Al final dice *ATENCION: hay copias viejas ... dentro de AutoCAD* con esa carpeta (o el `.bundle` completo) y **no** la borra | |
| Z2 | AutoCAD: abre un dibujo | *GeoMar @VERSION@ listo en AutoCAD* y en la cinta la ficha *GeoMar*, sin agregarla a mano en CUI. Si tenías las tres fichas de la 3.2.3, queda sólo *GeoMar* | |
| Z2a | AutoCAD con una copia de una versión anterior instalada | *ATENCIÓN, hay copias anteriores de GeoMar instaladas* y debajo la carpeta que hay que borrar (el `.bundle` completo). Con la copia de `%APPDATA%\\GeoMar` (misma versión) no sale ese aviso | |
| Z2b | AutoCAD: `APPLOAD` → `%APPDATA%\\GeoMar\\GeoMar_Instalar.lsp` | Muestra el diagnóstico (copias instaladas, menú, SECURELOAD) y deja los comandos cargados. Al reabrir AutoCAD carga solo; no pregunta nada mientras la ventana de APPLOAD está abierta y el menú GeoMar queda en la barra de menús | |
| Z2c | AutoCAD: ficha *GeoMar* | Paneles en el orden del menú Memo original (@GRUPOS@), cada uno con los comandos que tenía ese grupo | |
| Z2d | AutoCAD: flecha de abajo de un panel con comandos nuevos (por ejemplo *Batimetría*) | Se despliegan los comandos que no estaban en el menú original (en *Batimetría*, los de XYZ-Tools) | |
| Z2e | Menú desplegable *GeoMar* (barra de menús) | Mismo orden que el menú Memo original, con *Bacheo* dentro de *Estimaciones*; los comandos nuevos de cada grupo están en *Más comandos* | |
| Z3 | ZWCAD: `APPLOAD` → `%APPDATA%\\GeoMar\\GeoMar_Instalar.lsp` | *Rutas de soporte: listas*, aparecen el menú **GeoMar** arriba y la barra de herramientas **GeoMar**, y dice *listo en ZWCAD* | |
| Z4 | ZWCAD: ciérralo, ábrelo y abre otro dibujo | El menú sigue y los comandos funcionan sin volver a usar APPLOAD | |
| Z5 | ZWCAD: clic derecho sobre una barra de herramientas → *GeoMar_ZW* | Se puede mostrar una barra por grupo del menú (@BARRAS@), con sus iconos | |
| Z6 | ZWCAD: menú *GeoMar* → *Estimaciones* → *Bacheo* → un comando | Ejecuta el comando | |
| Z7 | `MEMOPRO` | Cuadro con los grupos a la izquierda y sus comandos a la derecha; *Buscar* (Enter) filtra por nombre o descripción; doble clic o *Ejecutar* corre el comando | |
| Z8 | ZWCAD: `MEMO_COMPILAR` | Avisa que sólo aplica en AutoCAD (sin error) | |

### Comandos que dependían del idioma o de AutoCAD

| # | Prueba | Resultado esperado | OK |
|---|---|---|---|
| Z9 | Varios comandos (RS, COP, AC, PERFIL...) cancelados con **ESC** a la mitad | No aparece *Function cancelled* / *Función cancelada* como error, y OSMODE, la capa y demás quedan como estaban | |
| Z10 | `CV` dos veces con el mismo nombre de vista, con OSNAP (Punto final) activado | No pregunta si reemplaza la vista y la vista queda en las esquinas exactas (no salta a un punto cercano) | |
| Z11 | `COP`, `ASI` y `CSSA` con vistas por concepto | Igual que Z10; textos con su estilo (MONOTXT4/ARIAL) sin preguntas del comando STYLE | |
| Z12 | `AV`: guardar una vista que ya existe; restaurar una que no existe | Guarda sin preguntar; con la que no existe dice *No existe la vista* (antes decía *restaurada*) | |
| Z13 | `RS` y luego `HR` | Rectángulo, cotas, número y sombreado sólido. En ZWCAD, si no admite transparencia, el sombreado queda opaco pero **se crea** | |
| Z14 | `PTE` | Texto de la pendiente centrado y girado como la línea | |
| Z15 | `CHS`: toca un hatch y luego puntos internos | Hatch nuevo con el patrón, la escala, el ángulo y la capa del de referencia | |
| Z16 | `SPH` y `FH` | Separa y fusiona; en ZWCAD sin error de *BackgroundColor* | |
| Z17 | `UPP` | Une los puntos en una polilínea cerrada y el comando termina (no queda otra PLINE abierta) | |
| Z18 | `IBC` / `IBCZ` | Inserta los bloques con su escala y giro, sin preguntas de atributos | |
| Z19 | `CLIPIT`: polilínea cerrada (rectángulo o polígono) y luego la imagen | La imagen queda recortada al contorno; si ya tenía recorte, se reemplaza | |
| Z20 | `IJPG-EMF` con un SCP girado | Sale el área marcada. En ZWCAD, si no puede exportar EMF, genera un **WMF** con el mismo nombre | |
| Z21 | `ICE` (importar puntos) | Cuadros de mensaje y de abrir archivo sin Express Tools (también en ZWCAD) | |
| Z22 | `CCN`, `PCC`, `IXYZ`, `CTAF` | Terminan y dicen el tiempo que tardaron (en ZWCAD también) | |
| Z23 | `CFTL` y `SL` en AutoCAD en inglés y en español | No toman la ficha *Model* / *Modelo* como layout | |
| Z24 | `PERFIL`: Cancelar en el cuadro, o Enter sin elegir líneas | Sale sin mensajes de error (en ZWCAD también) | |
| Z25 | `EXR` y `EA` en ZWCAD con Excel instalado | Llenan Excel igual que en AutoCAD | |

## 1f. Versión 3.0 y 3.1: MemoPRO, bacheo y áreas

### Instalación con el nombre nuevo

| # | Prueba | Resultado esperado | OK |
|---|---|---|---|
| 1 | `INSTALAR.bat` como administrador | Dice "Borrada: ...MEMO_SISTEMA.bundle" (la versión anterior) e instala MemoPRO.bundle | |
| 2 | Abre AutoCAD | *Grupo de personalización: MemoPRO*, *MemoPRO 3.0.0 listo* y sin aviso de varias copias | |
| 3 | `MEMO_QUITAR_ANTERIOR` | Descarga el menú MEMO_SISTEMA si seguía cargado | |
| 4 | Cinta y barra de menús | Ficha *MemoPRO* y menú desplegable *MemoPRO* | |

### Bacheo (3.0.1 - 3.1)

| # | Prueba | Resultado esperado | OK |
|---|---|---|---|
| B1 | `RS`: primer punto, punto opuesto a 3.37 m, ancho `1.23` | Rectángulo de 3.37 × 1.23 exactos; cotas, número, hatch y XDATA con esas medidas (antes se forzaba a múltiplos de 0.1) | |
| B2 | `RS`: ancho `0.05` | Se acepta (antes exigía más de 0.09) | |
| B3 | `RS`: al pedir el ancho, señala **un** punto del lado donde va el bache | Pide un solo punto; el ancho es la distancia perpendicular a la línea del largo y el rectángulo se dibuja hacia ese lado | |
| B3b | `RS`: señala el punto del ancho del **otro** lado de la línea | El rectángulo sale hacia ese otro lado y las cotas quedan por fuera | |
| B4 | Después de `RS`, revisa la rejilla (SNAPUNIT) | Sigue como la tenías | |
| B6 | `BNUM` | Renumera los baches (antes RV/RNB); `RENUMERARVECINO` sigue funcionando | |
| B7 | `HR` | **No pregunta nada**: todos los baches quedan con sombreado SÓLIDO al 70% de transparencia en la capa SOMBREADOS_RECTANGULOS | |
| B8 | `HR` otra vez | Reemplaza los sombreados de HR (no se duplican) | |
| B9 | Selecciona 2 baches y luego `HR` | Sombrea sólo esos 2 | |
| B10 | `MEMO_INFO` después de usar RS | Un solo archivo cargado para todo el bacheo: Bacheo/MEMO_Bacheo | |
| B5 | `EXR` de esos baches → nombre de calle → guardar | Se abre Excel con el **Generador de Bacheo**: No., LARGO y ANCHO en las columnas del formato; áreas, sumas y volumen calculados; la calle en cada bloque; logo y firmas intactos | |
| B11 | `EXR` con más de 110 baches | Usa los bloques que hagan falta (110 por bloque); los bloques sobrantes se borran | |
| B12 | `MEMO_CONFIG` → *Bacheo: espesor* = 0.08 → `EXR` | Las fórmulas de volumen usan 0.08 y el texto dice "Vol Esp 8cm" | |
| B13 | `EXR` guardando sobre un archivo abierto en Excel | Avisa que lo cierres (no truena) | |
| B14 | `EXRCSV` | Exporta el CSV de antes | |

### Áreas

| # | Prueba | Resultado esperado | OK |
|---|---|---|---|
| 5 | `MAREA` | Abre el cuadro de diálogo; el ejemplo de abajo cambia al mover las opciones | |
| 6 | `MAREA` → *Un hatch → su texto* → Aceptar | Ejecuta HA: hatch, texto, hatch, texto... hasta Enter | |
| 7 | `HA` con *Cambiar sólo el número* sobre "AREA DE CORTE=12.50 M2" | Sólo cambia el número; el resto del texto queda igual | |
| 8 | `MAREA` → *Escribir el texto completo*, prefijo `A=`, sufijo `m2` → `HA` | "A=25.50m2" (como el antiguo HA) | |
| 9 | Prefijo `A= `, sufijo ` m²` | "A= 25.50 m²" (como el antiguo AM2) | |
| 10 | *Prefijo según el tipo* + MAYÚSCULAS + sufijo `M2` | "AREA DE CORTE=25.50M2" (como el antiguo AH) | |
| 11 | `AH` seleccionando varias secciones (hatches y textos) | Cada texto toma el hatch de su tipo y su recuadro; un hatch en capa sin tipo NO se escribe como CORTE | |
| 12 | `AC`: apaga a mano una capa cualquiera, ejecuta AC completo | Al terminar esa capa **sigue apagada** (antes AC encendía todas) | |
| 13 | `AC`: ESC a la mitad | Las capas XGRID, XFG, AC, XEG... vuelven a como estaban | |
| 14 | `AC` en un área con una isla adentro | El área descuenta la isla | |
| 15 | `AC`: en vez de contar áreas, toca las que haya y Enter | Pasa al siguiente tipo; ya no pregunta "¿cuántas áreas son?" | |
| 16 | `AS` con líneas de terreno de 4 o más vértices | Escribe A1, A2, A3... y At; antes sólo funcionaba con 3 | |
| 17 | `CAS` sobre un triángulo NO rectángulo | La fórmula (b*h)/2 da el área que escribe (antes no cuadraba) | |
| 18 | `CAS` sobre un trapecio | B y b son los dos lados paralelos (antes la base mayor salía igual a la menor) y la línea h es perpendicular | |
| 19 | `CAS` sobre un círculo | "CIRCULO =PI*r²" (antes salía como RECTANGULO) | |
| 20 | `HA2`, `AM2`, `QA`, `HAPREF`, `AHINFO` | Ya no existen (todo está en MAREA) | |

## 1g. Versión 2.5

### Menú

| # | Prueba | Resultado esperado | OK |
|---|---|---|---|
| 1 | Instala la 2.5 y abre AutoCAD | En la línea de comandos aparece *Grupo de personalización: MemoPRO* y aparecen las fichas MemoPRO | |
| 2 | Si no aparecen: `MEMO_MENU` | Dice si el menú cargó; si AutoCAD lo rechaza, muestra el error **(envíalo)** y crea el menú desplegable MEMO arriba | |

### EA

| # | Prueba | Resultado esperado | OK |
|---|---|---|---|
| 3 | Secciones dibujadas cada una dentro de su recuadro (polilínea cerrada) y muy juntas → `EA` → *Exportar* | Dice *Recuadros de sección con CAD: N*; cada área queda en la fila del CAD de **su** recuadro, aunque esté más cerca del CAD de otra sección | |
| 4 | `EA` → *Etiquetar* en esas secciones | Cada texto toma el hatch de su propio recuadro | |
| 5 | Secciones sin recuadro | Funciona como antes (CAD más cercano) | |
| 6 | Abre el Excel exportado | Hay una hoja **RESUMEN**: CAD, VOL. CORTE, CORTE x COEF., VOL. RELLENO, DIFERENCIA y CURVA MASA acumulada, más el volumen total por tipo | |
| 7 | En RESUMEN cambia el coeficiente de la celda D2 (ej. 1.25) | Se recalculan CORTE x COEF., DIFERENCIA y CURVA MASA | |
| 8 | Corrige un área en la hoja VOLUMEN | El RESUMEN se actualiza solo | |
| 9 | Texto "AREA DE SUB-BASE=…" y hatch en capa SUBBASE | Columna **SUBBASE** (antes se sumaba a BASE) | |
| 10 | Textos/capas de TERRAPLEN y DESMONTE | Tienen su columna y casilla en el cuadro de EA | |
| 11 | `MEMO_CONFIG` → *patrón del tipo BASE* = `*BASE*,*BAS-*` | Las capas "BAS-..." se reconocen como BASE | |
| 12 | `MEMO_CONFIG` → *tipos que son RELLENO* agrega SUBBASE | En RESUMEN, SUBBASE suma al relleno | |

## 1h. Versión 2.4: EA

| # | Prueba | Resultado esperado | OK |
|---|---|---|---|
| 1 | `EA` → *Exportar a Excel* en un dibujo con secciones | En Excel, las columnas PROMEDIO, VOLUMEN y TOTAL muestran **números** (antes salía #¿NOMBRE? por las fórmulas en español) | |
| 2 | Compara 5 áreas del Excel contra los textos del dibujo, sobre todo SUB-BASE, textos con "(M2)" y MTEXT con formato | Coinciden (antes podían salir negativas, 2.0 en vez de 12.50, etc.) | |
| 3 | Un cadenamiento escrito como `KM 1+020` o con texto antes | Columna CAD = 1+020 y la distancia entre secciones es correcta | |
| 4 | Un CAD escrito dos veces en el dibujo (arriba y abajo de la sección) | Aparece **una sola fila** con sus áreas (antes se duplicaban) | |
| 5 | `EA` → desmarca *Carpeta* → Exportar | No sale la columna CARPETA (antes las casillas no hacían nada) | |
| 6 | `EA` → *Exportar* con *Seleccionar secciones* | Pide seleccionar con ventana y exporta sólo eso | |
| 7 | `EA` → *Etiquetar* en MTEXT con formato | Cambia sólo el número del área; el formato del texto queda intacto | |
| 8 | Un texto "AREA..." en el membrete o en la capa NOTAS | Se ignora | |
| 9 | `MEMO_CONFIG` → *EA: decimales* = 3 → `EA-HA` | El área se escribe con 3 decimales (12.500) aunque DIMZIN suprima ceros | |

## 1i. Versión 2.3: malla de puntos desde curvas

| # | Prueba | Resultado esperado | OK |
|---|---|---|---|
| 1 | En tu dibujo con curvas de nivel: `MLL` con la misma separación de siempre | Dice *Metodo: ENTRECURVAS*; la malla **cubre todo el espacio entre curvas, sin huecos**, y las Z cambian de forma pareja de una curva a la siguiente (sin escalones pegados a cada curva) | |
| 2 | Revisa 3 o 4 puntos a la mitad entre dos curvas (ej. 100 y 101) | Su Z es ≈ 100.50; cerca de la curva de 100, ≈ 100.1 | |
| 3 | Curvas muy separadas (más de 20 m) | Ya no quedan franjas vacías entre ellas | |
| 4 | Cima de un cerro o fondo de una hondonada | Toma la Z de la última curva (plano), sin huecos | |
| 5 | `MEMO_CONFIG` → *Malla de puntos* = `IDW` → `MLL` | Sale igual que antes, para comparar | |
| 6 | Batimetría con Z negativas y etiquetas a 2 decimales | Redondea bien (−1.234 → −1.23; antes daba −1.22) | |
| 7 | Batimetría con curva de nivel 0: `MEMO_CONFIG` → *usar curvas con elevación 0* = `SI` | La curva 0 se toma en cuenta (antes se ignoraba siempre) | |
| 8 | Compara el tiempo con la versión anterior en el mismo dibujo | Igual o más rápido (en las pruebas fue unas 9 veces más rápido) | |

## 1j. Versión 2.2

| # | Prueba | Resultado esperado | OK |
|---|---|---|---|
| 1 | En Excel copia 3 filas de 5 columnas (No., Código, Concepto, Unidad, Precio). En AutoCAD: `COP`, elige el punto | **Sin pegar nada**: dice *Datos del portapapeles: 3 fila(s), 5 columna(s)*, muestra la 1a fila y dibuja la tabla **igual que antes** | |
| 2 | Después de la prueba 1, escribe `U` una sola vez | Desaparece **toda** la tabla (textos, rectángulos y vistas) de un solo paso | |
| 3 | Copia 7 columnas (formato ASI) y ejecuta `COP` | Avisa *esta tabla espera 5 columnas* y pregunta si usar los datos; con Enter (No) pide pegar a mano | |
| 4 | Una celda del Concepto con salto de línea (Alt+Enter en Excel) | La fila sale completa, con el concepto en una sola línea | |
| 5 | `COP` con el portapapeles vacío (copia una imagen o nada) | Pide pegar los datos a mano, como antes | |
| 6 | Copia 7 columnas y ejecuta `MTABLA` | Propone *Asipona* y con Enter dibuja la tabla ASI | |
| 7 | `COP`, elige el punto y presiona ESC; luego revisa OSMODE y la capa actual | Quedan **igual que antes** de ejecutar COP (antes podía quedar OSMODE=0 y capa CONCEPTOS) | |
| 8 | `CTF` (factor de ancho) y presiona ESC a la mitad | REGENMODE vuelve a 1 (antes se quedaba en 0) | |
| 9 | Copia una palabra (ej. `PAVIMENTO`) → `CTX` → Enter → selecciona textos | Los textos cambian a `PAVIMENTO`; si escribes otro texto, usa el que escribiste | |
| 10 | `RS` dibuja 3 rectángulos → `U` | Deshace todo lo que hizo RS en un paso | |
| 11 | `MEMO_INFO` | Dice *Deshacer agrupado y ESC seguro: activo, Portapapeles en tablas: SI* | |
| 12 | `MEMO_CONFIG` → *Tablas: tomar datos del portapapeles* = `PREGUNTAR` → `COP` | Vuelve a preguntar antes de usar lo copiado | |
| 13 | `MEMO_CONFIG` → *Un solo Deshacer...* = `NO` → abre otro dibujo → `COP` → `U` | Deshace paso por paso, como antes (sirve si algún comando se comportara raro) | |

## 1k. Versión 2.1

| # | Prueba | Resultado esperado | OK |
|---|---|---|---|
| 1 | `MAREA` → Enter | Ejecuta la opción por defecto (*Prefijo* = HA2); la segunda vez propone la última usada | |
| 2 | `MBACHEO` | Propone *Dibujar*; después de cada paso propone el siguiente (Numerar, Cotar, Exportar, Salir) | |
| 3 | `MEMO_CONFIG` → *Bacheo: espesor* = 0.15 → `EXR` | Las fórmulas de volumen del generador usan 0.15 | |
| 4 | `MP`, `EL`, `RV`, `PV`, `TM`, `CL`, `LC`, `CT`, `CTT`, `CC` | Hacen lo que dice tu acad.pgp (EMPALME, ELIPSE, REVOLUCION...) | |
| 5 | `MLL`, `ELTN`, `RNB`, `IBPV`, `IBTM`, `CLO`, `LCO`, `CTB`, `CTX`, `RSC` | Hacen lo que antes hacían los nombres viejos | |
| 6 | `BPOL` y ESC a la mitad; después otro comando con ESC | AutoCAD queda normal | |
| 7 | `MEMO_COMPILAR` → otro dibujo → `MEMO_INFO` | *Compilados (FAS): SÍ* y los comandos funcionan igual | |

## 2. Todos los comandos

Una prueba rápida por comando: ejecútalo en `Ejercicio COMANDOS NUEVOS.dwg` y compara con lo que hacía antes.
"""


def construir_pruebas():
    t = [PRUEBAS_CABECERA.replace("@VERSION@", VERSION)
         .replace("@GRUPOS@", ", ".join(g[1] for g in grupos()))
         .replace("@BARRAS@", ", ".join("*GeoMar %s*" % g for g, _c in barras_zwcad()))]
    listados = set()
    for _t, panel, items, mas in grupos():
        # en el orden del menú; un comando que está en dos grupos, una vez
        cmds = [c for c in cmds_de(items) + mas if c not in listados]
        listados.update(cmds)
        if not cmds:
            continue
        t.append("\n### %s\n" % panel)
        t.append("| Comando | Qué debe hacer | OK |")
        t.append("|---|---|---|")
        for c in cmds:
            t.append("| `%s` (antes `%s`) | %s | |" % (cat.gm(c), c, cat.COMANDOS[c][1].replace("|", "\\|")))
    open(os.path.join(BASE, "LISTA_DE_PRUEBAS.md"), "w", encoding="utf-8").write("\n".join(t) + "\n")


COMPAT_REGLAS = [
    ("Comando u opción sin guion bajo, por ejemplo `\"LINE\"` o `\"C\"`",
     "En AutoCAD o ZWCAD en español el comando y sus opciones se llaman distinto",
     "Todos llevan `_` (nombre internacional: `\"_.LINE\"`, `\"_C\"`). El generador se detiene si falta alguno"),
    ("`command-s`", "No existe en ZWCAD",
     "`(if command-s (command-s ...) (command ...))`: cada programa usa el que tiene"),
    ("`command` dentro de `*error*`", "AutoCAD 2015 o posterior no lo permite", "Igual que arriba"),
    ("`-STYLE`", "Pregunta distinto con fuentes SHX o TrueType, y en ZWCAD",
     "`memo:estilo-texto` crea o actualiza el estilo directamente"),
    ("`TEXT`", "Si el estilo tiene altura fija no pregunta la altura y los datos se recorren",
     "`memo:texto` crea el texto directamente"),
    ("`-HATCH`", "Con SOLID no pide escala ni ángulo; ZWCAD pregunta en otro orden",
     "`memo:sombrear` crea el sombreado con ActiveX"),
    ("`-INSERT`", "Pregunta distinto si el bloque tiene atributos o escala uniforme",
     "`memo:insertar-bloque` inserta con ActiveX"),
    ("`LAYER`", "En ZWCAD abre el cuadro de diálogo", "`-LAYER`"),
    ("`TILEMODE` como comando", "No siempre es comando", "`(setvar \"TILEMODE\" n)`"),
    ("Funciones de Express Tools (`acet-ui-message`, `acet-ui-txted`, `acet-ui-getfile`)",
     "No existen en ZWCAD ni en AutoCAD sin Express Tools", "Cuadros propios `memo:ui-*` (DCL)"),
    ("Mensaje de ESC `\"Function cancelled\"`", "En español es *Función cancelada*",
     "`memo:cancelado-p` reconoce la cancelación en cualquier idioma"),
    ("Ficha `\"Model\"`", "En español se llama *Modelo*", "Se reconoce por `ModelType`, no por el nombre"),
    ("`-VIEW` con una vista que ya existe", "Puede preguntar si se reemplaza; los OSNAP movían la ventana",
     "Se borra antes con `memo:borrar-vista`; los puntos llevan `_non`"),
    ("`MILLISECS`", "No existe en todos los programas", "`memo:millisecs` (con respaldo por DATE)"),
    ("`setvar` de MODEMACRO, MENUBAR, HPANNOTATIVE, BACKGROUNDPLOT...", "No existen en todos los programas",
     "Protegido con `vl-catch-all-apply`: si no existe, se ignora"),
    ("`vl-exit-with-error`", "Sólo existe en AutoCAD", "`(exit)`"),
    ("`(vl-catch-all-apply 'command-s ...)`", "No existe en ZWCAD",
     "En ZWCAD los datos se pasan uno a uno a `command` (`memo:comando-lista`)"),
    ("`(vl-catch-all-apply '(lambda () ...))` sin lista de argumentos", "AutoCAD lo acepta; ZWCAD podría exigir la lista",
     "Se agrega `nil` como lista. El generador se detiene si queda alguno"),
    ("Un `lambda` protegido que termina en otro `vl-catch-all-apply`",
     "Si ese último paso falla, todo el bloque cuenta como fallo (HR borraba el sombreado si no se podía poner la transparencia)",
     "El generador se detiene; el `lambda` debe terminar en `T`"),
    ("Constantes de ActiveX (`vlax-vbDouble`, `acHatchPatternTypePreDefined`...)", "Podrían faltar en alguna versión de ZWCAD",
     "`MEMO_Lib` define las `vlax-vb*` si faltan; los tipos de sombreado van como número"),
]


def construir_informe_compat():
    t = ["# Compatibilidad AutoCAD / ZWCAD - GeoMar %s" % VERSION, "",
         "> Archivo generado por `herramientas/construir_bundle.py` (no editar a mano).", "",
         "## Programas", "",
         "| Programa | Versiones | Idioma | Instalación |",
         "|---|---|---|---|",
         "| AutoCAD | 2018 o posterior | inglés, español u otro | `INSTALAR.bat` (bundle con fichas de cinta) |",
         "| ZWCAD | 2018 o posterior | inglés o español | `INSTALAR.bat` y una vez `GeoMar_Instalar.lsp` dentro de ZWCAD (menú y barras de herramientas) |",
         "",
         "## Cambios automáticos en todas las rutinas", "",
         "Al generar el sistema, `herramientas/compat.py` revisa cada llamada de cada LISP y corrige lo que",
         "depende del programa o del idioma. Los originales en `originales/` no se tocan.", "",
         "| Qué había | Por qué fallaba | Cómo queda |", "|---|---|---|"]
    for a, b, c in COMPAT_REGLAS:
        t.append("| %s | %s | %s |" % (a, b, c))
    t += ["", "## Cambios por archivo", ""]
    notas = {}
    for destino, ns, _avs in COMPAT_INFORME:
        for _l, m in ns:
            notas.setdefault(destino, []).append(m)
    for destino in sorted(set(notas) | set(COMPAT_PARCHES_HECHOS)):
        t.append("### %s" % destino)
        for desc in COMPAT_PARCHES_HECHOS.get(destino, []):
            t.append("- %s" % desc)
        cuenta = {}
        for m in notas.get(destino, []):
            cuenta[m] = cuenta.get(m, 0) + 1
        for m in sorted(cuenta):
            t.append("- %s%s" % (m, " (%d)" % cuenta[m] if cuenta[m] > 1 else ""))
        t.append("")
    avisos = [(d, l, m) for d, _n, avs in COMPAT_INFORME for l, nivel, m in avs if nivel == "AVISO"]
    t += ["## Revisión final", "",
          "Archivos revisados: %d. Errores: 0. Avisos: %d." % (len(COMPAT_INFORME), len(avisos)), ""]
    for a in avisos:
        t.append("- AVISO `%s` línea %d: %s" % a)
    open(os.path.join(BASE, "COMPATIBILIDAD.md"), "w", encoding="utf-8").write("\n".join(t) + "\n")


def construir_zip():
    ruta = os.path.join(BASE, "GeoMar_bundle.zip")
    with zipfile.ZipFile(ruta, "w", zipfile.ZIP_DEFLATED) as z:
        for raiz, _d, archivos in os.walk(BUNDLE):
            for a in sorted(archivos):
                p = os.path.join(raiz, a)
                z.write(p, os.path.relpath(p, BASE))
        for a in ("INSTALAR.bat", "DESINSTALAR.bat", "LEEME_INSTALACION.txt"):
            z.write(os.path.join(BASE, "instaladores", a), a)
    return ruta


def main():
    if os.path.isdir(BUNDLE):
        shutil.rmtree(BUNDLE)
    os.makedirs(os.path.join(CONT, "Iconos"))
    mapa, dueño, bitacora = construir_lisp()
    # Plantillas (Excel del generador de bacheo, etc.)
    shutil.copytree(os.path.join(FUENTE, "plantillas"), os.path.join(CONT, "Plantillas"))
    construir_cargador(mapa)
    construir_instalador()
    for nombre in ("MEMO_Cargador.lsp", "GeoMar_Instalar.lsp"):
        ruta = os.path.join(CONT, nombre)
        if os.path.exists(ruta):
            COMPAT_INFORME.append((nombre, [], compat.revisar(open(ruta, encoding="latin-1").read())))
    errores = [(d, l, m) for d, _n, avs in COMPAT_INFORME for l, nivel, m in avs if nivel == "ERROR"]
    if errores:
        raise SystemExit("Compatibilidad AutoCAD/ZWCAD:\n" + "\n".join("  %s L%d: %s" % e for e in errores))
    construir_informe_compat()
    todos = [c for c in cat.COMANDOS if c in set(dueño) | set(cat.COMANDOS_CARGADOR)]
    faltan = sorted(set(dueño) - set(cat.COMANDOS))
    if faltan:
        raise SystemExit("Comandos sin describir en catalogo.COMANDOS: %s" % faltan)
    iconos.generar(todos, cat, os.path.join(CONT, "Iconos"), nombre_icono)
    en_menu = construir_cuix(dueño)
    construir_mnu_zwcad(dueño)
    construir_package()
    construir_leeme(mapa)
    construir_pruebas()
    z = construir_zip()
    print("Archivos LISP: %d   Comandos: %d   En menú: %d" % (len(mapa), len(dueño) + len(cat.COMANDOS_CARGADOR), len(en_menu)))
    print("Parches:")
    print("\n".join(bitacora))
    avisos = [(d, l, m) for d, _n, avs in COMPAT_INFORME for l, nivel, m in avs if nivel == "AVISO"]
    print("Compatibilidad AutoCAD/ZWCAD: 0 errores, %d avisos (ver COMPATIBILIDAD.md)" % len(avisos))
    for a in avisos:
        print("  AVISO %s L%d: %s" % a)
    print("Bundle: %s\nZIP:    %s" % (BUNDLE, z))


if __name__ == "__main__":
    main()
