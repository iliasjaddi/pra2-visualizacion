# Cuando la IA causa un daño, ¿se sabe quién la desarrolló?

Visualización interactiva de 1.775 casos de daños relacionados con la inteligencia artificial, recogidos en la AI Incident Database. Analiza en cuáles se conoce al desarrollador del sistema, por tipo de daño, periodo y género de las víctimas.

Práctica final de Visualización de datos, Máster Universitario de Ciencia de Datos (UOC).

Página: https://iliasjaddi.github.io/pra2-visualizacion/

## Ver la página en local

Abre `docs/index.html` en el navegador. No necesita servidor ni conexión, salvo para cargar las tipografías. Con un servidor local:

```
python -m http.server --directory docs
```

## Regenerar los datos

1. Descarga la copia `backup-20261026101519` de https://incidentdatabase.ai/research/snapshots/ y extrae la carpeta `mongodump_full_snapshot` en `datos/raw/snapshot_20261026/`.
2. Guarda la exportación de Excel del mismo día como `datos/raw/AIID_Excel_Export-20261026.xlsx`.
3. Ejecuta:

```
pip install -r requirements.txt
python generar.py
```

`generar.py` comprueba al final que las cifras de la página coinciden con los datos. `src/05_sensibilidad.py` y `src/07_validacion_genero.py` se ejecutan aparte y evalúan la variable de género.

## Contenido

| Ruta | Qué es |
|---|---|
| `docs/` | La página, los datos que usa y la biblioteca D3 7.9.0 |
| `src/` | Preparación de los datos, reglas de género, variables derivadas y comprobaciones |
| `diccionario.md` | Variables, métricas y fórmulas |
| `datos/validacion_genero.csv` | Resultado de la revisión manual de 100 casos |
| `datos/wikidata_desarrolladores.csv` | Tipo de entidad y país de los desarrolladores, según Wikidata |

Las tablas intermedias no se incluyen porque contienen nombres de personas perjudicadas. `docs/datos.js` solo tiene el número de cada caso y sus categorías.

## Fuentes y licencias

- Código: licencia MIT (`LICENSE`).
- Datos derivados (`docs/datos.js`): CC BY-SA 4.0, como la base original. McGregor, S. (2021). Preventing repeated real world AI failures by cataloging incidents: The AI Incident Database. https://incidentdatabase.ai/
- Tipos de daño y definiciones: Slattery, P. et al. (2024). MIT AI Risk Repository. https://arxiv.org/abs/2408.12622
- Wikidata: CC0. D3: licencia ISC.
- Los titulares citados pertenecen a sus medios y enlazan a la noticia original.

Ilias Jaddi Douieb
