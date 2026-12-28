# Comandos en prueba

LISP que todavía **no** forman parte de MemoPRO: no entran al bundle ni a la
cinta. Se cargan a mano (APPLOAD) para probarlos en AutoCAD; cuando quedan
bien se pasan a `fuente/` y al catálogo (`herramientas/catalogo.py`).

## En prueba

### `ESON_EtiquetarSondajes.lsp`: etiquetar sondajes (1.1)

`ESON` pone a cada punto seleccionado la etiqueta de su sondaje, como en un
plano de sondas, con los mismos ajustes que las Etiquetas de IXYZ (altura 0.6,
factor de ancho 0.7, separación en Y 1.2, decimales, estilo MONOTXT4, texto en
Z 0 o a la elevación del punto) y además: profundidad sin signo (o la Z), 0 a 3 decimales, formato
normal, decimal más chico con punto o sin punto y abajo (carta); centrada,
debajo o con el punto decimal sobre el punto; rotación; una capa, por
intervalo de profundidad o por banda de la tabla TCOLOR; color por capa, de la
tabla o del punto. Cada etiqueta guarda el handle de su punto (MEMO_ESON): al
volver a etiquetar se reemplazan. RSON (desde esta versión) y PIT leen estas
etiquetas. Prueba sin AutoCAD: `python herramientas/probar_eson.py`.

### `PIT_PuntoInsTexto.lsp`: punto en texto (6.1)

6.1: botón **Etiquetas...** con el mismo cuadro que las Etiquetas de IXYZ
(Anotar Z, altura, factor de ancho, separación en Y, decimales, estilo, valor
absoluto, elevación, una capa con su nombre): cada punto nuevo lleva su
etiqueta, del color del punto. ESON las reemplaza si se vuelven a etiquetar.

`PIT` abre un cuadro (capa, color o tabla TCOLOR, lugar del punto, signo de
profundidad, no duplicar, borrar textos, exportar a XYZ) y convierte cifras
escritas como texto en puntos con su Z. Lee `-18 36`, `18,36`, MTEXT con el
decimal más chico y junta el entero con su decimal escrito aparte. Copia ASCII
de `fuente/PIT_PuntoInsTexto.lsp` (`python herramientas/lsp_ascii.py`).
Prueba sin AutoCAD: `python herramientas/probar_pit.py`.

### `TCOLOR_TablaColores.lsp`: tabla de colores (v1.1)

Archivo solo para probar con `APPLOAD` (trae las funciones `memo:tc-` de
MEMO_Lib; funciona con o sin MemoPRO). Al cargarse dice *TCOLOR v1.0
(prueba) cargado*. Si al escribir `TCOLOR` AutoCAD corre `COUNTCOLOR`, es
que TCOLOR no está cargado (AutoCAD busca un comando que contenga
"TCOLOR").

`TCOLOR` abre un cuadro de diálogo con todo; `-TCOLOR` [Tabla/Rango/Z/Usar/Lista/Leyenda]
lo hace en la línea de comandos. Elige la tabla `.HCF`, cambia su
rango con el mismo estilo de colores (guarda otro `.HCF`), Z profundidad o
cota, Usar Si/No, lista las bandas y dibuja la leyenda. Detalles en
`docs/TCOLOR_TablaColores.md`.

Los cambios en COLZ, XYZ-Tools, MALLA-PUNTOS, CPEC y ECN para usar la tabla se
prueban después, uno por uno.

El archivo se arma desde `fuente/` con `python herramientas/armar_tcolor_prueba.py`.
Prueba sin AutoCAD: `python herramientas/probar_tcolor.py` (sección 0).

## Ya pasaron a MemoPRO

* `RSON_ReducirSondajes.lsp` (reducir sondajes dibujados): en MemoPRO 3.2.18, en
  `fuente/RSON_ReducirSondajes.lsp` y en el grupo *Batimetría*; notas en
  `docs/RSON_ReducirSondajes.md`.
* `HYP_LineasBordes.lsp` (HYPACK: `LNWP`, `LNWT`, `RLNW`, `ILNW`, `ELNW`, `IBRD`,
  `EBRD`): en MemoPRO 3.2.16, en `fuente/HYP_LineasBordes.lsp` y en el grupo
  *Batimetría*; notas en `docs/HYP_LineasBordes.md`.
* `BNP_BordesNube.lsp` (bordes de una nube de puntos): en MemoPRO 3.2.12, en
  `fuente/BNP_BordesNube.lsp` y en el grupo *Batimetría* (desde 3.2.14).
* `ORTO_Ortofotos.lsp` (ortofotos: `IORTO` y `RORTO`): en MemoPRO 3.2.13, en
  `fuente/ORTO_Ortofotos.lsp` y en el grupo *Topografía*; notas en
  `docs/ORTO_Ortofotos.md`.
