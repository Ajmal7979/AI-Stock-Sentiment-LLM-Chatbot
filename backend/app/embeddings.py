# embeddings wrapper using sentence-transformers
from sentence_transformers import SentenceTransformer
import numpy as np

# model will download the first time run
EMB_MODEL = SentenceTransformer("all-MiniLM-L6-v2")

def embed_texts(texts: list) -> np.ndarray:
    """
    Input: list of strings
    Output: numpy array of shape (len(texts), dim)
    """
    embs = EMB_MODEL.encode(texts, show_progress_bar=False, convert_to_numpy=True)
    return embs
