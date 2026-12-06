# app/db/session.py
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from app.core.config import settings

# 1. La URL de conexión sale de config.py, que sabe resolver las dos formas de
#    configurar Postgres (DATABASE_URL del hosting o las POSTGRES_* del docker
#    compose local) y traducir los parámetros de SSL que asyncpg no entiende.
#    Usamos "postgresql+asyncpg" para indicar que queremos la versión asíncrona.
DATABASE_URL = settings.async_database_url

# 2. Creamos el "Motor" (Engine). Es el encargado de manejar las conexiones.
#    - echo: muestra el SQL. En local ayuda, en producción es ruido y costo.
#    - pool_pre_ping: antes de usar una conexión del pool hace un ping. Los
#      Postgres gestionados (Render, Neon) cierran conexiones ociosas y sin
#      esto el primer request después de un rato falla con "connection closed".
engine = create_async_engine(
    DATABASE_URL,
    echo=settings.SQL_ECHO,
    pool_pre_ping=True,
)

# 3. Creamos el "Creador de Sesiones". Cada petición HTTP tendrá su propia sesión.
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False
)

# 4. Esta función es una "Dependencia" de FastAPI.
# Le proveerá una sesión de base de datos a nuestros endpoints y la cerrará automáticamente al terminar.
async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
