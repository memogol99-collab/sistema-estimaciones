# GeoMar 4.0: comandos con GM + dos letras

Cada comando es **GM + dos letras** de lo que hace, sin tomar en cuenta los nombres de
antes. La primera letra agrupa la familia, así se adivinan:

| Letra | Familia |
|---|---|
| **B** | Bacheo (BD dibujar, BN numerar, BC cotar, BE Excel...) |
| **N** | Curvas de nivel (NP propagar, NE etiquetas, NC color...) |
| **X** | Archivos XYZ (XI importar, XP procesar, XU unir, XE exportar...) |
| **S** | Sondajes (SP a puntos, SE etiquetar, SR reducir) |
| **L** | Líneas planeadas HYPACK (LP paralelas, LT transversales, LI/LE .LNW) |
| **D** | Bordes (DI/DE .BRD, DN de nube) |
| **A** | Áreas · **H** hatch · **T** tablas · **Q** quitar · **V** vistas · **Y** layouts |
| **I** | Insertar (bloques, puntos) · **M** mostrar · **O** ortofoto/imagen · **Z** valor Z |

Ningún comando de AutoCAD o ZWCAD empieza con GM. Los nombres de antes siguen
funcionando escritos; el menú, la cinta y la ayuda usan los nombres GM.

## Textos

| GeoMar | Qué hace | Antes |
|---|---|---|
| **`GMTX`** | Caja de herramientas de texto (6 herramientas) | `CTB` |
| **`GMCT`** | Cambia los textos por uno tecleado o el copiado | `CTX` |
| **`GMCE`** | Copia texto con su estilo | `CTE` |
| **`GMCP`** | Copia texto con sus propiedades | `CTP` |
| **`GMIG`** | Iguala propiedades de textos | `IPT` |
| **`GMNU`** | Copia texto numerado (V-1, V-2...) | `CTN` |
| **`GMAL`** | Alinea textos | `ALIT` |
| **`GMRT`** | Rota textos sobre su punto medio | `RTT` |
| **`GMMM`** | Mayúsculas / minúsculas | `UL` |
| **`GMPS`** | Prefijo y sufijo a varios textos | `PS` |
| **`GMPI`** | Prefijo y sufijo texto por texto | `PREFSUFIND` |
| **`GMPG`** | Prefijo y sufijo: valores por defecto | `SETPREFSUF` |
| **`GMPV`** | Prefijo y sufijo: ver valores | `VERPREFSUF` |
| **`GMPL`** | Prefijo y sufijo: limpiar valores | `LIMPIARPREFSUF` |
| **`GMST`** | Suma los textos numéricos | `ST` |
| **`GMSV`** | Suma o resta un valor a textos numéricos | `STV` |
| **`GMPE`** | Rotula la pendiente entre dos puntos | `PTE` |
| **`GMAA`** | Altura y factor de ancho de textos | `CTAF` |
| **`GMAO`** | Altura y ancho, con opciones | `CTAF2` |
| **`GMFA`** | Sólo el factor de ancho | `CTF` |
| **`GMCO`** | Coordenadas de un punto a texto | `COR` |
| **`GMCR`** | Coordenadas rápido (3 decimales) | `COR2` |
| **`GMCM`** | Coordenadas E/N/Z de varios puntos | `CORM` |

## Secciones y áreas (A = áreas)

| GeoMar | Qué hace | Antes |
|---|---|---|
| **`GMAR`** | Cuadro de áreas (elige herramienta y formato) | `MAREA` |
| **`GMAT`** | Área de hatch o contorno a texto | `HA` |
| **`GMAS`** | Áreas por contorno, sumadas por tipo | `AC` |
| **`GMAC`** | Área entre terreno y corte (trapecios) | `AS` |
| **`GMAH`** | Hatches a texto (motor de EA) | `AH` |
| **`GMAE`** | Etiqueta áreas por capa y exporta a Excel | `EA` |
| **`GMAX`** | Sólo exporta áreas a Excel/CSV | `HAEA-EXPORT` |
| **`GMET`** | Elevaciones de terreno natural en secciones | `ELTN` |
| **`GMRN`** | Cambia números por 00.00 | `R00` |
| **`GMFG`** | Figuras con su fórmula y área total | `CAS` |

## Hatch (H = hatch)

| GeoMar | Qué hace | Antes |
|---|---|---|
| **`GMHF`** | Fusiona hatches en uno | `FH` |
| **`GMHS`** | Separa un hatch por frontera | `SPH` |
| **`GMHI`** | Hatch igual a otro | `CHS` |

## Estimaciones (T = tablas, Q = quitar)

| GeoMar | Qué hace | Antes |
|---|---|---|
| **`GMTA`** | Tabla de conceptos desde Excel (detecta el formato) | `MTABLA` |
| **`GMTO`** | Tabla de conceptos Obras Públicas (5 col.) | `COP` |
| **`GMTP`** | Tabla de conceptos Asipona (7 col.) | `ASI` |
| **`GMTS`** | Tabla de conceptos SSA (4 col.) | `CSSA` |
| **`GMQC`** | Quita textos de la capa CONCEPTOS | `LCO` |
| **`GMQT`** | Quita tablas Obras Públicas / Asipona | `LIMPIARTABLA` |
| **`GMQS`** | Quita tablas SSA | `LIMPIARCSSA` |
| **`GMJP`** | Área del dibujo a JPG/PNG | `IJPG` |
| **`GMEM`** | Área del dibujo a EMF vectorial | `IJPG-EMF` |
| **`GMJC`** | Configura el trazador para JPG/PNG | `IJPG-PC3` |

## Bacheo (B = bache)

| GeoMar | Qué hace | Antes |
|---|---|---|
| **`GMBF`** | Flujo de bacheo paso a paso | `MBACHEO` |
| **`GMBD`** | Dibuja baches (rectángulos con cotas y hatch) | `RS` |
| **`GMBN`** | Numera baches por vecino | `BNUM` |
| **`GMBC`** | Cota largo y ancho | `COTB` |
| **`GMBS`** | Sombreado sólido 70% | `HR` |
| **`GMBB`** | Borra textos dentro de los baches | `BTR` |
| **`GMBE`** | Generador de bacheo en Excel | `EXR` |
| **`GMBX`** | Exporta baches a CSV | `EXRCSV` |
| **`GMBR`** | Rehace el hatch | `RSHATCH` |
| **`GMBG`** | Configura el hatch de los baches | `RS-CONFIG` |
| **`GMBL`** | Lista de baches en memoria | `VERLISTA` |
| **`GMBI`** | Información (datos) de los baches | `VERXDATA` |
| **`GMBA`** | Asigna datos a rectángulos existentes | `AXD` |
| **`GMCD`** | Cotas con 2 decimales | `RSC` |
| **`GMEC`** | Estilo de cota | `AEC` |
| **`GMRD`** | Redondea cotas a 2 decimales | `RC2` |

## Vistas / Layout (V = vistas, Y = layouts)

| GeoMar | Qué hace | Antes |
|---|---|---|
| **`GMVC`** | Crea vistas desde puntos | `CV` |
| **`GMVG`** | Guarda la vista actual | `GV` |
| **`GMVA`** | Activa una vista guardada | `AV` |
| **`GMVB`** | Borra vistas | `BV` |
| **`GMYC`** | Clona el layout N veces | `CLO` |
| **`GMYB`** | Borra layouts | `SL` |
| **`GMYP`** | Configura página de varios layouts | `CFTL` |

## Topografía (P = puntos, N = curvas de nivel, O = ortofoto/imagen)

| GeoMar | Qué hace | Antes |
|---|---|---|
| **`GMIP`** | Importa puntos TXT/CSV/XYZ | `ICE` |
| **`GMEP`** | Exporta puntos a XYZ/CSV/TXT | `EXPORTAR-PUNTOS` |
| **`GMPC`** | Puntos y textos de CivilCAD a capas | `PCC` |
| **`GMUP`** | Une puntos con polilínea | `UPP` |
| **`GMUR`** | Une puntos con referencia a objetos | `UPPA` |
| **`GMCY`** | Coordenadas de una polilínea a TXT | `X-Y` |
| **`GMMA`** | Malla de puntos (TIN, arroyo, curvas) | `MALLA-PUNTOS` |
| **`GMCN`** | Curvas de nivel: elevación y etiquetas | `ECN` |
| **`GMNP`** | Curvas: propagar elevación | `ECN-P` |
| **`GMNM`** | Curvas: método manual | `ECN-M` |
| **`GMNE`** | Curvas: etiquetas automáticas | `ECN-ETIQ` |
| **`GMNI`** | Curvas: etiqueta individual | `ECN-ETIQM` |
| **`GMNC`** | Curvas: colorear por elevación | `ECN-RECOLOR` |
| **`GMNS`** | Curvas: sin color (los originales) | `ECN-LIMPIA` |
| **`GMND`** | Curvas: etiquetas duplicadas | `ECN-DUPLICADOS` |
| **`GMNQ`** | Curvas: quitar elevación y etiquetas | `ECN-QUITAR` |
| **`GMNH`** | Curvas: deshacer coloreo | `ECN-DESHACER` |
| **`GMNL`** | Curvas: listar por elevación | `ECN-LISTA` |
| **`GMNG`** | Curvas: configurar | `ECN-CONFIG` |
| **`GMBP`** | Borra o recorta por un polígono | `BPOL` |
| **`GMOC`** | Recorta (clip) una imagen con polilínea | `CLIPIT` |
| **`GMOI`** | Inserta ortofoto georreferenciada | `IORTO` |
| **`GMOR`** | Recorta ortofoto a un archivo nuevo | `RORTO` |

## Color por elevación

| GeoMar | Qué hace | Antes |
|---|---|---|
| **`GMTC`** | Tabla de colores del dibujo (.HCF) | `TCOLOR` |
| **`-GMTC`** | Tabla de colores en la línea de comandos | `-TCOLOR` |
| **`GMCZ`** | Colorea curvas, puntos y textos por Z | `COLZ` |
| **`GMPZ`** | Colorea puntos por Z | `CPEC` |
| **`GMCA`** | Ayuda de color por Z | `CCNAYUDA` |

## Hidrografía (X = archivos XYZ, Z = valor Z, S = sondajes, L = líneas HYPACK, D = bordes)

| GeoMar | Qué hace | Antes |
|---|---|---|
| **`GMXI`** | Importa XYZ con simbología | `IXYZ` |
| **`GMXP`** | Procesa XYZ (archivo o dibujo) | `PZ` |
| **`GMXU`** | Une archivos XYZ | `XYZU` |
| **`GMXE`** | Exporta puntos a XYZ | `EXYZ` |
| **`GMXL`** | Lista lotes importados | `XYZLOTES` |
| **`GMXB`** | Borra un lote | `XYZBORRAR` |
| **`GMXR`** | Restaura capas de los lotes | `XYZRESTAURAR` |
| **`GMXA`** | Ayuda de XYZ | `XYZAYUDA` |
| **`GMZI`** | Invierte el signo de Z | `IZ` |
| **`GMZO`** | Offset: suma una distancia a Z | `OZ` |
| **`GMZM`** | Z mínima y máxima | `ZM` |
| **`GMSP`** | Sondajes en texto a puntos | `PIT` |
| **`GMSE`** | Etiqueta sondajes (plano de sondas) | `ESON` |
| **`GMSR`** | Reduce sondajes sin encimar | `RSON` |
| **`GMPF`** | Perfiles / secciones batimétricas | `PERFIL` |
| **`GMDN`** | Bordes de una nube de puntos | `BNP` |
| **`GMLP`** | Líneas planeadas paralelas | `LNWP` |
| **`GMLT`** | Líneas planeadas transversales | `LNWT` |
| **`GMLR`** | Recorta líneas planeadas a un polígono | `RLNW` |
| **`GMLI`** | Importa líneas .LNW | `ILNW` |
| **`GMLE`** | Exporta líneas .LNW | `ELNW` |
| **`GMDI`** | Importa borde .BRD | `IBRD` |
| **`GMDE`** | Exporta borde .BRD | `EBRD` |

## Bloques (I = insertar, M = mostrar)

| GeoMar | Qué hace | Antes |
|---|---|---|
| **`GMIM`** | Inserta un bloque en múltiples puntos | `IBM` |
| **`GMIC`** | Inserta bloques por capa | `IBC` |
| **`GMIE`** | Inserta bloques con escala | `IBCZ` |
| **`GMIA`** | Inserta árbol | `ARBOLES` |
| **`GMIR`** | Inserta RAP | `RAP` |
| **`GMID`** | Inserta descarga | `DES` |
| **`GMIV`** | Inserta pozo de visita existente | `IBPV` |
| **`GMIT`** | Inserta poste de TM | `IBTM` |
| **`GMIF`** | Inserta poste de CFE | `CFE` |
| **`GMMB`** | Muestra los bloques del dibujo | `VERBLOQUES` |
| **`GMMC`** | Muestra las capas requeridas | `VERCAPAS` |
| **`GMME`** | Muestra las escalas | `CONFIGESCALAS` |

## GeoMar (sistema)

| GeoMar | Qué hace | Antes |
|---|---|---|
| **`GEOMAR`** | Todos los comandos, con buscador: GEOMAR | `MEMOPRO` |
| **`GMAY`** | Ayuda: lista de comandos | `MEMO_AYUDA` |
| **`GMCF`** | Configurar | `MEMO_CONFIG` |
| **`GMIN`** | Información: versión y archivos | `MEMO_INFO` |
| **`GMMN`** | Mostrar el menú | `MEMO_MENU` |
| **`GMVR`** | Verificar que todo carga | `MEMO_VERIFICAR` |
| **`GMFS`** | Compilar a FAS (AutoCAD) | `MEMO_COMPILAR` |
| **`GMQM`** | Quitar el menú Memo/MemoPRO viejo | `MEMO_QUITAR_ANTERIOR` |

## Duplicados que se quitan

| Antes | Era lo mismo que | En GeoMar |
|---|---|---|
| `XYZ` | `IXYZ` | `GMXI` |
| `P-Z` | `PZ` | `GMXP` |
| `XYZUNIR` | `XYZU` | `GMXU` |
| `XYZEXPORTAR` | `EXYZ` | `GMXE` |
| `BORDESNUBE` | `BNP` | `GMDN` |
| `MLL` | `MALLA-PUNTOS` | `GMMA` |
| `EXP` | `EXPORTAR-PUNTOS` | `GMEP` |
| `CCN` | `COLZ` | `GMCZ` |
| `CCNT` | `COLZ` | `GMCZ` |
| `ETM` | `ECN-ETIQM` | `GMNI` |
| `FUSIONHATCH` | `FH` | `GMHF` |
| `SEPARAHATCH` | `SPH` | `GMHS` |
| `RENUMERARVECINO` | `BNUM` | `GMBN` |

Total: 140 comandos, 13 duplicados quitados.
