import os
import uuid
import logging
from datetime import datetime

from app.utils.pdf.extractor import extract_text_from_bytes, extract_headings_from_pdf
from app.core.redis import cache_to_redis, sort_by_keys
from app.core.embedding import generate_embeddings_to_redis
from app.db.mongo_service import MongoService


logger = logging.getLogger(__name__)


class DocumentIngestionService:

    def __init__(self, redis_client, embedder):
        self.redis_client = redis_client
        self.embedder = embedder
        self.mongo = MongoService()

        self.upload_folder = "documents"
        os.makedirs(self.upload_folder, exist_ok=True)

        logger.info("DocumentIngestionService initialized")

    # ------------------------------------------------
    # Save Headings
    # ------------------------------------------------

    def save_headings_to_mongodb(self, document_id, pdf_path):

        logger.info(
            "Extracting headings from PDF | document_id=%s",
            document_id
        )

        headings = extract_headings_from_pdf(pdf_path)

        for heading in headings:

            self.mongo.headings.insert_one({
                "document_id": document_id,
                "title": heading,
                "created_at": datetime.utcnow()
            })

        logger.info(
            "Headings saved to MongoDB | document_id=%s count=%s",
            document_id,
            len(headings)
        )

        return len(headings)

    # ------------------------------------------------
    # Save Document
    # ------------------------------------------------

    def _save_document(self, user_id: str, pdf_bytes: bytes, filename: str):

        logger.info(
            "Saving document to filesystem | user_id=%s filename=%s",
            user_id,
            filename
        )

        file_id = str(uuid.uuid4())
        file_path = os.path.join(self.upload_folder, f"{file_id}_{filename}")

        with open(file_path, "wb") as f:
            f.write(pdf_bytes)

        doc = {
            "file_name": filename,
            "local_path": file_path,
            "uploaded_by": user_id,
            "uploaded_at": datetime.utcnow()
        }

        result = self.mongo.documents.insert_one(doc)

        logger.info(
            "Document saved to MongoDB | document_id=%s filename=%s",
            result.inserted_id,
            filename
        )

        return result.inserted_id, file_path

    # ------------------------------------------------
    # Main Ingestion
    # ------------------------------------------------

    def ingest_pdf_from_bytes(self, user_id: str, pdf_bytes: bytes, filename: str):

        logger.info(
            "Starting document ingestion | user_id=%s filename=%s",
            user_id,
            filename
        )

        try:

            # Save document
            document_id, file_path = self._save_document(user_id, pdf_bytes, filename)

            document_id = str(document_id)

            # Extract headings
            heading_count = self.save_headings_to_mongodb(document_id, file_path)

            logger.info(
                "Extracting text from PDF | document_id=%s",
                document_id
            )

            extracted_text = extract_text_from_bytes(pdf_bytes)

            logger.info(
                "Caching extracted text to Redis | document_id=%s",
                document_id
            )

            cache_to_redis(self.redis_client, extracted_text, document_id)

            logger.info(
                "Sorting Redis keys | document_id=%s",
                document_id
            )

            keys = sort_by_keys(document_id, self.redis_client)

            logger.info(
                "Generating embeddings | document_id=%s",
                document_id
            )

            res = generate_embeddings_to_redis(
                self.redis_client,
                keys,
                document_id,
                self.embedder
            )

            logger.info(
                "Document ingestion completed | document_id=%s",
                document_id
            )

            return {
                "status": "success",
                "document_id": document_id,
                "headings_extracted": heading_count,
                "embeddings": res
            }

        except Exception:

            logger.exception(
                "Document ingestion failed | user_id=%s filename=%s",
                user_id,
                filename
            )

            return {
                "status": "error",
                "message": "Document ingestion failed"
            }