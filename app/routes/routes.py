from flask import Blueprint, jsonify, request
import numpy as np
from redis.commands.search.query import Query
import traceback

from ..core.embedding import embedder, redis_client
from app.services.document_ingestion_service import *
from app.services.retrieval_service import *
from app.services.chat_service import *
from app.services.query_service import *

api_bp = Blueprint("api", __name__)

document_ingestion_service = DocumentIngestionService(redis_client, embedder)
retrieval_service = RetrievalService(redis_client, embedder)
chat_service = ChatService(retrieval_service)
query_service = QueryService(retrieval_service)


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
              example: ok
    """
    return jsonify({"status": "ok"}), 200


@api_bp.route("/embed", methods=["POST"])
def submit_url():
    """
    Ingest and embed a PDF document from URL
    ---
    tags:
      - Ingestion
    consumes:
      - application/json
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - user_id
            - url
          properties:
            user_id:
              type: string
              description: Identifier for the user / OS profile
            url:
              type: string
              description: Public URL of the PDF to ingest
    responses:
      200:
        description: Document ingested and embeddings created
      400:
        description: Missing required fields
      500:
        description: Internal server error during ingestion
    """

    data = request.get_json()

    if "user_id" not in data or "url" not in data:
        return jsonify({"error": "user_id and url are required"}), 400

    user_id = data["user_id"]
    download_url = data["url"]

    result = document_ingestion_service.ingest_pdf_from_url(user_id, download_url)

    if result["status"] == "error":
        return jsonify(result), 500

    return jsonify(result), 200

@api_bp.route("/embed/upload", methods=["POST"])
def submit_file():
    """
    Ingest and embed a PDF document uploaded directly
    ---
    tags:
      - Ingestion
    consumes:
      - multipart/form-data
    parameters:
      - in: formData
        name: user_id
        type: string
        required: true
        description: Identifier for the user / OS profile
      - in: formData
        name: file
        type: file
        required: true
        description: PDF file to ingest
    responses:
      200:
        description: Document ingested and embeddings created from uploaded file
      400:
        description: Missing required fields or file
      500:
        description: Internal server error during ingestion
    """
    if "user_id" not in request.form or "file" not in request.files:
        return jsonify({"error": "user_id and file are required"}), 400

    user_id = request.form["user_id"]
    file = request.files["file"]

    try:
        pdf_bytes = file.read()

        res = document_ingestion_service.ingest_pdf_from_bytes(
            user_id=user_id,
            pdf_bytes=pdf_bytes
        )

        return jsonify({"message": res}), 200

    except Exception:
        return jsonify({"message": "error"}), 500


@api_bp.route("/search", methods=["POST"])
def get_response():
    """
    Search ingested content and get structured JSON response
    ---
    tags:
      - Search
    consumes:
      - application/json
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - user_id
            - message
          properties:
            user_id:
              type: string
              description: Identifier for the user / OS profile
            message:
              type: string
              description: Title or query to search for
    responses:
      200:
        description: Structured JSON with audit and remediation
      400:
        description: Missing required fields
      500:
        description: Vector index not found or LLM error
    """
    data = request.get_json()

    if not data or "user_id" not in data or "message" not in data:
        return jsonify({"error": "user_id and message are required"}), 400

    user_id = data["user_id"]
    message = data["message"]

    try:
        result = query_service.query(user_id, message)

        return jsonify(result), 200

    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    except Exception as exc:
        return jsonify({"error": "Internal server error" + str(exc)}), 500


@api_bp.route("/refresh", methods=["GET"])
def refresh():
    """
    Clear Redis database and reset vector indices
    ---
    tags:
      - Admin
    responses:
      200:
        description: Redis database flushed successfully
      500:
        description: Failed to flush Redis
    """
    try:
        redis_client.flushdb()
        return jsonify({"Status": "Ok"})
    except Exception:  # noqa: BLE001
        traceback.print_exc()
        return jsonify({"error": "error"})



@api_bp.route("/chat", methods=["POST"])
def chat_response():
    """
    Chat endpoint for markdown-formatted answers based on ingested context
    ---
    tags:
      - Chat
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
              description: OS version / index name in Redis
            message:
              type: string
              description: User question about audit/remediation
    responses:
      200:
        description: Markdown-formatted answer from the LLM
      400:
        description: Missing required fields
    """
    data = request.get_json()

    if not data or "os_version" not in data or "message" not in data:
        return jsonify({"error": "os_version and message are required"}), 400

    os_version = data["os_version"]
    message = data["message"]

    try:
        result = chat_service.chat(os_version, message)

        return jsonify({"response": result}), 200

    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    except Exception:
        return jsonify({"error": "Internal server error"}), 500


__all__ = ["api_bp"]

