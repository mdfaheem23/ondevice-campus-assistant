"""Search over the document's chunks. Qdrant runs inside this process: no server, nothing leaves the laptop."""
import hashlib
import json

import numpy as np
from fastembed import SparseTextEmbedding
from qdrant_client import QdrantClient, models

from campus_rag.config import MODELS


class VectorStore:
    def __init__(self, embedder, passages, collection="docs", dim=384):
        self.client = QdrantClient(":memory:")
        self.collection = collection
        self.bm25 = SparseTextEmbedding("Qdrant/bm25", cache_dir=str(MODELS))
        self.client.create_collection(
            collection_name=collection,
            vectors_config={"dense": models.VectorParams(size=dim, distance=models.Distance.COSINE)},
            sparse_vectors_config={"sparse": models.SparseVectorParams(modifier=models.Modifier.IDF)},
        )
        self.load(embedder, passages)

    def load(self, embedder, path):
        raw = path.read_bytes()
        records = json.loads(raw)
        texts = [r["embed_text"] for r in records]

        # Embedding every chunk takes a while, so keep the vectors. The hash in the
        # name means changed chunks are embedded again instead of using old vectors.
        saved = path.with_name(f"{path.stem}-{hashlib.sha256(raw).hexdigest()[:12]}.npy")
        if saved.exists():
            vectors = np.load(saved)
        else:
            print(f"Indexing {len(texts)} passages (first run only)...", flush=True)
            vectors = np.array(embedder.embed(texts), dtype=np.float32)
            np.save(saved, vectors)

        self.client.upsert(collection_name=self.collection, points=[
            models.PointStruct(
                id=i,
                vector={"dense": vector.tolist(), "sparse": models.SparseVector(**sparse.as_object())},
                payload=record,
            ) for i, (record, vector, sparse) in enumerate(zip(records, vectors, self.bm25.embed(texts)))
        ])

    def search(self, query, query_vector, k=3, retrieval="hybrid"):
        if retrieval == "dense":   # meaning only
            hits = self.client.query_points(self.collection, query=query_vector, using="dense", limit=k).points
        else:                      # meaning + exact words, merged by rank (RRF)
            s = next(self.bm25.query_embed(query))
            hits = self.client.query_points(
                collection_name=self.collection,
                prefetch=[
                    models.Prefetch(query=query_vector, using="dense", limit=20),
                    models.Prefetch(query=models.SparseVector(indices=s.indices.tolist(), values=s.values.tolist()),
                                    using="sparse", limit=20),
                ],
                query=models.FusionQuery(fusion=models.Fusion.RRF),
                limit=k,
            ).points
        return [{**h.payload, "score": h.score} for h in hits]

    def close(self):
        self.client.close()
