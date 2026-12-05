# tests/test_post_service.py
"""Tests unitarios puros: no necesitan base de datos."""

import pytest
from pydantic import ValidationError

from app.schemas.post import PostCreate, PostUpdate
from app.services.post_service import slugify


class TestSlugify:
    def test_texto_simple(self):
        assert slugify("San Lorenzo gano el clasico") == "san-lorenzo-gano-el-clasico"

    def test_acentos_y_enies(self):
        assert slugify("¡Gol de Piatti! Año 2026") == "gol-de-piatti-ano-2026"

    def test_multiples_espacios_y_simbolos(self):
        assert slugify("  //  Nuevo   refuerzo  //  ") == "nuevo-refuerzo"

    def test_mayusculas(self):
        assert slugify("EL CICLON") == "el-ciclon"

    def test_vacio_devuelve_fallback(self):
        assert slugify("!!!") == "post"
        assert slugify("") == "post"

    def test_numeros_se_conservan(self):
        assert slugify("Victoria 3-1 vs Boca") == "victoria-3-1-vs-boca"


class TestPostCreate:
    def test_payload_valido(self):
        post = PostCreate(
            title="San Lorenzo presento su nueva camiseta",
            body="El club presento la camiseta oficial para la temporada 2026.",
        )
        assert post.category == "club"
        assert post.is_published is True

    def test_titulo_corto_falla(self):
        with pytest.raises(ValidationError):
            PostCreate(title="Ok", body="Un cuerpo suficientemente largo.")

    def test_cuerpo_corto_falla(self):
        with pytest.raises(ValidationError):
            PostCreate(title="Titulo valido", body="corto")


class TestPostUpdate:
    def test_todos_los_campos_son_opcionales(self):
        update = PostUpdate()
        assert update.model_dump(exclude_unset=True) == {}

    def test_actualizacion_parcial(self):
        update = PostUpdate(is_published=False)
        assert update.model_dump(exclude_unset=True) == {"is_published": False}
