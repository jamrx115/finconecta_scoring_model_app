from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    app_name: str = "FinConecta Scoring Model"
    app_env: str = "local"
    database_url: str
    cors_origins: str = "*"
    scoring_model_version: str = "P2P-LOGIT-1.0"

settings = Settings()
