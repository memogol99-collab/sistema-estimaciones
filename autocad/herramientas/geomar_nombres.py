# Genera docs/GeoMar_Comandos.md: la lista de nombres GeoMar (GM + dos letras según lo que hace).
import sys
sys.path.insert(0, 'herramientas')
import catalogo as C  # noqa: E402

from nombres_gm import G, RET, nombre  # noqa: E402


filas = [(a, b, d) for _g, _f, l in G for a, b, d in l]
codigos = [b for _a, b, _d in filas if b]
rep = sorted({c for c in codigos if codigos.count(c) > 1})
assert not rep, rep
assert all(len(c.lstrip("-")) == 2 and c.lstrip("-").isalpha() for c in codigos)
nuevo = {a: nombre(a, b) for a, b, _d in filas}
cat = set(C.COMANDOS) - set(C.OCULTOS) - {r for r, _ in RET}
print("faltan:", cat - set(nuevo), "nuevos:", set(nuevo) - cat)
L = ["# GeoMar 4.0: comandos con GM + dos letras", "",
     "Cada comando es **GM + dos letras** de lo que hace, sin tomar en cuenta los nombres de",
     "antes. La primera letra agrupa la familia, así se adivinan:", "",
     "| Letra | Familia |", "|---|---|",
     "| **B** | Bacheo (BD dibujar, BN numerar, BC cotar, BE Excel...) |",
     "| **N** | Curvas de nivel (NP propagar, NE etiquetas, NC color...) |",
     "| **X** | Archivos XYZ (XI importar, XP procesar, XU unir, XE exportar...) |",
     "| **S** | Sondajes (SP a puntos, SE etiquetar, SR reducir) |",
     "| **L** | Líneas planeadas HYPACK (LP paralelas, LT transversales, LI/LE .LNW) |",
     "| **D** | Bordes (DI/DE .BRD, DN de nube) |",
     "| **A** | Áreas · **H** hatch · **T** tablas · **Q** quitar · **V** vistas · **Y** layouts |",
     "| **I** | Insertar (bloques, puntos) · **M** mostrar · **O** ortofoto/imagen · **Z** valor Z |", "",
     "Ningún comando de AutoCAD o ZWCAD empieza con GM. Los nombres de antes siguen",
     "funcionando escritos; el menú, la cinta y la ayuda usan los nombres GM.", ""]
# 4.0: por grupo del menú (catalogo.FICHAS), en el orden de la cinta
desc = {a: d for a, _b, d in filas}
puestos = set()
for _t, _k, ps in C.FICHAS:
    for g, items, mas in ps:
        cmds = [c for it in items for c in (it if isinstance(it, list) else [it])] + list(mas)
        cmds = [c for c in cmds if c in nuevo and c not in puestos]
        puestos.update(cmds)
        L += ["## " + g, "", "| GeoMar | Qué hace | Antes |", "|---|---|---|"]
        L += ["| **`%s`** | %s | `%s` |" % (nuevo[a], desc[a], a) for a in cmds] + [""]
assert puestos == set(nuevo), set(nuevo) - puestos
L += ["## Duplicados que se quitan", "", "| Antes | Era lo mismo que | En GeoMar |", "|---|---|---|"]
L += ["| `%s` | `%s` | `%s` |" % (a, o, nuevo[o]) for a, o in RET]
L += ["", "Total: %d comandos, %d duplicados quitados." % (len(filas), len(RET))]
open("docs/GeoMar_Comandos.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
print(len(filas))
