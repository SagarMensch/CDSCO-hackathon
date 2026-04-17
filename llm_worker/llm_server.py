import argparse

import uvicorn
from llama_cpp import Llama


class LLMServer:
    def __init__(self, model_path: str, n_ctx: int = 4096, n_gpu_layers: int = -1, host: str = "0.0.0.0", port: int = 8001):
        self.model_path = model_path
        self.n_ctx = n_ctx
        self.n_gpu_layers = n_gpu_layers
        self.host = host
        self.port = port
        self.model = None

    def load_model(self):
        self.model = Llama(
            model_path=self.model_path,
            n_ctx=self.n_ctx,
            n_gpu_layers=self.n_gpu_layers,
            verbose=False,
        )

    def start(self):
        from fastapi import FastAPI
        from pydantic import BaseModel

        app = FastAPI(title="LLM Worker", version="1.0.0")

        class GenerateRequest(BaseModel):
            prompt: str
            system_prompt: str | None = None
            max_tokens: int = 1024
            temperature: float = 0.1

        class GenerateResponse(BaseModel):
            text: str
            tokens_used: int

        @app.on_event("startup")
        async def startup():
            self.load_model()

        @app.post("/generate", response_model=GenerateResponse)
        async def generate(request: GenerateRequest):
            messages = []
            if request.system_prompt:
                messages.append({"role": "system", "content": request.system_prompt})
            messages.append({"role": "user", "content": request.prompt})

            response = self.model.create_chat_completion(
                messages=messages,
                max_tokens=request.max_tokens,
                temperature=request.temperature,
            )
            text = response["choices"][0]["message"]["content"]
            tokens_used = response["usage"]["total_tokens"]
            return GenerateResponse(text=text, tokens_used=tokens_used)

        @app.get("/health")
        async def health():
            return {"status": "healthy", "model_loaded": self.model is not None}

        uvicorn.run(app, host=self.host, port=self.port)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="CDSCO RegIntel LLM Worker")
    parser.add_argument("--model", required=True, help="Path to GGUF model file")
    parser.add_argument("--ctx", type=int, default=4096, help="Context window size")
    parser.add_argument("--gpu-layers", type=int, default=-1, help="Number of GPU layers")
    parser.add_argument("--host", default="0.0.0.0", help="Host to bind")
    parser.add_argument("--port", type=int, default=8001, help="Port to bind")
    args = parser.parse_args()

    server = LLMServer(
        model_path=args.model,
        n_ctx=args.ctx,
        n_gpu_layers=args.gpu_layers,
        host=args.host,
        port=args.port,
    )
    server.start()
