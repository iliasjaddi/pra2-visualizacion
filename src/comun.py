"""Carga de incidentes con la corrección de tipo_desarrollador."""
from pathlib import Path
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
BASE = RAIZ if (RAIZ / "src/02_genero.py").exists() else RAIZ.parent / "PRA1"
P = BASE / "datos/procesados"
# Empresas o herramientas con nombre que la regla general marca como genéricas
REALES = {"Starship Technologies", "Spear Street Technology", "Evolv Technology", "Dahua Technology",
          "Sangfor Technologies", "SN Technologies", "Pieces Technologies", "Motive Technologies",
          "L3Harris Technologies", "Jiushi Intelligent Technology",
          "Developers of Clothoff", "ARTEX developers", "Xanthorox AI creators", "Noodlophile Stealer developers"}


# Reglas con menos de un 80 % de acierto en la revisión manual (datos/validacion_genero.csv)
INCIERTAS = {("Hombres o niños", "2_pronombres_persona"), ("Hombres o niños", "3_sustantivos_texto"),
             ("Mujeres o niñas", "3_sustantivos_texto")}


def cargar():
    d = pd.read_csv(P / "incidentes_enriquecidos.csv")
    e = pd.read_csv(P / "incidente_entidad.csv")
    reales = set(e[(e.rol == "desarrollador") & e.entidad_nombre.isin(REALES)].incident_id)
    d["no_consta_pra1"] = d.tipo_desarrollador.eq("No identificable")
    d["no_consta"] = d.no_consta_pra1 & ~d.incident_id.isin(reales)
    regla = pd.read_csv(P / "genero_perjudicado.csv").set_index("incident_id").regla_genero
    d["genero_incierto"] = [(g, regla[i]) in INCIERTAS for g, i in zip(d.genero_perjudicado, d.incident_id)]
    assert len(d) == d.incident_id.nunique() == 1775
    return d, e
