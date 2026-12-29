# Desarrolladores de IA en los incidentes documentados

La visualización analiza 1.775 incidentes de la [AI Incident Database](https://incidentdatabase.ai/) (copia del 26 de octubre de 2026). Compara si el catálogo identifica al desarrollador del sistema según el tipo de daño, el periodo y el género asignado a las víctimas.

La ausencia del dato se refiere al catálogo. Los recuentos describen los incidentes documentados, no la incidencia total de daños relacionados con la IA. La variable de género se obtiene mediante reglas aplicadas al texto; se analiza por incidente, no por víctima.

Práctica final de Visualización de datos, Máster Universitario de Ciencia de Datos (UOC).

[Abrir la visualización](https://iliasjaddi.github.io/pra2-visualizacion/)

## Ver la página en local

Abre `docs/index.html` en el navegador. Sin conexión se usan las tipografías del sistema. Si prefieres usar un servidor local, ejecuta este comando desde la raíz del repositorio y abre `http://localhost:8000`:

```sh
python -m http.server --directory docs
```

## Regenerar los datos

1. Descarga `backup-20261026101519` desde la [página de copias de la AIID](https://incidentdatabase.ai/research/snapshots/) y extrae la carpeta `mongodump_full_snapshot` en `datos/raw/snapshot_20261026/`.
2. Guarda la exportación de Excel del mismo día como `datos/raw/AIID_Excel_Export-20261026.xlsx`.
3. Desde la raíz del repositorio, ejecuta:

```sh
pip install -r requirements.txt
python generar.py
```

`generar.py` reconstruye los datos de la visualización y contrasta las cifras del texto con los datos procesados. Después puedes ejecutar `python src/05_sensibilidad.py` para el análisis de sensibilidad y `python src/07_validacion_genero.py` para reproducir los cálculos de la revisión manual.

## Contenido

- `docs/`: página, datos derivados y biblioteca D3 7.9.0.
- `src/`: preparación de datos, cálculo de variables y validaciones.
- [`diccionario.md`](diccionario.md): definición de variables, fórmulas, limitaciones y resultados de la validación.
- [`uso_ia.md`](uso_ia.md): declaración de uso de inteligencia artificial generativa.
- `datos/validacion_genero.csv`: etiquetas y pesos de la revisión manual de 100 incidentes.
- `datos/wikidata_desarrolladores.csv`: tipo de entidad y país del desarrollador, cuando consta en Wikidata.

No se incluyen los datos originales ni las tablas intermedias, que contienen textos de prensa y pueden contener nombres de víctimas. `docs/datos.js` incluye el identificador, variables codificadas y el recuento de noticias de cada incidente, además de los valores agregados de los gráficos.

## Fuentes y licencias

- Código: licencia MIT (`LICENSE`).
- Datos derivados (`docs/datos.js`): CC BY-SA 4.0, como la base original. McGregor, S. (2021). Preventing repeated real world AI failures by cataloging incidents: The AI Incident Database. https://incidentdatabase.ai/
- Tipos de daño y definiciones: Slattery, P. et al. (2024). MIT AI Risk Repository. https://arxiv.org/abs/2408.12622
- Wikidata: CC0. D3: licencia ISC.
- Los titulares citados pertenecen a sus medios y enlazan a la noticia original.

Ilias Jaddi Douieb
