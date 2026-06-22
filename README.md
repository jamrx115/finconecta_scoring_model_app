# FinConecta Scoring Model

Aplicación para probar el motor de scoring P2P de préstamos. Implementa el modelo documentado en `Motor_Scoring_P2P_Fintech.xlsx` y `Documentacion_Tecnica_Motor_Scoring_P2P.docx`.

## Qué incluye

- Backend FastAPI.
- Frontend web para probar casos de scoring.
- PostgreSQL 16.
- Creación automática de tablas y parámetros del modelo.
- Carga inicial de coeficientes, scaler y reglas de negocio.
- Historial de ejecuciones del modelo.
- Variables de entorno mediante `.env`.

## Modelo implementado

Variables de entrada:

- edad
- ingreso
- gastos
- monto_solicitado
- antiguedad_laboral
- tiempo_formulario
- num_intentos

Variables derivadas:

- `DTI = gastos / ingreso`
- `RCI = monto_solicitado / ingreso`
- `ScoreDigital = (-1 si tiempo_formulario < 200) + (1 si num_intentos > 2)`

Ecuación:

```text
logit = -0.392954
  + -0.082904 * (edad - 41.17) / 13.53
  + -0.099149 * (ingreso - 1986521.59) / 789716.13
  + -0.304790 * (antiguedad_laboral - 10.09) / 5.97
  + 1.358194 * (DTI - 0.769854) / 0.600045
  + 1.375929 * (RCI - 0.716898) / 0.950000
  + 0.258230 * (ScoreDigital - 0.2980) / 0.6290

P_default = 1 / (1 + exp(-logit))
Score = (1 - P_default) * 1000
```

Reglas duras:

- `DTI > 0.60` rechaza automáticamente con `RC-DTI`.
- `ScoreDigital > 0` rechaza automáticamente con `RC-DIGITAL`.

Decisión post-modelo:

- `score < 400`: RECHAZAR.
- `400 <= score < 600`: REVISAR.
- `score >= 600`: APROBAR.

## Despliegue

```bash
cp .env.example .env
docker compose up -d --build
```

Abrir:

```text
http://localhost:8000
```

API:

```text
http://localhost:8000/docs
```

Healthcheck:

```bash
curl http://localhost:8000/health
```

## Endpoints principales

| Método | Endpoint | Uso |
|---|---|---|
| GET | `/health` | Validar disponibilidad |
| GET | `/api/model` | Ver coeficientes, scaler y reglas activas |
| POST | `/api/score` | Ejecutar el modelo |
| GET | `/api/history` | Ver historial de pruebas |
| GET | `/api/dashboard` | Métricas agregadas |

## Ejemplo de prueba por API

```bash
curl -X POST http://localhost:8000/api/score \
  -H "Content-Type: application/json" \
  -d '{
    "edad": 42,
    "ingreso": 4200000,
    "gastos": 1500000,
    "monto_solicitado": 900000,
    "antiguedad_laboral": 8,
    "tiempo_formulario": 260,
    "num_intentos": 1
  }'
```

## Tablas creadas

- `model_metadata`
- `model_coefficients`
- `model_scalers`
- `business_rules`
- `scoring_executions`

## Notas técnicas

Esta aplicación deja los parámetros del modelo en PostgreSQL para que puedan ser consultados y auditados. La lógica del modelo no recalcula scaler ni coeficientes; usa los parámetros entrenados documentados.

Para producción se recomienda agregar autenticación, trazabilidad de cambios de parámetros, versionamiento de modelos, revisión legal/regulatoria y monitoreo de drift.
