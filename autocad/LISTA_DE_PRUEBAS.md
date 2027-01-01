# Lista de pruebas - GeoMar 4.0.0

> Archivo generado por `herramientas/construir_bundle.py`, a partir de `catalogo.py`.
> Imprime esta lista o cópiala a Excel y marca cada prueba.

## 0. Prueba automática (2 minutos, en cada programa)

1. Abre un **dibujo nuevo** (con plantilla vacía) en AutoCAD o en ZWCAD.
2. Escribe `GMIN`: debe decir *GeoMar 4.0.0 en AutoCAD* (o *en ZWCAD*), la carpeta, *Biblioteca MEMO_Lib: cargada* y *Menú GeoMar: cargado* (en ZWCAD, *Menú GeoMar_ZW: cargado*).
3. Escribe `GMVR` y presiona Enter: al final debe decir **Todo correcto**.
   Si aparece *ERROR AL CARGAR* o *NO DEFINIDO*, copia ese texto y envíamelo.

## 1. Lo nuevo en 4.0: GeoMar (probar primero)

MemoPRO ahora se llama **GeoMar** y cada comando tiene un nombre nuevo: `GM` + dos letras (la lista completa, con el nombre de antes, está en `docs/GeoMar_Comandos.md`). Los nombres de antes siguen funcionando escritos.

| # | Qué hacer | Qué debe pasar | ¿Bien? |
|---|---|---|---|
| G1 | Cierra AutoCAD y ZWCAD. Doble clic en `INSTALAR.bat` | Borra `MemoPRO.bundle` y `%APPDATA%\MemoPRO` (*Borrada: ...*) e instala `GeoMar.bundle` | |
| G2 | Abre AutoCAD | *GeoMar 4.0.0 listo en AutoCAD*; si seguía el menú MemoPRO, *se quitó el menú anterior MemoPRO*. En la cinta, la ficha **GeoMar** (y ya no la de MemoPRO) | |
| G3 | Pasa el cursor sobre un botón, por ejemplo *Bacheo* → *Bacheo RS* | La etiqueta termina en el nombre nuevo, por ejemplo *(GMBD)* | |
| G4 | Escribe `GMBD`, y después `RS` | Los dos hacen lo mismo | |
| G5 | `GEOMAR` | El cuadro de todos los comandos; *Ejecutar* corre el comando con su nombre GM | |
| G6 | `GMAY` | La ayuda lista los comandos con su nombre GM | |
| G7 | `GMTC` y `-GMTC` | Lo mismo que `TCOLOR` y `-TCOLOR` | |
| G7b | Ficha *GeoMar* de la cinta (y menú desplegable *GeoMar*) | Grupos por lo que hacen: Textos, Secciones y áreas, Hatch, Estimaciones, Bacheo, Vistas / Layout, Topografía, **Curvas de nivel**, **Colores**, Hidrografía, **HYPACK**, Bloques y GeoMar; sin *Nube de Puntos* ni *Batimetría*, y cada comando en un solo grupo | |
| G7c | Flecha de abajo de *Curvas de nivel*, *Hidrografía* y *Textos* | Ahí están los comandos que antes no tenían botón (`GMNQ`, `GMNS`, `GMXR`, `GMAO`, `GMFA`...) | |
| G8 | ZWCAD: `APPLOAD` → `%APPDATA%\GeoMar\GeoMar_Instalar.lsp` | Menú **GeoMar** y barra **GeoMar**; el menú MemoPRO_ZW ya no está | |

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
| A9 | `MLL` | El encabezado dice *MALLA DE PUNTOS v4.7 + GeoMar 4.0.0* | |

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
| Z1 | Doble clic en `INSTALAR.bat` | Windows pide permiso de administrador (responde Sí). Dice *Instalado para AutoCAD en: C:\Program Files\...* y *Copia para ZWCAD en: ...\AppData\Roaming\GeoMar* | |
| Z1b | `INSTALAR.bat` con AutoCAD abierto | Avisa que AutoCAD está abierto y espera a que lo cierres | |
| Z1c | Con una copia vieja en `%APPDATA%\Autodesk\ApplicationPlugins\MEMO_SISTEMA.bundle` (o `GeoMar.bundle`): `INSTALAR.bat` | La borra antes de pedir permiso de administrador. Al abrir AutoCAD ya no sale *MEMO SISTEMA 2.5.2 listo* ni *se reemplazó la versión...* | |
| Z1d | Con una carpeta vieja que tenga `MEMO_Cargador.lsp` dentro de `C:\Program Files\Autodesk\AutoCAD 20xx\Support`: `INSTALAR.bat` | Al final dice *ATENCION: hay copias viejas ... dentro de AutoCAD* con esa carpeta (o el `.bundle` completo) y **no** la borra | |
| Z2 | AutoCAD: abre un dibujo | *GeoMar 4.0.0 listo en AutoCAD* y en la cinta la ficha *GeoMar*, sin agregarla a mano en CUI. Si tenías las tres fichas de la 3.2.3, queda sólo *GeoMar* | |
| Z2a | AutoCAD con una copia de una versión anterior instalada | *ATENCIÓN, hay copias anteriores de GeoMar instaladas* y debajo la carpeta que hay que borrar (el `.bundle` completo). Con la copia de `%APPDATA%\GeoMar` (misma versión) no sale ese aviso | |
| Z2b | AutoCAD: `APPLOAD` → `%APPDATA%\GeoMar\GeoMar_Instalar.lsp` | Muestra el diagnóstico (copias instaladas, menú, SECURELOAD) y deja los comandos cargados. Al reabrir AutoCAD carga solo; no pregunta nada mientras la ventana de APPLOAD está abierta y el menú GeoMar queda en la barra de menús | |
| Z2c | AutoCAD: ficha *GeoMar* | Paneles en el orden del menú Memo original (Textos, Secciones y áreas, Hatch, Estimaciones, Bacheo, Vistas / Layout, Topografía, Curvas de nivel, Colores, Hidrografía, HYPACK, Bloques, GeoMar), cada uno con los comandos que tenía ese grupo | |
| Z2d | AutoCAD: flecha de abajo de un panel con comandos nuevos (por ejemplo *Batimetría*) | Se despliegan los comandos que no estaban en el menú original (en *Batimetría*, los de XYZ-Tools) | |
| Z2e | Menú desplegable *GeoMar* (barra de menús) | Mismo orden que el menú Memo original, con *Bacheo* dentro de *Estimaciones*; los comandos nuevos de cada grupo están en *Más comandos* | |
| Z3 | ZWCAD: `APPLOAD` → `%APPDATA%\GeoMar\GeoMar_Instalar.lsp` | *Rutas de soporte: listas*, aparecen el menú **GeoMar** arriba y la barra de herramientas **GeoMar**, y dice *listo en ZWCAD* | |
| Z4 | ZWCAD: ciérralo, ábrelo y abre otro dibujo | El menú sigue y los comandos funcionan sin volver a usar APPLOAD | |
| Z5 | ZWCAD: clic derecho sobre una barra de herramientas → *GeoMar_ZW* | Se puede mostrar una barra por grupo del menú (*GeoMar Textos*, *GeoMar Secciones y áreas*, *GeoMar Hatch*, *GeoMar Estimaciones*, *GeoMar Bacheo*, *GeoMar Vistas / Layout*, *GeoMar Topografía*, *GeoMar Curvas de nivel*, *GeoMar Colores*, *GeoMar Hidrografía*, *GeoMar HYPACK*, *GeoMar Bloques*), con sus iconos | |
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


### Textos

| Comando | Qué debe hacer | OK |
|---|---|---|
| `GMTX` (antes `CTB`) | Caja de herramientas de texto (diálogo con 6 herramientas). | |
| `GMCT` (antes `CTX`) | Cambia los textos seleccionados por un texto tecleado (Enter = usar el texto copiado). | |
| `GMCE` (antes `CTE`) | Copia texto con opción de estilo. | |
| `GMCP` (antes `CTP`) | Copia texto con propiedades (texto / todo / sólo rotación). | |
| `GMNU` (antes `CTN`) | Copia texto con numeración automática (V-1, V-2, V-3...). | |
| `GMIG` (antes `IPT`) | Iguala propiedades de texto. | |
| `GMAL` (antes `ALIT`) | Alinea textos (TEXT/MTEXT) en vertical u horizontal. | |
| `GMRT` (antes `RTT`) | Rota textos sobre su punto medio. | |
| `GMMM` (antes `UL`) | Cambia entre mayúsculas y minúsculas. | |
| `GMAA` (antes `CTAF`) | Cambia altura y factor de ancho de textos. | |
| `GMPS` (antes `PS`) | Agrega prefijo y/o sufijo a varios textos. | |
| `GMST` (antes `ST`) | Suma los valores numéricos de los textos seleccionados. | |
| `GMSV` (antes `STV`) | Suma o resta un valor a textos numéricos. | |
| `GMAO` (antes `CTAF2`) | Cambia altura y factor de ancho con opciones. | |
| `GMFA` (antes `CTF`) | Cambia sólo el factor de ancho de textos. | |
| `GMPI` (antes `PREFSUFIND`) | Agrega prefijo/sufijo texto por texto. | |
| `GMPG` (antes `SETPREFSUF`) | Establece los valores por defecto de PS. | |
| `GMPV` (antes `VERPREFSUF`) | Muestra los valores guardados de PS. | |
| `GMPL` (antes `LIMPIARPREFSUF`) | Limpia los valores guardados de PS. | |

### Secciones y áreas

| Comando | Qué debe hacer | OK |
|---|---|---|
| `GMAR` (antes `MAREA`) | Cuadro de diálogo de áreas: elige la herramienta y cómo escribir el área. | |
| `GMAT` (antes `HA`) | Hatch o área cerrada -> su texto, uno tras otro (Enter = terminar). Formato según MAREA. | |
| `GMAS` (antes `AC`) | Tocar dentro de los contornos y sumar por tipo (AC=, ACA=, AB=, ASR=, AT=); respeta tus capas. | |
| `GMAC` (antes `AS`) | Área entre la línea de terreno y la de corte, con su fórmula por trapecios. | |
| `GMAH` (antes `AH`) | Hatches seleccionados -> su texto del mismo tipo (motor de EA, por recuadro de sección). | |
| `GMAE` (antes `EA`) | Secciones: etiquetar por capa y exportar a Excel con hoja RESUMEN (cuadro de diálogo). | |
| `GMET` (antes `ELTN`) | Coloca elevaciones de terreno natural en secciones (escala vertical 1:1000 o 1:100). | |
| `GMRN` (antes `R00`) | Cambia números de los textos por 00.00 (conserva 'M2'). | |
| `GMFG` (antes `CAS`) | Generador: triángulos, trapecios, rectángulos, círculos con su fórmula y el área total. | |
| `GMAX` (antes `HAEA-EXPORT`) | Sólo exporta las áreas a Excel/CSV. | |

### Hatch

| Comando | Qué debe hacer | OK |
|---|---|---|
| `GMHF` (antes `FH`) | Fusiona varios hatches en uno solo con el patrón de referencia. | |
| `GMHS` (antes `SPH`) | Separa un hatch compuesto en un hatch por frontera. | |
| `GMHI` (antes `CHS`) | Crea un hatch con las propiedades de otro. | |

### Estimaciones

| Comando | Qué debe hacer | OK |
|---|---|---|
| `GMTA` (antes `MTABLA`) | Tabla de conceptos desde el portapapeles: detecta el formato (5 col. Obras Públicas, 7 Asipona, 4 SSA) y llama a COP/ASI/CSSA. | |
| `GMTO` (antes `COP`) | Tabla de conceptos de 5 columnas (No. \| Código \| Concepto \| Unidad \| Precio). Lee lo copiado en Excel (portapapeles). | |
| `GMTP` (antes `ASI`) | Tabla de conceptos de 7 columnas (No. \| Código \| Descripción \| Unidad \| P.U. \| Cantidad \| Importe) con total. Lee el portapapeles. | |
| `GMTS` (antes `CSSA`) | Tabla de conceptos formato SSA (No. \| Concepto \| Unidad \| Cantidad) con recuadros. Lee el portapapeles. | |
| `GMQC` (antes `LCO`) | Borra TEXT y MTEXT de la capa CONCEPTOS. | |
| `GMQT` (antes `LIMPIARTABLA`) | Borra textos de las capas CONCEPTOS y ENCABEZADOS (tablas COP/ASI). | |
| `GMQS` (antes `LIMPIARCSSA`) | Borra los elementos creados por CSSA. | |

### Bacheo

| Comando | Qué debe hacer | OK |
|---|---|---|
| `GMBF` (antes `MBACHEO`) | Bacheo paso a paso: Dibujar > Numerar > Cotar > Hatch > Exportar. | |
| `GMBD` (antes `RS`) | Dibuja rectángulos (baches) de cualquier medida, con cotas por fuera y hatch individual en capa Hatch_Bache. | |
| `GMBN` (antes `BNUM`) | Renumera los rectángulos seleccionados por vecino más cercano. | |
| `GMBC` (antes `COTB`) | Anota largo y ancho de cada rectángulo en la capa GEOMETRIA_RECTANGULOS. | |
| `GMBS` (antes `HR`) | Sin preguntas: sombreado SÓLIDO al 70% de transparencia en todos los baches (reemplaza los anteriores). | |
| `GMBB` (antes `BTR`) | Borra los textos que quedan dentro de los rectángulos seleccionados. | |
| `GMBE` (antes `EXR`) | Llena el formato Generador de Bacheo (Excel): No., largo y ancho en bloques de 5 columnas x 22; área, volumen y acumulados por fórmula. | |
| `GMBX` (antes `EXRCSV`) | Exportación anterior a CSV: número, largo, ancho, área, volumen y acumulado. | |
| `GMBR` (antes `RSHATCH`) | Vuelve a aplicar el hatch a polilíneas existentes. | |
| `GMBG` (antes `RS-CONFIG`) | Configura patrón, escala, ángulo, color y capa del hatch de RS. | |
| `GMBL` (antes `VERLISTA`) | Muestra la lista de rectángulos en memoria. | |
| `GMBI` (antes `VERXDATA`) | Muestra el XDATA de los rectángulos. | |
| `GMBA` (antes `AXD`) | Asigna XDATA (número, largo, ancho) a rectángulos existentes. | |
| `GMCD` (antes `RSC`) | Crea cotas con 2 decimales (estilo de RS). | |
| `GMEC` (antes `AEC`) | Actualiza el estilo de cota usado por RS. | |
| `GMRD` (antes `RC2`) | Redondea cotas existentes a 2 decimales. | |

### Vistas / Layout

| Comando | Qué debe hacer | OK |
|---|---|---|
| `GMVC` (antes `CV`) | Crea vistas en capa VISTAS a partir de puntos. | |
| `GMVG` (antes `GV`) | Guarda la vista actual con número o nombre. | |
| `GMVA` (antes `AV`) | Restaura una vista guardada. | |
| `GMVB` (antes `BV`) | Lista y borra vistas guardadas. | |
| `GMYC` (antes `CLO`) | Copia el layout activo N veces con prefijo. | |
| `GMYB` (antes `SL`) | Elimina layouts seleccionados de una lista. | |
| `GMYP` (antes `CFTL`) | Configura página de varios layouts a la vez (copiar de uno existente). | |
| `GMJP` (antes `IJPG`) | Exporta el área seleccionada a imagen JPG/PNG con recorte exacto. | |
| `GMEM` (antes `IJPG-EMF`) | Exporta el área seleccionada a EMF vectorial sin bordes. | |
| `GMJC` (antes `IJPG-PC3`) | Configura el trazador PC3 para JPG/PNG. | |

### Topografía

| Comando | Qué debe hacer | OK |
|---|---|---|
| `GMIP` (antes `ICE`) | Importa puntos desde TXT/CSV/XYZ con capas y etiquetas. | |
| `GMUP` (antes `UPP`) | Une puntos con una polilínea. | |
| `GMPC` (antes `PCC`) | Clasifica puntos y textos de CivilCAD en capas. | |
| `GMBP` (antes `BPOL`) | Borra/recorta objetos por un objeto cerrado. | |
| `GMMA` (antes `MALLA-PUNTOS`) | Genera malla de puntos desde puntos con elevación (red de triángulos, también siguiendo un arroyo) o desde curvas de nivel, con coloreo y etiquetas. | |
| `GMEP` (antes `EXPORTAR-PUNTOS`) | Exporta los puntos seleccionados (Enter = los de la malla) a XYZ con espacios para HYPACK, CSV o TXT, eligiendo la carpeta. | |
| `GMCY` (antes `X-Y`) | Exporta las coordenadas X Y de una polilínea a TXT. | |
| `GMCO` (antes `COR`) | Actualiza textos con coordenadas (decimales y prefijo). | |
| `GMCM` (antes `CORM`) | Actualiza textos E/N/Z con las coordenadas de varios puntos. | |
| `GMPE` (antes `PTE`) | Rotula la pendiente entre dos puntos. | |
| `GMOI` (antes `IORTO`) | Inserta una ortofoto (JP2, TIF, ECW, SID, JPG, PNG) en su lugar y a su escala, con su archivo de mundo o su georreferencia interna, en la capa ORTOFOTO y al fondo. | |
| `GMOR` (antes `RORTO`) | Recorta una ortofoto del dibujo con un polígono y guarda un archivo nuevo sólo con lo recortado, sin perder calidad (TIF, JP2, PNG o JPG); la original no se modifica. Usa GDAL (QGIS u OSGeo4W). | |
| `GMOC` (antes `CLIPIT`) | Recorta una imagen con una polilínea cerrada (rectángulo o polígono). | |
| `GMUR` (antes `UPPA`) | UPP con referencia a objetos automática (nodo, punto medio, intersección). | |
| `GMCR` (antes `COR2`) | Coordenadas rápido (3 decimales, con prefijo). | |

### Curvas de nivel

| Comando | Qué debe hacer | OK |
|---|---|---|
| `GMCN` (antes `ECN`) | Asigna elevación a curvas de nivel y las etiqueta (menú principal). | |
| `GMNP` (antes `ECN-P`) | ECN: propagación de elevación por clic. | |
| `GMNM` (antes `ECN-M`) | ECN: método manual. | |
| `GMNE` (antes `ECN-ETIQ`) | ECN: etiquetas automáticas con intervalo. | |
| `GMNI` (antes `ECN-ETIQM`) | ECN: etiqueta manual con intervalo. | |
| `GMNC` (antes `ECN-RECOLOR`) | ECN: colorear por elevación. | |
| `GMND` (antes `ECN-DUPLICADOS`) | ECN: limpia etiquetas duplicadas. | |
| `GMNQ` (antes `ECN-QUITAR`) | ECN: quitar elevación/etiquetas de lo seleccionado. | |
| `GMNS` (antes `ECN-LIMPIA`) | ECN: restaura colores originales. | |
| `GMNH` (antes `ECN-DESHACER`) | ECN: deshace el último coloreo. | |
| `GMNL` (antes `ECN-LISTA`) | ECN: lista curvas por capa/elevación. | |
| `GMNG` (antes `ECN-CONFIG`) | ECN: configurar parámetros. | |

### Colores

| Comando | Qué debe hacer | OK |
|---|---|---|
| `GMTC` (antes `TCOLOR`) | Elige la tabla de colores (.HCF de HYPACK) que usan todos los comandos que colorean por elevación o profundidad: COLZ, XYZ-Tools, MALLA-PUNTOS, CPEC y ECN. Rango: el mismo estilo de colores con otro mínimo, máximo e intervalo. También lista las bandas y dibuja la leyenda. | |
| `GMCZ` (antes `COLZ`) | Colorea curvas, puntos y textos por elevación o profundidad, con las paletas de GeoMar o una tabla de color de HYPACK (.HCF); también guarda la tabla como .HCF (no modifica geometría). | |
| `GMPZ` (antes `CPEC`) | Colorea puntos AutoCAD según su elevación (con la tabla de colores de TCOLOR si está activa). | |
| `GMCA` (antes `CCNAYUDA`) | Ayuda de CCN. | |
| `-GMTC` (antes `-TCOLOR`) | TCOLOR en la línea de comandos: Tabla, Rango, Z, Usar, Lista y Leyenda. | |

### Hidrografía

| Comando | Qué debe hacer | OK |
|---|---|---|
| `GMXI` (antes `IXYZ`) | Importa archivos XYZ con simbología por profundidad. | |
| `GMXP` (antes `PZ`) | Procesa puntos XYZ de un archivo o del dibujo: invertir, offset, rangos de Z, eliminar rango, Z mín/máx. | |
| `GMXU` (antes `XYZU`) | Une varios archivos XYZ. | |
| `GMXE` (antes `EXYZ`) | Exporta puntos seleccionados a XYZ. | |
| `GMSP` (antes `PIT`) | Convierte cifras de sondaje escritas como texto (TEXT, MTEXT, bloques) en puntos con su Z: lee -18 36, 18,36 y el decimal más chico (en el mismo MTEXT o en un texto aparte); capa, color (o tabla TCOLOR), signo de profundidad, no duplica, selecciona lo que no pudo leer y exporta a XYZ. | |
| `GMSE` (antes `ESON`) | Pone a cada punto la etiqueta de su sondaje, como en un plano de sondas: profundidad o Z, decimales, decimal más chico (con punto o de carta), lugar, rotación, capas por intervalo o por banda de la tabla de colores, color; al volver a etiquetar reemplaza las anteriores. | |
| `GMSR` (antes `RSON`) | Reduce sondajes ya dibujados (puntos con su etiqueta, etiquetas solas y bloques con atributo): sin encimar etiquetas para el plano, del más somero al más profundo, o uno por celda. Los quitados van a una capa _ELIMINADOS apagada o se borran. | |
| `GMPF` (antes `PERFIL`) | Genera secciones transversales batimétricas con retícula y área. | |
| `GMXL` (antes `XYZLOTES`) | Lista los lotes importados. | |
| `GMXB` (antes `XYZBORRAR`) | Borra un lote importado. | |
| `GMXR` (antes `XYZRESTAURAR`) | Restaura la visibilidad de capas. | |
| `GMXA` (antes `XYZAYUDA`) | Ayuda de XYZ-Tools. | |
| `GMZI` (antes `IZ`) | Invierte el signo de Z de los puntos seleccionados. | |
| `GMZO` (antes `OZ`) | Suma una distancia a la Z de los puntos seleccionados. | |
| `GMZM` (antes `ZM`) | Muestra Z mínima y máxima de la selección. | |

### HYPACK

| Comando | Qué debe hacer | OK |
|---|---|---|
| `GMLP` (antes `LNWP`) | Líneas planeadas de HYPACK paralelas a un eje (línea o polilínea): separación, lado, cantidad, nombres; se pueden recortar o ajustar al borde de un polígono y exportar a .LNW. | |
| `GMLT` (antes `LNWT`) | Líneas planeadas de HYPACK transversales a un eje, nombradas con su cadenamiento (0+020); se pueden recortar o ajustar al borde de un polígono y exportar a .LNW. | |
| `GMLR` (antes `RLNW`) | Recorta líneas planeadas ya dibujadas a un polígono (lo de adentro, o lo de afuera con un borde Outside) o las ajusta a su borde; el rótulo del nombre se mueve al nuevo inicio. | |
| `GMLI` (antes `ILNW`) | Importa las líneas planeadas de un archivo .LNW de HYPACK, con su nombre. | |
| `GMLE` (antes `ELNW`) | Exporta líneas y polilíneas a un archivo .LNW de HYPACK (2 decimales, como HYPACK). | |
| `GMDI` (antes `IBRD`) | Importa un borde .BRD de HYPACK; Inside en la capa HYP_BORDE y Outside (islas) en HYP_BORDE_OUTSIDE. | |
| `GMDE` (antes `EBRD`) | Exporta una polilínea cerrada o círculo como borde .BRD de HYPACK, Inside (se quedan los puntos de adentro) u Outside (islas). | |
| `GMDN` (antes `BNP`) | Borde exterior e islas de una nube de puntos (POINT), como en una superficie de Civil 3D: quita los triángulos con lados más largos que la longitud máxima y dibuja polilíneas cerradas 2D o 3D. | |

### Bloques

| Comando | Qué debe hacer | OK |
|---|---|---|
| `GMIM` (antes `IBM`) | Copia un bloque de referencia a múltiples puntos. | |
| `GMIC` (antes `IBC`) | Inserta bloques en los puntos de capas *-Punto detectando la escala. | |
| `GMIE` (antes `IBCZ`) | Inserta bloques en capa con escalas definidas. | |
| `GMMB` (antes `VERBLOQUES`) | Muestra los bloques existentes en el dibujo. | |
| `GMME` (antes `CONFIGESCALAS`) | Muestra las escalas configuradas. | |
| `GMIA` (antes `ARBOLES`) | Inserta 'Arbol' (escala 760.32). | |
| `GMIR` (antes `RAP`) | Inserta 'RAP'. | |
| `GMID` (antes `DES`) | Inserta 'Descarga'. | |
| `GMIV` (antes `IBPV`) | Inserta 'PV Existente'. | |
| `GMIT` (antes `IBTM`) | Inserta 'Poste de TM'. | |
| `GMIF` (antes `CFE`) | Inserta 'Poste de CFE'. | |
| `GMMC` (antes `VERCAPAS`) | Muestra las capas finales requeridas. | |

### GeoMar

| Comando | Qué debe hacer | OK |
|---|---|---|
| `GEOMAR` (antes `MEMOPRO`) | Cuadro con todos los comandos por grupo y con buscador: elige uno y se ejecuta (útil en ZWCAD, que no tiene las fichas). | |
| `GMAY` (antes `MEMO_AYUDA`) | Lista todos los comandos de GeoMar por categoría. | |
| `GMCF` (antes `MEMO_CONFIG`) | Anchos de tablas, espesor de bacheo, uso del portapapeles, etc. | |
| `GMIN` (antes `MEMO_INFO`) | Muestra versión, carpeta y archivos cargados de GeoMar. | |
| `GMVR` (antes `MEMO_VERIFICAR`) | Carga todos los archivos y comprueba que cada comando exista (usar en un dibujo nuevo). | |
| `GMFS` (antes `MEMO_COMPILAR`) | Sólo AutoCAD: compila los LISP a FAS en %APPDATA%\MEMO_SISTEMA\FAS para cargar más rápido. | |
| `GMQM` (antes `MEMO_QUITAR_ANTERIOR`) | Descarga el menú anterior 'MEMO' (Memo.cuix) para que no se duplique. | |
| `GMMN` (antes `MEMO_MENU`) | Carga el menú GeoMar si no está cargado: fichas en AutoCAD; menú y barras de herramientas en ZWCAD. | |
