/* ============================================================
   ESQUEMA E INGESTA — LENDINGCLUB (POSTGRESQL)
   ============================================================ */

DROP TABLE IF EXISTS prestamos;

CREATE TABLE prestamos (
    loan_amnt       INTEGER NOT NULL,
    funded_amnt     INTEGER NOT NULL,
    term            SMALLINT NOT NULL,
    int_rate        NUMERIC(5, 2) NOT NULL,
    grade           CHAR(1) NOT NULL,
    sub_grade       CHAR(2) NOT NULL,
    loan_status     VARCHAR(60) NOT NULL,
    annual_inc      NUMERIC(12, 2) NOT NULL,
    emp_length      SMALLINT NOT NULL,
    home_ownership  VARCHAR(20) NOT NULL,
    dti             NUMERIC(6, 2) NOT NULL,
    purpose         VARCHAR(40) NOT NULL,
    addr_state      CHAR(2) NOT NULL,
    delinq_2yrs     SMALLINT NOT NULL,
    issue_d         DATE NOT NULL,
    default_flag    SMALLINT NOT NULL CHECK (default_flag IN (0, 1))
);

-- Índices para acelerar las consultas de análisis por grade, fecha y propósito
CREATE INDEX idx_prestamos_grade ON prestamos (grade);
CREATE INDEX idx_prestamos_issue_d ON prestamos (issue_d);
CREATE INDEX idx_prestamos_grade_purpose ON prestamos (grade, purpose);

-- Para cargar los datos, ejecuta desde psql ubicado en la raíz del repositorio:
-- \copy prestamos FROM 'data/lending_club_limpio.csv' WITH (FORMAT csv, HEADER true);