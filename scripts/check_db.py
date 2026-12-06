# scripts/check_db.py
"""Muestra las tablas de la base. Sirve para confirmar que la conexión anda.

Uso (desde la raíz del repo fanapp-api):
    python scripts/check_db.py
"""

import asyncio
import sys
from pathlib import Path

# Para poder importar `app` cuando se ejecuta como script: sin esto, Python
# busca los módulos en scripts/ y falla con "No module named 'app'".
RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from sqlalchemy import text  # noqa: E402

from app.db.session import AsyncSessionLocal  # noqa: E402


async def main() -> None:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            text(
                "SELECT table_name FROM information_schema.tables "
                "WHERE table_schema = 'public' ORDER BY table_name"
            )
        )
        tablas = [row[0] for row in result]
        print(f"{len(tablas)} tablas: {', '.join(tablas)}")


if __name__ == "__main__":
    asyncio.run(main())
