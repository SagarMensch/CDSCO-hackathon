from app.core.config import get_settings


class RerankerEngine:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._model = None
        return cls._instance

    def _ensure_model(self):
        if self._model is None:
            from sentence_transformers import CrossEncoder
            settings = get_settings()
            self._model = CrossEncoder(settings.RERANKER_MODEL_NAME, device="cuda")

    def rerank(self, query: str, documents: list[str], top_k: int = 8) -> list[tuple[int, float]]:
        self._ensure_model()
        pairs = [(query, doc) for doc in documents]
        scores = self._model.predict(pairs)
        ranked = sorted(enumerate(scores), key=lambda x: x[1], reverse=True)
        return ranked[:top_k]

    def compute_similarity(self, text_a: str, text_b: str) -> float:
        self._ensure_model()
        score = self._model.predict([(text_a, text_b)])
        return float(score[0])
