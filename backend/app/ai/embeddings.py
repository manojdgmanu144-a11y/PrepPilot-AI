
"""
Embedding service for PrepPilot AI.

Text generation: IBM watsonx.ai Granite 4 H Small.
Embeddings: sentence-transformers all-MiniLM-L6-v2.
"""

from __future__ import annotations

import asyncio
import logging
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
    """Local embeddings using the MiniLM model."""

    def __init__(self) -> None:
        from sentence_transformers import SentenceTransformer

        complete_snapshots = []

        if MODEL_CACHE.exists():
            snapshots = [
                folder
                for folder in MODEL_CACHE.iterdir()
                if folder.is_dir()
            ]

            complete_snapshots = [
                folder
                for folder in snapshots
                if (folder / "modules.json").is_file()
                and (folder / "config.json").is_file()
                and (
                    (folder / "model.safetensors").is_file()
                    or (folder / "pytorch_model.bin").is_file()
                )
            ]

        if complete_snapshots:
            model_path = complete_snapshots[0]

            logger.info(
                "Loading MiniLM from cache: %s",
                model_path,
            )

            self._model = SentenceTransformer(
                str(model_path),
                local_files_only=True,
                device="cpu",
            )

        else:
            logger.info(
                "MiniLM cache not found. Downloading public model: %s",
                MODEL_NAME,
            )

            self._model = SentenceTransformer(
                f"sentence-transformers/{MODEL_NAME}",
                device="cpu",
            )

        logger.info("Local MiniLM model loaded successfully.")

    @property
    def provider_name(self) -> str:
        return "local_sentence_transformers"

    @property
    def model_name(self) -> str:
        return MODEL_NAME

    def embed_texts(
        self,
        texts: list[str],
    ) -> list[list[float]]:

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
    logger.info(
        "Using local embeddings: sentence-transformers/%s",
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
