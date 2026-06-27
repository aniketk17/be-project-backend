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
            "uploaded_at": datetime.utcnow(),
            "status": "processing"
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

    def ingest_pdf_from_bytes(self, user_id: str, pdf_bytes: bytes, filename: str, progress_callback=None):

        logger.info(
            "Starting document ingestion | user_id=%s filename=%s",
            user_id,
            filename
        )

        def update_progress(percent, message):
            if progress_callback:
                try:
                    progress_callback(percent, message)
                except Exception as e:
                    logger.warning("Progress callback failed: %s", e)

        try:
            update_progress(10, "Saving document to local storage and database...")

            # Save document
            document_id, file_path = self._save_document(user_id, pdf_bytes, filename)

            document_id = str(document_id)

            update_progress(30, "Document saved. Extracting headings from PDF...")

            # Extract headings
            heading_count = self.save_headings_to_mongodb(document_id, file_path)

            update_progress(50, f"Extracted {heading_count} headings. Parsing document text content...")

            logger.info(
                "Extracting text from PDF | document_id=%s",
                document_id
            )

            extracted_text = extract_text_from_bytes(pdf_bytes)

            update_progress(70, "Text parsing complete. Caching document text chunks to Redis...")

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

            update_progress(85, "Generating vector embeddings for the text chunks (RAG pipeline)...")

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

            update_progress(100, "Document ingestion and embedding generation completed successfully!")

            logger.info(
                "Document ingestion completed | document_id=%s",
                document_id
            )

            # Mark document as ready
            self.mongo.documents.update_one(
                {"_id": __import__('bson').ObjectId(document_id)},
                {"$set": {"status": "ready"}}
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