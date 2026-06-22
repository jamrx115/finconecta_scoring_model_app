from math import exp
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from .models import ModelCoefficient, ModelScaler

class ScoringRequest(BaseModel):
    edad: int = Field(ge=18, le=65, description="Edad del solicitante")
    ingreso: float = Field(ge=500000, le=10000000, description="Ingreso mensual COP")
    gastos: float = Field(ge=300000, le=8000000, description="Gastos mensuales COP")
    monto_solicitado: float = Field(ge=100000, le=8000000, description="Monto solicitado COP")
    antiguedad_laboral: float = Field(ge=0, le=20, description="Años de antigüedad laboral")
    tiempo_formulario: float = Field(ge=60, le=1200, description="Tiempo de diligenciamiento en segundos")
    num_intentos: int = Field(ge=1, le=4, description="Número de intentos")

class ScoringResponse(BaseModel):
    model_version: str
    prob_default: float | None
    score: float | None
    decision: str
    cupo_max_cop: int
    tasa_ea: float | None
    tasa_mensual: float | None
    codigo_rechazo: str | None
    dti: float
    rci: float
    score_digital: int
    logit: float | None
    normalized_features: dict
    contributions: dict
    applied_rules: list[dict]

FEATURES = ["edad", "ingreso", "antiguedad_laboral", "dti", "rci", "score_digital"]

def _load_params(db: Session, version: str):
    coefs = {r.feature_name: float(r.coefficient) for r in db.query(ModelCoefficient).filter_by(model_version=version).all()}
    scalers = {r.feature_name: (float(r.mean_value), float(r.std_value)) for r in db.query(ModelScaler).filter_by(model_version=version).all()}
    missing_c = {"intercept", *FEATURES} - set(coefs)
    missing_s = set(FEATURES) - set(scalers)
    if missing_c or missing_s:
        raise ValueError(f"Modelo incompleto. Coeficientes faltantes={missing_c}; scalers faltantes={missing_s}")
    return coefs, scalers

def _z(value: float, feature: str, scalers: dict) -> float:
    mean, std = scalers[feature]
    if std == 0:
        raise ValueError(f"Desviación estándar inválida para {feature}")
    return (value - mean) / std

def _round_to_thousand(value: float) -> int:
    return int(round(value / 1000) * 1000)

def calculate_score(payload: ScoringRequest, db: Session, model_version: str) -> ScoringResponse:
    coefs, scalers = _load_params(db, model_version)

    dti = payload.gastos / payload.ingreso
    rci = payload.monto_solicitado / payload.ingreso
    score_digital = (-1 if payload.tiempo_formulario < 200 else 0) + (1 if payload.num_intentos > 2 else 0)

    applied_rules = []
    if dti > 0.60:
        applied_rules.append({"code": "RC-DTI", "type": "HARD_RULE", "message": "DTI superior al 60%"})
    if score_digital > 0:
        applied_rules.append({"code": "RC-DIGITAL", "type": "HARD_RULE", "message": "Score digital mayor a 0"})

    feature_values = {
        "edad": payload.edad,
        "ingreso": payload.ingreso,
        "antiguedad_laboral": payload.antiguedad_laboral,
        "dti": dti,
        "rci": rci,
        "score_digital": score_digital,
    }
    normalized = {f: _z(feature_values[f], f, scalers) for f in FEATURES}
    contributions = {f: coefs[f] * normalized[f] for f in FEATURES}
    logit = coefs["intercept"] + sum(contributions.values())
    prob_default = 1 / (1 + exp(-logit))
    score = (1 - prob_default) * 1000

    if applied_rules:
        return ScoringResponse(
            model_version=model_version,
            prob_default=round(prob_default, 8), score=round(score, 4), decision="RECHAZAR",
            cupo_max_cop=0, tasa_ea=None, tasa_mensual=None,
            codigo_rechazo=applied_rules[0]["code"], dti=round(dti, 8), rci=round(rci, 8),
            score_digital=score_digital, logit=round(logit, 8),
            normalized_features={k: round(v, 8) for k, v in normalized.items()},
            contributions={"intercept": coefs["intercept"], **{k: round(v, 8) for k, v in contributions.items()}},
            applied_rules=applied_rules,
        )

    if score < 400:
        decision = "RECHAZAR"
        cupo, tasa, rechazo = 0, None, "RC-SCORE-LOW"
        applied_rules.append({"code": rechazo, "type": "POST_MODEL_RULE", "message": "Score menor a 400"})
    elif score < 600:
        decision = "REVISAR"
        cupo, tasa, rechazo = 300000, 0.40, None
        applied_rules.append({"code": "RV-SCORE-MID", "type": "POST_MODEL_RULE", "message": "Score entre 400 y 599.99"})
    else:
        decision, rechazo = "APROBAR", None
        if score >= 800:
            cupo = _round_to_thousand(500000 + min((score - 800) / 200, 1) * 300000)
            tasa = 0.28
        else:
            cupo = _round_to_thousand(300000 + ((score - 600) / 200) * 200000)
            tasa = 0.34
        applied_rules.append({"code": "AP-SCORE-HIGH", "type": "POST_MODEL_RULE", "message": "Score mayor o igual a 600"})

    monthly = round((1 + tasa) ** (1 / 12) - 1, 5) if tasa else None
    return ScoringResponse(
        model_version=model_version,
        prob_default=round(prob_default, 8), score=round(score, 4), decision=decision,
        cupo_max_cop=cupo, tasa_ea=tasa, tasa_mensual=monthly, codigo_rechazo=rechazo,
        dti=round(dti, 8), rci=round(rci, 8), score_digital=score_digital,
        logit=round(logit, 8),
        normalized_features={k: round(v, 8) for k, v in normalized.items()},
        contributions={"intercept": coefs["intercept"], **{k: round(v, 8) for k, v in contributions.items()}},
        applied_rules=applied_rules,
    )
