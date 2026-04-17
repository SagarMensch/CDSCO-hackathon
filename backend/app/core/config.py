from enum import Enum
from functools import lru_cache

from pydantic_settings import BaseSettings


class AppEnvironment(str, Enum):
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"


class Settings(BaseSettings):
    APP_NAME: str = "CDSCO RegIntel"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: AppEnvironment = AppEnvironment.DEVELOPMENT
    DEBUG: bool = False

    DATABASE_URL: str = "postgresql+asyncpg://regintel:AIKosh%402026@127.0.0.1:5432/cdsco_regintel"
    DATABASE_URL_SYNC: str = "postgresql://regintel:AIKosh%402026@127.0.0.1:5432/cdsco_regintel"
    DB_POOL_SIZE: int = 20
    DB_MAX_OVERFLOW: int = 10

    REDIS_URL: str = "redis://:AIKosh%402026@127.0.0.1:6379/0"
    CELERY_BROKER_URL: str = "redis://:AIKosh%402026@127.0.0.1:6379/1"

    MINIO_ENDPOINT: str = "127.0.0.1:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    MINIO_BUCKET_RAW: str = "raw-documents"
    MINIO_BUCKET_ANON: str = "anonymised-documents"
    MINIO_SECURE: bool = False

    QDRANT_MODE: str = "embedded"
    QDRANT_HOST: str = "127.0.0.1"
    QDRANT_PORT: int = 6333
    QDRANT_API_KEY: str = ""
    QDRANT_STORAGE_PATH: str = "./qdrant_storage"
    QDRANT_COLLECTION_DOCS: str = "regulatory_docs"
    QDRANT_COLLECTION_SAE: str = "sae_embeddings"

    VAULT_ADDR: str = "http://127.0.0.1:8200"
    VAULT_TOKEN: str = ""

    JWT_SECRET_KEY: str = "AIKosh@2026-jwt-secret-regintel"
    JWT_ALGORITHM: str = "RS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    JWT_REFRESH_TOKEN_EXPIRE_HOURS: int = 8

    ARGON2_TIME_COST: int = 3
    ARGON2_MEMORY_COST: int = 65536
    ARGON2_PARALLELISM: int = 4

    RATE_LIMIT_PER_MINUTE: int = 100

    LLM_MODEL_PATH: str = "/models/llama-3.1-8b-q4_k_m.gguf"
    LLM_N_CTX: int = 4096
    LLM_N_GPU_LAYERS: int = -1
    LLM_MAX_BATCH_SIZE: int = 8

    EMBEDDING_MODEL_NAME: str = "BAAI/bge-m3"
    EMBEDDING_DIMENSION: int = 1024
    EMBEDDING_BATCH_SIZE: int = 64

    RERANKER_MODEL_NAME: str = "BAAI/bge-reranker-v2-m3"

    SPACY_MODEL: str = "en_core_web_trf"
    SPACY_CUSTOM_MODEL: str = "en_medical_ner_custom"

    HNSW_M: int = 32
    HNSW_EF_CONSTRUCT: int = 200
    HNSW_EF_SEARCH: int = 100
    RRF_K: int = 60
    RAG_TOP_K_DENSE: int = 20
    RAG_TOP_K_SPARSE: int = 20
    RAG_TOP_K_STRUCTURED: int = 10
    RAG_FINAL_CHUNKS: int = 8

    CHUNK_TARGET_TOKENS: int = 512
    CHUNK_OVERLAP_TOKENS: int = 64

    SAE_DUPLICATE_THRESHOLD: float = 0.92
    SAE_REVIEW_THRESHOLD: float = 0.75
    SAE_K_ANONYMITY: int = 5

    PII_CONFIDENCE_THRESHOLD: float = 0.7

    CORS_ORIGINS: list[str] = ["https://localhost"]

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "case_sensitive": True}


@lru_cache
def get_settings() -> Settings:
    return Settings()
