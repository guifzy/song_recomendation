from __future__ import annotations

import json
from typing import Optional

from fastapi import FastAPI, HTTPException, Query, Request

from .recommender_service import RecommendationService
from .schemas import GenreArtistRequest, HybridRequest

app = FastAPI(
    title="Music Recommendation System",
    description="Sistema de recomendacao musical com abordagens de conteudo, colaborativa, hibrida e popularidade.",
    version="1.0.0",
)


@app.on_event("startup")
def startup_event() -> None:
    # Inicializa dataset e estruturas de recomendacao apenas uma vez.
    app.state.recommender = RecommendationService()


def get_service(request: Request) -> RecommendationService:
    return request.app.state.recommender


@app.get(
    "/recommendations/content-based/{song_title}",
    summary="Recomendacao baseada em conteudo",
    description=(
        "Retorna musicas similares considerando caracteristicas musicais. "
        "Parametro `weights` recebe JSON opcional, ex: {\"BPM\": 1.5, \"Energy\": 2.0}."
    ),
)
def content_based_recommendations(
    song_title: str,
    request: Request,
    limit: int = Query(default=5, ge=1, le=50),
    weights: Optional[str] = Query(default=None),
):
    parsed_weights = None
    if weights:
        try:
            parsed_weights = json.loads(weights)
            if not isinstance(parsed_weights, dict):
                raise ValueError
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Parametro weights deve ser um JSON valido") from exc

    service = get_service(request)
    try:
        return service.content_based(song_title=song_title, limit=limit, weights=parsed_weights)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post(
    "/recommendations/genre-artist",
    summary="Recomendacao por genero e artista",
    description="Retorna musicas do mesmo genero ou artista, ordenadas por popularidade.",
)
def genre_artist_recommendations(payload: GenreArtistRequest, request: Request):
    service = get_service(request)
    return service.genre_artist(genre=payload.genre, artist=payload.artist, limit=payload.limit)


@app.get(
    "/recommendations/collaborative/{user_id}",
    summary="Filtro colaborativo por co-ocorrencia",
    description=(
        "Usa dados ficticios de interacao para recomendar musicas por co-ocorrencia "
        "(usuarios que ouviram X tambem ouviram Y)."
    ),
)
def collaborative_recommendations(user_id: str, request: Request, limit: int = Query(default=5, ge=1, le=50)):
    service = get_service(request)
    return service.collaborative(user_id=user_id, limit=limit)


@app.post(
    "/recommendations/hybrid",
    summary="Recomendacao hibrida",
    description="Combina scores de conteudo e filtro colaborativo com pesos configuraveis.",
)
def hybrid_recommendations(payload: HybridRequest, request: Request):
    if payload.content_weight + payload.collab_weight <= 0:
        raise HTTPException(status_code=400, detail="A soma dos pesos deve ser maior que zero")

    service = get_service(request)
    return service.hybrid(
        song_title=payload.song_title,
        user_id=payload.user_id,
        content_weight=payload.content_weight,
        collab_weight=payload.collab_weight,
        limit=payload.limit,
    )


@app.get(
    "/recommendations/popular",
    summary="Recomendacao por popularidade",
    description="Retorna musicas populares com filtros opcionais de ano e genero.",
)
def popular_recommendations(
    request: Request,
    year: Optional[int] = None,
    genre: Optional[str] = None,
    limit: int = Query(default=5, ge=1, le=50),
):
    service = get_service(request)
    return service.popular(year=year, genre=genre, limit=limit)
