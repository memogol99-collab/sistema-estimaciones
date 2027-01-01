# -*- coding: utf-8 -*-
"""
Catálogo único del MemoPRO.

Es la "fuente de verdad": de aquí se generan el cargador (autoload), el menú
CUIX con fichas, los iconos y la tabla de comandos de la documentación.
Para agregar un LISP nuevo basta con:
  1. Agregarlo a ARCHIVOS (origen -> destino).
  2. Describir sus comandos en COMANDOS.
  3. Colocar los comandos en FICHAS (cinta y menú desplegable).
  4. Ejecutar:  python construir_bundle.py
"""

# ---------------------------------------------------------------------------
# Archivos que se incluyen en el sistema
#   origen  : ruta relativa dentro de autocad/originales/MEMO_SISTEMA
#   destino : ruta relativa dentro de Contents/LISP del bundle
#   parches : lista de correcciones a aplicar (ver construir_bundle.py)
# ---------------------------------------------------------------------------
ARCHIVOS = [
    # --- Estimaciones / Conceptos -----------------------------------------
    ("LISP_Estimaciones/Conceptos Obras Publicas ( COP ).lsp", "Estimaciones/COP_ConceptosObrasPublicas.lsp", ["prefijo:cop", "portapapeles:5", "cfg-cop"]),
    ("LISP_Estimaciones/Conceptos Asipona ( ASI ).lsp",        "Estimaciones/ASI_ConceptosAsipona.lsp",      ["prefijo:asi", "portapapeles:7", "cfg-asi"]),
    ("LISP_Estimaciones/Conceptos SSA ( CSSA ).lsp",           "Estimaciones/CSSA_ConceptosSSA.lsp",         ["prefijo:cssa", "portapapeles:4", "cfg-cssa"]),
    ("LISP_Estimaciones/Limpiar Conceptos ( LC ).lsp",         "Estimaciones/LC_LimpiarConceptos.lsp",       ["renombrar:LC=LCO"]),
    ("LISP_Estimaciones/CAD a JPG  ( IJPG ).LSP",              "Estimaciones/IJPG_CadAJpg.lsp",              ["compat-ijpg"]),
    # --- Bacheo ------------------------------------------------------------
    # --- Bacheo: TODO en un solo LISP -----------------------------------
    ("@combinar", "Bacheo/MEMO_Bacheo.lsp", [
        ("LISP_Estimaciones/RectanguloSnap ( RS ).lsp",       "Bacheo/RS_RectanguloSnap.lsp",       ["renombrar:CC=RSC", "rs-libre", "compat-rs"]),
        ("LISP_Estimaciones/RenumerarRectangulos ( RV ).lsp", "Bacheo/RV_RenumerarRectangulos.lsp", ["renombrar:RV=BNUM"]),
        ("LISP_Estimaciones/COTAR_BACHES  (COTB ).lsp",       "Bacheo/COTB_CotarBaches.lsp",        []),
        ("LISP_Estimaciones/ExportaRectangulos ( EXR ).lsp",  "Bacheo/EXR_ExportaRectangulos.lsp",  ["cfg-espesor", "renombrar:EXR=EXRCSV"]),
        ("@fuente/BACHEO_EXR_Excel.lsp",                      "Bacheo/EXR_GeneradorExcel.lsp",      []),
        ("@fuente/BACHEO_HR.lsp",                             "Bacheo/HR_Sombreado.lsp",            []),
        ("LISP_Estimaciones/BorrarTextoEnRect.lsp",           "Bacheo/BTR_BorrarTextoEnRect.lsp",   []),
    ]),
    # --- Secciones / Áreas -------------------------------------------------
    ("LISP_Secciones/Elevacion ( EL ).lsp",                    "Secciones/EL_Elevacion.lsp",                 ["renombrar:EL=ELTN"]),
    ("LISP_Secciones/Cambia Numeros x 00.00 ( R00 ).LSP",      "Secciones/R00_CambiaNumeros.lsp",            []),
    ("@fuente/MEMO_Areas.lsp",                                "Secciones/MEMO_Areas.lsp",                   []),   # MAREA HA AC AS CAS (nuevo)
    ("@fuente/EA_ExportarEstArea.lsp",                         "Secciones/EA_ExportarEstArea.lsp",           []),   # v7.1 corregida (original en originales/)
    # --- Textos ------------------------------------------------------------
    ("LISP_Textos/CT-Toolbox.lsp",                             "Textos/CT_Toolbox.lsp",                      ["renombrar:CT=CTB"]),
    ("LISP_Textos/Cambia Texto ( CTT ).lsp",                   "Textos/CTT_CambiaTexto.lsp",                 ["renombrar:CTT=CTX", "ctx-portapapeles"]),
    ("LISP_Textos/Alinear Texto ( ALIT ).lsp",                 "Textos/ALIT_AlinearTexto.lsp",               []),
    ("LISP_Textos/Pendiente ( PTE ).lsp",                      "Textos/PTE_Pendiente.lsp",                   ["compat-pte"]),
    ("LISP_Textos/MayMin ( UL ).lsp",                          "Textos/UL_MayMin.lsp",                       []),
    ("LISP_Textos/PrefijoSufijo ( PS ).lsp",                   "Textos/PS_PrefijoSufijo.lsp",                []),
    ("LISP_Textos/Rot-Text ( RTT ).lsp",                       "Textos/RTT_RotarTexto.lsp",                  []),
    ("LISP_Textos/Suma Valores Textos ( ST ).lsp",             "Textos/ST_SumaTextos.lsp",                   []),
    ("LISP_Textos/Texto_Alto_Ancho.lsp",                       "Textos/CTAF_TextoAltoAncho.lsp",             []),
    ("LISP_Textos/Coordenadas_a_texto ( CORM ).lsp",           "Textos/CORM_CoordenadasATexto.lsp",          ["corm-princ"]),
    # --- Hatch -------------------------------------------------------------
    ("LISP_Hatch/SeparaHatch ( SPH ).lsp",                     "Hatch/SPH_SeparaFusionaHatch.lsp",           ["compat-sph"]),
    ("LISP_Hatch/Crear Hatch Similar ( CHS ).lsp",             "Hatch/CHS_HatchSimilar.lsp",                 ["compat-chs"]),
    # --- Vistas / Layouts --------------------------------------------------
    ("LISP_VistasLayout/Crear Vistas ( CV ).lsp",              "VistasLayout/CV_CrearVistas.lsp",            []),
    ("LISP_VistasLayout/Restaurar Vistas ( AV ).lsp",          "VistasLayout/AV_GuardarRestaurarVistas.lsp", ["compat-av"]),
    ("LISP_VistasLayout/Borrar Vistas ( BV ).lsp",             "VistasLayout/BV_BorrarVistas.lsp",           ["prefijo:bv"]),
    ("LISP_VistasLayout/ClonLayout ( CL ).lsp",                "VistasLayout/CL_ClonarLayout.lsp",           ["renombrar:CL=CLO"]),
    ("LISP_VistasLayout/Configurar Layouts  ( CFTL ).lsp",     "VistasLayout/CFTL_ConfigurarLayouts.lsp",    []),
    ("LISP_VistasLayout/SuprimirLayouts ( SL ).lsp",           "VistasLayout/SL_SuprimirLayouts.lsp",        ["prefijo:sl"]),
    # --- Topografía --------------------------------------------------------
    ("LISP_Topografia/Importar PUNTOS ( ICE ).lsp",            "Topografia/ICE_ImportarPuntos.lsp",          []),
    ("LISP_Topografia/Ptos Civil a Capas ( PCC ).lsp",         "Topografia/PCC_PuntosCivilACapas.lsp",       []),
    ("LISP_Topografia/UnirPuntosPol ( UPP ).lsp",              "Topografia/UPP_UnirPuntosPol.lsp",           ["compat-upp"]),
    ("LISP_Topografia/Malla_PUNTOS  ( MALLA ).lsp",            "Topografia/MP_MallaPuntos.lsp",              ["quitar-mp", "malla-entrecurvas", "malla-puntos-tin", "tabla-color", "malla-exportar"]),
    ("LISP_Topografia/Exportar_Coord_POL ( X-Y ).lsp",         "Topografia/XY_ExportarCoordPol.lsp",         ["getfiled-c"]),
    ("LISP_Topografia/ColorearPorElevacion.lsp",               "Topografia/CPEC_ColorearPorElevacion.lsp",   ["tabla-color"]),
    ("LISP_Topografia/Curvas_Nivel ( CCN ).lsp",               "Topografia/CCN_CurvasNivel.lsp",             ["ccn-hcf"]),   # 3.2.15: COLZ, tablas .HCF de HYPACK
    ("LISP_Topografia/Elevación_Curvas_Nivel  ( ECN ).lsp",    "Topografia/ECN_ElevacionCurvas.lsp",         ["tabla-color"]),
    ("LISP_Topografia/Borra_pol ( BPOL ).lsp",                 "Topografia/BPOL_BorraPol.lsp",               ["bpol-error"]),
    ("@fuente/TOPO_CLIPIT.lsp",                               "Topografia/CLIPIT.lsp",                      []),   # corregido (original en originales/)
    ("@fuente/ORTO_Ortofotos.lsp",                            "Topografia/ORTO_Ortofotos.lsp",              []),   # 3.2.13: IORTO, RORTO (GDAL de QGIS u OSGeo4W)
    # --- Batimetría / Nube de puntos --------------------------------------
    ("LISP_Batimetria/XYZ-Tools  ( IXYZ ).lsp",                "Batimetria/XYZ_Tools.lsp",                   ["xyz-dibujo", "tabla-color", "xyz-separar"]),
    ("@fuente/PIT_PuntoInsTexto.lsp",                         "Batimetria/PIT_PuntoInsTexto.lsp",           []),   # 3.2.20: PIT 6.0
    ("LISP_NubePuntos/perfil_transversal.lsp",                 "Batimetria/PERFIL_Transversal.lsp",          ["getfiled-c"]),
    ("@fuente/BNP_BordesNube.lsp",                            "Batimetria/BNP_BordesNube.lsp",              []),   # 3.2.12 (lleva su copia de la red de MEMO_MallaTIN)
    ("@fuente/HYP_LineasBordes.lsp",                          "Batimetria/HYP_LineasBordes.lsp",            []),   # 3.2.16: líneas .LNW y bordes .BRD de HYPACK
    ("@fuente/ESON_EtiquetarSondajes.lsp",                    "Batimetria/ESON_EtiquetarSondajes.lsp",      []),   # GeoMar 4.0: etiquetar sondajes
    ("@fuente/RSON_ReducirSondajes.lsp",                      "Batimetria/RSON_ReducirSondajes.lsp",        []),   # 3.2.18: reducir sondajes dibujados
    ("@fuente/TCOLOR_TablaColores.lsp",                       "Batimetria/TCOLOR_TablaColores.lsp",         []),   # 3.2.19: tabla de colores para todos
    # --- Bloques -----------------------------------------------------------
    ("LISP_Bloques/Insertar Bloques en Capa ( IBC ).lsp",      "Bloques/IBC_BloquesEnCapa.lsp",              ["compat-ibc"]),
    ("LISP_Bloques/Insertar Bloques en Capa ( IBCZ ).lsp",     "Bloques/IBCZ_BloquesEnCapaEscala.lsp",       ["renombrar:PV=IBPV", "renombrar:TM=IBTM", "compat-ibcz"]),
    ("LISP_Bloques/Insetar Bloques Multiples ( IBM ).lsp",     "Bloques/IBM_BloquesMultiples.lsp",           []),
    # --- Comandos unificados (código nuevo, en autocad/fuente) -----------
    ("@fuente/MEMO_Unificados.lsp",                            "Sistema/MEMO_Unificados.lsp",                []),
]

# LISP con su propia copia de la red de triángulos de fuente/MEMO_MallaTIN.lsp
# (prefijo): el generador se detiene si la copia no es igual a la de la malla
# (se actualiza con herramientas/copiar_tin.py).
COPIAS_TIN = {"@fuente/BNP_BordesNube.lsp": "bnt"}

# Mensaje único de carga de los archivos combinados
MENSAJE_COMBINADO = {
    "Bacheo/MEMO_Bacheo.lsp": "RS, BNUM, COTB, EXR, EXRCSV, HR, BTR, RSC, AEC, RC2, RSHATCH, RS-CONFIG, VERLISTA, VERXDATA, AXD (MBACHEO = flujo guiado)",
}

# Encabezado (qué hace cada comando) al inicio de los archivos combinados
ENCABEZADO_COMBINADO = {
    "Bacheo/MEMO_Bacheo.lsp": """MEMO_Bacheo.lsp  -  MemoPRO  -  Todos los comandos de BACHEO en un archivo

 FLUJO NORMAL:  RS -> BNUM -> COTB -> HR -> EXR
 (MBACHEO, en MEMO_Unificados, guía estos pasos uno tras otro)

 DIBUJO
   RS         Dibuja un bache: 2 puntos dan el LARGO y la dirección; el
              ANCHO se da con UN punto (o tecleando la distancia). Medidas
              libres (sin redondeo). Pone número, cotas por fuera, hatch
              individual y guarda número/largo/ancho en XDATA.
   RS-CONFIG  Configura patrón, escala, ángulo, color y capa del hatch de RS.
   RSHATCH    Vuelve a aplicar el hatch de RS a polilíneas existentes.
   HR         Sin preguntas: sombreado SÓLIDO con 70 % de transparencia a
              todos los baches (o a los preseleccionados); reemplaza los
              sombreados anteriores de HR (capa SOMBREADOS_RECTANGULOS).

 NUMERACIÓN Y COTAS
   BNUM       Renumera los baches seleccionados por vecino más cercano
              (antes RV, que chocaba con AutoCAD). RENUMERARVECINO = igual.
   COTB       Anota largo x ancho de cada bache (capa GEOMETRIA_RECTANGULOS).
   RSC        Crea una cota con 2 decimales en el estilo de RS.
   AEC        Actualiza el estilo de cota que usa RS.
   RC2        Redondea a 2 decimales cotas ya dibujadas.
   BTR        Borra los textos que quedan dentro de los baches seleccionados.

 EXPORTAR
   EXR        Llena el formato "Generador de Bacheo" de Excel (plantilla
              Plantillas/Formato_Generador_Bacheo.xlsx del menú): No., LARGO
              y ANCHO, 22 baches por columna y 5 columnas por bloque; área,
              volumen y acumulados los calculan las fórmulas. Pide el nombre
              de la calle y dónde guardar. Espesor: MEMO_CONFIG >
              BACHEO_ESPESOR. Sin Excel o sin plantilla -> CSV.
   EXRCSV     Exportación anterior a CSV (número, largo, ancho, área,
              volumen y acumulado).

 CONSULTA / DATOS
   VERLISTA   Lista en la línea de comandos los baches en memoria.
   VERXDATA   Muestra el XDATA (número, largo, ancho) de los seleccionados.
   AXD        Asigna XDATA a rectángulos dibujados sin RS (para EXR).
""",
}

# Biblioteca común: se carga al abrir cada dibujo (no bajo demanda).
BIBLIOTECA = ("@fuente/MEMO_Lib.lsp", "Sistema/MEMO_Lib.lsp")

# Comandos renombrados por chocar con alias del acad.pgp del usuario.
RENOMBRADOS = {
    "EL": ("ELTN", "ELIPSE"), "RV": ("BNUM", "REVOLUCION"), "CC": ("RSC", "CERRARCINTA"),
    "PV": ("IBPV", "PTOVISTA"), "TM": ("IBTM", "TILEMODE"), "CL": ("CLO", "LINEACENTRO"),
    "LC": ("LCO", "LINEACENTRO"), "CT": ("CTB", "TXTC / CTABLESTYLE"), "CTT": ("CTX", "ADMATRB"),
    "MP": ("(eliminado; use MLL)", "EMPALME"),
}

# Mensajes de carga que mencionan el nombre viejo (texto exacto -> nuevo).
MENSAJES = {
    "Bacheo/RS_RectanguloSnap.lsp": [("|  CC       - Crear cotas", "|  RSC      - Crear cotas")],
    "Bacheo/RV_RenumerarRectangulos.lsp": [("RENUMERARVECINO (o RV) - Renumerar", "RENUMERARVECINO (o BNUM) - Renumerar")],
    "Secciones/EL_Elevacion.lsp": [("Comando EL cargado", "Comando ELTN cargado")],
    "Estimaciones/LC_LimpiarConceptos.lsp": [('"\\n  LC - Eliminar', '"\\n  LCO - Eliminar')],
    "Textos/CT_Toolbox.lsp": [("Comando: CT (di", "Comando: CTB (di")],
    "Bloques/IBCZ_BloquesEnCapaEscala.lsp": [('"\\n  PV            - Inserta', '"\\n  IBPV          - Inserta'),
                                            ('"\\n  TM            - Inserta', '"\\n  IBTM          - Inserta')],
    "Estimaciones/COP_ConceptosObrasPublicas.lsp": [("COP5 - Crear tabla completa", "COP  - Crear tabla completa")],
    "Topografia/XY_ExportarCoordPol.lsp": [("Ejecute EXPORCOOR para comenzar", "Ejecute X-Y para comenzar")],
    "VistasLayout/BV_BorrarVistas.lsp": [("Rutina LVA cargada. Escribe LVA para", "Comando BV cargado. Escribe BV para")],
    "VistasLayout/CL_ClonarLayout.lsp": [("Comando ClonLayout cargado. Ejecute ClonLayout para", "Comando CLO cargado. Ejecute CLO para")],
    "VistasLayout/AV_GuardarRestaurarVistas.lsp": [('"\\nAG - Guardar vista', '"\\nGV - Guardar vista')],
    "VistasLayout/SL_SuprimirLayouts.lsp": [("EliminarLayouts - Escribe ELIMINARLAYOUTS o EL para", "SL - Escribe SL para")],
    "Textos/CTT_CambiaTexto.lsp": [("Comandos cargados: CTE", "Comando CTX cargado (Enter = usar el texto copiado)")],
    "Topografia/MP_MallaPuntos.lsp": [("- MP / MLL         : Alias", "- MLL              : Alias"),
                                     ("Use MALLA-PUNTOS, MP o MLL", "Use MALLA-PUNTOS o MLL")],
}

# ---------------------------------------------------------------------------
# Compatibilidad AutoCAD/ZWCAD en inglés y español (herramientas/compat.py)
# Llamadas que el verificador marca como AVISO pero que ya se revisaron a
# mano y son correctas en todos los idiomas.  destino: (fragmentos,)
# Cada fragmento es un trozo del texto de la llamada (sin distinguir
# mayúsculas) que basta para identificarla.
# ---------------------------------------------------------------------------
COMPAT_REVISADO = {
}

# ---------------------------------------------------------------------------
# Configuración (MEMO_CONFIG).  CLAVE: (defecto, descripción, tipo, opciones)
# ---------------------------------------------------------------------------
CONFIG = [
    ("TABLA_PORTAPAPELES", "SI",      "Tablas: tomar datos del portapapeles (SI/NO/PREGUNTAR)", "TXT", "SI,NO,PREGUNTAR"),
    ("DESHACER_AGRUPADO",  "SI",      "Un solo Deshacer por comando y restaurar variables con ESC", "TXT", "SI,NO"),
    ("COP_ANCHO_NO",       "0.5",     "COP: ancho columna No.", "NUM", ""),
    ("COP_ANCHO_CODIGO",   "4.6641",  "COP: ancho No.+Código", "NUM", ""),
    ("COP_ANCHO_CONCEPTO", "21.1083", "COP: ancho Concepto", "NUM", ""),
    ("COP_ANCHO_UNIDAD",   "2.0596",  "COP: ancho Unidad", "NUM", ""),
    ("COP_ANCHO_PRECIO",   "2.0596",  "COP: ancho Precio", "NUM", ""),
    ("ASI_ANCHO_NO",       "0.9841",  "ASI: ancho No.", "NUM", ""),
    ("ASI_ANCHO_CODIGO",   "1.7887",  "ASI: ancho Código", "NUM", ""),
    ("ASI_ANCHO_DESCRIPCION", "14.8620", "ASI: ancho Descripción", "NUM", ""),
    ("ASI_ANCHO_UNIDAD",   "1.1700",  "ASI: ancho Unidad", "NUM", ""),
    ("ASI_ANCHO_PU",       "1.7250",  "ASI: ancho P.U.", "NUM", ""),
    ("ASI_ANCHO_CANTIDAD", "1.6997",  "ASI: ancho Cantidad", "NUM", ""),
    ("ASI_ANCHO_IMPORTE",  "1.9849",  "ASI: ancho Importe", "NUM", ""),
    ("CSSA_ANCHO_TOTAL",   "24.0964", "CSSA: ancho total de la tabla", "NUM", ""),
    ("BACHEO_ESPESOR",     "0.10",    "Bacheo: espesor para volumen en EXR (m)", "NUM", ""),
    ("BACHEO_CALLE",       "",        "Bacheo: última calle usada en EXR", "TXT", ""),
    ("MALLA_METODO",       "ENTRECURVAS", "Malla desde curvas: ENTRECURVAS (nuevo) o IDW (anterior)", "TXT", "ENTRECURVAS,IDW"),
    ("MALLA_RADIO",        "0",       "Malla desde curvas: distancia máx. de búsqueda (0 = automática)", "NUM", ""),
    ("MALLA_CURVA_CERO",   "NO",      "Malla: usar curvas y puntos con elevación 0 (SI para batimetría)", "TXT", "SI,NO"),
    ("MALLA_LADO_MAX",     "0",       "Malla desde puntos: lado máximo de los triángulos (0 = sin límite)", "NUM", ""),
    ("MALLA_RELLENO_TALUD", "50",     "Malla rellenando hasta el borde: porcentaje en talud desde donde termina la interpolación (negativo = baja; también en el cuadro de MLL)", "NUM", ""),
    ("MALLA_ARROYO_TRAMO", "0",       "Malla siguiendo un arroyo: largo de un tramo sin puntos para proyectarlo (0 = automático: 30 m o 3 anchos)", "NUM", ""),
    ("MALLA_ARROYO_DIST",  "0",       "Malla siguiendo un arroyo: distancia máx. por fuera del polígono para tomar un punto como de la orilla (0 = automática)", "NUM", ""),
    ("MALLA_ARROYO_FONDO", "10",      "Malla siguiendo un arroyo: de orilla a orilla baja hacia el centro (%) (0 = recto; también en el cuadro de MLL)", "NUM", ""),
    ("EA_ASIGNACION",      "RECUADRO", "EA: asignar áreas por RECUADRO de sección o CERCANO", "TXT", "RECUADRO,CERCANO"),
    ("EA_CAPA_RECUADRO",   "*",       "EA: capa(s) de los recuadros de sección (* = todas)", "TXT", ""),
    ("EA_TIPOS_CORTE",     "CORTE,EXCAVACION,DESMONTE", "EA resumen: tipos que son CORTE", "TXT", ""),
    ("EA_TIPOS_RELLENO",   "RELLENO,TERRAPLEN,NUCLEO,CORAZA,SUBRASANTE", "EA resumen: tipos que son RELLENO", "TXT", ""),
    ("EA_COEF_ABUND",      "1.00",    "EA resumen: coeficiente de abundamiento del corte", "NUM", ""),
    ("EA_TIPO_SUBBASE", '*SUBBASE*,*SUB-BASE*,*SUB BASE*', "EA: patrón de texto/capa del tipo SUBBASE", "TXT", ""),
    ("EA_TIPO_SUBRASANTE", '*SUBRASANTE*,*SUB-RASANTE*', "EA: patrón de texto/capa del tipo SUBRASANTE", "TXT", ""),
    ("EA_TIPO_CARPETA", '*CARPETA*', "EA: patrón de texto/capa del tipo CARPETA", "TXT", ""),
    ("EA_TIPO_EXCAVACION", '*EXCAVACION*,*EXCAVACIÓN*', "EA: patrón de texto/capa del tipo EXCAVACION", "TXT", ""),
    ("EA_TIPO_DESMONTE", '*DESMONTE*', "EA: patrón de texto/capa del tipo DESMONTE", "TXT", ""),
    ("EA_TIPO_TERRAPLEN", '*TERRAPLEN*,*TERRAPLÉN*', "EA: patrón de texto/capa del tipo TERRAPLEN", "TXT", ""),
    ("EA_TIPO_RELLENO", '*RELLENO*', "EA: patrón de texto/capa del tipo RELLENO", "TXT", ""),
    ("EA_TIPO_CORAZA", '*CORAZA*', "EA: patrón de texto/capa del tipo CORAZA", "TXT", ""),
    ("EA_TIPO_NUCLEO", '*NUCLEO*,*NÚCLEO*', "EA: patrón de texto/capa del tipo NUCLEO", "TXT", ""),
    ("EA_TIPO_ARENA", '*ARENA*', "EA: patrón de texto/capa del tipo ARENA", "TXT", ""),
    ("EA_TIPO_CORTE", '*CORTE*', "EA: patrón de texto/capa del tipo CORTE", "TXT", ""),
    ("EA_TIPO_AFINE", '*AFINE*', "EA: patrón de texto/capa del tipo AFINE", "TXT", ""),
    ("EA_TIPO_BASE", '*BASE*', "EA: patrón de texto/capa del tipo BASE", "TXT", ""),
    ("AREA_ULTIMO",        "HA",      "MAREA: última herramienta usada", "TXT", "HA,AH,AC,AS,CAS,EA"),
    ("AREA_ESCRITURA",     "NUMERO",  "Áreas: NUMERO (cambia sólo el número) o COMPLETO", "TXT", "NUMERO,COMPLETO"),
    ("AREA_PREFIJO",       "A=",      "Áreas: prefijo del texto completo", "TXT", ""),
    ("AREA_SUFIJO",        "m2",      "Áreas: sufijo (NINGUNO = sin sufijo)", "TXT", ""),
    ("AREA_PREF_TIPO",     "SI",      "Áreas: prefijo AREA DE <TIPO>= si se conoce el tipo", "TXT", "SI,NO"),
    ("AREA_MAYUSCULAS",    "NO",      "Áreas: texto completo en mayúsculas", "TXT", "SI,NO"),
    ("AREA_DECIMALES",     "2",       "Áreas y EA: decimales del área", "NUM", ""),
    ("AREA_MOVER_CAPA",    "NO",      "Áreas: pasar el texto a la capa del hatch", "TXT", "SI,NO"),
    ("AREA_DIST_MAX",      "50",      "Áreas y EA: distancia máx. texto-hatch (sin recuadro)", "NUM", ""),
    ("AREA_ALTURA_TEXTO",  "0.15",    "CAS: altura de texto", "NUM", ""),
    ("TABLA_ULTIMO",       "Obras",   "MTABLA: último formato usado", "TXT", ""),
]

# Archivos que se dejan FUERA a propósito (quedan en /originales) y por qué.
EXCLUIDOS = {
    "LISP_Secciones/Area Pref Guard ( HA ).lsp": "Reemplazado por MEMO_Areas.lsp (HA y MAREA). HA2/HAPREF/HARESET/HAINFO quedan como opciones de MAREA.",
    "LISP_Secciones/Area_m2 ( AM2 ).lsp": "AM2 hacía lo mismo que HA con otro formato: ahora es una opción de MAREA (sufijo ' m²').",
    "LISP_Secciones/Extraer Area de Hatch ( AH ).lsp": "AH/AH2 ahora usan el motor de etiquetado de EA (recuadros, tipos, sin escribir CORTE por defecto).",
    "LISP_Secciones/Extraer Area de Cont ( AC ).LSP": "Reescrito en MEMO_Areas.lsp: ya no enciende todas las capas y descuenta islas.",
    "LISP_Secciones/Area_Secc 3P( AS ).lsp": "Reescrito en MEMO_Areas.lsp: cualquier número de vértices.",
    "LISP_Estimaciones/Comp_Area_Secc ( CAS ).lsp": "Reescrito en MEMO_Areas.lsp: geometría corregida; QA era idéntico a CAS.",
    "LISP_Secciones/Area Pref Nuevo ( HA2 ).lsp": "Copia idéntica byte a byte de 'Area Pref Guard ( HA )'.",
    "LISP_Secciones/HAEA.lsp": "Versión 5.2 superada por EA v7.0 (mismos comandos EA/HA/HAEA). Además cambiaba el *error* global de AutoCAD al cargar.",
    "LISP_Hatch/Fusionar Hatch ( FH ).lsp": "FUSIONHATCH/FH ya vienen incluidos dentro de SeparaHatch ( SPH ).",
    "LISP_VistasLayout/Guardar Vistas ( GV ).lsp": "GV ya viene incluido dentro de Restaurar Vistas ( AV ).",
    "LISP_Textos/Coordenadas_a_texto ( COR ).lsp": "Versión anterior; CORM (versión mejorada 2024) define COR, COR2 y CORM. Sólo se pierde CORA.",
    "LISP_NubePuntos/Procesa-XYZ  ( PZ ).lsp": "Superado por XYZ-Tools 2.6.2 (incluye PZ y P-Z). Buscaba un Procesa-XYZ.dcl que no existe y armaba mal la ruta (sin '\\').",
    "LISP_NubePuntos/perfil_dialog.dcl": "No se usa: PERFIL genera su propio DCL temporal.",
}

# Comandos que existen idénticos en más de un archivo (permitido).
DUPLICADOS_PERMITIDOS = {
    # LIMPIARTABLA es idéntico en COP y ASI; se carga desde COP.
    "LIMPIARTABLA": "Estimaciones/COP_ConceptosObrasPublicas.lsp",
}

# Comandos de prueba/depuración: se cargan pero no aparecen en el menú.
OCULTOS = {"XYZTEST", "CCNTEST", "ST-TEST", "HARESET"}

# ---------------------------------------------------------------------------
# Categorías -> color del icono
# ---------------------------------------------------------------------------
CATEGORIAS = {
    "conceptos":  ("Conceptos",   "#1F6FB2"),
    "bacheo":     ("Bacheo",      "#D9730D"),
    "secciones":  ("Secciones",   "#2E8B57"),
    "areas":      ("Áreas",       "#3C9D5D"),
    "imagen":     ("Imagen",      "#6A4C93"),
    "textos":     ("Textos",      "#C0392B"),
    "coord":      ("Coordenadas", "#A93226"),
    "hatch":      ("Hatch",       "#8E6E3B"),
    "vistas":     ("Vistas",      "#34495E"),
    "layouts":    ("Layouts",     "#4A6076"),
    "puntos":     ("Puntos",      "#138D75"),
    "curvas":     ("Curvas",      "#117864"),
    "xyz":        ("Batimetría",  "#1F618D"),
    "hypack":     ("HYPACK",      "#1A5276"),
    "perfil":     ("Perfiles",    "#2874A6"),
    "edicion":    ("Edición",     "#5D6D7E"),
    "bloques":    ("Bloques",     "#7D3C98"),
    "memo":       ("MEMO",        "#212F3D"),
}

# ---------------------------------------------------------------------------
# Nombres GeoMar (GM + dos letras): el menú, la cinta y la ayuda usan éstos;
# el cargador define cada uno como atajo al comando de antes (ver nombres_gm.py).
from nombres_gm import NOMBRES as NOMBRES_GM  # noqa: E402
from nombres_gm import RET as _RET  # noqa: E402
# 4.0: comandos repetidos (el mismo que otro): sin nombre GM y fuera del menú
REPETIDOS = {r for r, _o in _RET}


def gm(c):
    """Nombre GeoMar de un comando (o el mismo si no tiene)."""
    return NOMBRES_GM.get(c, c)


# ---------------------------------------------------------------------------
# Comandos:  COMANDO -> (etiqueta corta, descripción/tooltip, glifo, categoría)
# ---------------------------------------------------------------------------
COMANDOS = {
    # Conceptos
    "COP":          ("Obras Públicas",   "Tabla de conceptos de 5 columnas (No. | Código | Concepto | Unidad | Precio). Lee lo copiado en Excel (portapapeles).", "tabla", "conceptos"),
    "ASI":          ("Asipona",          "Tabla de conceptos de 7 columnas (No. | Código | Descripción | Unidad | P.U. | Cantidad | Importe) con total. Lee el portapapeles.", "tabla", "conceptos"),
    "CSSA":         ("SSA",              "Tabla de conceptos formato SSA (No. | Concepto | Unidad | Cantidad) con recuadros. Lee el portapapeles.", "tabla", "conceptos"),
    "LCO":          ("Limpiar conceptos","Borra TEXT y MTEXT de la capa CONCEPTOS.", "limpiar", "conceptos"),
    "LIMPIARTABLA": ("Limpiar tabla",    "Borra textos de las capas CONCEPTOS y ENCABEZADOS (tablas COP/ASI).", "limpiar", "conceptos"),
    "LIMPIARCSSA":  ("Limpiar SSA",      "Borra los elementos creados por CSSA.", "limpiar", "conceptos"),
    # Bacheo
    "RS":           ("Rectángulo",       "Dibuja rectángulos (baches) de cualquier medida, con cotas por fuera y hatch individual en capa Hatch_Bache.", "rect", "bacheo"),
    "BNUM": ("Renumerar",        "Renumera los rectángulos seleccionados por vecino más cercano.", "renum", "bacheo"),
    "RENUMERARVECINO": ("Renumerar vecino", "Igual que BNUM.", "renum", "bacheo"),
    "COTB":         ("Cotar baches",     "Anota largo y ancho de cada rectángulo en la capa GEOMETRIA_RECTANGULOS.", "cota", "bacheo"),
    "EXR":          ("Generador Excel",  "Llena el formato Generador de Bacheo (Excel): No., largo y ancho en bloques de 5 columnas x 22; área, volumen y acumulados por fórmula.", "export", "bacheo"),
    "EXRCSV":       ("Exportar CSV",     "Exportación anterior a CSV: número, largo, ancho, área, volumen y acumulado.", "export", "bacheo"),
    "HR":           ("Sombrear baches", "Sin preguntas: sombreado SÓLIDO al 70% de transparencia en todos los baches (reemplaza los anteriores).", "hatch", "bacheo"),
    "BTR":          ("Borrar textos",    "Borra los textos que quedan dentro de los rectángulos seleccionados.", "borrar", "bacheo"),
    "RSHATCH":      ("Re-hatch",         "Vuelve a aplicar el hatch a polilíneas existentes.", "hatch", "bacheo"),
    "RS-CONFIG":    ("Config. RS",       "Configura patrón, escala, ángulo, color y capa del hatch de RS.", "engrane", "bacheo"),
    "RSC":          ("Cotas 2 dec.",     "Crea cotas con 2 decimales (estilo de RS).", "cota", "bacheo"),
    "AEC":          ("Estilo cota",      "Actualiza el estilo de cota usado por RS.", "cota", "bacheo"),
    "RC2":          ("Redondear cotas",  "Redondea cotas existentes a 2 decimales.", "cota", "bacheo"),
    "VERLISTA":     ("Ver lista",        "Muestra la lista de rectángulos en memoria.", "lista", "bacheo"),
    "VERXDATA":     ("Ver XDATA",        "Muestra el XDATA de los rectángulos.", "lista", "bacheo"),
    "AXD":          ("Asignar XDATA",    "Asigna XDATA (número, largo, ancho) a rectángulos existentes.", "lista", "bacheo"),
    # Secciones
    "ELTN":         ("Elevación T.N.",   "Coloca elevaciones de terreno natural en secciones (escala vertical 1:1000 o 1:100).", "elev", "secciones"),
    "CAS": ('Figuras con fórmula', 'Generador: triángulos, trapecios, rectángulos, círculos con su fórmula y el área total.', 'area', 'secciones'),
    "AS": ('Área terreno-corte', 'Área entre la línea de terreno y la de corte, con su fórmula por trapecios.', 'area', 'secciones'),
    "R00":          ("Números 00.00",    "Cambia números de los textos por 00.00 (conserva 'M2').", "renum", "secciones"),
    # Áreas
    "EA": ('Exportar áreas', 'Secciones: etiquetar por capa y exportar a Excel con hoja RESUMEN (cuadro de diálogo).', 'export', 'areas'),
    "HAEA-EXPORT":  ("Sólo exportar",    "Sólo exporta las áreas a Excel/CSV.", "export", "areas"),
    "HA": ('Área a texto', 'Hatch o área cerrada -> su texto, uno tras otro (Enter = terminar). Formato según MAREA.', 'area', 'areas'),
    "AC": ('Áreas contorno', 'Tocar dentro de los contornos y sumar por tipo (AC=, ACA=, AB=, ASR=, AT=); respeta tus capas.', 'area', 'areas'),
    "AH": ('Hatches a texto', 'Hatches seleccionados -> su texto del mismo tipo (motor de EA, por recuadro de sección).', 'hatch', 'areas'),
    # Imagen
    "IJPG":         ("CAD a JPG",        "Exporta el área seleccionada a imagen JPG/PNG con recorte exacto.", "imagen", "imagen"),
    "IJPG-EMF":     ("CAD a EMF",        "Exporta el área seleccionada a EMF vectorial sin bordes.", "imagen", "imagen"),
    "IJPG-PC3":     ("Trazador JPG",     "Configura el trazador PC3 para JPG/PNG.", "engrane", "imagen"),
    # Textos
    "CTB":          ("Copiar texto",     "Caja de herramientas de texto (diálogo con 6 herramientas).", "copiar", "textos"),
    "CTE":          ("Copia + estilo",   "Copia texto con opción de estilo.", "copiar", "textos"),
    "CTP":          ("Copia + prop.",    "Copia texto con propiedades (texto / todo / sólo rotación).", "copiar", "textos"),
    "IPT":          ("Igualar prop.",    "Iguala propiedades de texto.", "copiar", "textos"),
    "CTN":          ("Copia numerada",   "Copia texto con numeración automática (V-1, V-2, V-3...).", "renum", "textos"),
    "STV":          ("Sumar valor",      "Suma o resta un valor a textos numéricos.", "suma", "textos"),
    "CTX":          ("Cambiar texto",    "Cambia los textos seleccionados por un texto tecleado (Enter = usar el texto copiado).", "texto", "textos"),
    "ALIT":         ("Alinear",          "Alinea textos (TEXT/MTEXT) en vertical u horizontal.", "alinear", "textos"),
    "RTT":          ("Rotar texto",      "Rota textos sobre su punto medio.", "rotar", "textos"),
    "UL":           ("May/Min",          "Cambia entre mayúsculas y minúsculas.", "mayus", "textos"),
    "PS":           ("Prefijo/Sufijo",   "Agrega prefijo y/o sufijo a varios textos.", "prefijo", "textos"),
    "PREFSUFIND":   ("Pref/Suf indiv.",  "Agrega prefijo/sufijo texto por texto.", "prefijo", "textos"),
    "SETPREFSUF":   ("Config. Pref/Suf", "Establece los valores por defecto de PS.", "engrane", "textos"),
    "VERPREFSUF":   ("Ver Pref/Suf",     "Muestra los valores guardados de PS.", "info", "textos"),
    "LIMPIARPREFSUF": ("Limpiar Pref/Suf", "Limpia los valores guardados de PS.", "limpiar", "textos"),
    "ST":           ("Sumar textos",     "Suma los valores numéricos de los textos seleccionados.", "suma", "textos"),
    "PTE":          ("Pendiente",        "Rotula la pendiente entre dos puntos.", "pendiente", "textos"),
    "CTAF":         ("Alto/Ancho",       "Cambia altura y factor de ancho de textos.", "texto", "textos"),
    "CTAF2":        ("Alto/Ancho +",     "Cambia altura y factor de ancho con opciones.", "texto", "textos"),
    "CTF":          ("Factor ancho",     "Cambia sólo el factor de ancho de textos.", "texto", "textos"),
    # Coordenadas
    "CORM":         ("Coordenadas",      "Actualiza textos E/N/Z con las coordenadas de varios puntos.", "coord", "coord"),
    "COR":          ("Coord. punto",     "Actualiza textos con coordenadas (decimales y prefijo).", "coord", "coord"),
    "COR2":         ("Coord. rápida",    "Coordenadas rápido (3 decimales, con prefijo).", "coord", "coord"),
    # Hatch
    "FH":           ("Fusionar",         "Fusiona varios hatches en uno solo con el patrón de referencia.", "fusion", "hatch"),
    "FUSIONHATCH":  ("Fusionar hatch",   "Igual que FH.", "fusion", "hatch"),
    "SPH":          ("Separar",          "Separa un hatch compuesto en un hatch por frontera.", "separa", "hatch"),
    "SEPARAHATCH":  ("Separar hatch",    "Igual que SPH.", "separa", "hatch"),
    "CHS":          ("Hatch similar",    "Crea un hatch con las propiedades de otro.", "hatch", "hatch"),
    # Vistas
    "CV":           ("Crear vistas",     "Crea vistas en capa VISTAS a partir de puntos.", "vista", "vistas"),
    "GV":           ("Guardar vista",    "Guarda la vista actual con número o nombre.", "vista", "vistas"),
    "AV":           ("Activar vista",    "Restaura una vista guardada.", "vista", "vistas"),
    "BV":           ("Borrar vistas",    "Lista y borra vistas guardadas.", "borrar", "vistas"),
    # Layouts
    "CLO":          ("Clonar layout",    "Copia el layout activo N veces con prefijo.", "layout", "layouts"),
    "CFTL":         ("Config. layouts",  "Configura página de varios layouts a la vez (copiar de uno existente).", "engrane", "layouts"),
    "SL":           ("Suprimir layouts", "Elimina layouts seleccionados de una lista.", "borrar", "layouts"),
    # Puntos
    "ICE":          ("Importar puntos",  "Importa puntos desde TXT/CSV/XYZ con capas y etiquetas.", "import", "puntos"),
    "PCC":          ("Puntos a capas",   "Clasifica puntos y textos de CivilCAD en capas.", "capas", "puntos"),
    "UPP":          ("Unir puntos",      "Une puntos con una polilínea.", "poli", "puntos"),
    "UPPA":         ("Unir puntos (osnap)", "UPP con referencia a objetos automática (nodo, punto medio, intersección).", "poli", "puntos"),
    "PIT":          ("Punto en texto",   "Convierte cifras de sondaje escritas como texto (TEXT, MTEXT, bloques) en puntos con su Z: lee -18 36, 18,36 y el decimal más chico (en el mismo MTEXT o en un texto aparte); capa, color (o tabla TCOLOR), signo de profundidad, no duplica, selecciona lo que no pudo leer y exporta a XYZ.", "puntos", "puntos"),
    "MALLA-PUNTOS": ("Malla de puntos",  "Genera malla de puntos desde puntos con elevación (red de triángulos, también siguiendo un arroyo) o desde curvas de nivel, con coloreo y etiquetas.", "puntos", "puntos"),
    "MLL":          ("Malla (MLL)",      "Alias de MALLA-PUNTOS.", "puntos", "puntos"),
    "EXPORTAR-PUNTOS": ("Exportar puntos", "Exporta los puntos seleccionados (Enter = los de la malla) a XYZ con espacios para HYPACK, CSV o TXT, eligiendo la carpeta.", "export", "puntos"),
    "EXP":          ("Exportar (EXP)",   "Alias de EXPORTAR-PUNTOS.", "export", "puntos"),
    "X-Y":          ("Coord. polígono",  "Exporta las coordenadas X Y de una polilínea a TXT.", "export", "puntos"),
    "CPEC":         ("Puntos por Z",     "Colorea puntos AutoCAD según su elevación (con la tabla de colores de TCOLOR si está activa).", "color", "puntos"),
    "-TCOLOR":      ("Tabla de colores (línea de comandos)", "TCOLOR en la línea de comandos: Tabla, Rango, Z, Usar, Lista y Leyenda.", "tabla_color", "curvas"),
    "TCOLOR":       ("Tabla de colores", "Elige la tabla de colores (.HCF de HYPACK) que usan todos los comandos que colorean por elevación o profundidad: COLZ, XYZ-Tools, MALLA-PUNTOS, CPEC y ECN. Rango: el mismo estilo de colores con otro mínimo, máximo e intervalo. También lista las bandas y dibuja la leyenda.", "tabla_color", "curvas"),
    # Curvas
    "COLZ":         ("Color por Z",      "Colorea curvas, puntos y textos por elevación o profundidad, con las paletas de GeoMar o una tabla de color de HYPACK (.HCF); también guarda la tabla como .HCF (no modifica geometría).", "curvas", "curvas"),
    "CCN":          ("Color curvas",     "Nombre anterior de COLZ.", "curvas", "curvas"),
    "CCNT":         ("Color curvas (T)", "Alias de CCN.", "curvas", "curvas"),
    "CCNAYUDA":     ("Ayuda CCN",        "Ayuda de CCN.", "ayuda", "curvas"),
    "ECN":          ("Elevar curvas",    "Asigna elevación a curvas de nivel y las etiqueta (menú principal).", "elev", "curvas"),
    "ECN-P":        ("Propagar",         "ECN: propagación de elevación por clic.", "curvas", "curvas"),
    "ECN-M":        ("Manual",           "ECN: método manual.", "curvas", "curvas"),
    "ECN-ETIQ":     ("Etiquetas auto",   "ECN: etiquetas automáticas con intervalo.", "texto", "curvas"),
    "ECN-ETIQM":    ("Etiqueta manual",  "ECN: etiqueta manual con intervalo.", "texto", "curvas"),
    "ETM":          ("ETM",              "Atajo de ECN-ETIQM.", "texto", "curvas"),
    "ECN-RECOLOR":  ("Recolorear",       "ECN: colorear por elevación.", "color", "curvas"),
    "ECN-DUPLICADOS": ("Duplicados",     "ECN: limpia etiquetas duplicadas.", "limpiar", "curvas"),
    "ECN-CONFIG":   ("Config. ECN",      "ECN: configurar parámetros.", "engrane", "curvas"),
    "ECN-QUITAR":   ("Quitar",           "ECN: quitar elevación/etiquetas de lo seleccionado.", "borrar", "curvas"),
    "ECN-LIMPIA":   ("Limpiar color",    "ECN: restaura colores originales.", "limpiar", "curvas"),
    "ECN-DESHACER": ("Deshacer ECN",     "ECN: deshace el último coloreo.", "rotar", "curvas"),
    "ECN-LISTA":    ("Listar",           "ECN: lista curvas por capa/elevación.", "lista", "curvas"),
    # XYZ
    "XYZ":          ("XYZ-Tools",        "Igual que IXYZ: abre el cuadro de importar XYZ.", "agua", "xyz"),
    "IXYZ":         ("Importar XYZ",     "Importa archivos XYZ con simbología por profundidad.", "import", "xyz"),
    "PZ":           ("Procesar XYZ",     "Procesa puntos XYZ de un archivo o del dibujo: invertir, offset, rangos de Z, eliminar rango, Z mín/máx.", "agua", "xyz"),
    "P-Z":          ("Puntos Z",         "Panel de IZ, OZ y ZM (lo mismo hace PZ con Fuente Puntos del dibujo).", "puntos", "xyz"),
    "XYZU":         ("Unir XYZ",         "Une varios archivos XYZ.", "fusion", "xyz"),
    "XYZUNIR":      ("Unir XYZ",         "Igual que XYZU.", "fusion", "xyz"),
    "EXYZ":         ("Exportar XYZ",     "Exporta puntos seleccionados a XYZ.", "export", "xyz"),
    "XYZEXPORTAR":  ("Exportar XYZ",     "Igual que EXYZ.", "export", "xyz"),
    "IZ":           ("Invertir Z",       "Invierte el signo de Z de los puntos seleccionados.", "elev", "xyz"),
    "OZ":           ("Offset Z",         "Suma una distancia a la Z de los puntos seleccionados.", "elev", "xyz"),
    "ZM":           ("Z mín/máx",        "Muestra Z mínima y máxima de la selección.", "info", "xyz"),
    "XYZLOTES":     ("Lotes",            "Lista los lotes importados.", "lista", "xyz"),
    "XYZBORRAR":    ("Borrar lote",      "Borra un lote importado.", "borrar", "xyz"),
    "XYZRESTAURAR": ("Restaurar capas",  "Restaura la visibilidad de capas.", "vista", "xyz"),
    "XYZAYUDA":     ("Ayuda XYZ",        "Ayuda de XYZ-Tools.", "ayuda", "xyz"),
    "XYZTEST":      ("Prueba XYZ",       "Pruebas internas de XYZ-Tools.", "info", "xyz"),
    "IORTO":        ("Importar ortofoto", "Inserta una ortofoto (JP2, TIF, ECW, SID, JPG, PNG) en su lugar y a su escala, con su archivo de mundo o su georreferencia interna, en la capa ORTOFOTO y al fondo.", "orto", "imagen"),
    "RORTO":        ("Recortar ortofoto", "Recorta una ortofoto del dibujo con un polígono y guarda un archivo nuevo sólo con lo recortado, sin perder calidad (TIF, JP2, PNG o JPG); la original no se modifica. Usa GDAL (QGIS u OSGeo4W).", "orto_recorte", "imagen"),
    "BNP":          ("Bordes de nube",   "Borde exterior e islas de una nube de puntos (POINT), como en una superficie de Civil 3D: quita los triángulos con lados más largos que la longitud máxima y dibuja polilíneas cerradas 2D o 3D.", "borde", "puntos"),
    "BORDESNUBE":   ("Bordes de nube",   "Igual que BNP.", "borde", "puntos"),
    "ESON":         ("Etiquetar sondajes", "Pone a cada punto la etiqueta de su sondaje, como en un plano de sondas: profundidad o Z, decimales, decimal más chico (con punto o de carta), lugar, rotación, capas por intervalo o por banda de la tabla de colores, color; al volver a etiquetar reemplaza las anteriores.", "texto", "xyz"),
    "RSON":         ("Reducir sondajes", "Reduce sondajes ya dibujados (puntos con su etiqueta, etiquetas solas y bloques con atributo): sin encimar etiquetas para el plano, del más somero al más profundo, o uno por celda. Los quitados van a una capa _ELIMINADOS apagada o se borran.", "reducir", "xyz"),
    "LNWP":         ("Líneas paralelas", "Líneas planeadas de HYPACK paralelas a un eje (línea o polilínea): separación, lado, cantidad, nombres; se pueden recortar o ajustar al borde de un polígono y exportar a .LNW.", "lineas_par", "hypack"),
    "LNWT":         ("Transversales",    "Líneas planeadas de HYPACK transversales a un eje, nombradas con su cadenamiento (0+020); se pueden recortar o ajustar al borde de un polígono y exportar a .LNW.", "lineas_trans", "hypack"),
    "RLNW":         ("Recortar líneas",  "Recorta líneas planeadas ya dibujadas a un polígono (lo de adentro, o lo de afuera con un borde Outside) o las ajusta a su borde; el rótulo del nombre se mueve al nuevo inicio.", "lineas_recorte", "hypack"),
    "ILNW":         ("Importar .LNW",    "Importa las líneas planeadas de un archivo .LNW de HYPACK, con su nombre.", "import", "hypack"),
    "ELNW":         ("Exportar .LNW",    "Exporta líneas y polilíneas a un archivo .LNW de HYPACK (2 decimales, como HYPACK).", "export", "hypack"),
    "IBRD":         ("Importar borde",   "Importa un borde .BRD de HYPACK; Inside en la capa HYP_BORDE y Outside (islas) en HYP_BORDE_OUTSIDE.", "import", "hypack"),
    "EBRD":         ("Exportar borde",   "Exporta una polilínea cerrada o círculo como borde .BRD de HYPACK, Inside (se quedan los puntos de adentro) u Outside (islas).", "export", "hypack"),
    # Perfil
    "PERFIL":       ("Perfil transv.",   "Genera secciones transversales batimétricas con retícula y área.", "perfil", "perfil"),
    # Edición
    "BPOL":         ("Borra por pol.",   "Borra/recorta objetos por un objeto cerrado.", "clip", "edicion"),
    "CLIPIT":       ("CLIPIT",           "Recorta una imagen con una polilínea cerrada (rectángulo o polígono).", "clip", "edicion"),
    # Bloques
    "IBC":          ("Bloques en capa",  "Inserta bloques en los puntos de capas *-Punto detectando la escala.", "bloque", "bloques"),
    "IBCZ":         ("Bloques escala",   "Inserta bloques en capa con escalas definidas.", "bloque", "bloques"),
    "IBM":          ("Bloques múltiples","Copia un bloque de referencia a múltiples puntos.", "bloque", "bloques"),
    "ARBOLES":      ("Árboles",          "Inserta 'Arbol' (escala 760.32).", "bloque", "bloques"),
    "RAP":          ("RAP",              "Inserta 'RAP'.", "bloque", "bloques"),
    "DES":          ("Descarga",         "Inserta 'Descarga'.", "bloque", "bloques"),
    "IBPV":         ("PV existente",     "Inserta 'PV Existente'.", "bloque", "bloques"),
    "IBTM":         ("Poste TM",         "Inserta 'Poste de TM'.", "bloque", "bloques"),
    "CFE":          ("Poste CFE",        "Inserta 'Poste de CFE'.", "bloque", "bloques"),
    "VERBLOQUES":   ("Ver bloques",      "Muestra los bloques existentes en el dibujo.", "lista", "bloques"),
    "VERCAPAS":     ("Ver capas",        "Muestra las capas finales requeridas.", "capas", "bloques"),
    "CONFIGESCALAS":("Ver escalas",      "Muestra las escalas configuradas.", "info", "bloques"),
    # Unificados
    "MTABLA":       ("Tabla Excel",      "Tabla de conceptos desde el portapapeles: detecta el formato (5 col. Obras Públicas, 7 Asipona, 4 SSA) y llama a COP/ASI/CSSA.", "tabla", "conceptos"),
    "MAREA": ('Áreas (MAREA)', 'Cuadro de diálogo de áreas: elige la herramienta y cómo escribir el área.', 'area', 'areas'),
    "MBACHEO":      ("Flujo bacheo",     "Bacheo paso a paso: Dibujar > Numerar > Cotar > Hatch > Exportar.", "rect", "bacheo"),
    # MEMO (definidos en el cargador)
    "MEMOPRO":      ("Todos los comandos", "Cuadro con todos los comandos por grupo y con buscador: elige uno y se ejecuta (útil en ZWCAD, que no tiene las fichas).", "lista", "memo"),
    "MEMO_AYUDA":   ("Ayuda",            "Lista todos los comandos de GeoMar por categoría.", "ayuda", "memo"),
    "MEMO_MENU":    ("Mostrar menú",     "Carga el menú GeoMar si no está cargado: fichas en AutoCAD; menú y barras de herramientas en ZWCAD.", "ayuda", "memo"),
    "MEMO_INFO":    ("Info",             "Muestra versión, carpeta y archivos cargados de GeoMar.", "info", "memo"),
    "MEMO_QUITAR_ANTERIOR": ("Quitar menú viejo", "Descarga el menú anterior 'MEMO' (Memo.cuix) para que no se duplique.", "limpiar", "memo"),
    "MEMO_CONFIG":  ("Configurar",       "Anchos de tablas, espesor de bacheo, uso del portapapeles, etc.", "engrane", "memo"),
    "MEMO_VERIFICAR": ("Verificar",      "Carga todos los archivos y comprueba que cada comando exista (usar en un dibujo nuevo).", "lista", "memo"),
    "MEMO_COMPILAR": ("Compilar",        "Sólo AutoCAD: compila los LISP a FAS en %APPDATA%\\MEMO_SISTEMA\\FAS para cargar más rápido.", "engrane", "memo"),
    "ST-TEST":      ("Prueba ST",        "Prueba interna de ST.", "info", "textos"),
    "CCNTEST":      ("Prueba CCN",       "Prueba interna de CCN.", "info", "curvas"),
}

# Comandos que define el propio cargador (no vienen de un archivo).
COMANDOS_CARGADOR = ["MEMOPRO", "MEMO_AYUDA", "MEMO_MENU", "MEMO_INFO", "MEMO_QUITAR_ANTERIOR", "MEMO_VERIFICAR", "MEMO_COMPILAR"]

# ---------------------------------------------------------------------------
# Menú: la ficha GeoMar de la cinta y el menú desplegable GeoMar.
# 4.0 (pedido del usuario): los comandos se acomodan por lo que hacen, cada
# uno en UN solo grupo (ya no como el menú "Memo" original).
#   FICHAS = [(ficha, keytip, [(grupo, visibles, mas), ...])]
#   visibles: los botones a la vista
#     "CMD"            -> botón grande con texto
#     ["A", "B", "C"]  -> columna de hasta 3 botones pequeños con texto
#   mas: el resto del grupo. En la cinta va en la parte que se despliega con
#        la flecha de abajo del panel; en el menú desplegable, en el
#        submenú "Más comandos" del grupo.
# ---------------------------------------------------------------------------
FICHAS = [
    ("GeoMar", "GM", [
        ("Textos", ["CTB", ["CTX", "CTE", "CTP"], ["CTN", "IPT", "ALIT"], ["RTT", "UL", "CTAF"], ["PS", "ST", "STV"]],
                   ["CTAF2", "CTF", "PREFSUFIND", "SETPREFSUF", "VERPREFSUF", "LIMPIARPREFSUF"]),
        ("Secciones y áreas", ["MAREA", ["HA", "AC", "AS"], ["AH", "EA", "ELTN"], ["R00", "CAS"]],
                              ["HAEA-EXPORT"]),
        ("Hatch", ["FH", "SPH", "CHS"], []),
        ("Estimaciones", ["MTABLA", ["COP", "ASI", "CSSA"], ["LCO", "LIMPIARTABLA", "LIMPIARCSSA"]], []),
        ("Bacheo", ["MBACHEO", "RS", ["BNUM", "COTB", "HR"], ["BTR", "EXR", "EXRCSV"]],
                   ["RSHATCH", "RS-CONFIG", "VERLISTA", "VERXDATA", "AXD", "RSC", "AEC", "RC2"]),
        ("Vistas / Layout", ["CV", ["GV", "AV", "BV"], ["CLO", "SL", "CFTL"], ["IJPG", "IJPG-EMF", "IJPG-PC3"]], []),
        ("Topografía", ["ICE", ["UPP", "PCC", "BPOL"], ["MALLA-PUNTOS", "EXPORTAR-PUNTOS", "X-Y"],
                        ["COR", "CORM", "PTE"], ["IORTO", "RORTO", "CLIPIT"]],
                       ["UPPA", "COR2"]),
        ("Curvas de nivel", ["ECN", ["ECN-P", "ECN-M", "ECN-ETIQ"], ["ECN-ETIQM", "ECN-RECOLOR", "ECN-DUPLICADOS"]],
                            ["ECN-QUITAR", "ECN-LIMPIA", "ECN-DESHACER", "ECN-LISTA", "ECN-CONFIG"]),
        ("Colores", ["TCOLOR", ["COLZ", "CPEC", "CCNAYUDA"]], ["-TCOLOR"]),
        ("Hidrografía", ["IXYZ", ["PZ", "XYZU", "EXYZ"], ["PIT", "ESON", "RSON"], ["PERFIL"]],
                        ["XYZLOTES", "XYZBORRAR", "XYZRESTAURAR", "XYZAYUDA", "IZ", "OZ", "ZM"]),
        ("HYPACK", ["LNWP", ["LNWT", "RLNW"], ["ILNW", "ELNW"], ["IBRD", "EBRD", "BNP"]], []),
        ("Bloques", ["IBM", "IBC", ["IBCZ", "VERBLOQUES", "CONFIGESCALAS"]],
                    ["ARBOLES", "RAP", "DES", "IBPV", "IBTM", "CFE", "VERCAPAS"]),
        ("GeoMar", ["MEMOPRO", ["MEMO_AYUDA", "MEMO_CONFIG", "MEMO_INFO"]],
                 ["MEMO_VERIFICAR", "MEMO_COMPILAR", "MEMO_QUITAR_ANTERIOR", "MEMO_MENU"]),
    ]),
]

# En el menú desplegable estos grupos irían dentro de otro (en el menú Memo
# original Bacheo estaba dentro de Estimaciones); desde 4.0, ninguno.
SUBMENUS = {}
