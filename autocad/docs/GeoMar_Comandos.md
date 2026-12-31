# GeoMar: nombres de los comandos según lo que hacen (propuesta 2)

Todos empiezan con **GM** y siguen con lo que hacen, en español. Los de una misma
familia empiezan igual, así se encuentran juntos y se adivinan:

* **GMBACHE…** bacheo · **GMCURVA…** curvas de nivel · **GMXYZ…** archivos XYZ · **GMSONDA…** sondajes
* **GMAREA…** áreas · **GMHATCH…** hatch · **GMTABLA…** tablas de conceptos · **GMVISTA… / GMLAYOUT…**
* **GMLINEAS… / GMLNW… / GMBRD…** HYPACK · **GMPUNTOS…** puntos · **GMCOORD…** coordenadas · **GMBLOQUE… / GMPOSTE…**
* Al final: **…IMP** importar, **…EXP** exportar, **…CFG** configurar, **…BORRAR**, **…VER**

Los nombres de ahora siguen funcionando un tiempo como atajos. Ningún comando de
AutoCAD o ZWCAD empieza con GM.

## Textos

| Ahora | GeoMar | Qué hace |
|---|---|---|
| `CTB` | **`GMTEXTO`** | Caja de herramientas de texto (6 herramientas) |
| `CTX` | **`GMCAMBIATEXTO`** | Cambia los textos por uno tecleado o el copiado |
| `CTE` | **`GMCOPIAESTILO`** | Copia texto con su estilo |
| `CTP` | **`GMCOPIAPROP`** | Copia texto con sus propiedades |
| `IPT` | **`GMIGUALAR`** | Iguala propiedades de textos |
| `CTN` | **`GMNUMERAR`** | Copia texto numerado (V-1, V-2...) |
| `ALIT` | **`GMALINEAR`** | Alinea textos |
| `RTT` | **`GMROTAR`** | Rota textos sobre su punto medio |
| `UL` | **`GMMAYMIN`** | Mayúsculas / minúsculas |
| `PS` | **`GMPREFSUF`** | Prefijo y sufijo a varios textos |
| `PREFSUFIND` | **`GMPREFSUF1`** | Prefijo y sufijo texto por texto |
| `SETPREFSUF` | **`GMPREFSUFCFG`** | Valores de PS por defecto |
| `VERPREFSUF` | **`GMPREFSUFVER`** | Ver valores de PS |
| `LIMPIARPREFSUF` | **`GMPREFSUFBORRAR`** | Borrar valores de PS |
| `ST` | **`GMSUMAR`** | Suma los textos numéricos |
| `STV` | **`GMSUMAVALOR`** | Suma o resta un valor a textos numéricos |
| `PTE` | **`GMPENDIENTE`** | Rotula la pendiente entre dos puntos |
| `CTAF` | **`GMALTURA`** | Altura y factor de ancho de textos |
| `CTAF2` | **`GMALTURA2`** | Altura y factor de ancho, con opciones |
| `CTF` | **`GMANCHO`** | Sólo el factor de ancho |
| `COR` | **`GMCOORD`** | Coordenadas de un punto a texto |
| `COR2` | **`GMCOORDRAPIDA`** | Coordenadas rápido (3 decimales) |
| `CORM` | **`GMCOORDS`** | Coordenadas E/N/Z de varios puntos |

## Secciones

| Ahora | GeoMar | Qué hace |
|---|---|---|
| `MAREA` | **`GMAREAS`** | Cuadro de áreas (elige herramienta y formato) |
| `HA` | **`GMAREATEXTO`** | Área de hatch o contorno a texto |
| `AC` | **`GMAREASUMA`** | Áreas por contorno, sumadas por tipo |
| `AS` | **`GMAREACORTE`** | Área entre terreno y corte (trapecios) |
| `AH` | **`GMHATCHTEXTO`** | Hatches a texto (motor de EA) |
| `EA` | **`GMAREAEXCEL`** | Etiqueta áreas por capa y exporta a Excel |
| `HAEA-EXPORT` | **`GMAREAEXP`** | Sólo exporta áreas a Excel/CSV |
| `ELTN` | **`GMELEVTN`** | Elevaciones de terreno natural en secciones |
| `R00` | **`GMCEROS`** | Cambia números por 00.00 |
| `CAS` | **`GMFIGURAS`** | Figuras con su fórmula y área total |

## Hatch

| Ahora | GeoMar | Qué hace |
|---|---|---|
| `FH` | **`GMHATCHUNIR`** | Fusiona hatches en uno |
| `SPH` | **`GMHATCHSEPARAR`** | Separa un hatch por frontera |
| `CHS` | **`GMHATCHIGUAL`** | Hatch con las propiedades de otro |

## Estimaciones

| Ahora | GeoMar | Qué hace |
|---|---|---|
| `MTABLA` | **`GMCONCEPTOS`** | Tabla de conceptos desde Excel (detecta el formato) |
| `COP` | **`GMTABLAOP`** | Tabla de conceptos Obras Públicas (5 col.) |
| `ASI` | **`GMTABLAASI`** | Tabla de conceptos Asipona (7 col.) |
| `CSSA` | **`GMTABLASSA`** | Tabla de conceptos SSA (4 col.) |
| `LCO` | **`GMCONCEPTOSBORRAR`** | Borra textos de la capa CONCEPTOS |
| `LIMPIARTABLA` | **`GMTABLABORRAR`** | Borra tablas COP/ASI |
| `LIMPIARCSSA` | **`GMTABLASSABORRAR`** | Borra tablas SSA |
| `IJPG` | **`GMJPG`** | Área del dibujo a JPG/PNG |
| `IJPG-EMF` | **`GMEMF`** | Área del dibujo a EMF vectorial |
| `IJPG-PC3` | **`GMJPGCFG`** | Configura el trazador para JPG/PNG |

## Bacheo

| Ahora | GeoMar | Qué hace |
|---|---|---|
| `MBACHEO` | **`GMBACHEO`** | Bacheo paso a paso |
| `RS` | **`GMBACHE`** | Dibuja baches (rectángulos con cotas y hatch) |
| `BNUM` | **`GMBACHENUM`** | Renumera baches por vecino |
| `COTB` | **`GMBACHECOTA`** | Anota largo y ancho |
| `HR` | **`GMBACHESOMBRA`** | Sombreado sólido 70% |
| `BTR` | **`GMBACHEBORRATXT`** | Borra textos dentro de los baches |
| `EXR` | **`GMBACHEEXCEL`** | Generador de bacheo en Excel |
| `EXRCSV` | **`GMBACHECSV`** | Exporta baches a CSV |
| `RSHATCH` | **`GMBACHEHATCH`** | Vuelve a poner el hatch |
| `RS-CONFIG` | **`GMBACHECFG`** | Configura el hatch de los baches |
| `VERLISTA` | **`GMBACHELISTA`** | Lista de baches en memoria |
| `VERXDATA` | **`GMBACHEDATOS`** | Ver datos de los baches |
| `AXD` | **`GMBACHEASIGNA`** | Asigna datos a rectángulos existentes |
| `RSC` | **`GMCOTA2D`** | Cotas con 2 decimales |
| `AEC` | **`GMCOTAESTILO`** | Actualiza el estilo de cota |
| `RC2` | **`GMCOTAREDONDEA`** | Redondea cotas a 2 decimales |

## Vistas / Layout

| Ahora | GeoMar | Qué hace |
|---|---|---|
| `CV` | **`GMVISTAS`** | Crea vistas desde puntos |
| `GV` | **`GMVISTAGUARDA`** | Guarda la vista actual |
| `AV` | **`GMVISTA`** | Activa una vista guardada |
| `BV` | **`GMVISTABORRA`** | Borra vistas |
| `CLO` | **`GMLAYOUTCLONAR`** | Copia el layout N veces |
| `SL` | **`GMLAYOUTBORRAR`** | Elimina layouts |
| `CFTL` | **`GMLAYOUTCFG`** | Configura página de varios layouts |

## Topografía

| Ahora | GeoMar | Qué hace |
|---|---|---|
| `ICE` | **`GMPUNTOSIMP`** | Importa puntos TXT/CSV/XYZ |
| `EXPORTAR-PUNTOS` | **`GMPUNTOSEXP`** | Exporta puntos a XYZ/CSV/TXT |
| `PCC` | **`GMPUNTOSCAPAS`** | Puntos y textos de CivilCAD a capas |
| `UPP` | **`GMUNIRPUNTOS`** | Une puntos con polilínea |
| `UPPA` | **`GMUNIRPUNTOSREF`** | Une puntos con referencia a objetos |
| `X-Y` | **`GMPOLCOORD`** | Coordenadas de una polilínea a TXT |
| `MALLA-PUNTOS` | **`GMMALLA`** | Malla de puntos (TIN, arroyo, curvas) |
| `ECN` | **`GMCURVAS`** | Elevación y etiquetas de curvas de nivel |
| `ECN-P` | **`GMCURVAPROPAGA`** | Curvas: propagar elevación |
| `ECN-M` | **`GMCURVAMANUAL`** | Curvas: método manual |
| `ECN-ETIQ` | **`GMCURVAETQ`** | Curvas: etiquetas automáticas |
| `ECN-ETIQM` | **`GMCURVAETQ1`** | Curvas: etiqueta manual |
| `ECN-RECOLOR` | **`GMCURVACOLOR`** | Curvas: colorear por elevación |
| `ECN-LIMPIA` | **`GMCURVASINCOLOR`** | Curvas: colores originales |
| `ECN-DUPLICADOS` | **`GMCURVADUPLIC`** | Curvas: etiquetas duplicadas |
| `ECN-QUITAR` | **`GMCURVAQUITAR`** | Curvas: quitar elevación/etiquetas |
| `ECN-DESHACER` | **`GMCURVADESHACER`** | Curvas: deshacer coloreo |
| `ECN-LISTA` | **`GMCURVALISTA`** | Curvas: listar por elevación |
| `ECN-CONFIG` | **`GMCURVACFG`** | Curvas: configurar |
| `BPOL` | **`GMBORRAPOL`** | Borra o recorta por un contorno |
| `CLIPIT` | **`GMRECORTAIMG`** | Recorta una imagen con polilínea |
| `IORTO` | **`GMORTO`** | Inserta ortofoto georreferenciada |
| `RORTO` | **`GMORTORECORTA`** | Recorta ortofoto a archivo nuevo |

## Color por elevación (Topografía e Hidrografía)

| Ahora | GeoMar | Qué hace |
|---|---|---|
| `TCOLOR` | **`GMTABLACOLOR`** | Tabla de colores del dibujo (.HCF) |
| `-TCOLOR` | **`-GMTABLACOLOR`** | Tabla de colores en la línea de comandos |
| `COLZ` | **`GMCOLORZ`** | Colorea curvas, puntos y textos por Z |
| `CPEC` | **`GMCOLORPUNTOS`** | Colorea puntos por Z |
| `CCNAYUDA` | **`GMCOLORZAYUDA`** | Ayuda de GMCOLORZ |

## Hidrografía

| Ahora | GeoMar | Qué hace |
|---|---|---|
| `IXYZ` | **`GMXYZ`** | Importa XYZ con simbología |
| `PZ` | **`GMXYZPROCESA`** | Procesa XYZ (archivo o dibujo) |
| `XYZU` | **`GMXYZUNIR`** | Une archivos XYZ |
| `EXYZ` | **`GMXYZEXP`** | Exporta puntos a XYZ |
| `XYZLOTES` | **`GMXYZLOTES`** | Lista lotes importados |
| `XYZBORRAR` | **`GMXYZBORRAR`** | Borra un lote |
| `XYZRESTAURAR` | **`GMXYZCAPAS`** | Restaura capas de los lotes |
| `XYZAYUDA` | **`GMXYZAYUDA`** | Ayuda de XYZ |
| `IZ` | **`GMZINVERTIR`** | Invierte el signo de Z |
| `OZ` | **`GMZSUMAR`** | Suma una distancia a Z |
| `ZM` | **`GMZRANGO`** | Z mínima y máxima |
| `PIT` | **`GMSONDAPUNTOS`** | Puntos desde cifras de sondaje en texto |
| `ESON` | **`GMSONDAETQ`** | Etiqueta sondajes (plano de sondas) |
| `RSON` | **`GMSONDAREDUCIR`** | Reduce sondajes sin encimar |
| `PERFIL` | **`GMSECCIONES`** | Secciones batimétricas |
| `BNP` | **`GMBORDENUBE`** | Borde e islas de una nube de puntos |
| `LNWP` | **`GMLINEASPARALELAS`** | Líneas planeadas paralelas |
| `LNWT` | **`GMLINEASTRANSV`** | Líneas planeadas transversales |
| `RLNW` | **`GMLINEASRECORTA`** | Recorta líneas planeadas a un polígono |
| `ILNW` | **`GMLNWIMP`** | Importa .LNW de HYPACK |
| `ELNW` | **`GMLNWEXP`** | Exporta .LNW de HYPACK |
| `IBRD` | **`GMBRDIMP`** | Importa borde .BRD |
| `EBRD` | **`GMBRDEXP`** | Exporta borde .BRD |

## Bloques

| Ahora | GeoMar | Qué hace |
|---|---|---|
| `IBM` | **`GMBLOQUECOPIA`** | Copia un bloque a varios puntos |
| `IBC` | **`GMBLOQUECAPAS`** | Bloques en puntos por capa |
| `IBCZ` | **`GMBLOQUEESCALA`** | Bloques con escalas definidas |
| `ARBOLES` | **`GMARBOL`** | Inserta árbol |
| `RAP` | **`GMRAP`** | Inserta RAP |
| `DES` | **`GMDESCARGA`** | Inserta descarga |
| `IBPV` | **`GMPOZOVISITA`** | Inserta pozo de visita existente |
| `IBTM` | **`GMPOSTETM`** | Inserta poste de TM |
| `CFE` | **`GMPOSTECFE`** | Inserta poste de CFE |
| `VERBLOQUES` | **`GMVERBLOQUES`** | Ver bloques del dibujo |
| `VERCAPAS` | **`GMVERCAPAS`** | Ver capas requeridas |
| `CONFIGESCALAS` | **`GMVERESCALAS`** | Ver escalas |

## GeoMar (sistema)

| Ahora | GeoMar | Qué hace |
|---|---|---|
| `MEMOPRO` | **`GEOMAR`** | Todos los comandos, con buscador |
| `MEMO_AYUDA` | **`GMAYUDA`** | Lista de comandos |
| `MEMO_CONFIG` | **`GMCONFIG`** | Configurar |
| `MEMO_INFO` | **`GMINFO`** | Versión y archivos |
| `MEMO_MENU` | **`GMMENU`** | Mostrar el menú |
| `MEMO_VERIFICAR` | **`GMVERIFICAR`** | Comprobar que todo carga |
| `MEMO_COMPILAR` | **`GMCOMPILAR`** | Compilar a FAS (AutoCAD) |
| `MEMO_QUITAR_ANTERIOR` | **`GMQUITARMEMO`** | Quitar el menú MemoPRO/Memo viejo |

## Duplicados que se quitan

| Ahora | Era lo mismo que | En GeoMar |
|---|---|---|
| `XYZ` | `IXYZ` | `GMXYZ` |
| `P-Z` | `PZ` | `GMXYZPROCESA` |
| `XYZUNIR` | `XYZU` | `GMXYZUNIR` |
| `XYZEXPORTAR` | `EXYZ` | `GMXYZEXP` |
| `BORDESNUBE` | `BNP` | `GMBORDENUBE` |
| `MLL` | `MALLA-PUNTOS` | `GMMALLA` |
| `EXP` | `EXPORTAR-PUNTOS` | `GMPUNTOSEXP` |
| `CCN` | `COLZ` | `GMCOLORZ` |
| `CCNT` | `COLZ` | `GMCOLORZ` |
| `ETM` | `ECN-ETIQM` | `GMCURVAETQ1` |
| `FUSIONHATCH` | `FH` | `GMHATCHUNIR` |
| `SEPARAHATCH` | `SPH` | `GMHATCHSEPARAR` |
| `RENUMERARVECINO` | `BNUM` | `GMBACHENUM` |

Total: 140 comandos, 13 duplicados quitados.
