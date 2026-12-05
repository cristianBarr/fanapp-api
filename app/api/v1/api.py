# app/api/v1/api.py
from fastapi import APIRouter

from app.api.v1.endpoints import (
    auth,
    community,
    matches,
    players,
    posts,
    sponsors,
    standings,
)

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["Autenticación"])
api_router.include_router(matches.router, prefix="/matches", tags=["Partidos"])
api_router.include_router(posts.router, prefix="/posts", tags=["Noticias"])
api_router.include_router(standings.router, prefix="/standings", tags=["Tabla"])
api_router.include_router(players.router, prefix="/players", tags=["Plantel"])
api_router.include_router(community.router, prefix="/community", tags=["La Tribuna"])
api_router.include_router(sponsors.router, prefix="/sponsors", tags=["Auspiciantes"])
