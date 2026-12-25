"""Metin gömme (embedding) katmanı.

`Embedder` protokolü retrieval kodunun bağımlı olduğu arayüzdür; somut model
(`SentenceTransformerEmbedder`) dışarıdan enjekte edilir. Böylece model değişimi
ve testlerde sahte model kullanımı kodu değiştirmeden yapılır.
"""
from __future__ import annotations

import threading

from collections.abc import Callable, Sequence
from typing import Any, Protocol, runtime_checkable

import numpy as np

from recipe_assistant import config

__all__ = ["Embedder", "SentenceTransformerEmbedder", "prefixes_for"]


@runtime_checkable
class Embedder(Protocol):
    """Sorgu ve belge metinlerini L2-normalize vektörlere çeviren arayüz."""

    @property
    def model_id(self) -> str:
        """Modelin Hugging Face kimliği (ör. 'BAAI/bge-m3')."""
        ...

    @property
    def dim(self) -> int:
        """Vektör boyutu."""
        ...

    def encode_queries(self, texts: Sequence[str]) -> np.ndarray:
        """Kullanıcı sorgularını (n, dim) float32 dizisine çevirir."""
        ...

    def encode_documents(self, texts: Sequence[str]) -> np.ndarray:
        """Tarif temsillerini (n, dim) float32 dizisine çevirir."""
        ...


def prefixes_for(model_id: str) -> tuple[str, str]:
    """Modelin beklediği (sorgu, belge) öneklerini döner; e5 ailesi 'query: '/'passage: ' ister."""
    return ("query: ", "passage: ") if "e5" in model_id.lower() else ("", "")


def _load_sentence_transformer(model_id: str, device: str | None) -> Any:
    """Modeli yükler; dosyalar proje içindeki `models/` klasörüne indirilir (git dışı)."""
    from sentence_transformers import SentenceTransformer  # ağır içe aktarma yalnızca gerektiğinde

    model = SentenceTransformer(model_id, device=device, cache_folder=str(config.MODELS_DIR))
    model.max_seq_length = min(model.max_seq_length or config.EMBEDDING_MAX_TOKENS, config.EMBEDDING_MAX_TOKENS)
    return model


class SentenceTransformerEmbedder:
    """sentence-transformers tabanlı `Embedder` uygulaması.

    Model ilk `encode_*` çağrısında yüklenir (tembel). Testler için `model` ya da `loader`
    enjekte edilebilir; böylece ağ erişimi ve GPU olmadan çalışır.
    """

    def __init__(
        self,
        model_id: str | None = None,
        *,
        model: Any | None = None,
        loader: Callable[[str, str | None], Any] = _load_sentence_transformer,
        device: str | None = None,
        batch_size: int = 32,
    ) -> None:
        self._model_id = model_id or config.embedding_model()
        self._model = model
        self._loader = loader
        self._device = device
        self._batch_size = batch_size
        self._query_prefix, self._doc_prefix = prefixes_for(self._model_id)
        self._lock = threading.Lock()  # web API'de eşzamanlı istekler: model yükleme ve kodlama sırayla

    @property
    def model_id(self) -> str:
        """Modelin Hugging Face kimliği."""
        return self._model_id

    @property
    def dim(self) -> int:
        """Vektör boyutu (modeli gerekirse yükler)."""
        return int(self._get_model().get_sentence_embedding_dimension())

    def encode_queries(self, texts: Sequence[str]) -> np.ndarray:
        """Sorguları modelin sorgu önekiyle kodlar."""
        return self._encode([self._query_prefix + t for t in texts])

    def encode_documents(self, texts: Sequence[str]) -> np.ndarray:
        """Belgeleri modelin belge önekiyle kodlar."""
        return self._encode([self._doc_prefix + t for t in texts])

    def _get_model(self) -> Any:
        if self._model is None:
            self._model = self._loader(self._model_id, self._device)
        return self._model

    def _encode(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, self.dim), dtype=np.float32)
        with self._lock:
            vecs = self._get_model().encode(texts, batch_size=self._batch_size, normalize_embeddings=True,
                                            convert_to_numpy=True, show_progress_bar=False)
        return np.asarray(vecs, dtype=np.float32)
