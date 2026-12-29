"""Compara la revisión manual a ciegas con las reglas de género.

Criterio fijado antes de ver los resultados: si una regla acierta menos del 80 %, sus
casos pasan a «incierto» y se comprueba si las conclusiones cambian. La muestra no se
usa para reajustar las reglas.
Uso: python src/07_validacion_genero.py
"""
import math
import pandas as pd
from comun import P, RAIZ, cargar

UMBRAL = .8
COL = "Colectivo sin género especificado"
r = pd.read_csv(RAIZ / "datos/validacion_genero.csv").rename(columns={"etiqueta_reglas": "genero_perjudicado", "etiqueta_manual": "manual"})
r["ok"] = r.manual == r.genero_perjudicado
print(f"Casos revisados: {len(r)}")
dud = r.manual == "Dudoso"
print("Dudosos:", int(dud.sum()))


def wilson(k, n, z=1.96):
    q = k / n
    c, m = q + z * z / (2 * n), z * math.sqrt(q * (1 - q) / n + z * z / (4 * n * n))
    return f"{100 * (c - m) / (1 + z * z / n):.0f}-{100 * (c + m) / (1 + z * z / n):.0f} %"


t = r[~dud].groupby(["genero_perjudicado", "regla_genero"]).ok.agg(aciertos="sum", casos="size")
t["acierto_%"] = (100 * t.aciertos / t.casos).round(0)
t["intervalo_95"] = [wilson(a, n) for a, n in zip(t.aciertos, t.casos)]
print("\nAcierto por regla, sin los dudosos\n", t.to_string())
for g, x in r[~dud].groupby("genero_perjudicado"):
    print(f"{g}: acierto ponderado {100 * (x.ok * x.peso).sum() / x.peso.sum():.0f} %")
print("\nReglas (filas) y revisión manual (columnas)\n", pd.crosstab(r.genero_perjudicado, r.manual).to_string())

malas = [k for k, v in (t.aciertos / t.casos).items() if v < UMBRAL and k[0] != COL]
print("\nReglas que pasan a «incierto»:", malas or "ninguna")
d, _ = cargar()
d = d.merge(pd.read_csv(P / "genero_perjudicado.csv")[["incident_id", "regla_genero"]], on="incident_id", validate="one_to_one")
fuera = pd.Series([(a, b) in malas for a, b in zip(d.genero_perjudicado, d.regla_genero)], index=d.index)
M, H = "Mujeres o niñas", "Hombres o niños"
for n, x in (("Todas las asignaciones", d), ("Sin las inciertas", d[~fuera])):
    x = x[x.anio >= 2023]
    s = x[x.contenido_sexual_sintetico]
    m, h = (s.genero_perjudicado == M).sum(), (s.genero_perjudicado == H).sum()
    o = [x[(x.genero_perjudicado == g) & ~x.contenido_sexual_sintetico].no_consta for g in (M, H)]
    print(f"{n}: sexual falso, {m} de {m + h} con víctimas mujeres o niñas | otros daños sin desarrollador:",
          " y ".join(f"{100 * q.mean():.0f} % (n={len(q)})" if len(q) else "sin casos" for q in o))
