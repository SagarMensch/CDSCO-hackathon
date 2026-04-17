from app.core.config import get_settings


class EmbeddingEngine:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._model = None
        return cls._instance

    def _ensure_model(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer
            settings = get_settings()
            self._model = SentenceTransformer(
                settings.EMBEDDING_MODEL_NAME,
                device="cuda",
            )

    def embed_single(self, text: str) -> list[float]:
        self._ensure_model()
        embedding = self._model.encode([text], normalize_embeddings=True)
        return embedding[0].tolist()

    def embed_batch(self, texts: list[str], batch_size: int | None = None) -> list[list[float]]:
        self._ensure_model()
        settings = get_settings()
        bs = batch_size or settings.EMBEDDING_BATCH_SIZE
        embeddings = self._model.encode(
            texts,
            batch_size=bs,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return embeddings.tolist()
