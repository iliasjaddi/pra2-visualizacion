"""Regenera los datos de la página a partir de la copia original de la AIID.

Uso: python generar.py
"""
import shutil
import subprocess
import sys
from pathlib import Path

R = Path(__file__).resolve().parent
if not (R / "datos/raw/snapshot_20261026/mongodump_full_snapshot/incidents.csv").exists():
    raise SystemExit("Faltan los datos originales. El README explica cómo descargarlos.")
(R / "datos/procesados").mkdir(parents=True, exist_ok=True)
shutil.copyfile(R / "datos/wikidata_desarrolladores.csv", R / "datos/procesados/wikidata_desarrolladores.csv")
for s in ("01_preparacion", "02_genero", "03_variables", "04_datos_web", "06_comprobar_cifras"):
    print("==", s, flush=True)
    subprocess.run([sys.executable, R / f"src/{s}.py"], check=True, cwd=R)
