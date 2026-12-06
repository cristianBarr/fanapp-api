#!/usr/bin/env python3
"""Convierte a un usuario en superusuario (o le saca el permiso).

El usuario tiene que existir antes: se registra desde la app o con
`POST /api/v1/auth/register`.

Uso (desde la raíz del repo fanapp-api):

    python scripts/make_superuser.py --email admin@fanapp.com
    python scripts/make_superuser.py --email otro@mail.com --revoke

En producción se corre igual, con las variables de entorno del servidor.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from sqlalchemy import select  # noqa: E402
from sqlalchemy import update  # noqa: E402

from app.db.session import AsyncSessionLocal  # noqa: E402
from app.models.user import User  # noqa: E402


async def cambiar(email: str, valor: bool) -> int:
    async with AsyncSessionLocal() as session:
        usuario = (
            await session.execute(select(User).where(User.email == email))
        ).scalar_one_or_none()

        if usuario is None:
            print(f"No existe un usuario con email {email}.", file=sys.stderr)
            print("Registralo primero desde la app o con "
                  "POST /api/v1/auth/register.", file=sys.stderr)
            return 1

        await session.execute(
            update(User).where(User.email == email).values(is_superuser=valor)
        )
        await session.commit()

        accion = "ahora es superusuario" if valor else "ya no es superusuario"
        print(f"{email} {accion} (id={usuario.id}).")
        return 0


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, OSError):
        pass

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--email", required=True, help="Email del usuario")
    parser.add_argument("--revoke", action="store_true",
                        help="Le saca el permiso en vez de darlo")
    args = parser.parse_args()

    return asyncio.run(cambiar(args.email, not args.revoke))


if __name__ == "__main__":
    raise SystemExit(main())
