"""Genera docs/datos.js con lo mínimo que usa la página. Sin títulos, descripciones ni nombres."""
import json
from pathlib import Path
from comun import cargar

d, _ = cargar()
d = d.sort_values(["fecha", "incident_id"])
SUB = ["4.3", "4.1", "3.1", "7.3", "2.1", "1.1", "1.2"]  # índices 0-6; 7 otros, 8 sin clasificar
GEN = {"Mujeres o niñas": 0, "Hombres o niños": 1, "Ambos": 2, "Colectivo sin género especificado": 3, "Sin personas perjudicadas": 4}


def sub(s):
    if s == "Sin clasificar":
        return 8
    return next((i for i, c in enumerate(SUB) if s.startswith(c)), 7)


filas = [[int(r.incident_id), int(r.anio), {"Intentional": 0, "Unintentional": 1}.get(r.mit_intencion, 2), sub(r.mit_subdominio),
          int(r.no_consta), GEN[r.genero_perjudicado], int(r.contenido_sexual_sintetico), int(r.n_noticias), int(r.genero_incierto)] for r in d.itertuples()]
c = d[d.mit_subdominio != "Sin clasificar"]
a, b = c[c.periodo == "2020-22"], c[c.periodo == "2025-26"]
w, t = a.mit_subdominio.value_counts(normalize=True), b.groupby("mit_subdominio").no_consta.mean()
com = w.index.intersection(t.index)
mezcla = [round(float(100 * v), 1) for v in (a.no_consta.mean(), (t[com] * w[com]).sum() / w[com].sum(), b.no_consta.mean())]
ANIOS = {"2020-22": 3, "2025-26": 1 + 295 / 365}  # 2026 llega al 22 de octubre
c = c.assign(grupo=c.mit_subdominio.map(sub))


def crece(x):
    n = x.groupby("periodo").size()
    return n["2025-26"] / ANIOS["2025-26"] / (n["2020-22"] / ANIOS["2020-22"])


cuad = [[k, round(float(100 * x.no_consta.mean()), 1), round(float(crece(x)), 2)] for k, x in c[c.grupo < 7].groupby("grupo")]
media = [round(float(100 * c.no_consta.mean()), 1), round(float(crece(c)), 2)]
out = Path(__file__).resolve().parents[1] / "docs/datos.js"
out.write_text("// id, año, intención, tipo de daño, no consta, género, sexual sintético, noticias, género incierto\nconst FILAS=[\n"
               + ",\n".join(json.dumps(f, separators=(",", ":")) for f in filas) + f"\n];\nconst MEZCLA={mezcla};\n// tipo de daño, % sin desarrollador, crecimiento anual\nconst CUAD={cuad};\nconst MEDIA={media};\n", encoding="utf-8")

# Comprobación de las cifras escritas a mano en index.html
f = d[d.mit_subdominio.str.startswith("4.3")]; x = d[d.mit_subdominio.str.startswith("7.3")]
r = d[(d.anio >= 2023)]; s = r[r.contenido_sexual_sintetico]
m, h = r[r.genero_perjudicado == "Mujeres o niñas"], r[r.genero_perjudicado == "Hombres o niños"]
sm, sh = s[s.genero_perjudicado == "Mujeres o niñas"], s[s.genero_perjudicado == "Hombres o niños"]
sc = d[d.mit_intencion.eq("Sin clasificar") | d.mit_intencion.eq("Other")]
print("fraudes", len(f), f.no_consta.mean(), "| fallos", len(x), x.no_consta.sum(), x.no_consta.mean())
print("2022/2025", (d.anio == 2022).sum(), (d.anio == 2025).sum(), "| mezcla", mezcla, "| grises 2026", (sc.anio == 2026).mean())
print("sexual", len(sm), len(sh), sm.no_consta.sum(), "| otros", m[~m.contenido_sexual_sintetico].no_consta.mean(), h[~h.contenido_sexual_sintetico].no_consta.mean())
print("cuadrante", cuad, "media", media)
