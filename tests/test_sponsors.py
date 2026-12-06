# tests/test_sponsors.py
"""Tests de los auspiciantes: esquemas de alta/edición y el JSON de contenido.

No tocan la base de datos.
"""

import json
from datetime import datetime
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.schemas.sponsor import SponsorCreate, SponsorUpdate

RAIZ = Path(__file__).resolve().parent.parent
CONTENT = RAIZ / "scripts" / "content.json"


@pytest.fixture(scope="module")
def contenido() -> dict:
    """El JSON de contenido, leído una sola vez para todos los tests."""
    assert CONTENT.exists(), f"Falta {CONTENT}"
    return json.loads(CONTENT.read_text(encoding="utf-8"))


class TestSponsorCreate:
    def test_minimo_valido(self):
        sponsor = SponsorCreate(name="Panadería Boedo")
        assert sponsor.cta_label == "Ver más"
        assert sponsor.weight == 1
        assert sponsor.is_active is True

    def test_nombre_muy_corto_falla(self):
        with pytest.raises(ValidationError):
            SponsorCreate(name="X")

    def test_peso_fuera_de_rango_falla(self):
        with pytest.raises(ValidationError):
            SponsorCreate(name="Bardo", weight=0)
        with pytest.raises(ValidationError):
            SponsorCreate(name="Bardo", weight=101)

    def test_todo_completo(self):
        sponsor = SponsorCreate(
            name="Bardo",
            tagline="Indumentaria azulgrana",
            cta_label="Comprar",
            cta_url="https://bardo.example",
            weight=3,
            is_active=False,
        )
        assert sponsor.cta_url.startswith("https://")
        assert sponsor.weight == 3


class TestSponsorUpdate:
    def test_todos_los_campos_son_opcionales(self):
        assert SponsorUpdate().model_dump(exclude_unset=True) == {}

    def test_parcial(self):
        update = SponsorUpdate(is_active=False)
        assert update.model_dump(exclude_unset=True) == {"is_active": False}


class TestContentJson:
    """Valida el archivo que consume scripts/seed_content.py.

    Si tiene un typo, esto falla antes de tocar la base.
    """

    def test_tiene_las_secciones(self, contenido):
        for seccion in ("teams", "matches", "standings", "news",
                        "players", "sponsors"):
            assert seccion in contenido, f"Falta la sección {seccion}"

    def test_los_equipos_tienen_nombre(self, contenido):
        nombres = [t["name"] for t in contenido["teams"]]
        assert "San Lorenzo" in nombres
        assert len(nombres) == len(set(nombres)), "Hay equipos repetidos"

    def test_las_referencias_a_equipos_existen(self, contenido):
        nombres = {t["name"] for t in contenido["teams"]}
        for partido in contenido["matches"]:
            assert partido["home_team"] in nombres, partido["home_team"]
            assert partido["away_team"] in nombres, partido["away_team"]
        for fila in contenido["standings"]:
            assert fila["team"] in nombres, fila["team"]
        for jugador in contenido["players"]:
            assert jugador["team"] in nombres, jugador["team"]

    def test_las_fechas_son_iso(self, contenido):
        for partido in contenido["matches"]:
            datetime.fromisoformat(partido["match_date"].replace("Z", "+00:00"))
        for noticia in contenido["news"]:
            datetime.fromisoformat(noticia["published_at"].replace("Z", "+00:00"))

    def test_las_noticias_pasan_la_validacion_de_la_api(self, contenido):
        # Los mismos mínimos que PostCreate: título >= 5, cuerpo >= 10.
        for noticia in contenido["news"]:
            assert len(noticia["title"]) >= 5, noticia["title"]
            assert len(noticia["body"]) >= 10, noticia["title"]

    def test_el_estado_de_los_partidos_es_valido(self, contenido):
        validos = {"scheduled", "live", "finished", "postponed", "cancelled"}
        for partido in contenido["matches"]:
            assert partido["status"] in validos, partido["status"]

    def test_los_auspiciantes_pasan_el_esquema(self, contenido):
        for item in contenido["sponsors"]:
            SponsorCreate(**{k: v for k, v in item.items()
                             if not k.startswith("_")})
