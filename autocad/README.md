# GeoMar para AutoCAD y ZWCAD

*(Antes MemoPRO.)*

Rutinas LISP para estimaciones, secciones, topografía y batimetría, con **instalación en un paso** y un **menú de fichas con iconos**.

![Ficha GeoMar](docs/vista_previa_fichas.png)

## Instalar

Funciona con **AutoCAD 2018 o posterior** (también Civil 3D y Map) y con **ZWCAD 2018 o posterior**, en **inglés o en español**.

1. Descarga [`GeoMar_bundle.zip`](GeoMar_bundle.zip) y descomprímelo.
2. Cierra AutoCAD y ZWCAD.
3. Doble clic en **`INSTALAR.bat`** y responde **Sí** cuando Windows pida permiso de administrador. Instala el bundle de AutoCAD en Program Files (ubicación de confianza: AutoCAD carga los LISP sin preguntar) y deja una copia para ZWCAD en `%APPDATA%\GeoMar`. Si AutoCAD o ZWCAD están abiertos, espera a que los cierres.

**AutoCAD**

4. Abre AutoCAD: aparece la ficha **GeoMar**, con los grupos del menú *Memo* de antes y en el mismo orden. Si no aparece: escribe `_CUI` → a la izquierda, *Espacios de trabajo* → tu espacio actual → *Personalizar espacio de trabajo* → en *Archivos de personalización parcial*: GEOMAR → *Cinta de opciones* → *Fichas* → marca **GeoMar** → *Hecho* → *Aceptar*.
5. **Sólo la primera vez**, si tenías el `Memo.cuix` anterior:
   - Escribe `GMQM`.
   - Quita los LISP viejos del *Conjunto de inicio* de `APPLOAD`.
6. **Si los comandos o el menú no cargan:** escribe `APPLOAD` y carga `%APPDATA%\GeoMar\GeoMar_Instalar.lsp`. Revisa la instalación, la repara y muestra un diagnóstico; si aun así no funciona, presiona F2 y envía una captura de ese texto.
7. **Si al abrir dice *ATENCIÓN, hay copias anteriores de GeoMar instaladas*** (o vuelve a salir *MEMO SISTEMA 2.5.2*): cierra AutoCAD y borra las carpetas que indica. La de tu perfil se abre con **Win + R** → `%APPDATA%\Autodesk\ApplicationPlugins`.
8. **Si AutoCAD se queda en el logo al abrir:** suele ser una copia vieja puesta a mano dentro de la carpeta de AutoCAD. Ciérralo desde el Administrador de tareas y ejecuta de nuevo `INSTALAR.bat`: al final dice qué carpetas sacar de ahí (muévelas en lugar de borrarlas si guardaste ahí LISP tuyos).

**ZWCAD** (sólo la primera vez)

4. Escribe `APPLOAD` y carga `%APPDATA%\GeoMar\GeoMar_Instalar.lsp` (o arrástralo a la ventana del dibujo).
5. Aparecen el menú **GeoMar** y la barra de herramientas **GeoMar**. Las barras de cada grupo (*GeoMar Textos*, *GeoMar Secciones*...) se muestran con clic derecho sobre cualquier barra → *GeoMar_ZW*. ZWCAD no tiene las fichas de la cinta del GeoMar: usa el menú, las barras o el comando **`GEOMAR`**.

**En ambos:** en un dibujo nuevo ejecuta `GMVR`: debe decir *Todo correcto*.

Para actualizar, vuelve a ejecutar `INSTALAR.bat`; tu configuración se conserva (en ZWCAD no hace falta repetir el paso 4).

## Novedades 4.0: GeoMar

* **MemoPRO ahora se llama GeoMar.** Paquete `GeoMar.bundle`, ficha y menú **GeoMar**, barras *GeoMar* en ZWCAD. `INSTALAR.bat` borra las copias de MemoPRO, y al abrir AutoCAD o ZWCAD se quita solo el menú MemoPRO si seguía cargado.
* **Cada comando con un nombre GeoMar: `GM` + dos letras** que dicen lo que hace (por ejemplo `GMBD` Bacheo, `GMTC` Tabla de colores, `GMXI` Importar XYZ, `GMSP` PIT). La lista completa, por grupo y con el nombre de antes: [`docs/GeoMar_Comandos.md`](docs/GeoMar_Comandos.md). El menú, la cinta, la ayuda (`GMAY`) y el cuadro de todos los comandos (`GEOMAR`) usan los nombres nuevos; **los nombres de antes siguen funcionando escritos**.
* Los 13 comandos repetidos (`XYZ`, `P-Z`, `CCN`, `MLL`...) ya no tienen nombre GeoMar ni están en el menú; siguen funcionando escritos.
* **ESON** (Etiquetar sondajes) pasó al menú: Hidrografía, junto a PIT y Reducir sondajes.
* **Menú reacomodado por lo que hace cada comando**, cada uno en un solo grupo: *Textos*, *Secciones y áreas*, *Hatch*, *Estimaciones*, *Bacheo* (ya no dentro de Estimaciones en el menú desplegable), *Vistas / Layout* (con CAD a JPG/EMF), *Topografía* (puntos, coordenadas a texto, pendiente y ortofotos), **Curvas de nivel** (ECN y sus opciones), **Colores** (Tabla de colores, Color por Z), *Hidrografía* (XYZ, sondajes y perfil), **HYPACK** (líneas planeadas, bordes .BRD y Bordes de nube), *Bloques* y *GeoMar*. Ya no hay *Nube de Puntos* ni *Batimetría*; los comandos que no estaban en el menú (p. ej. `GMAO`, `GMFA`, `GMNQ`, `GMNS`, `GMXR`, `GMBI`) ahora están en *Más comandos* de su grupo.

## Novedades 3.2.20

* **Grupo Hidrografía.** *Nube de Puntos* y *Batimetría* se juntaron en **Hidrografía** (cinta y menú desplegable): *Importar XYZ* (`IXYZ`), *Procesar Z* (`PZ`), *Unir XYZ* (`XYZU`), *Exportar XYZ* (`EXYZ`), *PIT*, *PERFIL*, *Reducir sondajes*, *Tabla de colores*, *Color por Z*, *Bordes de nube*, las líneas `.LNW` y los bordes `.BRD`. En *Más comandos*: *Coord. polígono* (`X-Y`), los lotes de XYZ y `XYZ`, `P-Z`, `IZ`, `OZ`, `ZM`, que siguen funcionando escritos.
* **Importar XYZ sólo importa.** `XYZ` e `IXYZ` eran el mismo comando; el cuadro ya no trae los botones de Procesar, Unir, Exportar y P-Z (cada uno tiene su botón en Hidrografía). Queda *Etiquetas...* junto a *Buscar...*. `PZ` hace lo de `IZ`, `OZ` y `ZM` con *Fuente: Puntos del dibujo*.
* **ESON (Etiquetar sondajes), en prueba** (`en_prueba/ESON_EtiquetarSondajes.lsp`): la etiqueta de sondaje de cada punto ya dibujado, como en un plano de sondas, con los ajustes de las Etiquetas de IXYZ (profundidad sin signo, decimal más chico con o sin punto, lugar, rotación, capas por intervalo o por banda de TCOLOR, color de la tabla o del punto); al volver a etiquetar reemplaza las anteriores. **RSON** ahora lee las etiquetas con el decimal más chico.
* **TCOLOR 1.2: cada dibujo con su tabla de colores.** La tabla que se elige o edita en un dibujo se guarda en ese DWG; los dibujos sin tabla propia usan la tabla por defecto (*Asignarla por defecto* / *Usar la de por defecto*).
* **IXYZ avisa** cuando el 90% o más de los puntos cae en la banda abierta de abajo o de arriba de la tabla (la Z del archivo no está en su rango; casi siempre la profundidad viene en positivo con Z = Profundidad) y dice qué cambiar en TCOLOR.
* **PIT 6.1 (Punto en texto).** Botón *Etiquetas...* igual al de IXYZ: cada punto nuevo con su etiqueta de Z. Cuadro con capa, color (rojo, por capa o la tabla de TCOLOR), lugar del punto (inserción o centro del texto), signo (*Profundidad: Z = −cifra*), Z de la elevación del texto o siempre de la cifra, no duplicar, borrar los textos usados y exportar a XYZ/CSV/TXT. Lee `-18 36`, `-18.36`, `-18,36`, MTEXT con el decimal más chico y **junta el entero con su decimal escrito en un texto aparte, más chico**. Bloques: la cifra del primer atributo visible, en el punto de inserción del bloque. Al final dice cuántos puntos hizo, la Z mínima y máxima, cuántos ya tenían punto, y deja seleccionados los textos sin cifra. Corrige que los textos alineados a la izquierda y los MTEXT daban el punto en 0,0.

## Novedades 3.2.19

* **Tabla de colores para todos: `TCOLOR`**, *Tabla de colores* en la parte que se despliega de *Batimetría* y de *Topografía*. Eliges una tabla `.HCF` de HYPACK, le cambias el **rango** con el mismo estilo de colores si quieres (mínimo, máximo e intervalo; se guarda como otro `.HCF`), y si la Z es profundidad o cota, y con ella colorean **COLZ, XYZ-Tools (IXYZ), MALLA-PUNTOS, CPEC y ECN**. También lista las bandas y dibuja la leyenda. Detalles en [docs/TCOLOR_TablaColores.md](docs/TCOLOR_TablaColores.md).
* **MALLA-PUNTOS exporta la malla en XYZ para HYPACK.** La casilla *Exportar malla* (antes *Exportar CSV*) pregunta dónde guardar y en qué formato: **XYZ** (`x y z` con espacios, sin encabezado, como lo lee HYPACK; es el que propone), **CSV** (`X,Y,Z` con encabezado) o **TXT** (con tabulador). Recuerda la última carpeta y el último formato. Los puntos van en el orden en que se generan. La casilla nueva **Solo exportar (no dibujar la malla)** calcula y guarda el archivo sin dibujar puntos, etiquetas ni leyenda, y deja la malla anterior del dibujo como estaba; si cancelas el archivo, la malla se dibuja para no perder el cálculo. `EXPORTAR-PUNTOS` (`EXP`) ahora selecciona los puntos (Enter = los de la capa de la malla) y pregunta carpeta y formato igual.

## Novedades 3.2.18

* **Reducir sondajes: `RSON`**, *Reducir sondajes* en la parte que se despliega del grupo *Batimetría* (en el menú desplegable, *Más comandos*). Reduce sondajes ya dibujados (puntos con su etiqueta, etiquetas solas y bloques con atributo): **sin encimar etiquetas** para el plano, del más somero al más profundo, o **uno por celda** (somero, profundo, centro o primero). Los quitados pasan a una capa `_ELIMINADOS` apagada o se borran; un `U` deshace. Detalles en [docs/RSON_ReducirSondajes.md](docs/RSON_ReducirSondajes.md).

## Novedades 3.2.17

* **`COLZ` colorea sondajes con las tablas de HYPACK**: puntos, sus etiquetas (TEXT/MTEXT) y bloques de sondaje con atributo, con el mismo color para el punto y su etiqueta.
  * *Objetos a colorear*: nueva opción **Sondajes** (puntos, textos y bloques con atributo); *Todo* y *Etiquetas* también toman los bloques. Un bloque sin atributo con número (una flecha de norte) no se toca.
  * *Base para la escala*: nueva opción **Mismos** (el rango sale de los objetos a colorear, sin seleccionar otra vez); con una tabla de HYPACK la base no importa. Se recuerdan la base y los objetos.
  * *Z de los objetos* (Cota / Profundidad) cambia sólo la Z de puntos y curvas; para los textos se elige el **número tal cual** (etiquetas ya en profundidad, como las de XYZ-Tools en valor absoluto), la **Z del texto** o el **número con el signo cambiado** (etiquetas escritas como cota negativa).
  * El cuadro dice el **rango de Z** de la referencia, para ver si puntos y etiquetas están en el mismo signo antes de colorear.
  * En los bloques se colorean el bloque y sus atributos; el dibujo dentro del bloque toma el color sólo si está hecho *PorBloque*.

## Novedades 3.2.16

* **HYPACK: líneas planeadas (.LNW) y bordes (.BRD)**, en la parte que se despliega del grupo *Batimetría* (en el menú desplegable, *Más comandos*). Es el `HYP_LineasBordes.lsp` v1.2 que se probó aparte: si lo cargabas con `APPLOAD` o en el *Conjunto de inicio*, ya no hace falta. Detalles en [docs/HYP_LineasBordes.md](docs/HYP_LineasBordes.md).
  * `LNWP` líneas paralelas a un eje y `LNWT` transversales con su cadenamiento (0+020); se pueden recortar a un polígono o ajustar a su borde (alargar las que no llegan y cortar las que se pasan) y exportar a .LNW.
  * `RLNW` recorta o ajusta al borde líneas ya dibujadas; el rótulo del nombre se mueve con la línea.
  * `ILNW` / `ELNW` importan y exportan .LNW; `IBRD` / `EBRD` importan y exportan bordes .BRD, Inside u Outside (islas), con 2 decimales como HYPACK.

## Novedades 3.2.15

* **`COLZ`** (*Color por Z*, el botón que antes era `CCN`; `CCN` y `CCNT` siguen funcionando): colorea con una **tabla de color de HYPACK (.HCF)**, con las mismas bandas y colores que en HYPACK; guarda las bandas de cualquier paleta como .HCF; y toma la Z como cota o como profundidad (Z negativa = hondo).

## Novedades 3.2.14

* *Bordes de nube* (`BNP`) pasa al grupo *Batimetría* (en la parte que se despliega y en *Más comandos*); antes estaba en *Nube de Puntos*.

## Novedades 3.2.13

* **Ortofotos: `IORTO` y `RORTO`**, en la parte que se despliega del grupo *Topografía* (en el menú desplegable, *Más comandos*). Es el `ORTO_Ortofotos.lsp` v1.4 que se probó aparte: si lo cargabas con `APPLOAD` o en el *Conjunto de inicio*, ya no hace falta.
  * `IORTO` inserta una ortofoto (JP2, TIF, ECW, SID, JPG, PNG) en su lugar y a su escala, con su archivo de mundo (.j2w, .tfw…) o su georreferencia interna, en la capa *ORTOFOTO* y al fondo, y ofrece recortarla.
  * `RORTO` recorta una ortofoto del dibujo con un polígono (polilínea cerrada, puntos o rectángulo) y guarda un archivo nuevo sólo con lo recortado, sin perder calidad (TIF o PNG sin pérdida, JP2 sin pérdida o comprimido, JPG), con su archivo de mundo. Lo inserta en el mismo lugar, recortado al polígono. La ortofoto original no se modifica.
  * Para recortar usa GDAL, que viene gratis con QGIS u OSGeo4W; lo busca solo y, si no aparece, lo pide una vez.
  * Encuentra la ortofoto aunque el dibujo guarde otra ruta (de red que no responde, unidades mapeadas, carpetas donde se ubicó antes) y, antes de recortar, revisa que sea la misma imagen.
  * Un JP2 guardado en un solo bloque que GDAL lee sin ECW tarda horas o días: RORTO lo avisa antes y pregunta. Si el recorte no se hace, dice en qué paso se quedó y cuánto tardó. Detalles en [docs/ORTO_Ortofotos.md](docs/ORTO_Ortofotos.md).

## Novedades 3.2.12

* **Bordes de una nube de puntos: `BNP`** (o `BORDESNUBE`), *Bordes de nube* en la parte que se despliega del grupo *Batimetría* (en el menú desplegable, *Más comandos*; desde 3.2.14, antes estaba en *Nube de Puntos*). Dibuja el borde exterior y las islas (huecos sin puntos) de una nube de POINT, como los de una superficie de Civil 3D, en AutoCAD o ZWCAD sin Civil 3D.
  * Arma la red de triángulos de `MLL`, quita los que tienen algún lado más largo que la *Longitud máxima de lado* (en Civil 3D, *Maximum triangle length*) y dibuja el contorno de lo que queda: una polilínea cerrada por cada zona separada y una por cada isla, que pasan exactamente por los puntos de la orilla.
  * Sugiere la longitud: 3 veces el lado típico de la red (con líneas de batimetría cada 10 m, 30 m). Con 0 no quita ninguno y sale el contorno convexo.
  * En el cuadro también se elige si se dibujan las islas y desde qué área, polilíneas 2D (en elevación 0) o 3D (con la Z de cada punto) y las capas: *BORDE_EXTERIOR* (rojo) y *BORDE_ISLAS* (azul). Se recuerdan de una vez a otra, menos la longitud, que depende de los puntos.
  * Pregunta *¿Están bien los bordes? [Si/Cambiar/Quitar]*: *Cambiar* vuelve al cuadro sin volver a triangular. Un solo `U` deshace los bordes.
  * Enter al seleccionar usa todos los POINT visibles. Los puntos repetidos (misma X,Y) cuentan una vez, con la Z promedio. Dice cuántos puntos quedaron fuera de los bordes.
  * Es el `BNP_BordesNube.lsp` que se probó aparte: si lo cargabas con `APPLOAD` o en el *Conjunto de inicio*, ya no hace falta.

## Novedades 3.2.11

* **XYZ-Tools: Procesar también con puntos ya dibujados.** El cuadro *Procesar* (`PZ`, o el botón *Procesar Z (archivo o dibujo)* de `XYZ`) tiene arriba la **Fuente de datos**: *Archivo XYZ / TXT / CSV*, como antes, o *Puntos del dibujo (POINT seleccionados)*. Con puntos del dibujo:
  * *Offset constante Z*, *Ajustar Z por rangos*, *Invertir Z*, *Eliminar rango Z* y *Analizar Z mínima / máxima* se aplican a los POINT seleccionados en pantalla.
  * Los rangos funcionan igual que con archivos: `min max ajuste; ...`. Cada rango incluye su mínimo y no su máximo, salvo el último, que incluye los dos, y cada punto se ajusta una sola vez según su Z original. Con `3.00 3.50 -1.35; 2.50 3.00 -1.25; 2.00 2.50 -0.85`, un punto en 3.00 queda en 1.65 y uno en 3.50 en 2.15.
  * Sólo cambia la Z de cada punto; X, Y, capa y propiedades quedan igual. Los puntos de capas bloqueadas no se tocan.
  * *Seleccionar puntos...* elige los puntos antes y *Vista previa* dice cuántos cambiarían en cada rango, con ejemplos, sin modificar el dibujo. Si no se eligieron antes, *Ejecutar* los pide.
  * Al terminar dice cuántos puntos cambiaron en cada rango. Todo se deshace con un solo `U`; si algo falla a medias, se restauran los puntos ya cambiados.
  * Si los puntos son de un lote de `IXYZ`, el lote queda marcado como editado: sus etiquetas de Z, clases y leyenda no se recalculan, igual que con `IZ` y `OZ`.
* XYZ-Tools pasa a la versión 2.7.0.

## Novedades 3.2.10

* **Los porcentajes, en el cuadro de `MLL`**: debajo de *Rellenar hasta el borde* está *Porcentaje en talud* (50) y debajo de *Seguir un arroyo*, *De orilla a orilla baja hacia el centro* (10). Cada uno se puede escribir sólo con su casilla marcada. Son los mismos valores de `MEMO_CONFIG`: lo que se escribe en el cuadro queda guardado ahí y la siguiente vez el cuadro lo trae. Acepta `30`, `30 %` o `12,5`; si no es un número, lo avisa abajo del cuadro y no lo cierra.

## Novedades 3.2.9

En el cuadro de `MALLA-PUNTOS` (`MLL`), con *Puntos con elevación*, hay dos casillas aparte, porque sirven para cosas distintas:

* **Rellenar hasta el borde del polígono con talud** (nueva). Primero interpola entre los puntos, igual que la 3.2.6. Luego, desde donde termina la interpolación, sigue llenando hasta el borde del polígono (la orilla del canal): cada punto toma la Z del borde de la interpolación más cercano y sube **50%** según se aleja de él. Ya no se ajusta la malla a la zona de los puntos: cubre todo el polígono o las esquinas. La pendiente se cambia en `MEMO_CONFIG` (negativa = baja); desde la 3.2.10, también en el cuadro.
* **Seguir un arroyo** (cambia). Es para el tramo de un arroyo que no se pudo levantar, con puntos levantados **a todo lo ancho del cauce, dentro del polígono**, en los dos extremos del tramo.
  * Donde hay puntos, la malla es la de los puntos.
  * Entre los dos extremos, proyecta siguiendo el cauce y llena todo el polígono.
  * Cada orilla va en línea recta, a lo largo del arroyo, de la Z de los puntos levantados junto a ella en un extremo a la del otro extremo. De orilla a orilla baja **10% hacia el centro** (transversal).
  * Ya no usa los puntos de afuera, a los lados del polígono, ni el talud de 50%.
  * Un tramo cuenta como sin levantar si mide más de 30 m o 3 anchos del cauce entre puntos (`MEMO_CONFIG` → *Malla siguiendo un arroyo: largo de un tramo sin puntos*).
  * Los puntos que quedan por fuera del polígono, pegados a una orilla (a menos de un cuarto del ancho), también cuentan como de esa orilla.

## Novedades 3.2.8

* **Malla siguiendo un arroyo: todo el polígono sigue el arroyo.** En 3.2.7, donde un lado no tenía puntos levantados cerca (antes del primero o después del último de ese lado), ese tramo del cauce se dejaba a la red normal, que podía subir hacia un cerro lejano de ese lado (*el lado izquierdo muy elevado*). Ahora la orilla sin puntos toma poco a poco la Z de la otra orilla, y más allá de los puntos de los dos lados el cauce sigue con la Z de los últimos. El comando dice en cuántos cortes pasó cada cosa.
* Al confirmar los extremos se ven, además de las orillas (amarillo y azul), **25 cortes en verde** que deben cruzar el arroyo de una orilla a la otra (antes los extremos se marcaban en rojo, que no se veía sobre un polígono rojo). Si los cortes salen a lo largo del arroyo (por ejemplo, con clics en las orillas en lugar de los extremos), avisa; después de marcar los extremos con clics vuelve a mostrar los cortes y a preguntar.
* El polígono del arroyo también puede ser una **POLYLINE** 2D o 3D (de `3DPOLY` o de otros programas), no sólo una LWPOLYLINE.

## Novedades 3.2.7

* **Malla siguiendo un arroyo** (`MALLA-PUNTOS` / `MLL`, con *Puntos con elevación*): para un arroyo que no se pudo levantar, con puntos sólo a los lados.
  * Se dibuja una **polilínea cerrada a lo largo del cauce**: sus lados largos son las orillas. En el cuadro se marca *Seguir un arroyo* y, después de los puntos, se selecciona el polígono (Enter = sin arroyo; se pueden seleccionar varios).
  * Los extremos del polígono se encuentran solos: se marcan en pantalla (orillas en amarillo y azul, extremos en rojo) y se confirman con Enter; con *No* se indican con un clic junto a cada extremo.
  * Las orillas se unen con cortes de orilla a orilla y sobre el eje del arroyo se mide el cadenamiento. De cada lado se toma el **último punto levantado** (el más cercano a la orilla); a lo largo del arroyo su Z va de uno a otro con la pendiente entre ellos, aunque estén lejos: sigue las curvas del arroyo, no la línea recta.
  * En cada corte: del último punto de cada lado baja con **talud de 50%** hasta la orilla del polígono; de una orilla a la otra el fondo va en línea recta (la diferencia entre los lados) y además baja **10% hacia el centro**, para que quede acanalado. Se cambian en `MEMO_CONFIG` → *Malla siguiendo un arroyo: pendiente (%) ...* (0 = sin talud / fondo recto).
  * Esos puntos proyectados se suman a los levantados para la red de triángulos (*Puntos utilizados: N + M proyectados en el arroyo*). Un punto levantado dentro del cauce se respeta tal cual.
  * Sólo se usan los puntos a menos de 30 m (o 3 anchos del cauce) de las orillas; para buscar más lejos: `MEMO_CONFIG` → *Malla siguiendo un arroyo: distancia máx. de los puntos a las orillas*.

## Novedades 3.2.6

* **Malla desde puntos más rápida**: la malla sólo cubre la zona de los puntos seleccionados. Con un polígono o unas esquinas mucho más grandes que esa zona (por ejemplo 800 × 1200 m a 0.50 m con unos cuantos puntos) se calculaban millones de nodos vacíos y tardaba horas; ahora dice *Malla ajustada a la zona de los puntos* y quedan los mismos nodos. Si los puntos quedan fuera del área elegida, avisa y no crea nada.
* El encabezado del comando dice la versión (*MALLA DE PUNTOS v4.7 + MemoPRO 3.2.6*), para saber cuál está cargado.

## Novedades 3.2.5

* **Malla de puntos desde puntos** (`MALLA-PUNTOS` / `MLL`). El cuadro tiene la opción nueva *Interpolar desde*:
  * **Puntos con elevación** (marcada al abrir el cuadro): arma la red de triángulos (TIN de Delaunay, como CivilCAD o Civil 3D) con los objetos PUNTO que tienen Z, por ejemplo los de `ICE` o `IXYZ`. Cada punto de la malla toma la Z del plano del triángulo que lo contiene: la malla pasa exacto por los puntos medidos y entre ellos cambia en línea recta.
  * **Curvas de nivel**: igual que antes.
  * Después de las esquinas (o del polígono de recorte) se seleccionan los puntos; con Enter usa todos los de las capas visibles. No usa los de la malla anterior (capa `MALLA_PUNTOS`) ni los de Z = 0, salvo con `MEMO_CONFIG` → *usar curvas y puntos con elevación 0* = `SI`. Los puntos repetidos se juntan con su Z promedio.
  * Fuera del contorno de los puntos no pone malla. Para quitar los triángulos largos que cruzan huecos sin datos: `MEMO_CONFIG` → *Malla desde puntos: lado máximo de los triángulos* (0 = sin límite).
  * El cuadro recuerda la última opción mientras el dibujo esté abierto.
* **Batimetría con color**: todos los puntos salían de un solo color (se invertía el rango de cotas, pero no la Z de cada punto). Ahora *Batimetría* sólo invierte la escala de colores: lo más hondo sale azul oscuro.
* Si a la advertencia de muchos puntos se responde *No*, ya no genera la malla (antes decía *Cancelado* y la generaba igual).

## Novedades 3.2.4

* **El menú queda como el menú *Memo* de antes.** La cinta tiene una sola ficha, **MemoPRO**, con los grupos del menú original en el mismo orden: Textos, Secciones, Hatch, Estimaciones, Bacheo, Vistas / Layout, Nube de Puntos, Topografía, Batimetría y Bloques, y al final MEMO.
  * Cada panel muestra los comandos que tenía ese grupo, en el mismo orden. *AM2* y *HA2* son ahora el comando *MAREA*; los renombrados llevan su nombre nuevo (CTB, ELTN, LCO, BNUM, CLO, MALLA-PUNTOS).
  * Los comandos que no estaban en el menú original (XYZ-Tools, ECN-*, IBCZ, MTABLA, MBACHEO...) aparecen al desplegar el panel con la flecha ▾ de abajo.
  * Si la pantalla no alcanza para toda la ficha, AutoCAD reduce los últimos paneles a un botón con su nombre. Al hacer clic se abre el panel completo.
* El **menú desplegable MemoPRO** (barra de menús) es igual al original, con *Bacheo* dentro de *Estimaciones*. Los comandos nuevos de cada grupo están en su submenú *Más comandos*. En ZWCAD el menú es el mismo y hay una barra de herramientas por grupo.
* Al actualizar desaparecen las fichas *MemoPRO Estimaciones*, *MemoPRO Topografía* y *MemoPRO Dibujo*. La ficha MemoPRO ocupa el lugar de la primera en tu espacio de trabajo.
* Para mover comandos de lugar se cambia `FICHAS` en `herramientas/catalogo.py` y se vuelve a generar. Lo que se cambie con `CUI` dentro de `MemoPRO.cuix` se pierde al actualizar.

## Novedades 3.2.3

* **Las fichas MemoPRO aparecen en la cinta.** El menú se cargaba, pero AutoCAD no agregaba sus fichas al espacio de trabajo y no se veían. Ahora cada ficha lleva la indicación para que AutoCAD la agregue al cargar el menú (`WorkspaceBehavior="AddTabOnly"`, como la guarda el editor CUI).
* `MEMO_MENU` da los nombres correctos de las fichas y los pasos para agregarlas a mano si hiciera falta.

## Novedades 3.2.2

* **Copias viejas** (en AutoCAD 2026, una copia vieja dentro de la carpeta de AutoCAD lo dejaba detenido en el logo, y la de `MEMO_SISTEMA.bundle` en el perfil del usuario volvía a cargarse en cada inicio):
  * `INSTALAR.bat` borra las copias del perfil del usuario **antes** de pedir permiso de administrador; la ventana de administrador puede ser de otra cuenta y no las veía. También borra carpetas con archivos de solo lectura.
  * Al final avisa de las copias viejas puestas a mano dentro de la carpeta de AutoCAD (`Support`). No las borra, porque ahí puede haber LISP del usuario.
  * `DESINSTALAR.bat` funciona igual y sólo pide permiso de administrador si hay algo que borrar en Program Files.
  * Al abrir AutoCAD, si hay una copia de una versión anterior, MemoPRO dice qué carpeta borrar. Ya no avisa de la copia de `%APPDATA%\MemoPRO`, que es de la misma versión.
  * `MemoPRO.mnl` carga el `MEMO_Cargador.lsp` que está junto a su menú, de la misma versión, aunque en las rutas de soporte haya uno viejo.

## Novedades 3.2.1

* **Carga más segura en AutoCAD** (en AutoCAD 2024 el menú aparecía pero los comandos no cargaban):
  * `INSTALAR.bat` pide permiso de administrador e instala en Program Files, la ubicación en la que AutoCAD carga los LISP sin preguntar. Antes, con doble clic, se instalaba en el perfil del usuario, donde AutoCAD pide permiso o los bloquea.
  * `INSTALAR.bat` y `DESINSTALAR.bat` esperan a que AutoCAD y ZWCAD estén cerrados.
  * `MemoPRO.mnl` (se carga con el menú) busca los comandos junto al archivo del menú, aunque la carpeta no esté en las rutas de soporte.
  * `MemoPRO_Instalar.lsp` también sirve en AutoCAD para reparar: muestra qué copias hay, desde dónde se cargó el menú, `SECURELOAD` y `APPAUTOLOAD`, agrega las carpetas de MemoPRO a las de confianza y carga los comandos y el menú.
* `MEMO_MENU` ya no pregunta ni usa `(command ...)` si hay otro comando activo (por ejemplo, la ventana de `APPLOAD` al cargar `MemoPRO_Instalar.lsp`): carga el menú con ActiveX y pone el menú MemoPRO en la barra de menús clásica.
* La etiqueta *Áreas (MAREA)* ya no sale repetida en los menús (*Áreas (MAREA) (MAREA)*).
* El generador se detiene si una ruta en un LISP lleva una barra invertida sin duplicar (`"\MEMO"` en lugar de `"\\MEMO"`).

## Novedades 3.2

* **AutoCAD y ZWCAD, en inglés y en español (2018 o posterior).** Se revisaron todas las rutinas; el detalle por archivo está en [COMPATIBILIDAD.md](COMPATIBILIDAD.md).
  * Comandos y opciones con nombre internacional (`"_.LINE"`, `"_C"`), que funcionan en cualquier idioma.
  * Sin Express Tools: los cuadros de `ICE` y otros usan funciones propias.
  * `command-s` con respaldo (ZWCAD no lo tiene).
  * Texto, estilos, sombreados y bloques se crean directamente, sin las preguntas de STYLE, TEXT, -HATCH o -INSERT, que cambian entre programas y versiones.
  * ESC se reconoce en cualquier idioma y la ficha *Model* / *Modelo* por su tipo.
  * Variables de sistema que no existen en todos los programas (MILLISECS, MODEMACRO...) quedan protegidas.
* **Errores corregidos:**
  * `CV`, `ASI` y `CSSA`: el OSNAP podía mover las esquinas de las vistas. En esos y en `COP`, si la vista ya existía, la pregunta de reemplazarla desfasaba el comando.
  * `AV` decía *restaurada* aunque la vista no existiera.
  * `UPP` mandaba un Enter de más al cerrar la polilínea (podía volver a iniciar PLINE).
  * `IJPG-EMF` no respetaba el SCP.
  * `CLIPIT` no recortaba (mandaba la polilínea donde el comando espera un punto).
  * `HR` borraba el sombreado si no se podía poner la transparencia.
* **ZWCAD:** menú clásico (`MemoPRO_ZWCAD.mnu`) con menú desplegable y barras de herramientas con iconos; se carga con `MemoPRO_Instalar.lsp` y, desde ahí, el sistema se carga solo en cada dibujo.
* **`MEMOPRO`:** cuadro con todos los comandos por grupo y un buscador (útil sobre todo en ZWCAD).
* El bundle de AutoCAD pide AutoCAD 2018 o posterior.
* `herramientas/compat.py` revisa cada LISP al generar el sistema y corrige lo que puede. El generador se detiene si queda algo que fallaría en ZWCAD o en otro idioma. `herramientas/probar_compat.py` lo prueba.

## Novedades 3.1

* **Bacheo en un solo LISP** (`Bacheo/MEMO_Bacheo.lsp`): RS, renumerar, COTB, EXR, HR y BTR. El generador une los archivos, verifica que no se repitan funciones y deja un solo mensaje de carga.
* **RS:** medidas libres (sin la rejilla de 0.1 m). El ancho se teclea o se señala con **un** punto, que también define hacia qué lado va el bache.
* **Renumerar:** el atajo pasa a ser **`BNUM`** (antes RV/RNB); `RENUMERARVECINO` sigue funcionando.
* **EXR llena tu formato de Excel** (*Generador de Bacheo*): la plantilla limpia viene en `MemoPRO.bundle/Contents/Plantillas/Formato_Generador_Bacheo.xlsx`. EXR escribe No., largo y ancho (22 por columna, 5 columnas por bloque), la calle en cada bloque, ajusta los bloques al número de baches y respeta el espesor de `MEMO_CONFIG`; el área, las sumas y los acumulados los calculan las fórmulas del formato. Sin Excel exporta a CSV. El CSV anterior sigue en **`EXRCSV`**.
* `MEMO_Bacheo.lsp` empieza con la descripción de cada comando.
* **HR:** sin preguntas. Sombreado sólido con 70% de transparencia en todos los baches; reemplaza los sombreados anteriores en lugar de duplicarlos.

## Novedades 3.0

* **Nuevo nombre: MemoPRO.** El instalador borra las copias anteriores (MEMO_SISTEMA) y `MEMO_QUITAR_ANTERIOR` descarga los menús viejos. Tus valores de `MEMO_CONFIG` se conservan.
* **Áreas en un solo motor con cuadro de diálogo (`MAREA`):** eliges la herramienta y cómo escribir el área (sólo el número, o texto completo con prefijo y sufijo; prefijo por tipo; mayúsculas; decimales; mover a la capa del hatch).
  * Se quedan **HA, AH, AC, AS, CAS, EA y HAEA-EXPORT**.
  * Se eliminaron por duplicados **HA2, HAPREF, HARESET, HAINFO, AM2, AH2, AHINFO, QA, EA-HA y HAEA**.
* **Errores corregidos:**
  * **AC** encendía todas las capas al terminar; además ahora descuenta islas y ya no pregunta cuántas áreas hay.
  * **AH** escribía "CORTE" en hatches sin tipo.
  * **CAS:** en triángulos la fórmula no cuadraba; en trapecios la base mayor salía igual a la menor; los círculos salían como rectángulo.
  * **AS** sólo servía con 3 vértices.
* `herramientas/probar_areas.py`: 22 pruebas con el código AutoLISP real.

## Novedades 2.5

* **Menú:**
  * El bundle ahora pide a AutoCAD cargar el menú al iniciar (`LoadOnAutoCADStartup`); antes sólo se cargaban los LISP.
  * El CUIX usa el formato exacto que guarda AutoCAD, con iconos BMP incrustados.
  * Si aun así no carga, `MEMO_MENU` crea el menú desplegable MEMO.
* **EA v7.2:**
  * Áreas asignadas por el **recuadro de cada sección**.
  * Hoja **RESUMEN** con corte, relleno y **curva masa**.
  * Tipos nuevos SUBBASE, TERRAPLEN y DESMONTE, con patrones de texto y capa configurables.

## Novedades 2.4

* **EA (Exportar áreas) v7.1 corregido.**
  * Las fórmulas de Excel daban #¿NOMBRE?.
  * Algunas áreas se exportaban mal: negativas con "SUB-BASE", 2.0 en lugar de 12.50 con "(M2)", 1 en lugar de 1,234.56, valores tomados de los códigos de formato de MTEXT, etc.
  * Cadenamientos mal leídos y CAD repetidos que duplicaban áreas.
  * Las casillas de tipos no filtraban, y "Exportar" no respetaba la opción "Seleccionar secciones".
* `herramientas/probar_ea.py` comprueba 22 casos con el código AutoLISP real.

## Novedades 2.3

* **Malla de puntos (`MLL`) interpolada ENTRE las curvas de nivel**, como CivilCAD. Cada punto toma la curva más cercana y la del otro lado, y reparte la diferencia según la distancia a cada una. Ya no deja huecos cuando las curvas están separadas, ni escalones pegados a cada curva.
  * En las pruebas fue unas 30 veces más precisa y 9 veces más rápida que antes.
  * El método anterior (IDW) sigue disponible en `MEMO_CONFIG`.
* Corregido el redondeo de elevaciones negativas (batimetría) y opción para usar curvas de elevación 0.
* `herramientas/probar_malla.py` prueba la interpolación con terrenos de elevación conocida, ejecutando el código AutoLISP real.

## Novedades 2.2

* **COP, ASI y CSSA toman solos lo copiado en Excel.** Escribes `COP`, eliges el punto y la tabla se dibuja, sin Ctrl+V ni Enter. Si lo copiado no tiene las columnas que espera la tabla, te avisa antes de dibujar.
* **Un solo `U` deshace todo lo que hizo cualquier comando MEMO**: una tabla completa, varios rectángulos RS, etc.
* **Cancelar con ESC ya no deja AutoCAD desconfigurado**: se restauran OSMODE, capa, estilo de texto, REGENMODE y otras variables. Esto aplica a todos los comandos.
* **`CTX`** propone como texto nuevo lo que tengas copiado (Enter = usarlo).
* Se corrigieron mensajes de carga que anunciaban comandos que no existen (EXPORCOOR, LVA, AG, ClonLayout, CLIPIMAGE_RECT, EliminarLayouts, HA3).
* Ambos comportamientos nuevos se pueden apagar en `MEMO_CONFIG`.

## Novedades 2.1

* **Las tablas COP, ASI y CSSA leen el portapapeles**: copias en Excel, ejecutas el comando y eliges el punto. Ya no hay que pegar y presionar Enter dos veces.
* **Comandos unificados**:
  * `MTABLA`: tablas; detecta el formato según las columnas copiadas.
  * `MAREA`: los 9 comandos de áreas en uno.
  * `MBACHEO`: flujo guiado Dibujar → Numerar → Cotar → Exportar.
* **`MEMO_CONFIG`**: anchos de columnas de las tablas, espesor de bacheo y uso del portapapeles.
* **`MEMO_VERIFICAR`** (prueba automática) y **`MEMO_COMPILAR`** (FAS compilados).
* **Comandos renombrados** para que tus alias del `acad.pgp` vuelvan a funcionar:

| Antes | Ahora | Tu alias |
|---|---|---|
| MP | *(eliminado, usa `MLL`)* | EMPALME |
| EL | `ELTN` | ELIPSE |
| RV | `BNUM` | REVOLUCION |
| CC | `RSC` | CERRARCINTA |
| PV / TM | `IBPV` / `IBTM` | PTOVISTA / TILEMODE |
| CL | `CLO` | LINEACENTRO |
| LC | `LCO` | LINEACENTRO |
| CT | `CTB` | TXTC |
| CTT | `CTX` | ADMATRB |

## Documentos

* [ANALISIS_Y_PROPUESTAS.md](ANALISIS_Y_PROPUESTAS.md): errores encontrados en los LISP originales y cómo se resolvió cada propuesta.
* [LISTA_DE_PRUEBAS.md](LISTA_DE_PRUEBAS.md): qué probar y qué resultado esperar (sección 1: lo nuevo de cada versión; 1e: AutoCAD y ZWCAD, inglés y español).
* [COMPATIBILIDAD.md](COMPATIBILIDAD.md): qué se adaptó en cada LISP para AutoCAD y ZWCAD en inglés y en español.

## Estructura

| Carpeta | Contenido |
|---|---|
| `originales/` | Los LISP tal como estaban (no se editan) |
| `fuente/` | Código nuevo o corregido: `MEMO_Lib.lsp` (biblioteca), `MEMO_Unificados.lsp`, áreas, la red de triángulos de la malla (`MEMO_MallaTIN.lsp`), `BNP_BordesNube.lsp`, `ORTO_Ortofotos.lsp`, `HYP_LineasBordes.lsp`, `RSON_ReducirSondajes.lsp`, `TCOLOR_TablaColores.lsp`, `CCN_HCF.lsp`... |
| `en_prueba/` | Comandos sueltos en prueba (se cargan con APPLOAD); pasan a `fuente/` y al catálogo cuando funcionan |
| `herramientas/catalogo.py` | **Fuente de verdad**: archivos, parches, comandos, iconos, fichas y configuración |
| `herramientas/construir_bundle.py` | Genera el bundle, el CUIX, el menú de ZWCAD, el cargador, el instalador de ZWCAD, los iconos, la lista de pruebas y el ZIP |
| `herramientas/compat.py` | Adapta y revisa cada LISP para AutoCAD y ZWCAD en inglés y en español |
| `herramientas/probar_*.py` | Pruebas sin AutoCAD (ejecutan el código AutoLISP real con un intérprete mínimo) |
| `instaladores/` | `INSTALAR.bat`, `DESINSTALAR.bat` |
| `MemoPRO.bundle/` | Resultado listo para AutoCAD y ZWCAD (generado) |

## Modificar o agregar un LISP

```bash
pip install pillow
# 1. copia el .lsp a originales/MEMO_SISTEMA/<carpeta>/ (o escribe uno nuevo en fuente/)
# 2. edita herramientas/catalogo.py (ARCHIVOS, COMANDOS, FICHAS)
python herramientas/construir_bundle.py
python herramientas/probar_compat.py
python herramientas/vista_previa.py docs/vista_previa_fichas.png
```

El script se detiene si hay comandos duplicados, botones que apuntan a comandos inexistentes, comandos sin describir, paréntesis desbalanceados, XML inválido o llamadas que fallarían en ZWCAD o en otro idioma (por ejemplo, un comando sin `_`).
