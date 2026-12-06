# Dockerfile — FanApp API
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Dependencias del sistema minimas (psycopg/asyncpg compilan contra libpq)
RUN apt-get update \
    && apt-get install -y --no-install-recommends libpq-dev gcc \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

# El puerto NO se hardcodea: los hostings lo inyectan en $PORT (Render usa uno
# propio y si no escuchamos ahi, el health check falla y el deploy se cae).
#
# Tambien corremos las migraciones antes de levantar: asi el primer deploy deja
# la base creada sin entrar a una shell. Es seguro mientras haya una sola
# instancia; con varias en paralelo conviene un paso de release aparte.
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
