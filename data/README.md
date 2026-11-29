# Datos

El dataset de LendingClub **no está incluido** en este repositorio por su tamaño (varios cientos de MB, por encima del límite de GitHub).

## Cómo obtener el dataset

1. Descargar el dataset **"Lending Club Loan Data"** desde [Kaggle](https://www.kaggle.com/datasets/wordsforthewise/lending-club).
2. Usar el archivo de préstamos aceptados (`accepted_*.csv` o `loan.csv`).
3. Colocarlo en esta carpeta (`data/`).
4. Ejecutar el notebook `notebooks/01_limpieza_datos.ipynb` para generar el CSV limpio (`data/lending_club_limpio.csv`).

## Sobre el dataset

- **Crudo:** ~2.26 millones de filas, 145 columnas (2007–2018).
- **Limpio (este proyecto):** 1,268,929 préstamos terminados, 15 columnas + variable objetivo `default_flag`.

El proceso de limpieza completo, con sus validaciones y justificación, está documentado en `notebooks/01_limpieza_datos.ipynb`.