from __future__ import annotations

from typing import Dict, List, Optional

import pandas as pd

from .config import FEATURES
from .data_loader import (
    build_collaborative_structures,
    build_content_similarity,
    build_scaled_dataframe,
    load_music_dataframe,
    load_or_create_interactions,
    safe_normalize,
)


class RecommendationService:
    def __init__(self) -> None:
        self.df = load_music_dataframe()
        self.scaled_df = build_scaled_dataframe(self.df)
        self.base_similarity = build_content_similarity(self.scaled_df)

        self.title_to_idx = {title: idx for idx, title in enumerate(self.df["Title"].tolist())}

        interactions_df = load_or_create_interactions(self.df)
        self.user_items, self.cooccurrence, self.popularity_counts = build_collaborative_structures(interactions_df)

    def content_based(
        self,
        song_title: str,
        limit: int = 5,
        weights: Optional[Dict[str, float]] = None,
    ) -> list:
        
        if song_title not in self.title_to_idx:
            raise ValueError("Música não encontrada")

        idx = self.title_to_idx[song_title]

        if weights:
            weighted = self.scaled_df[FEATURES].copy()
            for feature, weight in weights.items():
                if feature in weighted.columns:
                    weighted[feature] = weighted[feature] * weight
            similarity = weighted.dot(weighted.T).to_numpy()
        else:
            similarity = self.base_similarity

        scores = list(enumerate(similarity[idx]))
        scores.sort(key=lambda item: item[1], reverse=True)

        top = scores[1 : limit + 1]
        result = self.df.iloc[[i[0] for i in top]][["Title", "Artist"]].copy()
        result["score"] = [float(i[1]) for i in top]
        return result.to_dict(orient="records")

    def genre_artist(self, genre: Optional[str], artist: Optional[str], limit: int = 5) -> list:

        filtered = self.df.copy()

        if genre:
            filtered = filtered[filtered["Genre"].str.contains(genre, case=False, na=False)]

        if artist:
            filtered = filtered[filtered["Artist"].str.contains(artist, case=False, na=False)]

        return (
            filtered.sort_values(by="Popularity", ascending=False)
            .head(limit)[["Title", "Artist", "Popularity"]]
            .to_dict(orient="records")
        )

    def collaborative(self, user_id: str, limit: int = 5) -> List[Dict]:

        liked_items = self.user_items.get(user_id, set())

        candidate_scores: Dict[str, float] = {}
        for item in liked_items:
            for candidate, score in self.cooccurrence.get(item, {}).items():
                if candidate in liked_items:
                    continue
                candidate_scores[candidate] = candidate_scores.get(candidate, 0.0) + float(score)

        if not candidate_scores:
            ranked_popular = sorted(self.popularity_counts.items(), key=lambda x: x[1], reverse=True)[:limit]
            return [{"song": str(song), "score": float(score)} for song, score in ranked_popular]

        ranked = sorted(candidate_scores.items(), key=lambda x: x[1], reverse=True)[:limit]
        return [{"song": song, "score": float(score)} for song, score in ranked]

    def hybrid(
        self,
        song_title: str,
        user_id: str,
        content_weight: float,
        collab_weight: float,
        limit: int,
    ) -> List[Dict]:
        
        content_result = self.content_based(song_title, limit=20)
        collab_result = self.collaborative(user_id, limit=20)

        content_scores = {item["Title"]: float(item["score"]) for item in content_result}
        collab_scores = {item["song"]: float(item["score"]) for item in collab_result}

        content_scores = safe_normalize(content_scores)
        collab_scores = safe_normalize(collab_scores)

        final_scores: Dict[str, float] = {}
        all_songs = set(content_scores) | set(collab_scores)
        for song in all_songs:
            final_scores[song] = (
                content_weight * content_scores.get(song, 0.0) + collab_weight * collab_scores.get(song, 0.0)
            )

        ranked = sorted(final_scores.items(), key=lambda x: x[1], reverse=True)[:limit]
        return [{"song": song, "score": float(score)} for song, score in ranked]

    def popular(
        self,
        year: Optional[int] = None,
        genre: Optional[str] = None,
        limit: int = 5,
    ) -> list:
        
        filtered = self.df.copy()

        if year is not None:
            filtered = filtered[filtered["Year"] == year]

        if genre:
            filtered = filtered[filtered["Genre"].str.contains(genre, case=False, na=False)]

        return (
            filtered.sort_values(by="Popularity", ascending=False)
            .head(limit)[["Title", "Artist", "Popularity"]]
            .to_dict(orient="records")
        )
