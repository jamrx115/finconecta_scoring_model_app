CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE IF NOT EXISTS model_metadata (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    model_version VARCHAR(50) NOT NULL UNIQUE,
    model_type VARCHAR(80) NOT NULL,
    target_variable VARCHAR(80) NOT NULL,
    auc_roc NUMERIC(8,4),
    base_default_rate NUMERIC(8,4),
    training_records INTEGER,
    source_document VARCHAR(200),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS model_coefficients (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    model_version VARCHAR(50) NOT NULL REFERENCES model_metadata(model_version),
    feature_name VARCHAR(80) NOT NULL,
    coefficient NUMERIC(18,9) NOT NULL,
    feature_order INTEGER NOT NULL,
    UNIQUE(model_version, feature_name)
);

CREATE TABLE IF NOT EXISTS model_scalers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    model_version VARCHAR(50) NOT NULL REFERENCES model_metadata(model_version),
    feature_name VARCHAR(80) NOT NULL,
    mean_value NUMERIC(18,6) NOT NULL,
    std_value NUMERIC(18,6) NOT NULL,
    UNIQUE(model_version, feature_name)
);

CREATE TABLE IF NOT EXISTS business_rules (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    model_version VARCHAR(50) NOT NULL REFERENCES model_metadata(model_version),
    rule_code VARCHAR(50) NOT NULL,
    rule_name VARCHAR(120) NOT NULL,
    rule_type VARCHAR(40) NOT NULL,
    expression TEXT NOT NULL,
    outcome VARCHAR(40) NOT NULL,
    priority INTEGER NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    UNIQUE(model_version, rule_code)
);

CREATE TABLE IF NOT EXISTS scoring_executions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    model_version VARCHAR(50) NOT NULL,
    edad INTEGER NOT NULL,
    ingreso NUMERIC(18,2) NOT NULL,
    gastos NUMERIC(18,2) NOT NULL,
    monto_solicitado NUMERIC(18,2) NOT NULL,
    antiguedad_laboral NUMERIC(8,2) NOT NULL,
    tiempo_formulario NUMERIC(10,2) NOT NULL,
    num_intentos INTEGER NOT NULL,
    dti NUMERIC(18,8) NOT NULL,
    rci NUMERIC(18,8) NOT NULL,
    score_digital INTEGER NOT NULL,
    logit NUMERIC(18,8),
    prob_default NUMERIC(18,8),
    score NUMERIC(18,4),
    decision VARCHAR(40) NOT NULL,
    cupo_max_cop INTEGER NOT NULL,
    tasa_ea NUMERIC(8,5),
    tasa_mensual NUMERIC(8,5),
    codigo_rechazo VARCHAR(50),
    detail JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

INSERT INTO model_metadata(model_version, model_type, target_variable, auc_roc, base_default_rate, training_records, source_document)
VALUES ('P2P-LOGIT-1.0', 'Regresión Logística', 'default', 0.8469, 0.3770, 5000, 'Motor_Scoring_P2P_Fintech.xlsx / Documentacion_Tecnica_Motor_Scoring_P2P.docx')
ON CONFLICT(model_version) DO NOTHING;

INSERT INTO model_coefficients(model_version, feature_name, coefficient, feature_order) VALUES
('P2P-LOGIT-1.0','intercept',-0.392954,0),
('P2P-LOGIT-1.0','edad',-0.082904,1),
('P2P-LOGIT-1.0','ingreso',-0.099149,2),
('P2P-LOGIT-1.0','antiguedad_laboral',-0.304790,3),
('P2P-LOGIT-1.0','dti',1.358194,4),
('P2P-LOGIT-1.0','rci',1.375929,5),
('P2P-LOGIT-1.0','score_digital',0.258230,6)
ON CONFLICT(model_version, feature_name) DO UPDATE SET coefficient=EXCLUDED.coefficient, feature_order=EXCLUDED.feature_order;

INSERT INTO model_scalers(model_version, feature_name, mean_value, std_value) VALUES
('P2P-LOGIT-1.0','edad',41.17,13.53),
('P2P-LOGIT-1.0','ingreso',1986521.59,789716.13),
('P2P-LOGIT-1.0','antiguedad_laboral',10.09,5.97),
('P2P-LOGIT-1.0','dti',0.769854,0.600045),
('P2P-LOGIT-1.0','rci',0.716898,0.950000),
('P2P-LOGIT-1.0','score_digital',0.2980,0.6290)
ON CONFLICT(model_version, feature_name) DO UPDATE SET mean_value=EXCLUDED.mean_value, std_value=EXCLUDED.std_value;

INSERT INTO business_rules(model_version, rule_code, rule_name, rule_type, expression, outcome, priority) VALUES
('P2P-LOGIT-1.0','RC-DTI','DTI superior al 60%','HARD_RULE','dti > 0.60','RECHAZAR',10),
('P2P-LOGIT-1.0','RC-DIGITAL','Score digital riesgoso','HARD_RULE','score_digital > 0','RECHAZAR',20),
('P2P-LOGIT-1.0','RC-SCORE-LOW','Score menor a 400','POST_MODEL_RULE','score < 400','RECHAZAR',30),
('P2P-LOGIT-1.0','RV-SCORE-MID','Score entre 400 y 599.99','POST_MODEL_RULE','400 <= score < 600','REVISAR',40),
('P2P-LOGIT-1.0','AP-SCORE-HIGH','Score mayor o igual a 600','POST_MODEL_RULE','score >= 600','APROBAR',50)
ON CONFLICT(model_version, rule_code) DO UPDATE SET expression=EXCLUDED.expression, outcome=EXCLUDED.outcome, priority=EXCLUDED.priority;
