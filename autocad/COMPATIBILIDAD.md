# Compatibilidad AutoCAD / ZWCAD - MemoPRO 3.2.11

> Archivo generado por `herramientas/construir_bundle.py` (no editar a mano).

## Programas

| Programa | Versiones | Idioma | Instalación |
|---|---|---|---|
| AutoCAD | 2018 o posterior | inglés, español u otro | `INSTALAR.bat` (bundle con fichas de cinta) |
| ZWCAD | 2018 o posterior | inglés o español | `INSTALAR.bat` y una vez `MemoPRO_Instalar.lsp` dentro de ZWCAD (menú y barras de herramientas) |

## Cambios automáticos en todas las rutinas

Al generar el sistema, `herramientas/compat.py` revisa cada llamada de cada LISP y corrige lo que
depende del programa o del idioma. Los originales en `originales/` no se tocan.

| Qué había | Por qué fallaba | Cómo queda |
|---|---|---|
| Comando u opción sin guion bajo, por ejemplo `"LINE"` o `"C"` | En AutoCAD o ZWCAD en español el comando y sus opciones se llaman distinto | Todos llevan `_` (nombre internacional: `"_.LINE"`, `"_C"`). El generador se detiene si falta alguno |
| `command-s` | No existe en ZWCAD | `(if command-s (command-s ...) (command ...))`: cada programa usa el que tiene |
| `command` dentro de `*error*` | AutoCAD 2015 o posterior no lo permite | Igual que arriba |
| `-STYLE` | Pregunta distinto con fuentes SHX o TrueType, y en ZWCAD | `memo:estilo-texto` crea o actualiza el estilo directamente |
| `TEXT` | Si el estilo tiene altura fija no pregunta la altura y los datos se recorren | `memo:texto` crea el texto directamente |
| `-HATCH` | Con SOLID no pide escala ni ángulo; ZWCAD pregunta en otro orden | `memo:sombrear` crea el sombreado con ActiveX |
| `-INSERT` | Pregunta distinto si el bloque tiene atributos o escala uniforme | `memo:insertar-bloque` inserta con ActiveX |
| `LAYER` | En ZWCAD abre el cuadro de diálogo | `-LAYER` |
| `TILEMODE` como comando | No siempre es comando | `(setvar "TILEMODE" n)` |
| Funciones de Express Tools (`acet-ui-message`, `acet-ui-txted`, `acet-ui-getfile`) | No existen en ZWCAD ni en AutoCAD sin Express Tools | Cuadros propios `memo:ui-*` (DCL) |
| Mensaje de ESC `"Function cancelled"` | En español es *Función cancelada* | `memo:cancelado-p` reconoce la cancelación en cualquier idioma |
| Ficha `"Model"` | En español se llama *Modelo* | Se reconoce por `ModelType`, no por el nombre |
| `-VIEW` con una vista que ya existe | Puede preguntar si se reemplaza; los OSNAP movían la ventana | Se borra antes con `memo:borrar-vista`; los puntos llevan `_non` |
| `MILLISECS` | No existe en todos los programas | `memo:millisecs` (con respaldo por DATE) |
| `setvar` de MODEMACRO, MENUBAR, HPANNOTATIVE, BACKGROUNDPLOT... | No existen en todos los programas | Protegido con `vl-catch-all-apply`: si no existe, se ignora |
| `vl-exit-with-error` | Sólo existe en AutoCAD | `(exit)` |
| `(vl-catch-all-apply 'command-s ...)` | No existe en ZWCAD | En ZWCAD los datos se pasan uno a uno a `command` (`memo:comando-lista`) |
| `(vl-catch-all-apply '(lambda () ...))` sin lista de argumentos | AutoCAD lo acepta; ZWCAD podría exigir la lista | Se agrega `nil` como lista. El generador se detiene si queda alguno |
| Un `lambda` protegido que termina en otro `vl-catch-all-apply` | Si ese último paso falla, todo el bloque cuenta como fallo (HR borraba el sombreado si no se podía poner la transparencia) | El generador se detiene; el `lambda` debe terminar en `T` |
| Constantes de ActiveX (`vlax-vbDouble`, `acHatchPatternTypePreDefined`...) | Podrían faltar en alguna versión de ZWCAD | `MEMO_Lib` define las `vlax-vb*` si faltan; los tipos de sombreado van como número |

## Cambios por archivo

### Bacheo/MEMO_Bacheo.lsp
- -STYLE -> memo:estilo-texto
- command-s con respaldo para ZWCAD
- mensaje de ESC en cualquier idioma (2)
- vl-catch-all-apply con su lista de argumentos (nil)

### Bacheo/RS_RectanguloSnap.lsp
- RS/RSHATCH: hatch de cada bache sin -HATCH (SOLID no pide escala ni ángulo; ZWCAD pregunta distinto)
- RS: número del bache sin el comando TEXT (falla si el estilo ARIAL tiene altura fija)
- RS: opción Cerrar de PLINE con nombre internacional (_C)

### Batimetria/PERFIL_Transversal.lsp
- vl-exit-with-error -> exit (sólo existe en AutoCAD) (7)

### Batimetria/XYZ_Tools.lsp
- MILLISECS con respaldo (no existe en todos los programas) (2)

### Bloques/IBCZ_BloquesEnCapaEscala.lsp
- IBCZ: inserción sin -INSERT (preguntas distintas con atributos o escala uniforme)
- mensaje de ESC en cualquier idioma

### Bloques/IBC_BloquesEnCapa.lsp
- IBC: inserción sin -INSERT (preguntas distintas con atributos o escala uniforme); corrige el giro, que se pasaba en radianes donde -INSERT espera grados
- mensaje de ESC en cualquier idioma

### Estimaciones/ASI_ConceptosAsipona.lsp
- -STYLE -> memo:estilo-texto (5)
- -VIEW: borra antes la vista existente y usa _non en la ventana
- LAYER -> -LAYER (sin cuadro de diálogo) (2)
- TILEMODE por setvar

### Estimaciones/COP_ConceptosObrasPublicas.lsp
- -STYLE -> memo:estilo-texto (4)
- -VIEW: borra antes la vista existente y usa _non en la ventana
- LAYER -> -LAYER (sin cuadro de diálogo) (2)

### Estimaciones/CSSA_ConceptosSSA.lsp
- -STYLE -> memo:estilo-texto (5)
- -VIEW: borra antes la vista existente y usa _non en la ventana (2)
- TILEMODE por setvar
- mensaje de ESC en cualquier idioma

### Estimaciones/IJPG_CadAJpg.lsp
- IJPG-EMF: sin -COLOR (el rectángulo blanco se crea ya con su color)
- IJPG-EMF: rectángulo del borde con entmake (RECTANG recibía puntos universales y usaba OSNAP)
- IJPG-EMF: la ventana de selección usa los puntos del SCP actual (ssget no recibe puntos universales)
- IJPG-EMF: EXPORT sólo en AutoCAD (en ZWCAD sus preguntas son otras); si el archivo ya existía se reemplaza
- IJPG-EMF: WMFOUT guarda con extensión .wmf (antes quedaba un WMF llamado .emf) y avisa si no se generó
- command-s con respaldo para ZWCAD
- vl-catch-all-apply con su lista de argumentos (nil) (2)

### Hatch/CHS_HatchSimilar.lsp
- CHS: HPANNOTATIVE no existe en ZWCAD (ya no detiene el comando)
- CHS: -HATCH en lugar de BHATCH (BHATCH no existe en todos los programas)

### Hatch/SPH_SeparaFusionaHatch.lsp
- SPH: el color de fondo del sombreado es opcional (BackgroundColor no existe en todos los programas)
- FH: restaurar el color de fondo sólo si el programa lo admite
- vl-catch-all-apply con su lista de argumentos (nil)

### Secciones/EL_Elevacion.lsp
- mensaje de ESC en cualquier idioma

### Textos/CTAF_TextoAltoAncho.lsp
- MILLISECS con respaldo (no existe en todos los programas) (6)

### Textos/PTE_Pendiente.lsp
- PTE: rótulo sin el comando TEXT (opción 'c' en inglés y altura fija del estilo)
- mensaje de ESC en cualquier idioma (2)

### Topografia/BPOL_BorraPol.lsp
- command dentro de *error* -> command-s / command (2)

### Topografia/CCN_CurvasNivel.lsp
- MILLISECS con respaldo (no existe en todos los programas) (3)
- vl-catch-all-apply 'command-s con respaldo para ZWCAD

### Topografia/ICE_ImportarPuntos.lsp
- acet-ui-getfile -> memo:ui-getfile (3)
- acet-ui-message -> memo:ui-message (16)
- acet-ui-txted -> memo:ui-txted
- mensaje de ESC en cualquier idioma
- setvar protegido (variable que no existe en todos los programas) (5)

### Topografia/PCC_PuntosCivilACapas.lsp
- MILLISECS con respaldo (no existe en todos los programas) (2)
- command dentro de *error* -> command-s / command
- mensaje de ESC en cualquier idioma

### Topografia/UPP_UnirPuntosPol.lsp
- UPP: al cerrar la polilínea basta con _C (el Enter de más podía repetir PLINE)
- mensaje de ESC en cualquier idioma

### VistasLayout/AV_GuardarRestaurarVistas.lsp
- AV: comprueba que la vista exista antes de restaurarla (antes decía 'restaurada' aunque no existiera)
- -VIEW: borra antes la vista existente y usa _non en la ventana

### VistasLayout/CFTL_ConfigurarLayouts.lsp
- ficha Modelo por ModelType (no por su nombre)
- nombre de la ficha Modelo en cualquier idioma

### VistasLayout/CV_CrearVistas.lsp
- -VIEW: borra antes la vista existente y usa _non en la ventana
- LAYER -> -LAYER (sin cuadro de diálogo) (2)
- TILEMODE por setvar

### VistasLayout/SL_SuprimirLayouts.lsp
- ficha Modelo por ModelType (no por su nombre)
- vl-catch-all-apply con su lista de argumentos (nil)

## Revisión final

Archivos revisados: 48. Errores: 0. Avisos: 0.

