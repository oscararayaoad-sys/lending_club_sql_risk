# Análisis de Riesgo de Mora — LendingClub (P2P Lending)

Análisis de riesgo crediticio sobre **1.27 millones de préstamos** de LendingClub, una plataforma de préstamos *peer-to-peer* (P2P). El proyecto identifica **qué características predicen que un préstamo caiga en mora (default)**, usando PostgreSQL para el análisis y Python para la preparación y visualización de datos.

Está orientado al rubro **fintech de crédito y lending P2P**, donde la evaluación y el monitoreo del riesgo de impago son el corazón del negocio.

---

## Pregunta central

> ¿Qué características predicen que un préstamo caiga en mora?

**Tasa base de default del portafolio: 19.5%** — aproximadamente 1 de cada 5 préstamos terminados cayó en mora (sobre **1,268,929 préstamos terminados** tras limpieza y filtrado de outliers). Cada análisis busca identificar **dónde se desvía** ese número base.

---

## Stack técnico

| Herramienta | Uso |
|---|---|
| **Python** (pandas, NumPy) | Limpieza, validación y preparación de datos (2.26M → 1.27M filas) |
| **PostgreSQL** | Modelado de tabla, ingesta y análisis SQL avanzado (window functions, CTEs) |
| **Matplotlib / Seaborn** | Generación reproducible de visualizaciones |

---

## Estructura del repositorio

```text
lending_club_sql_risk/
├── .gitattributes
├── .gitignore
├── README.md
├── requirements.txt
├── notebooks/
│   └── 01_limpieza_datos.ipynb    # Limpieza, validaciones y exportación del CSV
├── sql/
│   ├── 02_schema_y_carga.sql      # DDL de la tabla 'prestamos' e índices
│   └── 03_analisis_riesgo.sql     # 5 queries documentadas de riesgo crediticio
├── src/
│   └── 04_visualizaciones.py      # Script reproducible para generar los gráficos
├── data/
│   └── README.md                  # Instrucciones para obtener el dataset crudo
└── img/
    ├── 01_pareto_grade.png
    ├── 02_cohortes_anual.png
    └── 03_tail_risk.png
```

---

## Preparación de datos

El dataset crudo (2.26M filas) se redujo a **1,268,929 préstamos terminados** mediante:

- **Selección de 15 columnas** relevantes para riesgo crediticio cargadas directamente con `usecols`.
- **Tratamiento de nulos con criterio de dominio:** los nulos en `delinq_2yrs` (morosidades históricas) se imputaron con `0` tras confirmar que correspondían a préstamos bajo una política de crédito antigua; los nulos en `emp_length` (`14.38%` de *Charged Off* vs. `11.71%` en no nulos) se filtraron en esta versión para mantener el esquema entero (`SMALLINT NOT NULL`) en PostgreSQL, dejando documentada la alternativa de imputar `-1` para futuros modelos.
- **Corrección de tipos:** `term` y `emp_length` (texto → entero), `issue_d` (texto → fecha).
- **Construcción de la variable objetivo `default_flag`:** binaria (`1` = *Charged Off*, `0` = *Fully Paid*), excluyendo préstamos en curso (*Current*) y estados no definitivos porque contaminarían el análisis.
- **Tratamiento de outliers:** se eliminaron errores evidentes de captura (`dti < 0`, `dti > 100`, `annual_inc < 1,000`) y se aplicó un techo de análisis de `annual_inc <= 1,000,000` (285 casos) para enfocar el estudio en el segmento minorista estándar de LendingClub.

---

## Análisis y hallazgos

### 1. Concentración de riesgo por grade

El sistema de calificación (`grade`, de A a G) de LendingClub **predice efectivamente la mora**: la tasa de default crece de forma monótona de A hacia G. El modelo de scoring discrimina riesgo correctamente.

### 2. Concentración de la mora (Pareto)

![Pareto de concentración de mora por grade](img/01_pareto_grade.png)

**Hallazgo clave — la paradoja del riesgo individual vs. agregado:** los grades de mayor riesgo relativo no son los que aportan más morosos absolutos por su menor volumen; en cambio, los grades intermedios con mayor volumen concentran la mayor parte de la mora total.

**Insight de negocio:** el monitoreo de riesgo debe priorizar **volumen × tasa**, no solo la tasa.

### 3. Evolución temporal por cohorte anual

![Evolución de la tasa de mora por cohorte anual](img/02_cohortes_anual.png)

La calidad de la cartera **se deterioró a medida que crecía el volumen**. Tras estabilizarse post-crisis, la mora se quiebra al alza en **2014** y alcanza su pico en **2016**. El patrón sugiere un relajamiento de los criterios de crédito durante la fase de crecimiento acelerado.

> **Nota metodológica:** los extremos de la serie están marcados como datos no confiables: **2007** cuenta con una muestra inicial reducida y **2018** sufre un **artefacto de cohorte incompleta** (los préstamos a 60 meses emitidos ese año aún no terminaban al momento de capturar los datos, reduciendo artificialmente su tasa de default).

### 4. Variación año a año (delta)

Aplicando `LAG()` sobre la tasa anual, los deltas localizan con precisión el **punto de quiebre en 2014** y el deterioro máximo en **2016**, mientras que la caída abrupta en **2018** confirma cuantitativamente el sesgo de cohorte incompleta.

### 5. Tail Risk — combinaciones Grade × Purpose

![Heatmap de tail risk](img/03_tail_risk.png)

Al cruzar `grade` con `purpose` (propósito del préstamo), el **`grade` domina sobre el `purpose`**: los grades bajos son riesgosos con casi cualquier propósito, destacando `debt_consolidation` tanto en riesgo como en volumen.

**Insight de negocio:** los bolsones de riesgo extremo *con volumen significativo* (`n >= 500`) son candidatos prioritarios a encarecimiento o veto.

---

## Técnicas SQL aplicadas

- **Window functions:** `SUM() OVER ()` para Pareto (porcentaje del total y acumulado), `LAG()` para variación año a año.
- **CTEs** (`WITH`): para análisis de agregados sobre agregados (cohortes con delta).
- **Agregación condicional:** `AVG(default_flag)` como tasa de mora, `SUM(default_flag)` como conteo absoluto.
- **Filtrado de grupos:** `HAVING COUNT(*) >= 500` para excluir combinaciones con masa estadística insuficiente.

---

## Cómo reproducir

1. **Instalar dependencias:**
   ```bash
   pip install -r requirements.txt
   ```
2. **Obtener los datos:** descargar el dataset de LendingClub siguiendo `data/README.md` y colocarlo en `data/`.
3. **Limpiar y exportar datos:** ejecutar `notebooks/01_limpieza_datos.ipynb` para generar `data/lending_club_limpio.csv`.
4. **Cargar y analizar en PostgreSQL** (desde la raíz del repositorio):
   ```bash
   psql -U <tu_usuario> -d <tu_bd> -f sql/02_schema_y_carga.sql
   psql -U <tu_usuario> -d <tu_bd> -c "\copy prestamos FROM 'data/lending_club_limpio.csv' WITH (FORMAT csv, HEADER true);"
   psql -U <tu_usuario> -d <tu_bd> -f sql/03_analisis_riesgo.sql
   ```
5. **Regenerar visualizaciones:**
   ```bash
   python src/04_visualizaciones.py
   ```

---

## Próximos pasos

- **Modelo predictivo de default:** entrenar un modelo de clasificación (regresión logística como baseline, luego árboles/XGBoost) para estimar probabilidad de mora individual.
- **Análisis de severidad de pérdida:** incorporar el monto recuperado para estimar *Loss Given Default* (LGD).
- **Dashboard interactivo:** llevar estos hallazgos a Power BI para monitoreo continuo del riesgo de cartera.

---

*Proyecto de portafolio orientado al análisis de riesgo crediticio en fintech de lending P2P.*