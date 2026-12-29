"""Comprobaciones de robustez. No modifica datos.

1. Cómo cambian las conclusiones de género al excluir asignaciones ambiguas.
2. Recuentos por periodo normalizados por duración.
3. Incidentes distintos después de cada unión.
Uso: python src/05_sensibilidad.py
"""
import importlib.util
import pandas as pd
from comun import BASE, P

spec = importlib.util.spec_from_file_location("genero", BASE / "src/02_genero.py")
G = importlib.util.module_from_spec(spec)
spec.loader.exec_module(G)

d = pd.read_csv(P / "incidentes_enriquecidos.csv", parse_dates=["fecha"])
g = pd.read_csv(P / "genero_perjudicado.csv")
ent = pd.read_csv(P / "incidente_entidad.csv")
enl = pd.read_csv(P / "incidente_noticia.csv")
d = d.merge(g[["incident_id", "regla_genero", "genero_perjudicado"]].rename(columns={"genero_perjudicado": "g2"}),
            on="incident_id", validate="one_to_one")
assert (d.genero_perjudicado == d.g2).all()

txt = (d.titulo.fillna("") + " " + d.descripcion.fillna("")).str.lower()
f = txt.map(lambda t: G.contar(G.F_SUST + "|" + G.F_PRON, t))
m = txt.map(lambda t: G.contar(G.M_SUST + "|" + G.M_PRON, t))
d["mixto"] = (f > 0) & (m > 0)

MUJ, HOM = "Mujeres o niñas", "Hombres o niños"
print(pd.crosstab([d.genero_perjudicado, d.regla_genero], d.mixto), "\n")

r1 = d.regla_genero == "1_entidades"
esc = {
    "A. todas": d,
    "B. sin pronombres con texto mixto": d[~((d.regla_genero == "2_pronombres_persona") & d.mixto)],
    "C. sin texto mixto (salvo regla 1)": d[r1 | ~d.mixto],
    "D. solo entidades (regla 1)": d[r1],
}
filas = []
for nombre, x in esc.items():
    for gen in (MUJ, HOM):
        s = x[x.genero_perjudicado == gen]
        c = s[s.mit_dominio != "Sin clasificar"]
        r = s[s.anio >= 2023]
        filas.append([nombre, gen[:7], len(s), 100 * s.contenido_sexual_sintetico.mean(),
                      100 * r.tipo_desarrollador.eq("No identificable").mean(),
                      100 * r.n_noticias.eq(1).mean(), len(r),
                      100 * c[c.anio < 2020].mit_dominio.str.startswith("1.").mean(), int((c.anio < 2020).sum()),
                      100 * c[c.anio >= 2025].mit_dominio.str.startswith("1.").mean(), int((c.anio >= 2025).sum())])
print(pd.DataFrame(filas, columns=["escenario", "genero", "n", "%sexual", "%no_identif_2023+", "%una_noticia_2023+",
      "n_2023+", "%discrim_<2020", "n_<2020", "%discrim_2025+", "n_2025+"]).round(1).to_string(index=False), "\n")

fin = d.fecha.max()
dur = {"2016-19": 4, "2020-22": 3, "2023-24": 2, "2025-26": 1 + (fin - pd.Timestamp("2025-12-31")).days / 365}
t = d.groupby("periodo").size().to_frame("n").loc[list(dur)]
for k in ("Intentional", "Unintentional"):
    t[k] = d[d.mit_intencion == k].groupby("periodo").size()
t["anios"] = pd.Series(dur)
for k in ("n", "Intentional", "Unintentional"):
    t[k + "_por_anio"] = t[k] / t.anios
print(t.round(1).to_string(), "\n")

for nombre, x in (("entidades", ent), ("noticias", enl)):
    j = d[["incident_id"]].merge(x, on="incident_id", how="left")
    print(nombre, "filas", len(j), "incidentes distintos", j.incident_id.nunique(),
          "| sin pareja", d.incident_id.nunique() - x[x.incident_id.isin(d.incident_id)].incident_id.nunique())
