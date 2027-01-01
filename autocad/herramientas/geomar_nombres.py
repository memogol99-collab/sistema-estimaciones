# Genera docs/GeoMar_Comandos.md: la propuesta de nombres GeoMar (GM + dos letras según lo que hace).
import sys
sys.path.insert(0, 'herramientas')
import catalogo as C  # noqa: E402

G = [
("Textos", "", [("CTB","TX","Caja de herramientas de texto (6 herramientas)"),("CTX","CT","Cambia los textos por uno tecleado o el copiado"),
 ("CTE","CE","Copia texto con su estilo"),("CTP","CP","Copia texto con sus propiedades"),("IPT","IG","Iguala propiedades de textos"),
 ("CTN","NU","Copia texto numerado (V-1, V-2...)"),("ALIT","AL","Alinea textos"),("RTT","RT","Rota textos sobre su punto medio"),
 ("UL","MM","Mayúsculas / minúsculas"),("PS","PS","Prefijo y sufijo a varios textos"),("PREFSUFIND","PI","Prefijo y sufijo texto por texto"),
 ("SETPREFSUF","PG","Prefijo y sufijo: valores por defecto"),("VERPREFSUF","PV","Prefijo y sufijo: ver valores"),
 ("LIMPIARPREFSUF","PL","Prefijo y sufijo: limpiar valores"),("ST","ST","Suma los textos numéricos"),
 ("STV","SV","Suma o resta un valor a textos numéricos"),("PTE","PE","Rotula la pendiente entre dos puntos"),
 ("CTAF","AA","Altura y factor de ancho de textos"),("CTAF2","AO","Altura y ancho, con opciones"),("CTF","FA","Sólo el factor de ancho"),
 ("COR","CO","Coordenadas de un punto a texto"),("COR2","CR","Coordenadas rápido (3 decimales)"),("CORM","CM","Coordenadas E/N/Z de varios puntos")]),
("Secciones y áreas", "A = áreas", [("MAREA","AR","Cuadro de áreas (elige herramienta y formato)"),("HA","AT","Área de hatch o contorno a texto"),
 ("AC","AS","Áreas por contorno, sumadas por tipo"),("AS","AC","Área entre terreno y corte (trapecios)"),
 ("AH","AH","Hatches a texto (motor de EA)"),("EA","AE","Etiqueta áreas por capa y exporta a Excel"),("HAEA-EXPORT","AX","Sólo exporta áreas a Excel/CSV"),
 ("ELTN","ET","Elevaciones de terreno natural en secciones"),("R00","RN","Cambia números por 00.00"),("CAS","FG","Figuras con su fórmula y área total")]),
("Hatch", "H = hatch", [("FH","HF","Fusiona hatches en uno"),("SPH","HS","Separa un hatch por frontera"),("CHS","HI","Hatch igual a otro")]),
("Estimaciones", "T = tablas, Q = quitar", [("MTABLA","TA","Tabla de conceptos desde Excel (detecta el formato)"),
 ("COP","TO","Tabla de conceptos Obras Públicas (5 col.)"),("ASI","TP","Tabla de conceptos Asipona (7 col.)"),("CSSA","TS","Tabla de conceptos SSA (4 col.)"),
 ("LCO","QC","Quita textos de la capa CONCEPTOS"),("LIMPIARTABLA","QT","Quita tablas Obras Públicas / Asipona"),("LIMPIARCSSA","QS","Quita tablas SSA"),
 ("IJPG","JP","Área del dibujo a JPG/PNG"),("IJPG-EMF","EM","Área del dibujo a EMF vectorial"),("IJPG-PC3","JC","Configura el trazador para JPG/PNG")]),
("Bacheo", "B = bache", [("MBACHEO","BF","Flujo de bacheo paso a paso"),("RS","BD","Dibuja baches (rectángulos con cotas y hatch)"),
 ("BNUM","BN","Numera baches por vecino"),("COTB","BC","Cota largo y ancho"),("HR","BS","Sombreado sólido 70%"),
 ("BTR","BB","Borra textos dentro de los baches"),("EXR","BE","Generador de bacheo en Excel"),("EXRCSV","BX","Exporta baches a CSV"),
 ("RSHATCH","BR","Rehace el hatch"),("RS-CONFIG","BG","Configura el hatch de los baches"),("VERLISTA","BL","Lista de baches en memoria"),
 ("VERXDATA","BI","Información (datos) de los baches"),("AXD","BA","Asigna datos a rectángulos existentes"),
 ("RSC","CD","Cotas con 2 decimales"),("AEC","EC","Estilo de cota"),("RC2","RD","Redondea cotas a 2 decimales")]),
("Vistas / Layout", "V = vistas, Y = layouts", [("CV","VC","Crea vistas desde puntos"),("GV","VG","Guarda la vista actual"),("AV","VA","Activa una vista guardada"),
 ("BV","VB","Borra vistas"),("CLO","YC","Clona el layout N veces"),("SL","YB","Borra layouts"),("CFTL","YP","Configura página de varios layouts")]),
("Topografía", "P = puntos, N = curvas de nivel, O = ortofoto/imagen", [("ICE","IP","Importa puntos TXT/CSV/XYZ"),("EXPORTAR-PUNTOS","EP","Exporta puntos a XYZ/CSV/TXT"),
 ("PCC","PC","Puntos y textos de CivilCAD a capas"),("UPP","UP","Une puntos con polilínea"),("UPPA","UR","Une puntos con referencia a objetos"),
 ("X-Y","CY","Coordenadas de una polilínea a TXT"),("MALLA-PUNTOS","MA","Malla de puntos (TIN, arroyo, curvas)"),
 ("ECN","CN","Curvas de nivel: elevación y etiquetas"),("ECN-P","NP","Curvas: propagar elevación"),("ECN-M","NM","Curvas: método manual"),
 ("ECN-ETIQ","NE","Curvas: etiquetas automáticas"),("ECN-ETIQM","NI","Curvas: etiqueta individual"),("ECN-RECOLOR","NC","Curvas: colorear por elevación"),
 ("ECN-LIMPIA","NS","Curvas: sin color (los originales)"),("ECN-DUPLICADOS","ND","Curvas: etiquetas duplicadas"),
 ("ECN-QUITAR","NQ","Curvas: quitar elevación y etiquetas"),("ECN-DESHACER","NH","Curvas: deshacer coloreo"),("ECN-LISTA","NL","Curvas: listar por elevación"),
 ("ECN-CONFIG","NG","Curvas: configurar"),("BPOL","BP","Borra o recorta por un polígono"),("CLIPIT","OC","Recorta (clip) una imagen con polilínea"),
 ("IORTO","OI","Inserta ortofoto georreferenciada"),("RORTO","OR","Recorta ortofoto a un archivo nuevo")]),
("Color por elevación", "", [("TCOLOR","TC","Tabla de colores del dibujo (.HCF)"),("-TCOLOR","-TC","Tabla de colores en la línea de comandos"),
 ("COLZ","CZ","Colorea curvas, puntos y textos por Z"),("CPEC","PZ","Colorea puntos por Z"),("CCNAYUDA","CA","Ayuda de color por Z")]),
("Hidrografía", "X = archivos XYZ, Z = valor Z, S = sondajes, L = líneas HYPACK, D = bordes", [
 ("IXYZ","XI","Importa XYZ con simbología"),("PZ","XP","Procesa XYZ (archivo o dibujo)"),("XYZU","XU","Une archivos XYZ"),("EXYZ","XE","Exporta puntos a XYZ"),
 ("XYZLOTES","XL","Lista lotes importados"),("XYZBORRAR","XB","Borra un lote"),("XYZRESTAURAR","XR","Restaura capas de los lotes"),("XYZAYUDA","XA","Ayuda de XYZ"),
 ("IZ","ZI","Invierte el signo de Z"),("OZ","ZO","Offset: suma una distancia a Z"),("ZM","ZM","Z mínima y máxima"),
 ("PIT","SP","Sondajes en texto a puntos"),("ESON","SE","Etiqueta sondajes (plano de sondas)"),("RSON","SR","Reduce sondajes sin encimar"),
 ("PERFIL","PF","Perfiles / secciones batimétricas"),("BNP","DN","Bordes de una nube de puntos"),
 ("LNWP","LP","Líneas planeadas paralelas"),("LNWT","LT","Líneas planeadas transversales"),("RLNW","LR","Recorta líneas planeadas a un polígono"),
 ("ILNW","LI","Importa líneas .LNW"),("ELNW","LE","Exporta líneas .LNW"),("IBRD","DI","Importa borde .BRD"),("EBRD","DE","Exporta borde .BRD")]),
("Bloques", "I = insertar, M = mostrar", [("IBM","IM","Inserta un bloque en múltiples puntos"),("IBC","IC","Inserta bloques por capa"),
 ("IBCZ","IE","Inserta bloques con escala"),("ARBOLES","IA","Inserta árbol"),("RAP","IR","Inserta RAP"),("DES","ID","Inserta descarga"),
 ("IBPV","IV","Inserta pozo de visita existente"),("IBTM","IT","Inserta poste de TM"),("CFE","IF","Inserta poste de CFE"),
 ("VERBLOQUES","MB","Muestra los bloques del dibujo"),("VERCAPAS","MC","Muestra las capas requeridas"),("CONFIGESCALAS","ME","Muestra las escalas")]),
("GeoMar (sistema)", "", [("MEMOPRO","","Todos los comandos, con buscador: GEOMAR"),("MEMO_AYUDA","AY","Ayuda: lista de comandos"),
 ("MEMO_CONFIG","CF","Configurar"),("MEMO_INFO","IN","Información: versión y archivos"),("MEMO_MENU","MN","Mostrar el menú"),
 ("MEMO_VERIFICAR","VR","Verificar que todo carga"),("MEMO_COMPILAR","FS","Compilar a FAS (AutoCAD)"),("MEMO_QUITAR_ANTERIOR","QM","Quitar el menú Memo/MemoPRO viejo")]),
]
RET = [("XYZ","IXYZ"),("P-Z","PZ"),("XYZUNIR","XYZU"),("XYZEXPORTAR","EXYZ"),("BORDESNUBE","BNP"),("MLL","MALLA-PUNTOS"),
 ("EXP","EXPORTAR-PUNTOS"),("CCN","COLZ"),("CCNT","COLZ"),("ETM","ECN-ETIQM"),("FUSIONHATCH","FH"),("SEPARAHATCH","SPH"),("RENUMERARVECINO","BNUM")]


def nombre(a, b):
    return "GEOMAR" if a == "MEMOPRO" else ("-GM" + b[1:] if b.startswith("-") else "GM" + b)


filas = [(a, b, d) for _g, _f, l in G for a, b, d in l]
codigos = [b for _a, b, _d in filas if b]
rep = sorted({c for c in codigos if codigos.count(c) > 1})
assert not rep, rep
assert all(len(c.lstrip("-")) == 2 and c.lstrip("-").isalpha() for c in codigos)
nuevo = {a: nombre(a, b) for a, b, _d in filas}
cat = set(C.COMANDOS) - set(C.OCULTOS) - {r for r, _ in RET}
print("faltan:", cat - set(nuevo), "nuevos:", set(nuevo) - cat)
L = ["# GeoMar: comandos con GM + dos letras (propuesta 3)", "",
     "Cada comando es **GM + dos letras** de lo que hace, sin tomar en cuenta los nombres de",
     "antes. La primera letra agrupa la familia, así se adivinan:", "",
     "| Letra | Familia |", "|---|---|",
     "| **B** | Bacheo (BD dibujar, BN numerar, BC cotar, BE Excel...) |",
     "| **N** | Curvas de nivel (NP propagar, NE etiquetas, NC color...) |",
     "| **X** | Archivos XYZ (XI importar, XP procesar, XU unir, XE exportar...) |",
     "| **S** | Sondajes (SP a puntos, SE etiquetar, SR reducir) |",
     "| **L** | Líneas planeadas HYPACK (LP paralelas, LT transversales, LI/LE .LNW) |",
     "| **D** | Bordes (DI/DE .BRD, DN de nube) |",
     "| **A** | Áreas · **H** hatch · **T** tablas · **Q** quitar · **V** vistas · **Y** layouts |",
     "| **I** | Insertar (bloques, puntos) · **M** mostrar · **O** ortofoto/imagen · **Z** valor Z |", "",
     "Ningún comando de AutoCAD o ZWCAD empieza con GM. Los nombres de antes pueden seguir",
     "funcionando un tiempo como atajos, si así lo quieres.", ""]
for g, fam, l in G:
    L += ["## " + g + (" (" + fam + ")" if fam else ""), "", "| GeoMar | Qué hace | Antes |", "|---|---|---|"]
    L += ["| **`%s`** | %s | `%s` |" % (nuevo[a], d, a) for a, _b, d in l] + [""]
L += ["## Duplicados que se quitan", "", "| Antes | Era lo mismo que | En GeoMar |", "|---|---|---|"]
L += ["| `%s` | `%s` | `%s` |" % (a, o, nuevo[o]) for a, o in RET]
L += ["", "Total: %d comandos, %d duplicados quitados." % (len(filas), len(RET))]
open("docs/GeoMar_Comandos.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
print(len(filas))
