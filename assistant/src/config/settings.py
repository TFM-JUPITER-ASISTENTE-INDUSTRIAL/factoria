from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class AssistantSettings(BaseSettings):
    """Configuración del servicio assistant-api cargada desde variables de entorno."""

    model_config = SettingsConfigDict(
        env_file=("../.env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    service_name: str = "factoria-assistant"
    log_level: str = "INFO"

    # Conectividad con servicios de FactorIA
    plant_api_url: str = "http://plant-api:8000"
    qdrant_url: str = "http://qdrant:6333"
    qdrant_collection: str = "factoria_alarms_kb"
    alarm_catalog_path: str = "../data/alarm_catalogs/catalogo_completo_alarmas.json"

    # Proveedor LLM y Embeddings
    llm_model: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"
    openai_api_key: str = ""
    machine_aliases: dict[str, str] = Field(default_factory=dict)


@lru_cache
def get_settings() -> AssistantSettings:
    """Devuelve una instancia cacheada de la configuración."""
    return AssistantSettings()
