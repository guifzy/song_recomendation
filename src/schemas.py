from typing import Optional

from pydantic import BaseModel, Field


class GenreArtistRequest(BaseModel):
    genre: Optional[str] = Field(default=None, examples=["pop"])
    artist: Optional[str] = Field(default=None, examples=["Adele"])
    limit: int = Field(default=5, ge=1, le=50)


class HybridRequest(BaseModel):
    song_title: str = Field(examples=["Hey, Soul Sister"])
    user_id: str = Field(examples=["user_1"])
    content_weight: float = Field(default=0.7, ge=0.0, le=1.0)
    collab_weight: float = Field(default=0.3, ge=0.0, le=1.0)
    limit: int = Field(default=5, ge=1, le=50)
