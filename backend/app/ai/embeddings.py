
"""
Embedding service for PrepPilot AI.

Text generation: IBM watsonx.ai Granite 4 H Small.
Embeddings: locally cached sentence-transformers all-MiniLM-L6-v2.
"""

from __future__ import annotations

import asyncio
import logging
import os
from functools import lru_cache
from pathlib import Path
from typing import Protocol, runtime_checkable

logger = logging.getLogger(__name__)

MODEL_NAME = "all-MiniLM-L6-v2"
MODEL_CACHE = (
    Path.home()
    / ".cache"
    / "huggingface"
    / "hub"
    / "models--sentence-transformers--all-MiniLM-L6-v2"
    / "snapshots"
)


@runtime_checkable
class EmbeddingProvider(Protocol):
    @property
    def provider_name(self) -> str:
        ...

    @property
    def model_name(self) -> str:
        ...

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        ...


class LocalEmbeddingProvider:
    """Local embeddings using the cached MiniLM model."""

    def __init__(self) -> None:
        from sentence_transformers import SentenceTransformer

        if not MODEL_CACHE.exists():
            raise FileNotFoundError(
                f"Local model cache not found: {MODEL_CACHE}"
            )

        snapshots = [
            folder for folder in MODEL_CACHE.iterdir()
            if folder.is_dir()
        ]

        complete_snapshots = [
            folder for folder in snapshots
            if (folder / "modules.json").is_file()
            and (folder / "config.json").is_file()
            and (
                (folder / "model.safetensors").is_file()
                or (folder / "pytorch_model.bin").is_file()
            )
        ]

        if not complete_snapshots:
            raise FileNotFoundError(
                "No complete MiniLM model snapshot was found."
            )

        model_path = complete_snapshots[0]

        logger.info(
            "Loading MiniLM from local cache: %s",
            model_path,
        )

        self._model = SentenceTransformer(
            str(model_path),
            local_files_only=True,
        )

        logger.info("Local MiniLM model loaded successfully.")

    @property
    def provider_name(self) -> str:
        return "local_sentence_transformers"

    @property
    def model_name(self) -> str:
        return MODEL_NAME

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []

        embeddings = self._model.encode(
            texts,
            show_progress_bar=False,
            convert_to_numpy=True,
            normalize_embeddings=True,
        )

        return embeddings.tolist()


@lru_cache(maxsize=1)
def get_embedding_provider() -> EmbeddingProvider:
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"

    logger.info(
        "Using offline local embeddings: sentence-transformers/%s",
        MODEL_NAME,
    )

    return LocalEmbeddingProvider()


async def embed_texts_async(
    texts: list[str],
) -> list[list[float]]:
    provider = get_embedding_provider()

    return await asyncio.to_thread(
        provider.embed_texts,
        texts,
    )
