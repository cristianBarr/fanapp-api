# tests/test_config.py
"""Tests de la configuración del deploy. No necesitan base de datos ni red.

Lo que se cubre acá es justo lo que rompe un deploy a la primera: la cadena de
conexión que entrega el hosting (formato libpq) y las variables que el panel
inyecta.
"""

import pytest
from pydantic import ValidationError

from app.core.config import Settings, normalize_database_url


def make_settings(**overrides) -> Settings:
    """Settings aislado del .env del repo, con una base válida por defecto."""
    base = {
        "_env_file": None,
        "SECRET_KEY": "x" * 40,
        "POSTGRES_USER": "fanapp_user",
        "POSTGRES_PASSWORD": "secreto",
        "POSTGRES_DB": "fanapp_db",
    }
    base.update(overrides)
    return Settings(**base)


class TestNormalizeDatabaseUrl:
    def test_url_local_no_se_toca(self):
        url = "postgresql+asyncpg://u:p@localhost:5432/db"
        assert normalize_database_url(url) == url

    def test_esquema_postgres_a_asyncpg(self):
        out = normalize_database_url("postgres://u:p@h:5432/db")
        assert out == "postgresql+asyncpg://u:p@h:5432/db"

    def test_esquema_postgresql_a_asyncpg(self):
        out = normalize_database_url("postgresql://u:p@h:5432/db")
        assert out == "postgresql+asyncpg://u:p@h:5432/db"

    def test_sslmode_se_traduce_a_ssl(self):
        # Render y Neon entregan sslmode=require, que asyncpg no entiende.
        out = normalize_database_url("postgresql://u:p@h/db?sslmode=require")
        assert "ssl=require" in out
        assert "sslmode" not in out

    def test_sslmode_desconocido_cae_en_require(self):
        out = normalize_database_url("postgresql://u:p@h/db?sslmode=verify-full")
        assert "ssl=require" in out

    def test_ssl_explicito_tiene_prioridad(self):
        out = normalize_database_url("postgresql://u:p@h/db?ssl=prefer&sslmode=require")
        assert "ssl=prefer" in out

    def test_channel_binding_se_descarta(self):
        # Neon agrega channel_binding=require, que asyncpg rechaza.
        out = normalize_database_url(
            "postgresql://u:p@h/db?sslmode=require&channel_binding=require"
        )
        assert "channel_binding" not in out
        assert "ssl=require" in out

    def test_conserva_parametros_utiles(self):
        out = normalize_database_url("postgresql://u:p@h/db?application_name=cuervos")
        assert "application_name=cuervos" in out

    def test_password_con_caracteres_especiales(self):
        # El proveedor la entrega URL-encoded; no se debe decodificar ni romper.
        out = normalize_database_url("postgresql://u:p%40ss%3Aword@h/db")
        assert "p%40ss%3Aword" in out


class TestSettingsDatabase:
    def test_arma_la_url_con_las_postgres_sueltas(self):
        s = make_settings(
            POSTGRES_USER="fanapp_user",
            POSTGRES_PASSWORD="secreto",
            POSTGRES_DB="fanapp_db",
        )
        assert s.async_database_url == (
            "postgresql+asyncpg://fanapp_user:secreto@localhost:5432/fanapp_db"
        )

    def test_database_url_gana_sobre_las_sueltas(self):
        s = make_settings(
            DATABASE_URL="postgres://otro:otra@db.host:5432/otra?sslmode=require",
            POSTGRES_USER="fanapp_user",
            POSTGRES_PASSWORD="secreto",
            POSTGRES_DB="fanapp_db",
        )
        assert s.async_database_url == (
            "postgresql+asyncpg://otro:otra@db.host:5432/otra?ssl=require"
        )

    def test_sin_database_url_ni_postgres_falla_al_arrancar(self):
        with pytest.raises(ValidationError):
            Settings(_env_file=None, SECRET_KEY="x" * 40)

    def test_falta_una_sola_variable_y_falla(self):
        with pytest.raises(ValidationError):
            Settings(
                _env_file=None,
                SECRET_KEY="x" * 40,
                POSTGRES_USER="u",
                POSTGRES_PASSWORD="p",
            )


class TestSettingsCors:
    def test_estrella_es_comodin(self):
        assert make_settings(CORS_ORIGINS="*").cors_origins == ["*"]

    def test_lista_con_espacios_y_vacios(self):
        s = make_settings(
            CORS_ORIGINS="https://cuervos.app, https://www.cuervos.app ,",
        )
        assert s.cors_origins == ["https://cuervos.app", "https://www.cuervos.app"]


class TestSettingsProduccion:
    def test_produccion_exige_secret_key_larga(self):
        with pytest.raises(ValidationError):
            make_settings(ENVIRONMENT="production", SECRET_KEY="corto")

    def test_produccion_con_secret_larga_pasa(self):
        s = make_settings(ENVIRONMENT="production", SECRET_KEY="x" * 40)
        assert s.is_production is True

    def test_development_es_el_default(self):
        s = make_settings()
        assert s.is_production is False

    def test_sql_echo_apagado_por_defecto(self):
        assert make_settings().SQL_ECHO is False
