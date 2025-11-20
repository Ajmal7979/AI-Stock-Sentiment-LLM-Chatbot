# FAISS wrapper (in-memory). Save metadata list to python pickle if needed.
import faiss
import numpy as np
from typing import List, Tuple, Any

class FaissStore:
    def __init__(self, dim: int):
        self.dim = dim
        self.index = faiss.IndexFlatL2(dim)
        self.metadatas = []  # list of dicts aligned with vectors

    def add(self, vectors: np.ndarray, metadatas: List[dict]):
        assert vectors.shape[1] == self.dim
        self.index.add(vectors.astype('float32'))
        self.metadatas.extend(metadatas)

    def query(self, vector: np.ndarray, k: int = 5) -> List[Tuple[dict, float]]:
        D, I = self.index.search(np.array([vector]).astype('float32'), k)
        results = []
        for dist, idx in zip(D[0], I[0]):
            if idx == -1:
                continue
            results.append((self.metadatas[idx], float(dist)))
        return results

# single global store (simple for MVP)
FAISS_STORE = None

def init_store(dim: int):
    global FAISS_STORE
    FAISS_STORE = FaissStore(dim)
