from sqlalchemy import Boolean, Column, DateTime, Integer, Numeric, String, Text, text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from .db import Base

class ModelMetadata(Base):
    __tablename__ = "model_metadata"
    id = Column(UUID(as_uuid=True), primary_key=True)
    model_version = Column(String(50), unique=True, nullable=False)
    model_type = Column(String(80), nullable=False)
    target_variable = Column(String(80), nullable=False)
    auc_roc = Column(Numeric(8,4))
    base_default_rate = Column(Numeric(8,4))
    training_records = Column(Integer)
    source_document = Column(String(200))
    is_active = Column(Boolean, nullable=False, server_default=text("true"))
    created_at = Column(DateTime(timezone=True), server_default=text("now()"))

class ModelCoefficient(Base):
    __tablename__ = "model_coefficients"
    id = Column(UUID(as_uuid=True), primary_key=True)
    model_version = Column(String(50), nullable=False)
    feature_name = Column(String(80), nullable=False)
    coefficient = Column(Numeric(18,9), nullable=False)
    feature_order = Column(Integer, nullable=False)

class ModelScaler(Base):
    __tablename__ = "model_scalers"
    id = Column(UUID(as_uuid=True), primary_key=True)
    model_version = Column(String(50), nullable=False)
    feature_name = Column(String(80), nullable=False)
    mean_value = Column(Numeric(18,6), nullable=False)
    std_value = Column(Numeric(18,6), nullable=False)

class BusinessRule(Base):
    __tablename__ = "business_rules"
    id = Column(UUID(as_uuid=True), primary_key=True)
    model_version = Column(String(50), nullable=False)
    rule_code = Column(String(50), nullable=False)
    rule_name = Column(String(120), nullable=False)
    rule_type = Column(String(40), nullable=False)
    expression = Column(Text, nullable=False)
    outcome = Column(String(40), nullable=False)
    priority = Column(Integer, nullable=False)
    is_active = Column(Boolean, nullable=False, server_default=text("true"))

class ScoringExecution(Base):
    __tablename__ = "scoring_executions"
    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    model_version = Column(String(50), nullable=False)
    edad = Column(Integer, nullable=False)
    ingreso = Column(Numeric(18,2), nullable=False)
    gastos = Column(Numeric(18,2), nullable=False)
    monto_solicitado = Column(Numeric(18,2), nullable=False)
    antiguedad_laboral = Column(Numeric(8,2), nullable=False)
    tiempo_formulario = Column(Numeric(10,2), nullable=False)
    num_intentos = Column(Integer, nullable=False)
    dti = Column(Numeric(18,8), nullable=False)
    rci = Column(Numeric(18,8), nullable=False)
    score_digital = Column(Integer, nullable=False)
    logit = Column(Numeric(18,8))
    prob_default = Column(Numeric(18,8))
    score = Column(Numeric(18,4))
    decision = Column(String(40), nullable=False)
    cupo_max_cop = Column(Integer, nullable=False)
    tasa_ea = Column(Numeric(8,5))
    tasa_mensual = Column(Numeric(8,5))
    codigo_rechazo = Column(String(50))
    detail = Column(JSONB, nullable=False, server_default=text("'{}'::jsonb"))
    created_at = Column(DateTime(timezone=True), server_default=text("now()"))
