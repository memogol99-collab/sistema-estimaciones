# Comandos en prueba

LISP que todavía **no** forman parte de MemoPRO: no entran al bundle ni a la
cinta. Se cargan a mano (APPLOAD) para probarlos en AutoCAD; cuando quedan
bien se pasan a `fuente/` y al catálogo (`herramientas/catalogo.py`).

## ORTO_Ortofotos.lsp

| Comando | Qué hace |
|---|---|
| `IORTO` | Importa una ortofoto (JP2, TIF, ECW, SID, JPG, PNG) en su lugar y a su escala, con su archivo de mundo (.j2w, .tfw…) o su georreferencia interna (GeoTIFF/GeoJP2). La pone en la capa ORTOFOTO, al fondo, y ofrece recortarla. |
| `RORTO` | Recorta una ortofoto del dibujo con un polígono (polilínea cerrada, puntos o rectángulo) y guarda un archivo nuevo sólo con lo recortado, sin perder calidad (TIF/PNG sin pérdida, JP2 sin pérdida o comprimido, JPG). Lo inserta en el mismo lugar, recortado al polígono. |

- Para recortar, o para leer la georreferencia interna, usa GDAL, que viene
  con QGIS u OSGeo4W. Lo busca solo; si no lo encuentra, pide `gdal_translate.exe`
  una vez y lo recuerda (`MEMO_GDAL_BIN`).
- La ortofoto original nunca se modifica: GDAL sólo la lee (sin dejar
  `.aux.xml` a su lado), el recorte no puede guardarse con su nombre ni con el
  de su archivo de mundo, y en el dibujo se queda salvo que se conteste `Si` a
  quitarla (por omisión `No`; el archivo nunca se borra).
- Revisa los archivos con el FileSystemObject de Windows (rutas de red
  `\\servidor\...` y archivos de varios GB). Para encontrar el archivo de la
  ortofoto prueba primero lo rápido: donde AutoCAD dice que la encontró, la
  carpeta del dibujo, las carpetas donde el usuario la ubicó antes
  (`MEMO_ORTO_OTRAS`, hasta 5), las de búsqueda del proyecto (`PROJECTNAME`),
  la misma ruta por las unidades de red mapeadas (aunque usen el nombre del
  servidor y la ruta su IP) y las rutas de búsqueda. La ruta guardada va al
  final, porque si es de red y no responde Windows tarda en decirlo. Si no
  aparece, dice por qué (la red no respondió y cuánto se esperó, no hay acceso,
  falta la carpeta o el archivo) y lo pide. Antes de recortar revisa que el
  archivo tenga la proporción de la imagen del dibujo.
- El TIF que guarda es el que AutoCAD lee: LZW sin predictor y nunca BigTIFF
  (AutoCAD no abre BigTIFF; para recortes de más de 4 GB conviene JP2). Lleva
  la transparencia como máscara interna, que usan QGIS y GDAL; en AutoCAD el
  recorte se ve por el contorno (IMAGECLIP).
- El archivo está en UTF-8, como `fuente/`. Para entregarlo suelto se usa la
  copia sólo con ASCII que hace `herramientas/lsp_ascii.py` (en las cadenas,
  `¿Dónde` va como `\277D\363nde`, que AutoLISP lee igual): un `.lsp` suelto
  puede llegar convertido a UTF-8 y AutoCAD, que lo lee como ANSI, mostraría
  `Â¿EstÃ¡`.

Prueba sin AutoCAD: `python3 herramientas/probar_orto.py`. Primero revisa el
archivo como lo lee AutoCAD (`herramientas/lispestricto.py`: paréntesis,
`if`/`setq`/`cond` bien armados, número de argumentos de cada llamada,
variables declaradas), porque minilisp perdona errores que AutoCAD no, y hace
y revisa la copia ASCII, que es la que carga en las pruebas. Simula AutoCAD
para la búsqueda del archivo (red que no responde, unidades mapeadas, carpeta
recordada, diálogo). Con GDAL y python-gdal/numpy instalados también hace el
recorte real con la misma línea de comandos que arma el LISP, lo compara píxel
por píxel y revisa que las ortofotos de origen no cambien.

## BNP_BordesNube.lsp

| Comando | Qué hace |
|---|---|
| `BNP` (o `BORDESNUBE`) | Dibuja los bordes de una nube de puntos (objetos POINT), como los de una superficie de Civil 3D, pero en AutoCAD solo: el borde exterior (uno por cada zona separada) y los bordes interiores, las islas o huecos sin puntos. Son polilíneas cerradas 2D (en elevación 0) o 3D (con la Z de cada punto), que pasan exactamente por los puntos de la orilla. |

- Arma con los puntos la red de triángulos (TIN), la misma de `MLL`. Lleva su
  propia copia, con el prefijo `bnt:`, que escribe `herramientas/copiar_tin.py`
  desde `fuente/MEMO_MallaTIN.lsp`: así no necesita MemoPRO y no lo pisa si
  los dos están cargados.
- Quita los triángulos que tienen algún lado más largo que la *Longitud
  máxima de lado* (en Civil 3D, *Maximum triangle length*): son los que
  cruzan zonas sin puntos, por fuera o por dentro de la nube. El contorno de
  lo que queda son los bordes.
- Sugiere la longitud: 3 veces el lado típico de la red (la mediana de los
  lados), redondeada a 2 cifras. Con líneas de batimetría cada 10 m sugiere
  30 m: un hueco de más de 30 m entre puntos sale como isla.
- Después de dibujar pregunta *¿Están bien los bordes? [Si/Cambiar/Quitar]*.
  *Cambiar* borra los bordes y vuelve al cuadro sin volver a triangular;
  *Quitar* (o Esc) los borra. Todo queda en un solo deshacer.
- Enter al seleccionar = todos los POINT visibles (no los de capas apagadas o
  congeladas). Los puntos repetidos (misma X,Y) cuentan una vez, con la Z
  promedio. Dice cuántos puntos quedaron fuera de los bordes.
- En el cuadro: no dibujar islas de área menor que un valor, polilíneas 2D o
  3D y las capas (*BORDE_EXTERIOR* en rojo y *BORDE_ISLAS* en azul, si no
  existen). Se recuerdan de una vez a otra (`MEMO_BNP_*`, con `setenv`); la
  longitud no, porque depende de los puntos.

Prueba sin AutoCAD: `python3 herramientas/probar_bnp.py`.
- Revisa que la copia de la red sea igual a la de `fuente/MEMO_MallaTIN.lsp`.
- Compara los bordes del LISP con los que salen en Python de los mismos
  triángulos: las aristas de un solo triángulo de los que quedan, y el área
  encerrada igual a la de esos triángulos. Los casos son una cuadrícula con
  hueco, dos zonas, una forma de U, dos triángulos que se tocan en un punto,
  puntos sueltos, repetidos y alineados, transectos con una isla y una nube
  al azar con un hueco.
- Prueba el comando con un AutoCAD simulado: el cuadro, Cambiar, Quitar, Esc,
  el deshacer, 2D y 3D, las capas, los avisos y los ajustes recordados.
- Todo se prueba con la copia ASCII, que es la que se entrega.
