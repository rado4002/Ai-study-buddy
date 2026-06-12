import builtins

import pytest

from services import embeddings
from services.embeddings import EmbeddingError, embed_query, embed_text, embed_texts


class FakeModel:
    def encode(self, texts, convert_to_numpy=True):
        return [[float(len(text)), 1.0] for text in texts]


def test_empty_text_rejected():
    with pytest.raises(EmbeddingError, match="empty text"):
        embed_text("   ")


def test_empty_text_list_rejected():
    with pytest.raises(EmbeddingError, match="empty text list"):
        embed_texts([])


def test_embedding_output_shape_and_type(monkeypatch):
    monkeypatch.setattr(embeddings, "load_embedding_model", lambda model_name: FakeModel())

    vectors = embed_texts(["alpha", "beta"])

    assert vectors == [[5.0, 1.0], [4.0, 1.0]]
    assert all(isinstance(value, float) for vector in vectors for value in vector)
    assert embed_query("question") == [8.0, 1.0]


def test_model_import_error_is_clear(monkeypatch):
    original_import = builtins.__import__

    def fake_import(name, *args, **kwargs):
        if name == "sentence_transformers":
            raise ImportError("missing")
        return original_import(name, *args, **kwargs)

    embeddings.load_embedding_model.cache_clear()
    monkeypatch.setattr(builtins, "__import__", fake_import)

    with pytest.raises(EmbeddingError, match="sentence-transformers is not installed"):
        embeddings.load_embedding_model("test-model")

    embeddings.load_embedding_model.cache_clear()
