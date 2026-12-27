"""Turns text into vectors, on the CPU. Same model as Business RAG, run through ONNX so PyTorch isn't needed."""
from fastembed import TextEmbedding

from campus_rag.config import MODELS


class Embedder:
    def __init__(self, model_name="BAAI/bge-small-en-v1.5"):
        self.model = TextEmbedding(model_name, cache_dir=str(MODELS))

    def embed_query(self, query):
        return next(self.model.query_embed(query)).tolist()

    def embed(self, texts):
        return [v.tolist() for v in self.model.embed(texts, batch_size=16)]
