"""Embedder birim testleri: gerçek model indirilmez, sahte model enjekte edilir."""
import numpy as np
import pytest

from recipe_assistant import config
from recipe_assistant.embedding import Embedder, SentenceTransformerEmbedder, prefixes_for


class FakeModel:
    """SentenceTransformer'ın kullandığımız yüzeyi: encode + get_sentence_embedding_dimension."""

    def __init__(self, dim: int = 4):
        self.dim = dim
        self.calls: list[tuple[list[str], dict]] = []

    def encode(self, texts, **kwargs):
        self.calls.append((list(texts), kwargs))
        return np.ones((len(texts), self.dim), dtype=np.float32)

    def get_sentence_embedding_dimension(self) -> int:
        return self.dim


@pytest.mark.parametrize("model_id, q, p", [
    ("intfloat/multilingual-e5-base", "query: ", "passage: "),
    ("intfloat/multilingual-e5-large", "query: ", "passage: "),
    ("BAAI/bge-m3", "", ""),
])
def test_prefixes_for(model_id, q, p):
    assert prefixes_for(model_id) == (q, p)


def test_e5_prefixes_are_applied_and_vectors_normalized():
    fake = FakeModel()
    e = SentenceTransformerEmbedder("intfloat/multilingual-e5-base", model=fake)
    out = e.encode_queries(["domates"])
    e.encode_documents(["Menemen"])
    assert fake.calls[0][0] == ["query: domates"]
    assert fake.calls[1][0] == ["passage: Menemen"]
    assert fake.calls[0][1]["normalize_embeddings"] is True
    assert out.shape == (1, 4)


def test_model_id_dim_and_protocol():
    e = SentenceTransformerEmbedder("BAAI/bge-m3", model=FakeModel(dim=8))
    assert isinstance(e, Embedder)
    assert (e.model_id, e.dim) == ("BAAI/bge-m3", 8)
    assert e.encode_documents([]).shape == (0, 8)


def test_model_is_loaded_lazily(monkeypatch):
    loaded = []

    def fake_loader(model_id: str, device: str | None) -> FakeModel:
        loaded.append((model_id, device))
        return FakeModel()

    e = SentenceTransformerEmbedder("BAAI/bge-m3", loader=fake_loader, device="cpu")
    assert loaded == []  # oluşturmak modeli indirmez/yüklemez
    e.encode_queries(["x"])
    e.encode_queries(["y"])
    assert loaded == [("BAAI/bge-m3", "cpu")]


def test_default_model_comes_from_config(monkeypatch):
    monkeypatch.setenv("EMBEDDING_MODEL", "intfloat/multilingual-e5-large")
    assert config.embedding_model() == "intfloat/multilingual-e5-large"
    monkeypatch.delenv("EMBEDDING_MODEL")
    assert config.embedding_model() == config.DEFAULT_EMBEDDING_MODEL
    assert config.MODELS_DIR == config.ROOT / "models"
