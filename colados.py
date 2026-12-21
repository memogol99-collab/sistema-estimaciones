"""
Resumen de colados por puente (pilas, zapatas, columnas, cabezales/caballetes) a partir de los
reportes de actividades y mensajes de los grupos. Requiere haber corrido antes whatsapp_resumen.py
(usa reportes_whatsapp/pilas_Barrio V.xlsx). Genera reportes_whatsapp/colados_Barrio V.xlsx.

    python colados.py
"""
import re
from pathlib import Path

import pandas as pd

import formato
import reportes_originales as ro
import whatsapp_resumen as w

rep, df = ro.cargar_reportes(Path("whatsapp"), con_mensajes=True)
_, act = w.extraer_reportes(df)
GZ, GV = "Garzas (2ª etapa)", "Gaviotas (Barrio V)"
filas = []
def add(pte, tipo, ident, fecha, vol, fuente, quien, texto, obs=""):
    filas.append({"puente": pte, "elemento": tipo, "identificación": ident, "fecha_de_colado": fecha, "volumen_m3": vol,
                  "fuente": fuente, "reportó": quien, "texto_original": texto, "observación": obs})

# --- Garzas: pilas desde la tabla depurada
pil = pd.read_excel('reportes_whatsapp/pilas_Barrio V.xlsx', sheet_name='Pilas', header=4)
pil = pil[pil['Elemento'].notna() & pil['Fecha colado'].notna()]
ev = pd.read_excel('reportes_whatsapp/pilas_Barrio V.xlsx', sheet_name='Eventos (reportes)', header=4)
for _, r in pil.iterrows():
    e = ev[(ev['Eje'] == r['Eje']) & (ev['Pila'] == r['Pila']) & (ev['Evento'] == 'Colado') & (pd.to_datetime(ev['Fecha']) == pd.to_datetime(r['Fecha colado']))]
    txt = e['Actividad'].iloc[0] if len(e) else ""
    add(GZ, "Pila", f"Eje {int(r['Eje'])} - Pila {int(r['Pila'])}", pd.to_datetime(r['Fecha colado']).date(),
        r['Volumen colado m3'] if pd.notna(r['Volumen colado m3']) else None, "Reporte de actividades PSV Complemento Barrio V",
        "Marco Antonio Tapia", txt, r['Observaciones'] if isinstance(r['Observaciones'], str) else "")
# --- Garzas: columnas, cabezales, plantillas de zapata (reportes de Marco)
for _, a in act[act['reportó'].str.startswith('Marco')].iterrows():
    t = a['actividad']; n = t.lower()
    if 'colad' not in n or 'relleno fluido' in n or re.search(r'\bpila\s*#', n) and 'columna' not in n and 'cabezal' not in n and 'plantilla' not in n:
        continue
    m3 = re.findall(r'(\d+(?:[.,]\d+)?)\s*m3', t, re.I); vol = float(m3[0].replace(',', '.')) if m3 else None
    if 'columna' in n:
        cols = re.findall(r'#\s*(\d+)', t.split('Caballete')[0]); cab = re.search(r'caballete\s*#\s*(\d+)', t, re.I)
        add(GZ, "Columna", f"Caballete {cab.group(1) if cab else '1 (sin número en el reporte)'} - Columnas {' y '.join(cols)}",
            a['fecha'], vol, "Reporte de actividades PSV Complemento Barrio V", "Marco Antonio Tapia", t,
            "" if cab else "El reporte dice 'Caballete #' sin número; el 04/11 se cuelan las columnas 3 y 4 del Caballete 1")
    elif 'cabezal' in n:
        cab = re.search(r'caballete\s*#\s*(\d+)', t, re.I)
        add(GZ, "Cabezal / caballete", f"Cabezal Caballete {cab.group(1)}", a['fecha'], vol,
            "Reporte de actividades PSV Complemento Barrio V", "Marco Antonio Tapia", t)
    elif 'plantilla' in n:
        z = re.search(r'(?:zapata del eje|eje)\s*#\s*(\d+)', t, re.I)
        add(GZ, "Zapata (plantilla)", f"Plantilla de zapata Eje {z.group(1) if z else '?'}", a['fecha'], vol,
            "Reporte de actividades PSV Complemento Barrio V", "Marco Antonio Tapia", t,
            "Solo la plantilla: la zapata aún no se cuela al corte")

# --- Gaviotas: reportes de David Soto / David Torres Soto
for _, x in rep[rep['autor'].str.contains('David')].iterrows():
    for linea in x['texto'].splitlines():
        for p, tipo, num in re.findall(r'COLADO\s+(?:DE\s+)?PILA\s+0?(\d+)\s+(APOYO|CABALLETE)\s+(\d+)', linea.upper()):
            add(GV, "Pila", f"{tipo.capitalize()} {num} - Pila {int(p)}", x['fecha_reporte'], None,
                "Reporte de actividades PSV Gaviotas", x['autor'], linea.strip().strip('*'),
                "Pila de caballete" if tipo == "CABALLETE" else "")
# --- Mensajes que confirman colados (no programas del día)
conf = re.compile(r'se termina colado|se lleva a cabo colado|concluye colado|en colado|inicio de colado|estamos por iniciar el colado|colado de gaviotas', re.I)
msgs = df[~df['adjunto'] & ~df['es_reporte'] & df['texto'].str.contains(conf)]
mens = []
for _, m in msgs.iterrows():
    mens.append({"fecha": m['fecha'], "hora": m['hora'], "grupo": m['grupo'], "autor": m['autor'], "mensaje": m['texto']})
mens = pd.DataFrame(mens)
# Programas del contratista (no confirmados)
prog = df[~df['adjunto'] & ~df['es_reporte'] & df['texto'].str.contains(r'colado (?:de |pila|en )|izaje,? (?:y )?colado|colado del caballete|colado de caballete', case=False)
          & ~df['texto'].str.contains(conf)]
progs = pd.DataFrame([{"fecha": m['fecha'], "hora": m['hora'], "grupo": m['grupo'], "autor": m['autor'], "mensaje": m['texto']} for _, m in prog.iterrows()])

# Colados confirmados solo por mensaje (no aparecen en un reporte de actividades)
ya = {(f["puente"], f["identificación"]) for f in filas}
for _, m in msgs.iterrows():
    t = m['texto']
    for p_, ap in re.findall(r'pila\s*(\d+)\s*(?:del?\s*)?apoyo\s*(\d+)', t, re.I) + \
                  [(b, a_) for a_, b in re.findall(r'apoyo\s*(\d+)\s*pila\s*(\d+)', t, re.I)]:
        ident = f"Apoyo {ap} - Pila {int(p_)}"
        if (GV, ident) not in ya:
            add(GV, "Pila", ident, m['fecha'], None, f"Mensaje ({m['grupo']}, {m['hora']})", m['autor'], t.strip(),
                "Solo confirmado por mensaje; no aparece en un reporte de actividades")
            ya.add((GV, ident))
# Confirmación cruzada en mensajes
def confirma(f):
    out = []
    for _, m in msgs.iterrows():
        if abs((pd.Timestamp(m['fecha']) - pd.Timestamp(f["fecha_de_colado"])).days) > 1:
            continue
        nums = re.findall(r'\d+', f["identificación"])
        t = m['texto'].lower()
        if all(n in re.findall(r'\d+', t) for n in nums) or ("caballete" in f["identificación"].lower() and "caballete" in t and nums[0] in t):
            out.append(f"{m['fecha']:%d/%m} {m['hora']} {m['autor']}: {m['texto'].strip()[:80]}")
    return " | ".join(out)
for f in filas:
    if f["fuente"].startswith("Reporte"):
        f["confirmado_en_mensajes"] = confirma(f)
col = pd.DataFrame(filas)
orden = {"Pila": 0, "Zapata (plantilla)": 1, "Columna": 2, "Cabezal / caballete": 3}
col = col.sort_values(["puente", "elemento", "fecha_de_colado"], key=lambda s: s.map(orden) if s.name == "elemento" else s)

# Resumen por puente y elemento
res = []
for (pte, el), g in col.groupby(["puente", "elemento"], sort=False):
    res.append({"puente": pte, "elemento": el, "colados": len(g), "primer_colado": g['fecha_de_colado'].min(),
                "último_colado": g['fecha_de_colado'].max(),
                "fechas_de_colado": "; ".join(f"{d:%d/%m} {i}" for d, i in zip(g['fecha_de_colado'], g['identificación']))})
res = pd.DataFrame(res)
# Faltantes (zapatas, columnas, cabezales sin colado)
falt = [{"puente": GV, "elemento": "Zapata", "situación": "Sin colados reportados al corte"},
        {"puente": GV, "elemento": "Columna", "situación": "Sin colados reportados al corte"},
        {"puente": GV, "elemento": "Cabezal / caballete", "situación": "Caballete 9: armado y cimbrado del cabezal desde el 14/10; la contratista pidió liberación para colar el 28/10 a las 13:30, pero no hay reporte que confirme el colado"},
        {"puente": GZ, "elemento": "Zapata", "situación": "Solo plantillas (Eje 8 el 19/11 y Eje 3 el 21/11); armado de zapatas en proceso, ninguna colada al corte"}]
falt = pd.DataFrame(falt)

ruta = Path('reportes_whatsapp/colados_Barrio V.xlsx')
formato.guardar_libro(ruta, "Colados por puente — Barrio V",
    [("Corte", "21/11/2026 (último mensaje de los chats)"),
     ("Fuente principal", "Reportes de actividades: Marco Antonio Tapia (PSV Complemento Barrio V = Garzas) y David Soto / David Torres Soto (PSV Gaviotas)"),
     ("Fecha de colado", "La del reporte de actividades (cuando el reporte se envió al día siguiente, se usa la fecha escrita en el reporte)"),
     ("Ojo", "El contratista llama 'apoyo 6 a 9 garzas' a pilas que Proyeterra reporta en 'PSV Gaviotas'. Aquí se respeta el título del reporte de Proyeterra; confirmar.")],
    [{"nombre": "Resumen", "df": res, "descripcion": "Por puente y tipo de elemento: número de colados y fechas"},
     {"nombre": "Colados", "df": col, "descripcion": "Cada colado con fecha, elemento, volumen (si se reportó), quién lo reportó y el texto original"},
     {"nombre": "Pendientes de colar", "df": falt, "descripcion": "Elementos sin colado reportado al corte"},
     {"nombre": "Mensajes de colado", "df": mens, "descripcion": "Mensajes de los grupos que confirman colados (inicio, en proceso, terminado)"},
     {"nombre": "Programados (contratista)", "df": progs, "descripcion": "Programas del día de la contratista que mencionan colados (no confirman que se hayan hecho)"}])
print(res.to_string()); print(len(col), len(mens), len(progs))
