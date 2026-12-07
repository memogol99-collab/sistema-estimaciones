# Lista de pruebas - MemoPRO 3.2.3

> Archivo generado por `herramientas/construir_bundle.py`, a partir de `catalogo.py`.
> Imprime esta lista o cópiala a Excel y marca cada prueba.

## 0. Prueba automática (2 minutos, en cada programa)

1. Abre un **dibujo nuevo** (con plantilla vacía) en AutoCAD o en ZWCAD.
2. Escribe `MEMO_INFO`: debe decir *MemoPRO 3.2.3 en AutoCAD* (o *en ZWCAD*), la carpeta, *Biblioteca MEMO_Lib: cargada* y *Menú MemoPRO: cargado* (en ZWCAD, *Menú MemoPRO_ZW: cargado*).
3. Escribe `MEMO_VERIFICAR` y presiona Enter: al final debe decir **Todo correcto**.
   Si aparece *ERROR AL CARGAR* o *NO DEFINIDO*, copia ese texto y envíamelo.

## 1. Lo nuevo en 3.2: AutoCAD y ZWCAD, en inglés y en español (probar primero)

Haz estas pruebas en cada programa que uses, 2018 o posterior: **AutoCAD en español**, **AutoCAD en inglés**, **ZWCAD en español** y **ZWCAD en inglés**. En la columna OK anota cuál probaste (por ejemplo *ACAD-ES, ZW-EN*).

### Instalación y menú

| # | Prueba | Resultado esperado | OK |
|---|---|---|---|
| Z1 | Doble clic en `INSTALAR.bat` | Windows pide permiso de administrador (responde Sí). Dice *Instalado para AutoCAD en: C:\Program Files\...* y *Copia para ZWCAD en: ...\AppData\Roaming\MemoPRO* | |
| Z1b | `INSTALAR.bat` con AutoCAD abierto | Avisa que AutoCAD está abierto y espera a que lo cierres | |
| Z1c | Con una copia vieja en `%APPDATA%\Autodesk\ApplicationPlugins\MEMO_SISTEMA.bundle` (o `MemoPRO.bundle`): `INSTALAR.bat` | La borra antes de pedir permiso de administrador. Al abrir AutoCAD ya no sale *MEMO SISTEMA 2.5.2 listo* ni *se reemplazó la versión...* | |
| Z1d | Con una carpeta vieja que tenga `MEMO_Cargador.lsp` dentro de `C:\Program Files\Autodesk\AutoCAD 20xx\Support`: `INSTALAR.bat` | Al final dice *ATENCION: hay copias viejas ... dentro de AutoCAD* con esa carpeta (o el `.bundle` completo) y **no** la borra | |
| Z2 | AutoCAD: abre un dibujo | *MemoPRO 3.2.3 listo en AutoCAD* y en la cinta las fichas *MemoPRO Estimaciones*, *MemoPRO Topografía* y *MemoPRO Dibujo*, sin agregarlas a mano en CUI | |
| Z2a | AutoCAD con una copia de una versión anterior instalada | *ATENCIÓN, hay copias anteriores de MemoPRO instaladas* y debajo la carpeta que hay que borrar (el `.bundle` completo). Con la copia de `%APPDATA%\MemoPRO` (misma versión) no sale ese aviso | |
| Z2b | AutoCAD: `APPLOAD` → `%APPDATA%\MemoPRO\MemoPRO_Instalar.lsp` | Muestra el diagnóstico (copias instaladas, menú, SECURELOAD) y deja los comandos cargados. Al reabrir AutoCAD carga solo; no pregunta nada mientras la ventana de APPLOAD está abierta y el menú MemoPRO queda en la barra de menús | |
| Z3 | ZWCAD: `APPLOAD` → `%APPDATA%\MemoPRO\MemoPRO_Instalar.lsp` | *Rutas de soporte: listas*, aparecen el menú **MemoPRO** arriba y la barra de herramientas **MemoPRO**, y dice *listo en ZWCAD* | |
| Z4 | ZWCAD: ciérralo, ábrelo y abre otro dibujo | El menú sigue y los comandos funcionan sin volver a usar APPLOAD | |
| Z5 | ZWCAD: clic derecho sobre una barra de herramientas → *MemoPRO_ZW* | Se pueden mostrar las barras *MemoPRO Estimaciones*, *MemoPRO Topografía* y *MemoPRO Dibujo*, con sus iconos | |
| Z6 | ZWCAD: menú *MemoPRO* → una ficha → un panel → un comando | Ejecuta el comando | |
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

## 1a. Versión 3.0 y 3.1: MemoPRO, bacheo y áreas

### Instalación con el nombre nuevo

| # | Prueba | Resultado esperado | OK |
|---|---|---|---|
| 1 | `INSTALAR.bat` como administrador | Dice "Borrada: ...MEMO_SISTEMA.bundle" (la versión anterior) e instala MemoPRO.bundle | |
| 2 | Abre AutoCAD | *Grupo de personalización: MemoPRO*, *MemoPRO 3.0.0 listo* y sin aviso de varias copias | |
| 3 | `MEMO_QUITAR_ANTERIOR` | Descarga el menú MEMO_SISTEMA si seguía cargado | |
| 4 | Cinta y barra de menús | Fichas *MemoPRO Estimaciones / Topografía / Dibujo* y menú desplegable *MemoPRO* | |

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

## 1b. Lo nuevo en 2.5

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

## 1c. Versión 2.4: EA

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

## 1d. Versión 2.3: malla de puntos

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

## 1e. Versión 2.2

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

## 1f. Versión 2.1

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


### MemoPRO Estimaciones

| Panel | Comando | Qué debe hacer | OK |
|---|---|---|---|
| Conceptos | `MTABLA` | Tabla de conceptos desde el portapapeles: detecta el formato (5 col. Obras Públicas, 7 Asipona, 4 SSA) y llama a COP/ASI/CSSA. | |
| Conceptos | `COP` | Tabla de conceptos de 5 columnas (No. \| Código \| Concepto \| Unidad \| Precio). Lee lo copiado en Excel (portapapeles). | |
| Conceptos | `ASI` | Tabla de conceptos de 7 columnas (No. \| Código \| Descripción \| Unidad \| P.U. \| Cantidad \| Importe) con total. Lee el portapapeles. | |
| Conceptos | `CSSA` | Tabla de conceptos formato SSA (No. \| Concepto \| Unidad \| Cantidad) con recuadros. Lee el portapapeles. | |
| Conceptos | `LCO` | Borra TEXT y MTEXT de la capa CONCEPTOS. | |
| Conceptos | `LIMPIARTABLA` | Borra textos de las capas CONCEPTOS y ENCABEZADOS (tablas COP/ASI). | |
| Conceptos | `LIMPIARCSSA` | Borra los elementos creados por CSSA. | |
| Bacheo | `MBACHEO` | Bacheo paso a paso: Dibujar > Numerar > Cotar > Hatch > Exportar. | |
| Bacheo | `RS` | Dibuja rectángulos (baches) de cualquier medida, con cotas por fuera y hatch individual en capa Hatch_Bache. | |
| Bacheo | `BNUM` | Renumera los rectángulos seleccionados por vecino más cercano. | |
| Bacheo | `COTB` | Anota largo y ancho de cada rectángulo en la capa GEOMETRIA_RECTANGULOS. | |
| Bacheo | `EXR` | Llena el formato Generador de Bacheo (Excel): No., largo y ancho en bloques de 5 columnas x 22; área, volumen y acumulados por fórmula. | |
| Bacheo | `HR` | Sin preguntas: sombreado SÓLIDO al 70% de transparencia en todos los baches (reemplaza los anteriores). | |
| Bacheo | `BTR` | Borra los textos que quedan dentro de los rectángulos seleccionados. | |
| Bacheo | `RSHATCH` | Vuelve a aplicar el hatch a polilíneas existentes. | |
| Bacheo | `RSC` | Crea cotas con 2 decimales (estilo de RS). | |
| Bacheo | `AEC` | Actualiza el estilo de cota usado por RS. | |
| Bacheo | `RC2` | Redondea cotas existentes a 2 decimales. | |
| Bacheo | `RS-CONFIG` | Configura patrón, escala, ángulo, color y capa del hatch de RS. | |
| Bacheo | `VERLISTA` | Muestra la lista de rectángulos en memoria. | |
| Bacheo | `AXD` | Asigna XDATA (número, largo, ancho) a rectángulos existentes. | |
| Bacheo | `EXRCSV` | Exportación anterior a CSV: número, largo, ancho, área, volumen y acumulado. | |
| Secciones | `ELTN` | Coloca elevaciones de terreno natural en secciones (escala vertical 1:1000 o 1:100). | |
| Secciones | `CAS` | Generador: triángulos, trapecios, rectángulos, círculos con su fórmula y el área total. | |
| Secciones | `AS` | Área entre la línea de terreno y la de corte, con su fórmula por trapecios. | |
| Secciones | `R00` | Cambia números de los textos por 00.00 (conserva 'M2'). | |
| Áreas | `MAREA` | Cuadro de diálogo de áreas: elige la herramienta y cómo escribir el área. | |
| Áreas | `HA` | Hatch o área cerrada -> su texto, uno tras otro (Enter = terminar). Formato según MAREA. | |
| Áreas | `AH` | Hatches seleccionados -> su texto del mismo tipo (motor de EA, por recuadro de sección). | |
| Áreas | `AC` | Tocar dentro de los contornos y sumar por tipo (AC=, ACA=, AB=, ASR=, AT=); respeta tus capas. | |
| Áreas | `EA` | Secciones: etiquetar por capa y exportar a Excel con hoja RESUMEN (cuadro de diálogo). | |
| Áreas | `HAEA-EXPORT` | Sólo exporta las áreas a Excel/CSV. | |
| Imagen | `IJPG` | Exporta el área seleccionada a imagen JPG/PNG con recorte exacto. | |
| Imagen | `IJPG-EMF` | Exporta el área seleccionada a EMF vectorial sin bordes. | |
| Imagen | `IJPG-PC3` | Configura el trazador PC3 para JPG/PNG. | |

### MemoPRO Topografía

| Panel | Comando | Qué debe hacer | OK |
|---|---|---|---|
| Puntos | `ICE` | Importa puntos desde TXT/CSV/XYZ con capas y etiquetas. | |
| Puntos | `PCC` | Clasifica puntos y textos de CivilCAD en capas. | |
| Puntos | `MALLA-PUNTOS` | Genera malla de puntos interpolando entre curvas de nivel, con coloreo y etiquetas. | |
| Puntos | `UPP` | Une puntos con una polilínea. | |
| Puntos | `UPPA` | UPP con referencia a objetos automática (nodo, punto medio, intersección). | |
| Puntos | `PIT` | Convierte '-18 36' en '-18.36' y crea puntos en el punto de inserción. | |
| Puntos | `EXPORTAR-PUNTOS` | Exporta puntos a CSV. | |
| Puntos | `X-Y` | Exporta las coordenadas X Y de una polilínea a TXT. | |
| Puntos | `CPEC` | Colorea puntos AutoCAD según su elevación. | |
| Curvas de nivel | `CCN` | Colorea curvas de nivel existentes por intervalos (no modifica geometría). | |
| Curvas de nivel | `ECN` | Asigna elevación a curvas de nivel y las etiqueta (menú principal). | |
| Curvas de nivel | `ECN-P` | ECN: propagación de elevación por clic. | |
| Curvas de nivel | `ECN-M` | ECN: método manual. | |
| Curvas de nivel | `ECN-ETIQ` | ECN: etiquetas automáticas con intervalo. | |
| Curvas de nivel | `ECN-ETIQM` | ECN: etiqueta manual con intervalo. | |
| Curvas de nivel | `ECN-RECOLOR` | ECN: colorear por elevación. | |
| Curvas de nivel | `ECN-DUPLICADOS` | ECN: limpia etiquetas duplicadas. | |
| Curvas de nivel | `ECN-CONFIG` | ECN: configurar parámetros. | |
| Curvas de nivel | `ECN-DESHACER` | ECN: deshace el último coloreo. | |
| Curvas de nivel | `ECN-LISTA` | ECN: lista curvas por capa/elevación. | |
| Batimetría XYZ | `XYZ` | Menú principal de XYZ-Tools (importar, procesar, unir, exportar). | |
| Batimetría XYZ | `IXYZ` | Importa archivos XYZ con simbología por profundidad. | |
| Batimetría XYZ | `PZ` | Procesa archivos XYZ (5 modos de procesamiento). | |
| Batimetría XYZ | `P-Z` | Herramientas de puntos (Procesa_Puntos). | |
| Batimetría XYZ | `XYZU` | Une varios archivos XYZ. | |
| Batimetría XYZ | `EXYZ` | Exporta puntos seleccionados a XYZ. | |
| Batimetría XYZ | `IZ` | Invierte el signo de Z de los puntos seleccionados. | |
| Batimetría XYZ | `OZ` | Suma una distancia a la Z de los puntos seleccionados. | |
| Batimetría XYZ | `ZM` | Muestra Z mínima y máxima de la selección. | |
| Batimetría XYZ | `XYZLOTES` | Lista los lotes importados. | |
| Batimetría XYZ | `XYZBORRAR` | Borra un lote importado. | |
| Batimetría XYZ | `XYZAYUDA` | Ayuda de XYZ-Tools. | |
| Perfiles | `PERFIL` | Genera secciones transversales batimétricas con retícula y área. | |
| Edición | `BPOL` | Borra/recorta objetos por un objeto cerrado. | |
| Edición | `CLIPIT` | Recorta una imagen con una polilínea cerrada (rectángulo o polígono). | |
| Bloques | `IBC` | Inserta bloques en los puntos de capas *-Punto detectando la escala. | |
| Bloques | `IBCZ` | Inserta bloques en capa con escalas definidas. | |
| Bloques | `IBM` | Copia un bloque de referencia a múltiples puntos. | |
| Bloques | `ARBOLES` | Inserta 'Arbol' (escala 760.32). | |
| Bloques | `RAP` | Inserta 'RAP'. | |
| Bloques | `DES` | Inserta 'Descarga'. | |
| Bloques | `IBPV` | Inserta 'PV Existente'. | |
| Bloques | `IBTM` | Inserta 'Poste de TM'. | |
| Bloques | `CFE` | Inserta 'Poste de CFE'. | |
| Bloques | `VERBLOQUES` | Muestra los bloques existentes en el dibujo. | |
| Bloques | `VERCAPAS` | Muestra las capas finales requeridas. | |
| Bloques | `CONFIGESCALAS` | Muestra las escalas configuradas. | |

### MemoPRO Dibujo

| Panel | Comando | Qué debe hacer | OK |
|---|---|---|---|
| Textos | `CTB` | Caja de herramientas de texto (diálogo con 6 herramientas). | |
| Textos | `CTE` | Copia texto con opción de estilo. | |
| Textos | `CTP` | Copia texto con propiedades (texto / todo / sólo rotación). | |
| Textos | `IPT` | Iguala propiedades de texto. | |
| Textos | `CTN` | Copia texto con numeración automática (V-1, V-2, V-3...). | |
| Textos | `STV` | Suma o resta un valor a textos numéricos. | |
| Textos | `CTX` | Cambia los textos seleccionados por un texto tecleado (Enter = usar el texto copiado). | |
| Textos | `ALIT` | Alinea textos (TEXT/MTEXT) en vertical u horizontal. | |
| Textos | `RTT` | Rota textos sobre su punto medio. | |
| Textos | `UL` | Cambia entre mayúsculas y minúsculas. | |
| Textos | `PS` | Agrega prefijo y/o sufijo a varios textos. | |
| Textos | `PREFSUFIND` | Agrega prefijo/sufijo texto por texto. | |
| Textos | `SETPREFSUF` | Establece los valores por defecto de PS. | |
| Textos | `ST` | Suma los valores numéricos de los textos seleccionados. | |
| Textos | `PTE` | Rotula la pendiente entre dos puntos. | |
| Textos | `CTAF` | Cambia altura y factor de ancho de textos. | |
| Coordenadas | `CORM` | Actualiza textos E/N/Z con las coordenadas de varios puntos. | |
| Coordenadas | `COR` | Actualiza textos con coordenadas (decimales y prefijo). | |
| Coordenadas | `COR2` | Coordenadas rápido (3 decimales, con prefijo). | |
| Hatch | `FH` | Fusiona varios hatches en uno solo con el patrón de referencia. | |
| Hatch | `SPH` | Separa un hatch compuesto en un hatch por frontera. | |
| Hatch | `CHS` | Crea un hatch con las propiedades de otro. | |
| Vistas | `CV` | Crea vistas en capa VISTAS a partir de puntos. | |
| Vistas | `GV` | Guarda la vista actual con número o nombre. | |
| Vistas | `AV` | Restaura una vista guardada. | |
| Vistas | `BV` | Lista y borra vistas guardadas. | |
| Layouts | `CLO` | Copia el layout activo N veces con prefijo. | |
| Layouts | `CFTL` | Configura página de varios layouts a la vez (copiar de uno existente). | |
| Layouts | `SL` | Elimina layouts seleccionados de una lista. | |
| MEMO | `MEMOPRO` | Cuadro con todos los comandos por grupo y con buscador: elige uno y se ejecuta (útil en ZWCAD, que no tiene las fichas). | |
| MEMO | `MEMO_AYUDA` | Lista todos los comandos del MemoPRO por categoría. | |
| MEMO | `MEMO_CONFIG` | Anchos de tablas, espesor de bacheo, uso del portapapeles, etc. | |
| MEMO | `MEMO_INFO` | Muestra versión, carpeta y archivos cargados del MemoPRO. | |
| MEMO | `MEMO_VERIFICAR` | Carga todos los archivos y comprueba que cada comando exista (usar en un dibujo nuevo). | |
| MEMO | `MEMO_COMPILAR` | Sólo AutoCAD: compila los LISP a FAS en %APPDATA%\MEMO_SISTEMA\FAS para cargar más rápido. | |
| MEMO | `MEMO_QUITAR_ANTERIOR` | Descarga el menú anterior 'MEMO' (Memo.cuix) para que no se duplique. | |
| MEMO | `MEMO_MENU` | Carga el menú MemoPRO si no está cargado: fichas en AutoCAD; menú y barras de herramientas en ZWCAD. | |
