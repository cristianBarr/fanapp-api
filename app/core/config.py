# app/core/config.py

"""Configuración central de la API.

Regla de oro: en local manda el `.env`; en el hosting mandan las variables de
entorno del panel. Las dos formas de conexión a Postgres conviven:

  * `DATABASE_URL`  → una sola cadena, que es lo que dan Render/Neon/Railway.
  * `POSTGRES_*`    → variables sueltas, como en `docker-compose.yml`.

Si están las dos, gana `DATABASE_URL`.
"""

from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Parámetros de libpq (psycopg) que asyncpg no entiende. Si viajan en la URL,
# la conexión falla con "invalid connection option". El caso típico es
# `channel_binding=require`, que agrega Neon.
_LIBPQ_ONLY_PARAMS = ("channel_binding", "sslcert", "sslkey", "sslrootcert")

# Valores de `ssl` que asyncpg acepta. `sslmode=verify-full` (libpq) no está en
# esa lista, así que se traduce a `require` en vez de romper.
_ASYNCPG_SSL_MODES = {"disable", "allow", "prefer", "require"}


def normalize_database_url(url: str) -> str:
    """Deja una URL de Postgres lista para SQLAlchemy + asyncpg.

    Los hosts gestionados entregan la cadena en formato libpq, que no sirve
    tal cual:

      postgres://u:p@h:5432/db?sslmode=require
      ↓
      postgresql+asyncpg://u:p@h:5432/db?ssl=require
    """
    parsed = urlparse(url)
    scheme = parsed.scheme
    if scheme in ("postgres", "postgresql"):
        scheme = "postgresql+asyncpg"

    query = parse_qs(parsed.query, keep_blank_values=True)

    # sslmode (libpq) -> ssl (asyncpg). setdefault respeta un ssl explícito.
    if "sslmode" in query:
        mode = query.pop("sslmode")[-1].strip()
        if mode not in _ASYNCPG_SSL_MODES:
            mode = "require"
        query.setdefault("ssl", [mode])

    for param in _LIBPQ_ONLY_PARAMS:
        query.pop(param, None)

    return urlunparse((
        scheme,
        parsed.netloc,
        parsed.path,
        parsed.params,
        urlencode(query, doseq=True),
        parsed.fragment,
    ))


class Settings(BaseSettings):
    """Configuración de la aplicación, leída de `.env` o del entorno."""

    # "production" activa los controles de seguridad de abajo.
    ENVIRONMENT: str = Field(default="development")

    # Variables generales
    PROJECT_NAME: str = Field(default="FanApp API")
    API_V1_STR: str = Field(default="/api/v1")

    # Puerto en el que escucha uvicorn. Los hostings lo inyectan (Render manda
    # el suyo en $PORT), por eso no se hardcodea en el CMD del contenedor.
    PORT: int = Field(default=8000)

    # PostgreSQL: o DATABASE_URL, o las variables sueltas.
    DATABASE_URL: str | None = Field(default=None)
    POSTGRES_USER: str | None = Field(default=None)
    POSTGRES_PASSWORD: str | None = Field(default=None)
    POSTGRES_DB: str | None = Field(default=None)
    POSTGRES_HOST: str = Field(default="localhost")
    POSTGRES_PORT: int = Field(default=5432)

    # MongoDB y Redis todavía NO se usan (no hay driver en requirements.txt).
    # Quedan opcionales para no obligar a configurarlas en el deploy.
    MONGO_USER: str = Field(default="fanapp_mongo")
    MONGO_PASSWORD: str = Field(default="fanapp_mongo_password")
    MONGO_HOST: str = Field(default="localhost")
    MONGO_PORT: int = Field(default=27017)
    REDIS_HOST: str = Field(default="localhost")
    REDIS_PORT: int = Field(default=6379)

    # JWT
    SECRET_KEY: str
    ALGORITHM: str = Field(default="HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=30)

    # CORS: "*" para desarrollo, o dominios separados por coma.
    # Ej: "https://cuervos.app,https://www.cuervos.app"
    CORS_ORIGINS: str = Field(default="*")

    # Loguear cada consulta SQL (útil en local, ruidoso y caro en producción).
    SQL_ECHO: bool = Field(default=False)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @model_validator(mode="after")
    def _validar_configuracion(self) -> "Settings":
        """Falla temprano, al arrancar, en vez de al primer request."""
        if not self.DATABASE_URL:
            faltantes = [
                nombre
                for nombre in ("POSTGRES_USER", "POSTGRES_PASSWORD", "POSTGRES_DB")
                if not getattr(self, nombre)
            ]
            if faltantes:
                raise ValueError(
                    "Falta DATABASE_URL o, en su defecto, "
                    + ", ".join(faltantes)
                )

        if self.is_production and len(self.SECRET_KEY) < 32:
            raise ValueError(
                "En producción SECRET_KEY tiene que tener al menos 32 caracteres "
                "(con menos, el token JWT es adivinable)."
            )
        return self

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT.strip().lower() in ("production", "prod", "produccion")

    @property
    def async_database_url(self) -> str:
        """URL final que consume SQLAlchemy. Es la única fuente de verdad."""
        if self.DATABASE_URL:
            return normalize_database_url(self.DATABASE_URL)

        return (
            f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    @property
    def cors_origins(self) -> list[str]:
        """`CORS_ORIGINS` como lista, sin espacios ni entradas vacías."""
        if self.CORS_ORIGINS.strip() == "*":
            return ["*"]
        return [
            origen.strip()
            for origen in self.CORS_ORIGINS.split(",")
            if origen.strip()
        ]


# Creamos una instancia de Settings para importarla en toda la app
settings = Settings()
