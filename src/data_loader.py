from __future__ import annotations

from itertools import combinations
from typing import Dict, Set

import numpy as np
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import MinMaxScaler

from .config import COLUMN_RENAMES, DATA_FILE, FEATURES, INTERACTIONS_FILE


def load_music_dataframe() -> pd.DataFrame:
    df = pd.read_csv(DATA_FILE)
    df = df.rename(columns=COLUMN_RENAMES)

    return df


def build_scaled_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    scaled_df = df.copy()
    scaler = MinMaxScaler()
    scaled_df[FEATURES] = scaler.fit_transform(scaled_df[FEATURES])
    return scaled_df


def build_content_similarity(scaled_df: pd.DataFrame) -> np.ndarray:
    return cosine_similarity(scaled_df[FEATURES])


def load_or_create_interactions(df: pd.DataFrame, users_count: int = 20, samples_per_user: int = 10) -> pd.DataFrame:
    if INTERACTIONS_FILE.exists():
        interactions_df = pd.read_csv(INTERACTIONS_FILE)
        required = {"user", "item", "rating"}
        if required.issubset(interactions_df.columns):
            return interactions_df

    rng = np.random.default_rng(seed=42)
    users = [f"user_{i}" for i in range(1, users_count + 1)]
    songs = df["Title"].tolist()

    interactions = []
    sample_size = min(samples_per_user, len(songs))
    for user in users:
        sampled = rng.choice(songs, size=sample_size, replace=False)
        for song in sampled:
            interactions.append((user, song, int(rng.integers(1, 6))))

    interactions_df = pd.DataFrame(interactions, columns=["user", "item", "rating"])
    interactions_df.to_csv(INTERACTIONS_FILE, index=False)
    return interactions_df


def build_collaborative_structures(
    interactions_df: pd.DataFrame,
) -> tuple[Dict[str, Set[str]], Dict[str, Dict[str, int]], dict]:
    user_items: Dict[str, Set[str]] = {}
    for user, group in interactions_df.groupby("user"):
        user_items[str(user)] = set(group["item"].tolist())

    cooccurrence: Dict[str, Dict[str, int]] = {}
    for items in user_items.values():
        for left, right in combinations(sorted(items), 2):
            cooccurrence.setdefault(str(left), {})
            cooccurrence.setdefault(str(right), {})
            cooccurrence[str(left)][str(right)] = cooccurrence[str(left)].get(str(right), 0) + 1
            cooccurrence[str(right)][str(left)] = cooccurrence[str(right)].get(str(left), 0) + 1

    popularity_counts = interactions_df["item"].value_counts().to_dict()

    return user_items, cooccurrence, popularity_counts


def safe_normalize(scores: dict) -> dict:
    if not scores:
        return {}

    values = np.array(list(scores.values()), dtype=float)
    min_v, max_v = values.min(), values.max()
    if np.isclose(max_v, min_v):
        return {key: 1.0 for key in scores}

    return {key: float((value - min_v) / (max_v - min_v)) for key, value in scores.items()}
