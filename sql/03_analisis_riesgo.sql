/* ════════════════════════════════════════════════════════════
   ANÁLISIS DE RIESGO DE MORA — LENDINGCLUB (P2P LENDING)
   ════════════════════════════════════════════════════════════
   Autor:            Oscar Araya Diaz
   Dataset:          LendingClub — 1,268,929 préstamos terminados
   Pregunta central: ¿Qué características predicen que un
                     préstamo caiga en mora (default)?
   Tasa base de default: 19.5%
   ════════════════════════════════════════════════════════════ */

/* ============================================================
   ANÁLISIS 1: CONCENTRACIÓN DE RIESGO POR GRADE
   ------------------------------------------------------------
   Pregunta:  ¿El sistema de 'grades' de LendingClub predice efectivamente la mora?
   Hipótesis: La tasa de default debería crecer de A hacia G.
   Hallazgo:  Confirmado. La proporción crece monótonamente, pero el grado C
              genera más morosos absolutos que el grado G.
   Insight:   El 'grade' es un predictor válido para anticipar la mora.
   ============================================================ */

SELECT
    grade,
    COUNT(*) AS cantidad,
    SUM(default_flag) AS morosos_absolutos,
    ROUND(AVG(default_flag) * 100, 1) AS tasa_default_pct
FROM prestamos
GROUP BY grade
ORDER BY grade;


/* ============================================================
   ANÁLISIS 2: CONCENTRACIÓN DE LA MORA POR GRADE (PARETO)
   ------------------------------------------------------------
   Pregunta:  ¿Qué 'grades' concentran el grueso de la mora total?
   Hipótesis: Los grades intermedios (C, D), por volumen, deberían acumular la
              mayor parte de los morosos. El grade G se descarta por bajo volumen.
   Hallazgo:  Los 3 mayores 'grades' (C, D, B) acumulan el 73.8% del total de
              morosos. En cambio, el grado G, aunque es el más riesgoso en
              proporción, representa el menor aporte absoluto.
   Insight:   El monitoreo debe priorizar volumen * tasa y no solo la tasa.
              Vigilar C/D/B cubre 3 de cada 4 préstamos morosos (73.8%).
   ============================================================ */

SELECT
    grade,
    SUM(default_flag) AS morosos,
    ROUND(
        100.0 * SUM(default_flag) / SUM(SUM(default_flag)) OVER (),
        1
    ) AS pct_del_total,
    ROUND(
        100.0 * SUM(SUM(default_flag)) OVER (
            ORDER BY SUM(default_flag) DESC
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) / SUM(SUM(default_flag)) OVER (),
        1
    ) AS pct_acumulado
FROM prestamos
GROUP BY grade
ORDER BY morosos DESC;


/* ============================================================
   ANÁLISIS 3: COHORTES POR AÑO DE EMISIÓN
   ------------------------------------------------------------
   Pregunta:  ¿La calidad de la cartera de LendingClub mejoró o empeoró con el
              paso del tiempo?
   Hipótesis: Se espera una ligera tendencia en U, dado que muchos préstamos a
              60 meses (5 años) tardan más en registrar un desenlace definitivo.
   Hallazgo:  La mora baja tras la crisis financiera de 2008 y vuelve a subir
              de forma sostenida junto con el volumen de préstamos, alcanzando
              un pico en 2016 (23.7%). Esto sugiere un relajamiento en los
              criterios de originación durante la expansión.
              El año 2018 se considera incompleto (censura por la derecha), ya
              que los préstamos a 60 meses aún no habían madurado al cierre del
              dataset.
   Insight:   Escalar el volumen de préstamos tensiona la calidad crediticia.
   ============================================================ */

SELECT
    EXTRACT(YEAR FROM issue_d)::INT AS issue_d_anio,
    COUNT(*) AS cantidad,
    ROUND(AVG(default_flag) * 100, 1) AS tasa_default_pct
FROM prestamos
GROUP BY EXTRACT(YEAR FROM issue_d)
ORDER BY issue_d_anio;


/* ============================================================
   ANÁLISIS 4: VARIACIÓN AÑO A AÑO DE LA TASA DE MORA (DELTA)
   ------------------------------------------------------------
   Pregunta:  ¿En qué años empeoró o mejoró la calidad crediticia (delta)?
   Hipótesis: Deltas positivos en 2014–2016 (años de expansión y relajo).
   Hallazgo:  Años estables entre 2010 y 2013 (baja variación). Punto de quiebre
              en 2014 (+2.9 pp) y pico de deterioro en 2016 (+3.8 pp).
              La caída de -8.2 pp en 2018 no representa una mejora real; confirma
              cuantitativamente el sesgo de cohorte incompleta.
   Insight:   Los deltas localizan el punto de quiebre (2014) y delatan datos
              poco fiables (2018).
   ============================================================ */

WITH tasa_anual AS (
    SELECT
        EXTRACT(YEAR FROM issue_d)::INT AS issue_d_anio,
        COUNT(*) AS cantidad,
        ROUND(AVG(default_flag) * 100, 1) AS tasa_default_pct
    FROM prestamos
    GROUP BY EXTRACT(YEAR FROM issue_d)
)
SELECT
    issue_d_anio,
    cantidad,
    tasa_default_pct,
    LAG(tasa_default_pct) OVER (ORDER BY issue_d_anio) AS tasa_anio_anterior,
    ROUND(
        tasa_default_pct - LAG(tasa_default_pct) OVER (ORDER BY issue_d_anio),
        1
    ) AS variacion_pp -- Variación en puntos porcentuales, no porcentaje relativo
FROM tasa_anual
ORDER BY issue_d_anio;


/* ============================================================
   ANÁLISIS 5: RIESGO DE COLA — GRADE x PURPOSE
   ------------------------------------------------------------
   Pregunta:  ¿Qué combinaciones de 'grade' y 'purpose' elevan de forma más
              agresiva la mora por sobre el 19.7% base?
   Hipótesis: Grades bajos (E, F, G) combinados con propósitos riesgosos
              deberían liderar la tasa de mora.
   Hallazgo:  El 'grade' domina sobre el 'purpose'. G y F encabezan el riesgo en
              casi cualquier propósito (máximo: G + debt_consolidation: 50.6%).
   Insight:   Las combinaciones más dañinas con volumen significativo (>= 500
              préstamos) son F + debt_consolidation (46.9%) y E +
              debt_consolidation (39.4%), candidatas a encarecimiento o veto.
   ============================================================ */

SELECT
    grade,
    purpose,
    COUNT(*) AS cantidad,
    ROUND(AVG(default_flag) * 100, 1) AS tasa_default_pct
FROM prestamos
GROUP BY grade, purpose
HAVING COUNT(*) >= 500 -- Excluimos grupos con masa estadística insuficiente
ORDER BY tasa_default_pct DESC
LIMIT 15;