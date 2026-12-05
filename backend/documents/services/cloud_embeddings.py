from threading import Lock

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
_model = None
_lock = Lock()


def generate_cloud_embeddings(texts):
    global _model
    if not texts:
        return []
    with _lock:
        if _model is None:
            from fastembed import TextEmbedding
            _model = TextEmbedding(model_name=MODEL_NAME, threads=1)
        result = []
        for embedding in _model.embed(texts, batch_size=4):
            if len(embedding) != 384:
                raise RuntimeError("Unexpected embedding dimension")
            result.append(embedding.tolist())
        return result
