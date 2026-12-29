"""Recalcula las cifras de la página y comprueba que el texto coincide. Falla si alguna no cuadra."""
import html
import re
import pandas as pd
from comun import P, RAIZ, cargar

d, _ = cargar()
t = html.unescape(re.sub(r"<[^>]+>", " ", (RAIZ / "docs/index.html").read_text(encoding="utf-8").split("<script")[0]))
t = re.sub(r"\s+", " ", t.replace("\xa0", " "))
num = lambda v, n=0: f"{v:.{n}f}".replace(".", ",")
pct = lambda s, n=0: num(100 * s.mean() + 1e-9, n) + " %"
c = d[d.mit_subdominio != "Sin clasificar"]
f, x = (d[d.mit_subdominio.str.startswith(k)] for k in ("4.3", "7.3"))
A, B = c[c.periodo == "2020-22"], c[c.periodo == "2025-26"]
an = 1 + 295 / 365
at = lambda i, p: ((d.mit_intencion == i) & (d.periodo == p)).sum()
r = d[d.anio >= 2023]
s = r[r.contenido_sexual_sintetico]
g = lambda q, k: q[q.genero_perjudicado == k]
M, H = "Mujeres o niñas", "Hombres o niños"
noti = pd.read_csv(P / "incidente_noticia.csv").merge(pd.read_csv(P / "noticias.csv"), on="noticia_id")
fa, fb = f[f.periodo == "2020-22"], f[f.periodo == "2025-26"]
otros = r[~r.contenido_sexual_sintetico]
seg, os = s[~s.genero_incierto], otros[~otros.genero_incierto]
assert len(g(seg, H)) == 0
v = pd.read_csv(RAIZ / "datos/validacion_genero.csv")


def ac(k):
    y = v[(v.etiqueta_reglas == k) & (v.etiqueta_manual != "Dudoso")]
    return 100 * ((y.etiqueta_manual == k) * y.peso).sum() / y.peso.sum()


esperado = [
    f"{len(d):,}".replace(",", ".") + " casos de daños",
    f"el {pct(noti.idioma.eq('en'))} de esas noticias",
    f"por {num((d.anio == 2025).sum() / (d.anio == 2022).sum(), 1)} entre 2022 y 2025",
    f"de {(d.anio == 2022).sum()} a {(d.anio == 2025).sum()} al año",
    f"unos {num(at('Intentional', '2020-22') / 3)} al año, y desde 2025 son unos {num(at('Intentional', '2025-26') / an)}",
    f"de unos {num(at('Unintentional', '2020-22') / 3)} a unos {num(at('Unintentional', '2025-26') / an)} al año",
    f"En el {pct(f.no_consta)} de los {len(f)} casos de fraude", f"Son {f.no_consta.sum()} casos",
    f"en el {pct(~x.no_consta)} de los {len(x)} fallos", f"solo en {x.no_consta.sum()} no se sabe",
    f"por {num(len(fb) / an / (len(fa) / 3), 1)} desde 2020-2022", f"unos {num(len(fa) / 3)} al año, y desde 2025 son unos {num(len(fb) / an)}",
    f"En el {pct(B.no_consta, 1)} de los {len(B)} casos", f"era del {pct(A.no_consta, 1)}",
    f"no se conocía en el {pct(fa.no_consta)} y ahora no se conoce en el {pct(fb.no_consta)}",
    f"En el {num(100 * len(g(s, M)) / (len(g(s, M)) + len(g(s, H))))} % de los {len(g(s, M)) + len(g(s, H))} casos de contenido sexual",
    f"en {g(s, M).no_consta.sum()} de los {len(g(s, M))} con víctimas mujeres o niñas",
    f"falta en el {pct(g(otros, M).no_consta)} de los casos con víctimas mujeres o niñas y en el {pct(g(otros, H).no_consta)}",
    f"quedan {len(g(seg, M))} casos de contenido sexual falso, todos", f"en el {pct(g(os, M).no_consta)} de los casos de mujeres y en el {pct(g(os, H).no_consta)} de los de hombres, aunque de estos solo quedan {len(g(os, H))}",
    f"en el {num(ac(M))} % de los asignados a mujeres o niñas y en el {num(ac(H))} % de los asignados a hombres", f"sin contar {(v.etiqueta_manual == 'Dudoso').sum()} casos dudosos",
]
mal = [e for e in esperado if e not in t]
print(f"{len(esperado) - len(mal)} de {len(esperado)} afirmaciones coinciden con los datos")
for e in mal:
    print("NO COINCIDE:", e)
raise SystemExit(bool(mal))
