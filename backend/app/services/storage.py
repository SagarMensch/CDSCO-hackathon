import io
import uuid

from minio import Minio
from minio.error import S3Error

from app.core.config import get_settings


class StorageService:
    def __init__(self):
        settings = get_settings()
        self._client = Minio(
            endpoint=settings.MINIO_ENDPOINT,
            access_key=settings.MINIO_ACCESS_KEY,
            secret_key=settings.MINIO_SECRET_KEY,
            secure=settings.MINIO_SECURE,
        )
        self._raw_bucket = settings.MINIO_BUCKET_RAW
        self._anon_bucket = settings.MINIO_BUCKET_ANON
        self._ensure_buckets()

    def _ensure_buckets(self):
        for bucket in [self._raw_bucket, self._anon_bucket]:
            if not self._client.bucket_exists(bucket):
                self._client.make_bucket(bucket)

    def upload_raw(self, file_data: bytes, doc_id: uuid.UUID, filename: str) -> str:
        object_name = f"{doc_id}/{filename}"
        self._client.put_object(
            self._raw_bucket,
            object_name,
            io.BytesIO(file_data),
            length=len(file_data),
        )
        return f"{self._raw_bucket}/{object_name}"

    def upload_anonymised(self, file_data: bytes, doc_id: uuid.UUID, filename: str) -> str:
        object_name = f"{doc_id}/{filename}"
        self._client.put_object(
            self._anon_bucket,
            object_name,
            io.BytesIO(file_data),
            length=len(file_data),
        )
        return f"{self._anon_bucket}/{object_name}"

    def download_raw(self, object_path: str) -> bytes:
        bucket, _, key = object_path.partition("/")
        response = self._client.get_object(bucket, key)
        data = response.read()
        response.close()
        response.release_conn()
        return data

    def delete_object(self, object_path: str) -> None:
        bucket, _, key = object_path.partition("/")
        self._client.remove_object(bucket, key)
