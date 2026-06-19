"""
El resto de la app importa `settings` desde aquí; nunca se llama a `os.getenv`
ni a `load_dotenv` en otros módulos. Pydantic lee los
valores del entorno / del fichero .env y valida los tipos al construir el objeto,
de modo que un fallo de configuración revienta en el arranque y no a mitad de una
petición.
"""

from pathlib import Path
from typing import Annotated

from pydantic import field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parents[1] / ".env"


class Settings(BaseSettings):
    # env_file: en desarrollo los valores vienen de backend/.env; en producción
    # (Railway) vienen de variables de entorno reales, que tienen prioridad.
    # extra="ignore": el entorno puede traer claves que no son nuestras (PATH,
    # variables de Railway, etc.); las ignoramos en lugar de fallar.
    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    # Campos sin valor por defecto => obligatorio rellenar en .env o en el entorno de Railway.
    supabase_url: str
    supabase_anon_key: str
    supabase_service_role_key: str
    database_url: str
    
    openai_api_key: str
    openai_embedding_model: str = "text-embedding-3-small"
    openai_embedding_dimensions: int = 1536
    # En .env esto se escribe como lista separada por comas. NoDecode evita que
    # pydantic intente parsearlo como JSON (su comportamiento por defecto para
    # tipos complejos como list); del split nos encargamos en el validador.
    allowed_origins: Annotated[list[str], NoDecode]

    @field_validator("allowed_origins", mode="before")
    @classmethod
    def _split_origins(cls, value: str | list[str]) -> list[str]:
        # Acepta tanto el string CSV del .env como una lista ya formada (p. ej.
        # en tests), normalizando espacios y descartando entradas vacías.
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value


# Instancia única e importable. Construirla aquí, a nivel de módulo, hace que la
# validación ocurra al importar config => el arranque falla pronto si algo falta.
settings = Settings()
