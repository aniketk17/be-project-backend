from flask import Blueprint, jsonify, request
import logging
from flask import g
from ..core.embedding import embedder, redis_client
from app.services.document_ingestion_service import DocumentIngestionService
from app.services.retrieval_service import RetrievalService
from app.services.chat_service import ChatService
from app.services.query_service import QueryService
from app.middleware.jwt_middleware import jwt_required


logger = logging.getLogger(__name__)

api_bp = Blueprint("api", __name__)

# Initialize services
document_ingestion_service = DocumentIngestionService(redis_client, embedder)
retrieval_service = RetrievalService(redis_client, embedder)
chat_service = ChatService(retrieval_service)
query_service = QueryService(retrieval_service)


# ------------------------------------------------
# HEALTH CHECK
# ------------------------------------------------

@api_bp.route("/health", methods=["GET"])
def health_check():
    """
    Health check endpoint
    ---
    tags:
      - Health
    responses:
      200:
        description: Backend is healthy
        schema:
          type: object
          properties:
            status:
              type: string
              example: success
            message:
              type: string
              example: ok
    """

    logger.info("Health check requested")

    return jsonify({
        "status": "success",
        "message": "ok"
    }), 200


# ------------------------------------------------
# DOCUMENT UPLOAD
# ------------------------------------------------

@api_bp.route("/upload-document", methods=["POST"])
@jwt_required
def upload_document():
    """
    Upload PDF document and generate embeddings
    ---
    tags:
      - Document Ingestion
    security:
      - Bearer: []
    consumes:
      - multipart/form-data
    parameters:
      - in: formData
        name: file
        type: file
        required: true
        description: PDF file to ingest
    responses:
      200:
        description: Document uploaded and processed successfully
      400:
        description: Missing or invalid file
      500:
        description: Internal server error
    """

    logger.info("Document upload request received | user_id=%s", g.user_id)

    try:

        if "file" not in request.files:
            logger.warning("Upload failed: file not provided")
            return jsonify({
                "status": "error",
                "message": "file is required"
            }), 400

        file = request.files["file"]

        pdf_bytes = file.read()

        result = document_ingestion_service.ingest_pdf_from_bytes(
            user_id=g.user_id,
            filename=file.filename,
            pdf_bytes=pdf_bytes
        )

        logger.info(
            "Document uploaded successfully | user_id=%s filename=%s",
            g.user_id,
            file.filename
        )

        return jsonify({
            "status": "success",
            "data": result
        }), 200

    except Exception as exc:

        logger.exception("Document upload failed")

        return jsonify({
            "status": "error",
            "message": "Internal server error"
        }), 500


# ------------------------------------------------
# SEARCH CIS CONTROL
# ------------------------------------------------

@api_bp.route("/generate-scripts", methods=["POST"])
@jwt_required
def search_control():
    """
    Search CIS control and generate audit/remediation scripts
    ---
    tags:
      - Search
    security:
      - Bearer: []
    consumes:
      - application/json
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - document_id
            - message
          properties:
            document_id:
              type: string
              example: "65f4c8d1a2c91a1c"
            message:
              type: string
              example: "Ensure SSH PermitEmptyPasswords is disabled"
    responses:
      200:
        description: Generated scripts
      400:
        description: Invalid request
      500:
        description: Internal server error
    """

    logger.info("Search request received | user_id=%s", g.user_id)

    try:

        data = request.get_json(silent=True)

        if not data:
            logger.warning("Search failed: invalid JSON")
            return jsonify({
                "status": "error",
                "message": "Invalid JSON payload"
            }), 400

        document_id = data.get("document_id")
        message = (data.get("message") or "").strip()

        if not document_id or not message:
            logger.warning("Search validation failed")
            return jsonify({
                "status": "error",
                "message": "document_id and message are required"
            }), 400

        result = query_service.query(
            user_id=g.user_id,
            document_id=document_id,
            message=message
        )

        logger.info("Search successful | document_id=%s", document_id)

        return jsonify({
            "status": "success",
            "data": result
        }), 200

    except ValueError as exc:

        logger.warning("Search validation error: %s", exc)

        return jsonify({
            "status": "error",
            "message": str(exc)
        }), 400

    except Exception:

        logger.exception("Search API failure")

        return jsonify({
            "status": "error",
            "message": "Internal server error"
        }), 500


# ------------------------------------------------
# CHAT WITH DOCUMENT
# ------------------------------------------------

@api_bp.route("/chat", methods=["POST"])
@jwt_required
def chat():
    """
    Chat with ingested document context
    ---
    tags:
      - Chat
    security:
      - Bearer: []
    consumes:
      - application/json
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - os_version
            - message
          properties:
            os_version:
              type: string
              example: ubuntu22
            message:
              type: string
              example: What is the remediation for SSH root login?
    responses:
      200:
        description: Chat response
    """

    logger.info("Chat request received | user_id=%s", g.user_id)

    try:

        data = request.get_json(silent=True)

        if not data:
            return jsonify({
                "status": "error",
                "message": "Invalid JSON payload"
            }), 400

        os_version = data.get("os_version")
        message = (data.get("message") or "").strip()

        if not os_version or not message:
            return jsonify({
                "status": "error",
                "message": "os_version and message are required"
            }), 400

        result = chat_service.chat(
            user_id=g.user_id,
            os_version=os_version,
            message=message
        )

        logger.info("Chat response generated")

        return jsonify({
            "status": "success",
            "data": result
        }), 200

    except Exception:

        logger.exception("Chat API failure")

        return jsonify({
            "status": "error",
            "message": "Internal server error"
        }), 500


# ------------------------------------------------
# ADMIN - CLEAR REDIS
# ------------------------------------------------

@api_bp.route("/refresh-embeddings", methods=["POST"])
@jwt_required
def refresh_cache():
    """
    Clear Redis database (Admin operation)
    ---
    tags:
      - Admin
    security:
      - Bearer: []
    responses:
      200:
        description: Redis cleared successfully
    """

    logger.warning("Redis flush requested | user_id=%s", g.user_id)

    try:

        redis_client.flushdb()

        logger.warning("Redis database cleared")

        return jsonify({
            "status": "success",
            "message": "Redis cache cleared"
        }), 200

    except Exception:

        logger.exception("Redis refresh failed")

        return jsonify({
            "status": "error",
            "message": "Internal server error"
        }), 500


__all__ = ["api_bp"]