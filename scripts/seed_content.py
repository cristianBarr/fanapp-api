#!/usr/bin/env python3
"""Carga el contenido de Cuervos (partidos, noticias, tabla, plantel y auspiciantes).

Por qué existe
--------------
La app no tiene panel de administración. Cargar partidos y noticias a mano por
Swagger, con un token de 30 minutos, era el agujero más grande del proyecto:
una app de fútbol sin contenido fresco se desinstala sola.

Esto es el "panel" mínimo: editás `content.json` (que queda versionado en git) y
corrés este script. Es **idempotente**: si lo corrés dos veces, actualiza lo que
cambió en vez de duplicar.

Uso (desde la raíz del repo fanapp-api):

    python scripts/seed_content.py              # aplica los cambios
    python scripts/seed_content.py --dry-run    # muestra qué haría, sin tocar nada
    python scripts/seed_content.py --file otro.json

En producción (Render/VPS) se corre igual, con las variables de entorno del
servidor. En local usa el `.env`.

Detalle de la tabla: `points` no va en el JSON, se calcula como won*3 + drawn.
Así no se puede desincronizar con los resultados.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
# Para poder importar `app` cuando se ejecuta como script.
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from sqlalchemy import select  # noqa: E402

from app.db.session import AsyncSessionLocal  # noqa: E402
from app.models.match import Match  # noqa: E402
from app.models.player import Player  # noqa: E402
from app.models.post import Post  # noqa: E402
from app.models.sponsor import Sponsor  # noqa: E402
from app.models.standing import Standing  # noqa: E402
from app.models.team import Team  # noqa: E402
from app.services.post_service import slugify  # noqa: E402


# --- Utilidades ------------------------------------------------------------

class Cuenta:
    """Cuenta creados / actualizados / sin cambios de una sección."""

    def __init__(self, nombre: str) -> None:
        self.nombre = nombre
        self.creados = 0
        self.actualizados = 0
        self.iguales = 0

    def resumen(self) -> str:
        return (f"{self.nombre}: {self.creados} creados, "
                f"{self.actualizados} actualizados, {self.iguales} sin cambios")


def fecha(valor: str) -> datetime:
    """ISO 8601 -> datetime con zona horaria (UTC si no trae)."""
    limpio = valor.replace("Z", "+00:00")
    resultado = datetime.fromisoformat(limpio)
    if resultado.tzinfo is None:
        resultado = resultado.replace(tzinfo=timezone.utc)
    return resultado


def aplicar(fila, valores: dict) -> bool:
    """Asigna solo los campos que cambiaron. Devuelve True si hubo cambios."""
    cambio = False
    for campo, valor in valores.items():
        if getattr(fila, campo) != valor:
            setattr(fila, campo, valor)
            cambio = True
    return cambio


# --- Secciones -------------------------------------------------------------

async def sembrar_equipos(session, datos: list[dict], cuenta: Cuenta) -> dict[str, int]:
    """Crea los equipos que falten. Devuelve {nombre: id}."""
    ids: dict[str, int] = {}
    for item in datos:
        nombre = item["name"]
        fila = (
            await session.execute(select(Team).where(Team.name == nombre))
        ).scalar_one_or_none()

        if fila is None:
            fila = Team(**item)
            session.add(fila)
            await session.flush()  # para tener el id
            cuenta.creados += 1
        else:
            if aplicar(fila, {k: v for k, v in item.items() if k != "name"}):
                cuenta.actualizados += 1
            else:
                cuenta.iguales += 1
        ids[nombre] = fila.id
    return ids


async def sembrar_partidos(session, datos: list[dict], equipos: dict[str, int],
                           cuenta: Cuenta) -> None:
    for item in datos:
        local = equipos.get(item["home_team"])
        visitante = equipos.get(item["away_team"])
        if local is None or visitante is None:
            raise ValueError(
                f"Partido con equipo desconocido: "
                f"{item['home_team']!r} vs {item['away_team']!r}. "
                "Agregalos en 'teams'."
            )
        cuando = fecha(item["match_date"])

        fila = (
            await session.execute(
                select(Match).where(
                    Match.home_team_id == local,
                    Match.away_team_id == visitante,
                    Match.match_date == cuando,
                )
            )
        ).scalar_one_or_none()

        valores = {
            "stadium": item.get("stadium", ""),
            "competition": item.get("competition"),
            "status": item.get("status", "scheduled"),
            "home_score": item.get("home_score", 0),
            "away_score": item.get("away_score", 0),
        }

        if fila is None:
            session.add(Match(home_team_id=local, away_team_id=visitante,
                              match_date=cuando, **valores))
            cuenta.creados += 1
        elif aplicar(fila, valores):
            cuenta.actualizados += 1
        else:
            cuenta.iguales += 1


async def sembrar_tabla(session, datos: list[dict], equipos: dict[str, int],
                        cuenta: Cuenta) -> None:
    for item in datos:
        team_id = equipos.get(item["team"])
        if team_id is None:
            raise ValueError(
                f"Tabla con equipo desconocido: {item['team']!r}. "
                "Agregalo en 'teams'."
            )

        ganados = item.get("won", 0)
        empatados = item.get("drawn", 0)
        valores = {
            "position": item.get("position", 0),
            "played": item.get("played", 0),
            "won": ganados,
            "drawn": empatados,
            "lost": item.get("lost", 0),
            "goals_for": item.get("goals_for", 0),
            "goals_against": item.get("goals_against", 0),
            # Se calcula: si viniera del JSON se podría desincronizar.
            "points": ganados * 3 + empatados,
        }

        fila = (
            await session.execute(
                select(Standing).where(Standing.team_id == team_id)
            )
        ).scalar_one_or_none()

        if fila is None:
            session.add(Standing(team_id=team_id, **valores))
            cuenta.creados += 1
        elif aplicar(fila, valores):
            cuenta.actualizados += 1
        else:
            cuenta.iguales += 1


async def sembrar_noticias(session, datos: list[dict], cuenta: Cuenta) -> None:
    for item in datos:
        slug = slugify(item["title"])
        fila = (
            await session.execute(select(Post).where(Post.slug == slug))
        ).scalar_one_or_none()

        valores = {
            "title": item["title"],
            "summary": item.get("summary"),
            "body": item["body"],
            "image_url": item.get("image_url"),
            "category": item.get("category", "club"),
            "is_published": item.get("is_published", True),
            "published_at": fecha(item["published_at"]),
        }

        if fila is None:
            session.add(Post(slug=slug, **valores))
            cuenta.creados += 1
        elif aplicar(fila, valores):
            cuenta.actualizados += 1
        else:
            cuenta.iguales += 1


async def sembrar_plantel(session, datos: list[dict], equipos: dict[str, int],
                          cuenta: Cuenta) -> None:
    for item in datos:
        team_id = equipos.get(item["team"])
        if team_id is None:
            raise ValueError(
                f"Jugador con equipo desconocido: {item['team']!r}."
            )

        fila = (
            await session.execute(
                select(Player).where(
                    Player.team_id == team_id,
                    Player.name == item["name"],
                )
            )
        ).scalar_one_or_none()

        valores = {
            "position": item.get("position", "MF"),
            "shirt_number": item.get("shirt_number"),
            "nationality": item.get("nationality"),
            "photo_url": item.get("photo_url"),
            "is_active": item.get("is_active", True),
        }

        if fila is None:
            session.add(Player(team_id=team_id, name=item["name"], **valores))
            cuenta.creados += 1
        elif aplicar(fila, valores):
            cuenta.actualizados += 1
        else:
            cuenta.iguales += 1


async def sembrar_auspiciantes(session, datos: list[dict], cuenta: Cuenta) -> None:
    for item in datos:
        fila = (
            await session.execute(
                select(Sponsor).where(Sponsor.name == item["name"])
            )
        ).scalar_one_or_none()

        valores = {
            "tagline": item.get("tagline"),
            "cta_label": item.get("cta_label", "Ver más"),
            "cta_url": item.get("cta_url"),
            "image_url": item.get("image_url"),
            "weight": item.get("weight", 1),
            "is_active": item.get("is_active", True),
        }

        if fila is None:
            session.add(Sponsor(name=item["name"], **valores))
            cuenta.creados += 1
        elif aplicar(fila, valores):
            cuenta.actualizados += 1
        else:
            cuenta.iguales += 1


# --- Main ------------------------------------------------------------------

async def sembrar(session, datos: dict) -> list[Cuenta]:
    equipos_cuenta = Cuenta("equipos")
    equipos = await sembrar_equipos(session, datos.get("teams", []), equipos_cuenta)
    secciones = [equipos_cuenta]

    partidos = Cuenta("partidos")
    await sembrar_partidos(session, datos.get("matches", []), equipos, partidos)
    secciones.append(partidos)

    tabla = Cuenta("tabla")
    await sembrar_tabla(session, datos.get("standings", []), equipos, tabla)
    secciones.append(tabla)

    noticias = Cuenta("noticias")
    await sembrar_noticias(session, datos.get("news", []), noticias)
    secciones.append(noticias)

    plantel = Cuenta("plantel")
    await sembrar_plantel(session, datos.get("players", []), equipos, plantel)
    secciones.append(plantel)

    auspiciantes = Cuenta("auspiciantes")
    await sembrar_auspiciantes(session, datos.get("sponsors", []), auspiciantes)
    secciones.append(auspiciantes)

    return secciones


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, OSError):
        pass

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", type=Path,
                        default=Path(__file__).resolve().parent / "content.json",
                        help="JSON con el contenido (por defecto scripts/content.json)")
    parser.add_argument("--dry-run", action="store_true",
                        help="No guarda nada: muestra qué cambiaría.")
    args = parser.parse_args()

    if not args.file.exists():
        print(f"No encuentro el archivo: {args.file}", file=sys.stderr)
        return 1

    datos = json.loads(args.file.read_text(encoding="utf-8"))

    async def correr() -> list[Cuenta]:
        async with AsyncSessionLocal() as session:
            try:
                cuentas = await sembrar(session, datos)
                if args.dry_run:
                    await session.rollback()
                else:
                    await session.commit()
                return cuentas
            except Exception:
                await session.rollback()
                raise

    try:
        cuentas = asyncio.run(correr())
    except ValueError as exc:
        print(f"Error de contenido: {exc}", file=sys.stderr)
        return 1

    print(f"\n{'SIMULACIÓN (no se guardó nada)' if args.dry_run else 'Contenido aplicado'}"
          f" desde {args.file.name}\n")
    for cuenta in cuentas:
        print(f"  {cuenta.resumen()}")

    total_cambios = sum(c.creados + c.actualizados for c in cuentas)
    if total_cambios == 0:
        print("\nNada para cambiar: el contenido ya estaba al día.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
