# app/main.py

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.api import api_router  # <-- NUEVO: Importamos nuestro enrutador
from app.core.config import settings
from app.db.session import get_db

# Creamos la instancia principal de la aplicación.
# Los parámetros title, description y version son opcionales, 
# pero hacen que la documentación automática se vea profesional.
#
# En producción la documentación automática se apaga: /docs le muestra a
# cualquiera todos los endpoints y ya no hace falta para cargar contenido (eso
# lo hace scripts/seed_content.py). En local sigue prendida.
app = FastAPI(
    title="FanApp API",
    description="Backend oficial para la app móvil del Ciclón. ¡Vamos San Lorenzo!",
    version="0.1.0",
    docs_url=None if settings.is_production else "/docs",
    redoc_url=None if settings.is_production else "/redoc",
    openapi_url=None if settings.is_production else "/openapi.json",
)

# CORS: en desarrollo acepta cualquier origen ("*"); en producción se limita a
# los dominios de la variable CORS_ORIGINS (separados por coma).
# Nota: allow_credentials tiene que ser False cuando el origen es "*", porque
# los navegadores rechazan la combinación.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# <-- NUEVO: Conectamos las rutas de la versión 1 con el prefijo /api/v1
app.include_router(api_router, prefix="/api/v1")

# Este es nuestro primer Endpoint (Ruta)
# El decorador @app.get("/") indica que si alguien hace una petición GET a la raíz de la API,
# se ejecutará la función 'read_root'.
@app.get("/")
def read_root():
    return {"message": "¡Hola Cuervo! Bienvenido a FanApp API"}

# Endpoint de "Health Check" (Chequeo de Salud)
# Es una buena práctica tener una ruta que solo diga "estoy vivo". 
# GCP (Cloud Run) usa esto para saber si el servidor está sano.
@app.get("/health")
def health_check():
    return {"status": "ok"}


# Health check profundo: además de estar vivo, comprueba que Postgres responde.
# Es el que hay que mirar después de un deploy. Devuelve 503 si la base no
# contesta, para que el hosting no lo cuente como servicio sano.
# Ojo: "/health" a secas NO toca la base, así que responde 200 aunque Postgres
# esté caído; por eso existe este.
@app.get("/health/db")
async def health_db(db: AsyncSession = Depends(get_db)):
    try:
        await db.execute(text("SELECT 1"))
    except Exception as exc:  # noqa: BLE001 - queremos ver el error real
        raise HTTPException(
            status_code=503,
            detail=f"database: {type(exc).__name__}: {exc}",
        ) from exc
    return {"status": "ok", "database": "ok"}