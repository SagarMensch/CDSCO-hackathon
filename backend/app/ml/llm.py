from app.core.config import get_settings


class LLSEngine:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._model = None
        return cls._instance

    def _ensure_model(self):
        if self._model is None:
            from llama_cpp import Llama
            settings = get_settings()
            self._model = Llama(
                model_path=settings.LLM_MODEL_PATH,
                n_ctx=settings.LLM_N_CTX,
                n_gpu_layers=settings.LLM_N_GPU_LAYERS,
                verbose=settings.DEBUG,
            )

    def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        max_tokens: int = 1024,
        temperature: float = 0.1,
        stop: list[str] | None = None,
    ) -> str:
        self._ensure_model()
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        default_stop = ["[/INST]", "[INST]", "<|eot_id|>"]
        response = self._model.create_chat_completion(
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
            stop=stop or default_stop,
        )
        return response["choices"][0]["message"]["content"]

    def classify_sae(self, narrative: str) -> dict:
        system_prompt = (
            "You are a pharmacovigilance expert. Classify the following SAE narrative. "
            "Return JSON with keys: outcome, causality, meddra_pt, meddra_soc, "
            "severity_label, severity_confidence, relatedness. "
            "Outcome must be one of: DEATH, DISABILITY, HOSPITALIZATION, "
            "LIFE_THREATENING, CONGENITAL, OTHER. "
            "Causality must be one of: Certain, Probable, Possible, Unlikely, Unclassifiable. "
            "severity_confidence must be a float between 0 and 1."
        )
        response = self.generate(
            prompt=f"SAE Narrative:\n{narrative}",
            system_prompt=system_prompt,
            temperature=0.05,
        )
        import json
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            return {
                "outcome": "OTHER",
                "causality": "Unclassifiable",
                "meddra_pt": None,
                "meddra_soc": None,
                "severity_label": "UNKNOWN",
                "severity_confidence": 0.0,
                "relatedness": None,
                "raw_response": response,
            }

    def check_pii_contextual(self, text: str) -> list[dict]:
        system_prompt = (
            "Identify any remaining PII/PHI in the following text. "
            "Return a JSON array of objects with keys: entity_type, text, confidence. "
            "If no PII found, return an empty array."
        )
        response = self.generate(
            prompt=text,
            system_prompt=system_prompt,
            temperature=0.0,
        )
        import json
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            return []

    def answer_with_citations(self, question: str, context_chunks: list[str]) -> dict:
        context = "\n\n---\n\n".join(
            f"[Source {i+1}]: {chunk}" for i, chunk in enumerate(context_chunks)
        )
        system_prompt = (
            "You are a CDSCO regulatory affairs assistant. Answer the question using ONLY "
            "the provided context. Cite sources using [Source N] format. "
            "If you cannot answer from the context, say so. "
            "Return JSON with keys: answer, confidence (0-1), requires_review (boolean). "
            "Set requires_review=true if confidence < 0.75."
        )
        prompt = f"Context:\n{context}\n\nQuestion: {question}"
        response = self.generate(prompt=prompt, system_prompt=system_prompt, max_tokens=2048)
        import json
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            return {
                "answer": response,
                "confidence": 0.5,
                "requires_review": True,
            }
