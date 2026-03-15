import traceback

from app.utils.pdf.extractor import extract_text, extract_text_from_bytes
from app.core.redis import cache_to_redis, sort_by_keys
from app.core.embedding import generate_embeddings_to_redis


class DocumentIngestionService:

    def __init__(self, redis_client, embedder):
        self.redis_client = redis_client
        self.embedder = embedder

    def ingest_pdf_from_url(self, user_id: str, download_url: str):
        """
        Process PDF from URL and generate embeddings
        """

        try:
            # Extract text from PDF
            extracted_text = extract_text(download_url)

            # Cache extracted text in Redis
            cache_to_redis(self.redis_client, extracted_text, user_id)

            # Get sorted keys
            keys = sort_by_keys(user_id, self.redis_client)

            # Generate embeddings
            res = generate_embeddings_to_redis(
                self.redis_client,
                keys,
                user_id,
                self.embedder
            )

            return {
                "status": "success",
                "message": res
            }

        except Exception as exc:
            print(exc)
            traceback.print_exc()

            return {
                "status": "error",
                "message": "error"
            }
        
    def ingest_pdf_from_bytes(self, user_id: str, pdf_bytes: bytes):
        """Ingest uploaded PDF"""

        try:
            extracted_text = extract_text_from_bytes(pdf_bytes)

            cache_to_redis(self.redis_client, extracted_text, user_id)

            keys = sort_by_keys(user_id, self.redis_client)

            res = generate_embeddings_to_redis(
                self.redis_client,
                keys,
                user_id,
                self.embedder
            )

            return res

        except Exception as exc:
            print(exc)
            traceback.print_exc()
            raise exc