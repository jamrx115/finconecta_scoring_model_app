from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session
from .config import settings
from .db import get_db
from .models import ScoringExecution
from .scoring import ScoringRequest, calculate_score

app = FastAPI(title=settings.app_name, version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.cors_origins == "*" else settings.cors_origins.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "app": settings.app_name, "model_version": settings.scoring_model_version}

@app.get("/api/model")
def get_model(db: Session = Depends(get_db)):
    meta = db.execute(text("SELECT * FROM model_metadata WHERE model_version=:v"), {"v": settings.scoring_model_version}).mappings().one()
    coefs = db.execute(text("SELECT feature_name, coefficient, feature_order FROM model_coefficients WHERE model_version=:v ORDER BY feature_order"), {"v": settings.scoring_model_version}).mappings().all()
    scalers = db.execute(text("SELECT feature_name, mean_value, std_value FROM model_scalers WHERE model_version=:v ORDER BY feature_name"), {"v": settings.scoring_model_version}).mappings().all()
    rules = db.execute(text("SELECT rule_code, rule_name, rule_type, expression, outcome, priority FROM business_rules WHERE model_version=:v ORDER BY priority"), {"v": settings.scoring_model_version}).mappings().all()
    return {"metadata": dict(meta), "coefficients": [dict(r) for r in coefs], "scalers": [dict(r) for r in scalers], "rules": [dict(r) for r in rules]}

@app.post("/api/score")
def score(payload: ScoringRequest, db: Session = Depends(get_db)):
    result = calculate_score(payload, db, settings.scoring_model_version)
    row = ScoringExecution(
        model_version=result.model_version,
        edad=payload.edad,
        ingreso=payload.ingreso,
        gastos=payload.gastos,
        monto_solicitado=payload.monto_solicitado,
        antiguedad_laboral=payload.antiguedad_laboral,
        tiempo_formulario=payload.tiempo_formulario,
        num_intentos=payload.num_intentos,
        dti=result.dti,
        rci=result.rci,
        score_digital=result.score_digital,
        logit=result.logit,
        prob_default=result.prob_default,
        score=result.score,
        decision=result.decision,
        cupo_max_cop=result.cupo_max_cop,
        tasa_ea=result.tasa_ea,
        tasa_mensual=result.tasa_mensual,
        codigo_rechazo=result.codigo_rechazo,
        detail=result.model_dump(),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    data = result.model_dump()
    data["execution_id"] = str(row.id)
    return data

@app.get("/api/history")
def history(db: Session = Depends(get_db)):
    rows = db.execute(text("""
        SELECT id, created_at, edad, ingreso, gastos, monto_solicitado, antiguedad_laboral,
               tiempo_formulario, num_intentos, dti, rci, score_digital, logit,
               prob_default, score, decision, cupo_max_cop, tasa_ea, tasa_mensual, codigo_rechazo
        FROM scoring_executions
        ORDER BY created_at DESC
        LIMIT 30
    """)).mappings().all()
    return [dict(r) for r in rows]

@app.get("/api/dashboard")
def dashboard(db: Session = Depends(get_db)):
    return dict(db.execute(text("""
        SELECT COUNT(*)::int solicitudes,
               COALESCE(AVG(score),0)::numeric(10,2) score_promedio,
               COALESCE(AVG(prob_default),0)::numeric(10,4) pd_promedio,
               COUNT(*) FILTER (WHERE decision='APROBAR')::int aprobadas,
               COUNT(*) FILTER (WHERE decision='REVISAR')::int revisar,
               COUNT(*) FILTER (WHERE decision='RECHAZAR')::int rechazadas
        FROM scoring_executions
    """)).mappings().one())

app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")
