"""Recalcula las cifras de la página y comprueba que el texto coincide. Falla si alguna no cuadra."""
import html
import re
import pandas as pd
from comun import P, RAIZ, cargar

d, _ = cargar()


def texto(bloque):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", bloque)).split())


pagina = (RAIZ / "docs/index.html").read_text(encoding="utf-8")
escenas = {e: texto(b) for e, b in re.findall(r'<section\b[^>]*data-e="([^"]+)"[^>]*>(.*?)</section>', pagina, re.S)}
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
noti = pd.read_csv(P / "incidente_noticia.csv").merge(pd.read_csv(P / "noticias.csv"), on="noticia_id").drop_duplicates("noticia_id")
fa, fb = f[f.periodo == "2020-22"], f[f.periodo == "2025-26"]
otros = r[~r.contenido_sexual_sintetico]
seg, os = s[~s.genero_incierto], otros[~otros.genero_incierto]
assert len(g(seg, H)) == 0
v = pd.read_csv(RAIZ / "datos/validacion_genero.csv")


def ac(k):
    y = v[(v.etiqueta_reglas == k) & (v.etiqueta_manual != "Dudoso")]
    return 100 * ((y.etiqueta_manual == k) * y.peso).sum() / y.peso.sum()


m, h = len(g(s, M)), len(g(s, H))
esperado = {
    "circulo": [f"{len(d):,}".replace(",", ".") + " incidentes", f"{pct(noti.idioma.eq('en'))} de las noticias"],
    "anios": [
        f"{num((d.anio == 2025).sum() / (d.anio == 2022).sum(), 1)} veces el de 2022",
        f"de {(d.anio == 2022).sum()} incidentes ocurridos en 2022 a {(d.anio == 2025).sum()} en 2025",
        f"de unos {num(at('Intentional', '2020-22') / 3)} a {num(at('Intentional', '2025-26') / an)} al año",
        f"de unos {num(at('Unintentional', '2020-22') / 3)} a {num(at('Unintentional', '2025-26') / an)} al año",
    ],
    "danos": [f"{pct(f.no_consta)} de los casos de fraude", f"{f.no_consta.sum()} de los {len(f)} casos"],
    "fallos": [f"{pct(~x.no_consta)} de los {len(x)} fallos", f"{x.no_consta.sum()} de los {len(x)} casos no consta"],
    "cuadrante": [
        f"se multiplicó por {num(len(fb) / an / (len(fa) / 3), 1)}",
        f"de unos {num(len(fa) / 3)} casos al año en 2020–2022 a unos {num(len(fb) / an)}",
    ],
    "mezcla": [
        f"{pct(B.no_consta, 1)} de casos clasificados",
        f"{B.no_consta.sum()} de {len(B)} casos",
        f"{A.no_consta.sum()} de {len(A)} ({pct(A.no_consta, 1)})",
        f"pasó del {pct(fa.no_consta)} al {pct(fb.no_consta)}",
    ],
    "genero": [
        f"{num(100 * m / (m + h))} % corresponde a mujeres o niñas",
        f"{m} de los {m + h} casos",
        f"{g(s, M).no_consta.sum()} de esos {m} no consta",
        f"en el {pct(g(otros, M).no_consta)} de los casos asignados a mujeres o niñas y en el {pct(g(otros, H).no_consta)}",
        f"quedan {len(g(seg, M))} casos de contenido sexual sintético, todos asignados a mujeres o niñas",
        f"en el {pct(g(os, M).no_consta)} de los asignados a mujeres o niñas y en el {pct(g(os, H).no_consta)}",
        f"({len(g(os, H))} casos en este último grupo)",
        f"revisión manual a ciegas de {len(v)} casos",
        f"del {num(ac(M))} % para las asignaciones a mujeres o niñas y del {num(ac(H))} % para las de hombres o niños",
        f"tras excluir {(v.etiqueta_manual == 'Dudoso').sum()} casos dudosos",
    ],
}
mal = [(k, e) for k, fragmentos in esperado.items() for e in fragmentos if e not in escenas.get(k, "")]
total = sum(map(len, esperado.values()))
print(f"{total - len(mal)} de {total} afirmaciones coinciden con los datos")
for k, e in mal:
    print(f"NO COINCIDE ({k}):", e)
raise SystemExit(bool(mal))
