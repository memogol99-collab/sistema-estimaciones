"""
Agrega la hoja "Resumen de caídos" (análisis para conciliación) a:
  reportes_whatsapp/caidos_<nombre>.xlsx   (como primera hoja después de la portada)
  reportes_whatsapp/resumen_<nombre>.xlsx  (después de la Bitácora por día)

Las tablas salen de las hojas 'Pilas con caídos' y 'Caídos (publicaciones)' y de la tabla de pilas;
la cronología y las observaciones resumen lo publicado en los grupos al corte.

    python resumen_caidos.py --nombre "Barrio V"
"""

import argparse
from pathlib import Path

import openpyxl
import pandas as pd
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

AZUL, AZUL2, CLARO, GRIS = "1F3864", "2F5597", "EEF3FB", "5B6270"
ROJO, ROJO_F, VERDE, VERDE_F, AMBAR, AMBAR_F = "A4161A", "FDE8E8", "1E7B34", "E3F4E8", "8A6100", "FFF4D6"
LINEA = Side(style="thin", color="DDE3EC")
NCOL = 10

# Lo que pasó en cada pila (texto corto para la tabla)
QUE_PASO = {
    "E3-P3": "Llegó a 17 m y se recuperó a 12; reperforada a 21 m (11 recuperados); después 21 m con 16 recuperados",
    "E5-P5": "Se cayó la pared dos veces a 15 m (14/11 y 17/11)",
    "E4-P6": "Llegó a 17.1 m y no se recuperó",
    "E4-P2": "De 28 m programados solo avanzó a 12 m",
    "E3-P1": "Reperforación a 26.2 m, solo llegó a 25 m",
    "E2-P3": "15 m, se recuperó a 6 m; perforación suspendida por inestabilidad del terreno",
    "E3-P4": "Caídos a 9 m",
    "E4-P1": "Cae la pared a 5 m (05/10); reperforación a 21 m (23/10)",
    "E3-P5": "'Se cancela colado por caídos, se solicitaron 28 m³' (mensaje de la contratista)",
    "C9": "Geotecnium 'sigue con caídos' en caballetes 9 y 1; 45 m³ de fluido en un caído (pila sin indicar)",
    "C1-P1": "Caídos 20→18 m y 22→18.5 m; abierta el fin de semana subió a 12 m; 35 m³ solo subieron 9 m (posible caverna)",
}

CRONOLOGIA = [
    ("29/09 – 01/10", "Arranque con Geotecnium",
     "Caídos en caballetes 9 y 1 de Garzas. La contratista no entrega el procedimiento solicitado por escrito. "
     "En el mismo frente Aramburo perfora sin caídos (coló la Pila 2 del Caballete 9 donde Geotecnium tuvo caídos). "
     "Se vierten 45 m³ de fluido en un caído, 'más de lo que suele llevarse la pila'.", "Arq Constantino (PROYETERRA)"),
    ("01/10 y 22/10", "Supervisión pide la conciliación",
     "Se solicita a la contratista la conciliación de volúmenes de relleno fluido por caídos con justificación técnica. "
     "El 16/10 se pide el acumulado de concreto fluido y reperforación al 30/09 ('Claudia tiene la tabla actualizada').",
     "Arq Constantino / supervisión"),
    ("05/10", "Duda sobre E4-P1",
     "El reporte dice 'se cae la pared a 5 m', pero en el grupo se aclara: 'no tuvo caídos, la perforación se desalineó "
     "de la vertical y prefirieron rellenarla'.", "Marco Antonio Tapia (PROYETERRA)"),
    ("27/10", "Causa atribuible a la contratista",
     "'Ayer no hubo bombas y al no ser un trabajo constante empieza a haber caídos' (CEMEX sin suministro, colado "
     "suspendido). Se pide documentarlo para futuras conciliaciones.", "Arq Constantino (PROYETERRA)"),
    ("02 – 03/11", "Caverna en Gaviotas (C1-P1)",
     "La contratista pide validar el cobro del concreto fluido: terreno suelto, cercanía con el río, el polímero no "
     "estabiliza; 35 m³ solo subieron 9 m. Su propio reporte indica que la perforación quedó abierta sábado y domingo. "
     "Se propone reunión con el geotecnista para revisar la mecánica de suelos. Reperforada y colada el 04/11.",
     "Contratista (Construcción Puente)"),
    ("03/11", "Lodos", "Instrucción de no liberar perforaciones hasta retirar los lodos.", "Contratista / Arq Constantino"),
    ("05/11", "Llamado a la contratista", "'Su apoyo, eviten caídos.'", "Arq Constantino (Construcción Puente)"),
    ("11 – 19/11", "Siguen los caídos en Garzas",
     "E3-P4 (11/11), E5-P5 (14 y 17/11, dos veces a 15 m), E2-P3 (19/11, suspendida por inestabilidad).",
     "Marco Antonio Tapia (PROYETERRA)"),
    ("21/11", "Al corte", "'Se continúa con caídos en Garzas'. Los derrumbes de la excavación ya afectan la vialidad.",
     "Arq Constantino / supervisión"),
]

POR_DEFINIR = [
    ("Separar causas",
     "Pagables con conceptos 42 (concreto fluido) y 43 (reperforación): caídos por condiciones del terreno (suelo suelto, "
     "nivel freático, cercanía al río). Atribuibles a la contratista: interrupción del colado sin concreto (26/10), "
     "perforaciones abiertas el fin de semana (C1-P1), falta del procedimiento solicitado y la ejecución de Geotecnium "
     "(Aramburo no tuvo caídos en el mismo frente)."),
    ("Conciliación por escrito",
     "Pedir a la contratista, por pila: fecha, profundidad alcanzada y recuperada, m³ de fluido con remisiones y metros "
     "de reperforación. Cruzarla con la hoja 'Caídos (publicaciones)'. Se pidió el 01/10 y el 22/10 y no aparece entregada."),
    ("Datos que no cuadran",
     "29/09: la contratista habla de 'pila 5 del eje 3' y el reporte de la P1 del Eje 3, ambos con 28 m³ (probablemente "
     "el mismo relleno). 05/10 E4-P1: si fue desalineación y no caído, el relleno es a cargo de la contratista. "
     "23/10 E4-P1: texto idéntico al de E3-P3 del día anterior (posible copia). 45 m³ de Geotecnium sin pila identificada."),
    ("Metros de reperforación",
     "Hay 4 reperforaciones registradas pero ningún reporte da los metros; sin ellos no se puede medir el concepto 43."),
    ("Reunión con el geotecnista",
     "Propuesta el 04/11 y no aparece realizada. Definir el procedimiento de estabilización (polímero o ademe) para "
     "E2-P3, E4-P6 y las pilas pendientes de los ejes 5 a 8."),
]


def _c(ws, f, col, v, *, b=False, color="1D2330", fondo=None, tam=9, span=1, h="left", fmt=None, it=False, wrap=True):
    if span > 1:
        ws.merge_cells(start_row=f, start_column=col, end_row=f, end_column=col + span - 1)
    c = ws.cell(row=f, column=col, value=v)
    c.font = Font(name="Calibri", bold=b, color=color, size=tam, italic=it)
    c.alignment = Alignment(wrap_text=wrap, vertical="top", horizontal=h)
    for k in range(span):
        cc = ws.cell(row=f, column=col + k)
        cc.border = Border(bottom=LINEA)
        if fondo:
            cc.fill = PatternFill("solid", fgColor=fondo)
    if fmt:
        c.number_format = fmt
    return c


def _titulo(ws, f, texto):
    _c(ws, f, 1, texto, b=True, color=AZUL, tam=13, span=NCOL, wrap=False)
    for k in range(NCOL):
        ws.cell(row=f, column=1 + k).border = Border(bottom=Side(style="medium", color=AZUL))
    ws.row_dimensions[f].height = 22
    return f + 2


def _alto(textos):
    lineas = max([1] + [1 + len(str(t or "")) // max(a, 8) for t, a in textos])
    return min(15 * lineas, 200)


def _tabla(ws, f, cols, filas, fmts=None, total=None):
    fmts = fmts or {}
    col = 1
    for enc, span in cols:
        _c(ws, f, col, enc, b=True, color="FFFFFF", fondo=AZUL, span=span, h="center")
        col += span
    ws.row_dimensions[f].height = 30
    f += 1
    anchos = []
    col = 1
    for _, span in cols:
        anchos.append(sum(ws.column_dimensions[openpyxl.utils.get_column_letter(col + k)].width for k in range(span)))
        col += span
    for n, vals in enumerate(filas + ([total] if total else [])):
        es_total = total is not None and n == len(filas)
        col, textos = 1, []
        for i, ((_, span), v) in enumerate(zip(cols, vals)):
            fondo, color = (CLARO if es_total else ("F8FAFD" if n % 2 else None)), "1D2330"
            if isinstance(v, tuple):
                v, fondo, color = v
            if isinstance(v, float) and pd.isna(v):
                v = None
            num = isinstance(v, (int, float)) and not isinstance(v, bool)
            _c(ws, f, col, v, b=es_total or color != "1D2330", color=color, fondo=fondo, span=span,
               h="right" if num else "left", fmt=fmts.get(i))
            textos.append((v, int(anchos[i] * 1.1)))
            col += span
        ws.row_dimensions[f].height = _alto(textos)
        f += 1
    return f + 1


def escribir_hoja(wb, res: pd.DataFrame, det: pd.DataFrame, pilas: pd.DataFrame, vs_cat: pd.DataFrame, nombre: str,
                  posicion: int):
    if "Resumen de caídos" in wb.sheetnames:
        del wb["Resumen de caídos"]
    ws = wb.create_sheet("Resumen de caídos", posicion)
    ws.sheet_view.showGridLines = False
    for k, w in enumerate((12, 16, 9, 14, 30, 12, 14, 16, 16, 30), 1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(k)].width = w

    _c(ws, 1, 1, f"Resumen de caídos en pilas — {nombre}", b=True, color="FFFFFF", fondo=AZUL, tam=15, span=NCOL, wrap=False)
    ws.row_dimensions[1].height = 28
    fechas = [det["fecha"].max()] + [pd.to_datetime(pilas[c], errors="coerce").max() for c in
                                      ("fecha_colado", "inicio_perforación", "fecha_última_profundidad") if c in pilas]
    corte = max(f for f in fechas if pd.notna(f))
    _c(ws, 2, 1, f"Al corte del {corte:%d/%m/%Y}. Fuente: reportes de actividades y mensajes de los grupos de WhatsApp, "
                 "cruzados con la tabla de pilas y el catálogo del contrato.", color="FFFFFF", fondo=AZUL2, span=NCOL)
    f = 4

    # Indicadores
    garzas = res[res["puente"].str.contains("Garzas", na=False)]
    rf_total = float(pd.to_numeric(res.get("relleno_fluido_total_m3_tabla_pilas"), errors="coerce").fillna(0).sum())
    c42 = vs_cat[vs_cat["concepto"] == 42].iloc[0] if not vs_cat.empty and (vs_cat["concepto"] == 42).any() else None
    pct42 = rf_total / c42["cantidad_catálogo"] if c42 is not None else None
    imp42 = rf_total * c42["precio_unitario"] if c42 is not None else None
    por_rep = int((res.get("estado_actual", pd.Series(dtype=str)) == "Con relleno fluido (por reperforar)").sum())
    kpis = [(len(res), "pilas con caídos publicados", "#,##0"), (len(det), "publicaciones sobre caídos", "#,##0"),
            (rf_total, "m³ de relleno fluido (Garzas, tabla depurada)", "#,##0.0"),
            (pct42, "del concepto 42 del catálogo (1,060 m³)", "0%"), (imp42, "importe a P.U. del concepto 42", '"$"#,##0'),
            (por_rep, "pilas pendientes de reperforar", "#,##0")]
    for i, (v, et, fmt) in enumerate(kpis):
        col = 1 + (i % 5) * 2
        fila = f + (i // 5) * 2
        _c(ws, fila, col, v, b=True, color=ROJO if i in (2, 5) else AZUL, fondo=CLARO, tam=16, span=2, fmt=fmt)
        _c(ws, fila + 1, col, et, color=GRIS, fondo=CLARO, tam=8, span=2)
        ws.row_dimensions[fila].height = 26
        ws.row_dimensions[fila + 1].height = 26
    f += 5
    f = _c(ws, f, 1, "No incluye: 45 m³ vertidos por Geotecnium el 30/09 (pila sin indicar) ni 35 m³ de la caverna de "
                     "Gaviotas (C1-P1). Reperforación (concepto 43, 924 ml en catálogo): 4 eventos registrados, "
                     "sin metros reportados.", it=True, color=AMBAR, span=NCOL).row + 2

    # Tabla por pila
    f = _titulo(ws, f, "1. Pilas con caídos")
    filas = []
    for _, r in res.iterrows():
        est = r.get("estado_actual") or ""
        col_est = (est, VERDE_F, VERDE) if est == "Colada" else (est, ROJO_F, ROJO) if est else ""
        filas.append([(r["pila"], ROJO_F, ROJO), r["puente"], r["días_con_caídos"], r["fechas"],
                      QUE_PASO.get(r["pila"], ""), r.get("relleno_fluido_total_m3_tabla_pilas"), col_est,
                      r["quién_publicó"]])
    f = _tabla(ws, f, [("Pila", 1), ("Puente", 1), ("Días", 1), ("Fechas", 1), ("Qué pasó", 2), ("Relleno fluido (m³)", 1),
                       ("Estado", 1), ("Publicó", 2)], filas, {5: "#,##0.0"},
               total=["Total", "", int(res["días_con_caídos"].sum()), "", "", rf_total, "", ""])

    # Cronología
    f = _titulo(ws, f, "2. Cómo se fue dando")
    f = _tabla(ws, f, [("Fechas", 1), ("Tema", 2), ("Qué se publicó", 5), ("Quién / grupo", 2)],
               [list(x) for x in CRONOLOGIA])

    # Efecto en el avance
    f = _titulo(ws, f, "3. Efecto en el avance y en el catálogo")
    intentos = pilas.set_index("elemento")["intentos_perforación"] if not pilas.empty else pd.Series(dtype=float)
    filas = [["Perforación de pilas (concepto 41)", "15.1 ml/jornada (concurso)", "11.6 ml/jornada (obra)", "−23%",
              "Caídos y reperforaciones, más perforadoras inactivas"],
             ["Concreto fluido (concepto 42)", "1,060 m³ en catálogo", f"{rf_total:,.0f} m³ reportados",
              f"{pct42:.0%}" if pct42 else "", "Garzas, tabla depurada; sin Geotecnium ni Gaviotas"],
             ["Reperforación (concepto 43)", "924 ml en catálogo", "4 eventos, sin metros", "—",
              "Sin metros no se puede medir ni estimar"],
             ["Intentos de perforación", "1 por pila (ideal)",
              f"E3-P3: {int(intentos.get('E3-P3', 0))}; E5-P5: {int(intentos.get('E5-P5', 0))}", "—",
              "Las dos con más caídos"],
             ["Pilas pendientes de reperforar", "—", "E4-P6 y E2-P3", "—", "E2-P3 suspendida por inestabilidad"]]
    f = _tabla(ws, f, [("Indicador", 2), ("Referencia", 2), ("Obra", 2), ("Diferencia", 1), ("Comentario", 3)], filas)

    # Por definir
    f = _titulo(ws, f, "4. Lo que conviene definir antes de pagar")
    f = _tabla(ws, f, [("Tema", 2), ("Detalle", 8)], [[(t, AMBAR_F, AMBAR), d] for t, d in POR_DEFINIR])

    _c(ws, f, 1, "Detalle de cada publicación (fecha, hora, quién, grupo y texto completo) en la hoja "
                 "'Caídos (publicaciones)'.", it=True, color=GRIS, span=NCOL)
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.oddFooter.center.text = "Página &P de &N"
    return ws


def agregar(nombre: str, carpeta: Path) -> None:
    class A:
        pass
    a = A()
    a.nombre, a.carpeta = nombre, carpeta
    caidos = a.carpeta / f"caidos_{a.nombre}.xlsx"
    res = pd.read_excel(caidos, sheet_name="Pilas con caídos", header=4)
    det = pd.read_excel(caidos, sheet_name="Caídos (publicaciones)", header=4)
    res.columns = [c.strip().lower().replace(" ", "_") for c in res.columns]
    det.columns = [c.strip().lower().replace(" ", "_") for c in det.columns]
    res = res[res["pila"].notna() & (res["pila"] != "TOTAL")]
    det = det[det["fecha"].notna()]
    det["fecha"] = pd.to_datetime(det["fecha"])
    libro_pilas = a.carpeta / f"pilas_{a.nombre}.xlsx"
    pilas = pd.read_excel(libro_pilas, sheet_name="Pilas", header=4)
    pilas.columns = [c.strip().lower().replace(" ", "_") for c in pilas.columns]
    vs = pd.read_excel(libro_pilas, sheet_name="Pilas vs catálogo", header=4)
    vs.columns = [c.strip().lower().replace(" ", "_") for c in vs.columns]
    vs = vs[vs["concepto"].notna()]
    vs = vs.rename(columns={"cantidad_catálogo": "cantidad_catálogo", "precio_unitario": "precio_unitario"})
    # nombres de columnas como en el resumen original
    res = res.rename(columns={"relleno_fluido_total_m3_tabla_pilas": "relleno_fluido_total_m3_tabla_pilas",
                              "días_con_caídos": "días_con_caídos", "quién_publicó": "quién_publicó"})
    for libro, pos in ((caidos, 1), (a.carpeta / f"resumen_{a.nombre}.xlsx", 3)):
        wb = openpyxl.load_workbook(libro)
        escribir_hoja(wb, res, det, pilas, vs, a.nombre, pos)
        wb.save(libro)
        print(f"✅ Hoja 'Resumen de caídos' en {libro}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--nombre", default="Barrio V")
    ap.add_argument("--carpeta", type=Path, default=Path("reportes_whatsapp"))
    a = ap.parse_args()
    agregar(a.nombre, a.carpeta)


if __name__ == "__main__":
    main()
