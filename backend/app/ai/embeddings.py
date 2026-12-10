
"""
Embedding service for PrepPilot AI.

Text generation: IBM watsonx.ai Granite 4 H Small.
Embeddings: ChromaDB ONNX MiniLM all-MiniLM-L6-v2.
"""

from __future__ import annotations

import asyncio
import logging
import threading
from functools import lru_cache
from pathlib import Path
from typing import Protocol, runtime_checkable

from chromadb.utils.embedding_functions import ONNXMiniLM_L6_V2

logger = logging.getLogger(__name__)

MODEL_NAME = "all-MiniLM-L6-v2"

# backend/app/ai/embeddings.py -> backend/
BACKEND_DIR = Path(__file__).resolve().parents[2]

MODEL_DIR = (
    BACKEND_DIR
    / "models"
    / "onnx"
    / MODEL_NAME
)


@runtime_checkable
class EmbeddingProvider(Protocol):

    @property
    def provider_name(self) -> str:
        ...

    @property
    def model_name(self) -> str:
        ...

    def embed_texts(
        self,
        texts: list[str],
    ) -> list[list[float]]:
        ...


class _ProjectONNXMiniLM(ONNXMiniLM_L6_V2):
    """Use a project-local directory for the ONNX model."""

    DOWNLOAD_PATH = MODEL_DIR


class LocalEmbeddingProvider:
    """Local MiniLM embeddings using ONNX Runtime."""

    def __init__(self) -> None:
        logger.info(
            "Initializing ONNX MiniLM model. Model directory: %s",
            MODEL_DIR,
        )

        self._embedding_function = _ProjectONNXMiniLM()
        self._lock = threading.Lock()

        logger.info("ONNX MiniLM provider initialized.")

    @property
    def provider_name(self) -> str:
        return "local_onnx_minilm"

    @property
    def model_name(self) -> str:
        return MODEL_NAME

    def embed_texts(
        self,
        texts: list[str],
    ) -> list[list[float]]:

        if not texts:
            return []

        # Protect first-time model download and inference.
        with self._lock:
            embeddings = self._embedding_function(texts)

        return [
            [float(value) for value in embedding]
            for embedding in embeddings
        ]


@lru_cache(maxsize=1)
def get_embedding_provider() -> EmbeddingProvider:
    logger.info(
        "Using ONNX embeddings: %s",
        MODEL_NAME,
    )

    return LocalEmbeddingProvider()


async def embed_texts_async(
    texts: list[str],
) -> list[list[float]]:

    if not texts:
        return []

    provider = get_embedding_provider()

    return await asyncio.to_thread(
        provider.embed_texts,
        texts,
    )
