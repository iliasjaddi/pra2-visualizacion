"""
Variables derivadas y enriquecimiento
con Wikidata de los desarrolladores con 2 o más incidentes.

Variables por incidente:
- periodo: tramos ≤2015, 2016-19, 2020-22, 2023-24, 2025-26 (2026 parcial).
- n_medios: medios (dominios) distintos entre las noticias del incidente.
- latencia_catalogacion_dias: primer envío a la AIID menos primera publicación.
- contenido_sexual_sintetico: el título o la descripción mencionan contenido sexual o íntimo
  generado o manipulado (desnudos, pornografía, sextorsión...).
- tipo_desarrollador: "Big tech o laboratorio de IA" > "Otra organización" > "Persona" >
  "No identificable" (prioridad cuando hay varios desarrolladores).
- pais_desarrollador: país (Wikidata) de los desarrolladores identificables; "Varios" si difieren.
(genero_perjudicado viene de src/02_genero.py.)

Uso: python src/03_variables.py
"""

import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parents[1]
P = BASE / "datos/procesados"
CACHE = P / "wikidata_desarrolladores.csv"
UA = {"User-Agent": "visualizacion-aiid"}

# ---------------------------------------------------------------------------
# Clasificación de desarrolladores
# ---------------------------------------------------------------------------
GENERICO = re.compile(
    r"\b(developers?|creators?|technology|technologies|unknown|unnamed|platforms|companies|"
    r"systems? developers|tools?|providers|makers|vendors|operators|actors|scammers)\b", re.I)

# Productos o filiales -> organización matriz (para agrupar correctamente)
MATRIZ = {
    "ChatGPT": "OpenAI", "Google Bard": "Google", "Google DeepMind": "Google", "YouTube": "Google",
    "Waymo": "Google", "Waze": "Google", "Facebook": "Meta", "Instagram": "Meta",
    "WhatsApp": "Meta", "LinkedIn": "Microsoft", "GitHub": "Microsoft", "TikTok": "ByteDance",
    "WeChat": "Tencent", "DeepSeek AI": "DeepSeek", "Perplexity AI": "Perplexity",
    "X (Twitter)": "Twitter", "Character.AI": "Character.ai",
}
BIG_TECH_LAB = {  # un solo grupo
    "Google", "Meta", "Microsoft", "Amazon", "Apple", "ByteDance", "Alibaba", "Baidu",
    "Tencent", "Huawei", "OpenAI", "Anthropic", "xAI", "Mistral", "DeepSeek", "Character.ai",
    "Stability AI", "Midjourney",
}
NOMBRE_PROPIO = re.compile(r"^[A-Z][\w'’\.\-]+( [A-Z][\w'’\.\-]+){1,3}$")
NO_PERSONA = re.compile(
    r"\b(Inc|Ltd|LLC|Corp|Company|Group|Bank|University|Department|Ministry|Agency|Police|"
    r"Government|Party|Technologies|Technology|Labs?|AI|Foundation|Institute|Robotics|"
    r"Dynamics|Systems|Services|Health|Office|Research|Media|Security|Safety|Data)\b")

# Nombres ambiguos: término de búsqueda más preciso para Wikidata
BUSQUEDA = {
    "Meta": "Meta Platforms", "Google": "Google LLC", "Amazon": "Amazon company",
    "Apple": "Apple Inc.", "Tesla": "Tesla, Inc.", "Cruise": "Cruise LLC", "Twitter": "Twitter, Inc.",
    "Uber": "Uber Technologies", "Mistral": "Mistral AI", "Perplexity": "Perplexity AI",
    "Chai": "Chai Research", "Runway": "Runway AI", "Inflection": "Inflection AI",
    "Anthropic": "Anthropic PBC", "xAI": "xAI company", "Character.ai": "Character.ai",
    "Midjourney": "Midjourney Inc", "LAION": "LAION e.V.", "Moltbook": "Moltbook",
}


# Correcciones manuales tras revisar la búsqueda en Wikidata (homónimos o sin país).
# Solo casos con país conocido con seguridad; el resto queda sin país.
PAIS_MANUAL = {
    "Amazon": "Estados Unidos", "Gaggle": "Estados Unidos", "ProctorU": "Estados Unidos",
    "Proctorio": "Estados Unidos", "Synthesia": "Reino Unido", "UK Home Office": "Reino Unido",
    "Raytheon": "Estados Unidos", "Serve Robotics": "Estados Unidos", "Character.ai": "Estados Unidos",
    "Midjourney": "Estados Unidos", "LAION": "Alemania", "CompVis LMU": "Alemania",
    "Replika": "Estados Unidos", "NtechLab": "Rusia", "ShotSpotter": "Estados Unidos",
    "Snapchat": "Estados Unidos", "Omnilert": "Estados Unidos", "Peter Steinberger": "Austria",
}


def wd_api(params):
    url = "https://www.wikidata.org/w/api.php?" + urllib.parse.urlencode({**params, "format": "json"})
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return json.load(r)


def buscar_qid(nombre):
    res = wd_api({"action": "wbsearchentities", "search": BUSQUEDA.get(nombre, nombre),
                  "language": "en", "limit": 1})
    return res["search"][0]["id"] if res.get("search") else None


def entidades(qids, props="claims|labels"):
    out = {}
    qids = sorted({q for q in qids if isinstance(q, str)})
    for i in range(0, len(qids), 50):
        r = wd_api({"action": "wbgetentities", "ids": "|".join(qids[i:i + 50]),
                    "props": props, "languages": "es|en"})
        out.update(r.get("entities", {}))
        time.sleep(0.5)
    return out


def valor(ent, prop):
    try:
        return ent["claims"][prop][0]["mainsnak"]["datavalue"]["value"]["id"]
    except (KeyError, IndexError, TypeError):
        return None


def etiqueta(ent):
    lab = ent.get("labels", {})
    return (lab.get("es") or lab.get("en") or {}).get("value")


def wikidata_desarrolladores(nombres):
    if CACHE.exists():
        return pd.read_csv(CACHE)
    filas = []
    for n in nombres:
        filas.append({"organizacion": n, "qid": buscar_qid(n)})
        time.sleep(0.2)
    df = pd.DataFrame(filas)
    ents = entidades(df["qid"].tolist())
    df["es_humano"] = df["qid"].map(lambda q: valor(ents.get(q, {}), "P31") == "Q5" if q else None)
    # País: P17 (país) o, si falta, P159 (sede) -> su P17
    pais = {q: valor(ents.get(q, {}), "P17") for q in df["qid"].dropna()}
    sedes = {q: valor(ents.get(q, {}), "P159") for q, p in pais.items() if p is None}
    ents_sede = entidades(list(set(filter(None, sedes.values()))))
    for q, s in sedes.items():
        pais[q] = valor(ents_sede.get(s, {}), "P17") if s else None
    ents_pais = entidades(list(set(filter(None, pais.values()))))
    df["pais_qid"] = df["qid"].map(pais)
    df["pais"] = df["pais_qid"].map(lambda q: etiqueta(ents_pais[q]) if q in ents_pais else None)
    desc = entidades(df["qid"].dropna().tolist(), props="descriptions")
    df["descripcion_wd"] = df["qid"].map(
        lambda q: desc.get(q, {}).get("descriptions", {}).get("en", {}).get("value") if q else None)
    df.to_csv(CACHE, index=False)
    return df


def main():
    inc = pd.read_csv(P / "incidentes.csv", parse_dates=["fecha"])
    ent = pd.read_csv(P / "incidente_entidad.csv")
    noti = pd.read_csv(P / "noticias.csv", parse_dates=["fecha_publicacion", "fecha_envio"])
    enl = pd.read_csv(P / "incidente_noticia.csv")
    gen = pd.read_csv(P / "genero_perjudicado.csv")

    # --- Desarrolladores ---------------------------------------------------
    dev = ent[ent["rol"] == "desarrollador"].copy()
    dev["organizacion"] = dev["entidad_nombre"].replace(MATRIZ)
    dev["generico"] = dev["organizacion"].apply(lambda o: bool(GENERICO.search(o)))
    frec = dev.groupby("organizacion")["incident_id"].nunique()
    con_wd = sorted(o for o in frec[frec >= 2].index if not GENERICO.search(o))
    wd = wikidata_desarrolladores(con_wd)
    wd["fuente_pais"] = wd["pais"].notna().map({True: "Wikidata", False: "sin dato"})
    manual = wd["organizacion"].isin(PAIS_MANUAL)
    wd.loc[manual, "pais"] = wd.loc[manual, "organizacion"].map(PAIS_MANUAL)
    wd.loc[manual, "fuente_pais"] = "corrección manual"
    wd.to_csv(P / "wikidata_desarrolladores_revisado.csv", index=False)
    dev = dev.merge(wd[["organizacion", "es_humano", "pais"]], on="organizacion", how="left")

    def clase(f):
        if f["generico"]:
            return "No identificable"
        if f["organizacion"] in BIG_TECH_LAB:
            return "Big tech o laboratorio de IA"
        if f["es_humano"] is True or (pd.isna(f["es_humano"]) and NOMBRE_PROPIO.match(f["organizacion"])
                                      and not NO_PERSONA.search(f["organizacion"])):
            return "Persona"
        return "Otra organización"

    dev["clase"] = dev.apply(clase, axis=1)
    orden = ["Big tech o laboratorio de IA", "Otra organización", "Persona", "No identificable"]
    dev["rango"] = dev["clase"].map({c: i for i, c in enumerate(orden)})
    tipo = dev.sort_values("rango").groupby("incident_id")["clase"].first().rename("tipo_desarrollador")
    ident = dev[dev["clase"] != "No identificable"]
    pais = ident.dropna(subset=["pais"]).groupby("incident_id")["pais"].agg(
        lambda s: s.iloc[0] if s.nunique() == 1 else "Varios").rename("pais_desarrollador")
    dev[["incident_id", "entidad_id", "entidad_nombre", "organizacion", "clase", "pais"]].to_csv(
        P / "desarrolladores.csv", index=False)

    # --- Variables por incidente -------------------------------------------
    nl = enl.merge(noti, on="noticia_id")
    agg = nl.groupby("incident_id").agg(
        n_medios=("dominio", "nunique"), primera_pub=("fecha_publicacion", "min"),
        primer_envio=("fecha_envio", "min"))
    agg["latencia_catalogacion_dias"] = (agg["primer_envio"] - agg["primera_pub"]).dt.days

    texto = (inc["titulo"].fillna("") + " " + inc["descripcion"].fillna("")).str.lower()
    sexual = re.compile(
        r"\b(nudes?|naked|nudity|undress\w*|nudif\w*|porn\w*|sextort\w*|sexualized|"
        r"sexual(ly)? (explicit )?(images?|imagery|videos?|content|material|photos?|deepfakes?|depictions?)|"
        r"explicit (images?|content|videos?|photos?)|intimate (images?|imagery|photos?|videos?)|"
        r"ncii|csam|child sexual abuse)\b")
    # Exige además un marcador de contenido falsificado o generado
    sintetico = re.compile(
        r"\b(deepfakes?|ai[- ](generated|created|made)|nudif\w*|undress\w*|fake|faked|synthetic|"
        r"manipulated|altered|doctored|forged|face[- ]?swap\w*|digitally)\b"
        r"|\b(ai|stable diffusion|image generators?|generative)\b.{0,40}\b(creat|generat|produc|mak)\w*")
    inc["contenido_sexual_sintetico"] = texto.apply(
        lambda t: bool(sexual.search(t)) and bool(sintetico.search(t)))

    inc["periodo"] = pd.cut(inc["anio"], [0, 2015, 2019, 2022, 2024, 2026],
                            labels=["≤2015", "2016-19", "2020-22", "2023-24", "2025-26"])

    out = (inc.merge(agg[["n_medios", "latencia_catalogacion_dias"]], on="incident_id", how="left")
           .merge(gen[["incident_id", "genero_perjudicado"]], on="incident_id", how="left")
           .merge(tipo, on="incident_id", how="left")
           .merge(pais, on="incident_id", how="left"))
    out["n_medios"] = out["n_medios"].fillna(0).astype(int)
    out["tipo_desarrollador"] = out["tipo_desarrollador"].fillna("No identificable")
    out.to_csv(P / "incidentes_enriquecidos.csv", index=False)

    print(out.shape)
    for c in ["tipo_desarrollador", "contenido_sexual_sintetico", "genero_perjudicado"]:
        print(out[c].value_counts(dropna=False).to_string(), "\n")
    print(out["pais_desarrollador"].value_counts().head(10).to_string())
    print("\nWikidata: consultados", len(wd), "| con QID", wd["qid"].notna().sum(),
          "| con país", wd["pais"].notna().sum())


if __name__ == "__main__":
    main()
