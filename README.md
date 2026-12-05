# 🏉 FanApp API — San Lorenzo

Backend de la app para hinchas de **San Lorenzo de Almagro**. API REST en FastAPI con
autenticación JWT, PostgreSQL, MongoDB y Redis, lista para desplegar en contenedores.

> Proyecto personal / portfolio. **No es una app oficial del club.**

## Stack

| Capa | Tecnología |
|---|---|
| Lenguaje | Python 3.13 |
| Framework | FastAPI + Uvicorn |
| ORM | SQLAlchemy 2 (async) + Alembic |
| Base de datos | PostgreSQL 15 |
| Documentos / chat | MongoDB 6 |
| Caché | Redis 7 |
| Auth | JWT (PyJWT) + bcrypt |
| Contenedores | Docker + Docker Compose |

## Estructura

```
app/
├── api/v1/endpoints/   # auth, matches, posts, standings, players
├── core/               # config, security
├── db/                 # base, session
├── models/             # User, Team, Match, Post, Standing, Player
├── schemas/            # Pydantic
├── services/           # lógica de negocio
└── main.py
alembic/                # migraciones
tests/                  # pytest
```

## Cómo correrlo (desarrollo)

```bash
# 1. Base de datos y servicios
docker compose up -d

# 2. Entorno de Python
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt

# 3. Variables de entorno
copy .env.example .env          # completar SECRET_KEY

# 4. Migraciones y datos iniciales
alembic upgrade head
python scripts/seed_teams.py

# 5. Servidor
uvicorn app.main:app --reload --port 8000
```

Documentación interactiva: http://127.0.0.1:8000/docs

## Variables de entorno

`POSTGRES_*`, `MONGO_*`, `REDIS_*`, `SECRET_KEY`, `ALGORITHM`,
`ACCESS_TOKEN_EXPIRE_MINUTES`. Ver `.env.example`.

## Endpoints

| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| POST | `/api/v1/auth/register` | — | Registro |
| POST | `/api/v1/auth/login` | — | Login (form) → JWT |
| GET | `/api/v1/auth/me` | JWT | Perfil |
| GET | `/api/v1/matches` | — | Partidos (filtro `team_id`, paginación) |
| POST/PATCH/DELETE | `/api/v1/matches` | superuser | ABM de partidos |
| GET | `/api/v1/posts` | — | Noticias publicadas (filtro `category`) |
| GET | `/api/v1/posts/{id}` · `/posts/slug/{slug}` | — | Detalle |
| POST/PATCH/DELETE | `/api/v1/posts` | superuser | ABM de noticias |
| GET | `/api/v1/standings` | — | Tabla de posiciones |
| PUT | `/api/v1/standings/{team_id}` | superuser | Alta/edición de fila |
| GET | `/api/v1/players` | — | Plantel (filtro `team_id`) |
| POST/PATCH/DELETE | `/api/v1/players` | superuser | ABM de jugadores |

## Tests

```bash
pytest -q
```

## Estado

- [x] Auth (registro, login, perfil, roles)
- [x] Partidos
- [x] Noticias
- [x] Tabla de posiciones
- [x] Plantel
- [ ] Notificaciones push
- [ ] Caché Redis en lecturas
- [ ] Deploy en GCP

## Licencia

Uso educativo / portfolio. Las marcas del club pertenecen a sus titulares.
