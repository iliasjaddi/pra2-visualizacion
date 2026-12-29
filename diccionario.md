# Diccionario de datos de la visualización

El hecho que se estudia es el incidente notificado, un suceso en el que, según la prensa, un sistema de IA causó o pudo causar un daño. Cada incidente es una fila y un punto de la página. Las dimensiones sirven para agrupar los incidentes, y las métricas se calculan a partir de ellos con las fórmulas de la tercera tabla.

Fuente: AI Incident Database, copia del 26/10/2026, con 1.775 incidentes una vez excluidos dos duplicados.

## Dimensiones

| Variable | Tipo | Valores | Origen | Qué mide en realidad |
|---|---|---|---|---|
| anio | Fecha | 1983 a 2026 | AIID | Año en que ocurrió el incidente. 2026 llega al 22 de octubre |
| periodo | Ordinal | ≤2015, 2016-19, 2020-22, 2023-24, 2025-26 | Derivada de anio | Tramos de distinta duración, por lo que sus recuentos se comparan por año |
| mit_intencion | Nominal | Intencional, no intencional, otra, sin clasificar | MIT | Si el daño se buscaba, según quien clasificó el caso |
| mit_subdominio | Nominal jerárquica | 24 en la taxonomía, 22 en los datos, y «Sin clasificar» | MIT | Tipo de daño. La página muestra siete y agrupa el resto en «Otros tipos» |
| tipo_desarrollador | Nominal | Big tech o laboratorio de IA, otra organización, persona, no identificable | Derivada de la AIID y Wikidata | Quién figura en el catálogo como desarrollador |
| genero_perjudicado | Nominal | Mujeres o niñas, hombres o niños, ambos, colectivo sin género, sin personas | Derivada por reglas | Género que se deduce del texto. Puede no coincidir con el de la persona y solo se interpreta en conjunto |

## Variables lógicas

| Variable | Regla | Qué mide en realidad |
|---|---|---|
| no_consta | Verdadera si todos los desarrolladores del incidente son categorías genéricas («Deepfake technology developers», «Unknown») o no hay ninguno. Se corrigen 14 nombres de empresas o herramientas que la regla marcaba como genéricos y que afectan a 19 incidentes | Que el desarrollador no figura en el catálogo. No significa que nadie lo conozca |
| genero_incierto | Verdadera si el género se asignó con una regla que acertó en menos del 80 % de los casos revisados | Fiabilidad de la asignación, no del incidente |
| contenido_sexual_sintetico | El título o la descripción mencionan contenido sexual y también falsificación o generación con IA | Que el texto describe ese contenido |

## Métricas

El hecho es siempre el recuento de incidentes distintos. Ningún porcentaje se obtiene haciendo la media de otros porcentajes.

| Métrica | Fórmula | Base | Escena | Valor |
|---|---|---|---|---|
| Incidentes | Recuento de incident_id distintos | Todos | 1 | 1.775 |
| Crecimiento entre años | Incidentes de 2025 / incidentes de 2022 | Todos | 2 | 463 / 109 = 4,2 |
| Incidentes por año | Incidentes del periodo / años del periodo (3 en 2020-22 y 1,81 en 2025-26) | Todos en la escena 2, clasificados en la 5 | 2 y 5 | Intencionales: 27 y 176 |
| % sin desarrollador conocido | Incidentes con no_consta / incidentes del grupo | Incidentes del grupo | 3 y 4 | Fraude y manipulación: 336 / 412 = 82 % |
| Crecimiento por tipo de daño | Incidentes por año en 2025-26 / incidentes por año en 2020-22 | Clasificados | 5 | Fraude y manipulación: 127,2 / 8,7 = 14,7 |
| % sin desarrollador por periodo | Incidentes con no_consta / incidentes del periodo | Clasificados | 6 | 48 / 274 = 17,5 % y 297 / 509 = 58,3 % |
| Efecto de identificar menos al desarrollador | % de cada tipo en 2025-26 con el peso que tenía en 2020-22, menos el % de 2020-22 | Clasificados | 6 | 27,4 − 17,5 = 9,9 puntos |
| Efecto del cambio en los tipos de daño | % de 2025-26 menos el valor intermedio anterior | Clasificados | 6 | 58,3 − 27,4 = 30,9 puntos |
| % de víctimas mujeres en contenido sexual falso | Casos de mujeres o niñas / casos de mujeres o niñas más casos de hombres o niños | Desde 2023, con un solo género identificado | 7 | 49 / 53 = 92 % |

El reparto entre los dos efectos depende del periodo que se tome como referencia. Aquí se toma 2020-22, y el 2 % de los casos de ese periodo queda fuera del cálculo porque su tipo de daño no aparece en 2025-26.

## Límites

- 280 incidentes no tienen tipo de daño asignado, la mayoría de 2026. Se muestran como «Sin clasificar» y quedan fuera de las métricas que dependen del tipo.
- El catálogo recoge lo que publica la prensa, y el 95 % de las noticias está en inglés.
- La variable de género se obtiene mediante reglas y tiene errores, que se cuantifican a continuación.

## Validación de genero_perjudicado

Se revisaron a mano y a ciegas 100 incidentes, elegidos al azar por género y por regla entre los que no se habían usado para ajustar las reglas. Siete resultaron dudosos y no se cuentan en el acierto. El acierto por género se pondera por el tamaño de cada grupo.

| Asignación | Regla | Aciertos | Acierto | Intervalo de confianza del 95 % |
|---|---|---|---|---|
| Mujeres o niñas | Entidades perjudicadas | 10 de 10 | 100 % | 72-100 % |
| Mujeres o niñas | Pronombres | 16 de 19 | 84 % | 62-94 % |
| Mujeres o niñas | Sustantivos del texto | 3 de 8 | 38 % | 14-69 % |
| Hombres o niños | Entidades perjudicadas | 8 de 9 | 89 % | 56-98 % |
| Hombres o niños | Pronombres | 13 de 19 | 68 % | 46-85 % |
| Hombres o niños | Sustantivos del texto | 6 de 9 | 67 % | 35-88 % |
| Colectivo sin género | Sin señal de género | 15 de 19 | 79 % | 57-91 % |

El acierto ponderado es del 86 % en mujeres o niñas y del 71 % en hombres o niños. Los casos asignados por reglas con menos de un 80 % de acierto se marcan con genero_incierto. Son 210 de los 465 incidentes asignados a mujeres o a hombres. El criterio se fijó antes de conocer los resultados y la muestra no se utilizó para modificar las reglas.

Sin los casos inciertos quedan 41 casos de contenido sexual falso desde 2023, todos con víctimas mujeres o niñas. En los demás daños, el porcentaje sin desarrollador conocido pasa del 59 % al 57 % en mujeres o niñas y del 55 % al 50 % en hombres o niños, con solo 22 casos en este último grupo.
