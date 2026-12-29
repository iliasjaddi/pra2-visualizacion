"""
Preparación de los datos de la AI Incident Database (AIID).

Lee el snapshot en CSV (datos/raw/snapshot_20261026) y la exportación Excel del mismo
día (solo para los nombres legibles de las entidades). Genera tablas tidy en
datos/procesados y un registro de calidad en datos/procesados/calidad.json.

Criterios:
- snapshot del 26/10/2026.
- 2026 se incluye, marcado como año parcial.
- incidentes sin clasificación MIT se etiquetan "Sin clasificar".
- no se guarda el texto completo de las noticias.
- Se excluyen los incidentes que la propia AIID marca como duplicados (duplicates.csv).

Uso: python src/01_preparacion.py
"""

import json
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parents[1]
RAW = BASE / "datos/raw/snapshot_20261026/mongodump_full_snapshot"
EXCEL = BASE / "datos/raw/AIID_Excel_Export-20261026.xlsx"
OUT = BASE / "datos/procesados"
OUT.mkdir(parents=True, exist_ok=True)

FECHA_SNAPSHOT = pd.Timestamp("2026-10-26")
ANIO_PARCIAL = 2026
FECHA_MIN_VALIDA = pd.Timestamp("1980-01-01")  # fechas de noticias anteriores = valores de relleno

calidad = {}

# ---------------------------------------------------------------------------
# 1. Incidentes
# ---------------------------------------------------------------------------
inc = pd.read_csv(RAW / "incidents.csv")
dup = pd.read_csv(RAW / "duplicates.csv")
calidad["incidentes_en_bruto"] = len(inc)

ids_duplicados = set(dup["duplicate_incident_number"]) & set(inc["incident_id"])
calidad["incidentes_duplicados_excluidos"] = sorted(int(x) for x in ids_duplicados)
inc = inc[~inc["incident_id"].isin(ids_duplicados)].copy()
calidad["ids_inexistentes"] = sorted(set(range(1, int(inc["incident_id"].max()) + 1)) - set(inc["incident_id"]))

COL_ROL = {
    "Alleged deployer of AI system": "desplegador",
    "Alleged developer of AI system": "desarrollador",
    "Alleged harmed or nearly harmed parties": "perjudicado",
}
for col in list(COL_ROL) + ["reports"]:
    inc[col] = inc[col].fillna("[]").apply(json.loads)

inc["fecha"] = pd.to_datetime(inc["date"], errors="coerce")
inc["anio"] = inc["fecha"].dt.year
inc["mes"] = inc["fecha"].dt.to_period("M").astype(str)
inc["anio_parcial"] = inc["anio"] == ANIO_PARCIAL

calidad["incidentes_sin_noticias"] = inc.loc[inc["reports"].str.len() == 0, "incident_id"].tolist()
calidad["incidentes_sin_perjudicados"] = inc.loc[inc[list(COL_ROL)[2]].str.len() == 0, "incident_id"].tolist()
calidad["incidentes_anteriores_2000"] = inc.loc[inc["anio"] < 2000, ["incident_id", "date"]].values.tolist()

# ---------------------------------------------------------------------------
# 2. Tabla larga incidente-entidad-rol, con nombres legibles
# ---------------------------------------------------------------------------
ent_nombres = pd.read_excel(EXCEL, sheet_name="Entities", header=2)
ent_nombres.columns = ["entidad_id", "entidad_nombre"]

filas = []
for col, rol in COL_ROL.items():
    tmp = inc[["incident_id", col]].explode(col).dropna(subset=[col])
    tmp = tmp.rename(columns={col: "entidad_id"}).assign(rol=rol)
    filas.append(tmp)
inc_ent = pd.concat(filas, ignore_index=True).drop_duplicates()
inc_ent = inc_ent.merge(ent_nombres, on="entidad_id", how="left")
calidad["entidades_sin_nombre"] = int(inc_ent["entidad_nombre"].isna().sum())
inc_ent["entidad_nombre"] = inc_ent["entidad_nombre"].fillna(inc_ent["entidad_id"])

# ---------------------------------------------------------------------------
# 3. Noticias (sin el texto completo)
# ---------------------------------------------------------------------------
rep = pd.read_csv(RAW / "reports.csv", low_memory=False)


def epoch_a_fecha(serie):
    return pd.to_datetime(pd.to_numeric(serie, errors="coerce"), unit="s", errors="coerce")


rep["fecha_publicacion"] = epoch_a_fecha(rep["epoch_date_published"])
rep["fecha_envio"] = epoch_a_fecha(rep["epoch_date_submitted"])
invalida = rep["fecha_publicacion"] < FECHA_MIN_VALIDA
calidad["noticias_fecha_publicacion_relleno"] = int(invalida.sum())
calidad["noticias_fecha_publicacion_vacia"] = int(rep["fecha_publicacion"].isna().sum())
rep.loc[invalida, "fecha_publicacion"] = pd.NaT

noticias = rep.rename(columns={
    "report_number": "noticia_id", "title": "titulo", "url": "url",
    "source_domain": "dominio", "language": "idioma", "authors": "autores",
    "submitters": "remitentes", "tags": "etiquetas",
})[["noticia_id", "titulo", "url", "dominio", "idioma", "autores", "remitentes",
    "etiquetas", "fecha_publicacion", "fecha_envio"]]

# Marca de la AIID: True = noticia de un incidente (daño ocurrido); False = "issue" (riesgo sin daño)
marca = pd.read_excel(EXCEL, sheet_name="Reports", header=1)[["Report Number", "Is Incident Report"]]
marca.columns = ["noticia_id", "es_noticia_incidente"]
noticias = noticias.merge(marca, on="noticia_id", how="left")
calidad["noticias_tipo_issue"] = int((noticias["es_noticia_incidente"] == False).sum())  # noqa: E712

# Tabla puente incidente-noticia
inc_not = (inc[["incident_id", "reports"]].explode("reports").dropna()
           .rename(columns={"reports": "noticia_id"}))
inc_not["noticia_id"] = inc_not["noticia_id"].astype(int)
calidad["enlaces_incidente_noticia"] = len(inc_not)
sin_inc = ~noticias["noticia_id"].isin(inc_not["noticia_id"])
calidad["noticias_sin_incidente"] = int(sin_inc.sum())
calidad["noticias_sin_incidente_que_no_son_issue"] = int((sin_inc & noticias["es_noticia_incidente"]).sum())

# ---------------------------------------------------------------------------
# 4. Clasificaciones MIT (84 %) y CSETv1 (submuestra)
# ---------------------------------------------------------------------------
mit = pd.read_csv(RAW / "classifications_MIT.csv").rename(columns={
    "Incident ID": "incident_id", "Risk Domain": "mit_dominio", "Risk Subdomain": "mit_subdominio",
    "Entity": "mit_entidad", "Intent": "mit_intencion", "Timing": "mit_momento",
})[["incident_id", "mit_dominio", "mit_subdominio", "mit_entidad", "mit_intencion", "mit_momento"]]

cset = pd.read_csv(RAW / "classifications_CSETv1.csv", low_memory=False)
cset = cset.rename(columns={"Incident ID": "incident_id"})
cset = cset[[c for c in cset.columns if not c.startswith("Notes")]]

# ---------------------------------------------------------------------------
# 5. Tabla final de incidentes
# ---------------------------------------------------------------------------
cuenta = inc_ent.groupby(["incident_id", "rol"]).size().unstack(fill_value=0)
cuenta.columns = [f"n_{c}es" if c.endswith("dor") else f"n_{c}s" for c in cuenta.columns]

incidentes = (inc[["incident_id", "fecha", "anio", "mes", "anio_parcial", "title", "description"]]
              .rename(columns={"title": "titulo", "description": "descripcion"})
              .merge(cuenta, on="incident_id", how="left")
              .merge(inc_not.groupby("incident_id").size().rename("n_noticias"), on="incident_id", how="left")
              .merge(mit, on="incident_id", how="left"))
incidentes["n_noticias"] = incidentes["n_noticias"].fillna(0).astype(int)
for c in ["mit_dominio", "mit_subdominio", "mit_entidad", "mit_intencion", "mit_momento"]:
    incidentes[c] = incidentes[c].fillna("Sin clasificar")
incidentes["tiene_cset"] = incidentes["incident_id"].isin(cset["incident_id"])

calidad["incidentes_finales"] = len(incidentes)
calidad["incidentes_sin_clasificar_mit"] = int((incidentes["mit_dominio"] == "Sin clasificar").sum())
calidad["incidentes_con_cset"] = int(incidentes["tiene_cset"].sum())
calidad["rango_fechas_incidentes"] = [str(incidentes["fecha"].min().date()), str(incidentes["fecha"].max().date())]

# ---------------------------------------------------------------------------
# 6. Guardar
# ---------------------------------------------------------------------------
incidentes.to_csv(OUT / "incidentes.csv", index=False)
inc_ent.to_csv(OUT / "incidente_entidad.csv", index=False)
noticias.to_csv(OUT / "noticias.csv", index=False)
inc_not.to_csv(OUT / "incidente_noticia.csv", index=False)
cset.to_csv(OUT / "clasificacion_cset.csv", index=False)

calidad["tablas"] = {
    nombre: list(df.shape) for nombre, df in {
        "incidentes": incidentes, "incidente_entidad": inc_ent, "noticias": noticias,
        "incidente_noticia": inc_not, "clasificacion_cset": cset}.items()
}
(OUT / "calidad.json").write_text(json.dumps(calidad, indent=2, ensure_ascii=False, default=str))
print(json.dumps(calidad, indent=2, ensure_ascii=False, default=str))
