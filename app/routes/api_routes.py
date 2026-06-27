from flask import Blueprint, jsonify, request
import logging
import json
import jwt
import os
from flask import g
from ..core.embedding import embedder, redis_client
from app.core.websocket import sock
from app.services.document_ingestion_service import DocumentIngestionService
from app.services.retrieval_service import RetrievalService
from app.services.chat_service import ChatService
from app.services.query_service import QueryService
from app.middleware.jwt_middleware import jwt_required
from app.services.script_generation_service import ScriptGenerationService
from app.services.document_service import DocumentService
from app.core.llm_config.llm_client import LLMClient
from app.core.llm_config.llm_models import MODEL_CATALOGUE

logger = logging.getLogger(__name__)

api_bp = Blueprint("api", __name__)

# Initialize services
document_ingestion_service = DocumentIngestionService(redis_client, embedder)
retrieval_service = RetrievalService(redis_client, embedder)
chat_service = ChatService(retrieval_service)
query_service = QueryService(retrieval_service)
script_service = ScriptGenerationService(retrieval_service)
document_service = DocumentService()


# ------------------------------------------------
# MODELS
# ------------------------------------------------

@api_bp.route("/models", methods=["GET"])
def list_models():
    """
    List all available LLM models grouped by provider
    ---
    tags:
      - Models
    responses:
      200:
        description: Available models grouped by provider
    """
    catalogue = [
        {
            "provider": entry["provider"].value,
            "provider_label": entry["provider_label"],
            "models": [
                {"id": m["id"].value, "label": m["label"]}
                for m in entry["models"]
            ],
        }
        for entry in MODEL_CATALOGUE
    ]
    return jsonify({"status": "success", "data": catalogue}), 200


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
      - Documents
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


@sock.route("/ws/upload-document", bp=api_bp)
def upload_document_ws(ws):
    """
    WebSocket endpoint for uploading a document and receiving real-time progress updates.
    Expects JWT authentication.
    - Can authenticate via token query parameter, e.g. /ws/upload-document?token=<token>&filename=<filename>
    - Or via an initial JSON payload, e.g. {"token": "<token>", "filename": "<filename>"}
    Once authenticated, client sends binary PDF bytes.
    """
    logger.info("WebSocket connection requested for document upload")
    
    # Try getting token and filename from query parameters first
    token = request.args.get("token")
    filename = request.args.get("filename")
    
    user_id = None
    
    if token:
        try:
            payload = jwt.decode(
                token,
                os.getenv("JWT_SECRET"),
                algorithms=["HS256"]
            )
            user_id = payload["user_id"]
        except Exception as exc:
            logger.warning("WebSocket JWT decoding failed via query params: %s", exc)
            ws.send(json.dumps({"status": "error", "message": "Invalid token"}))
            ws.close(1008)
            return

    # If not authenticated via query params, expect the first message to be JSON metadata
    if not user_id:
        try:
            msg = ws.receive()
            if not msg:
                ws.close(1008, "Token and filename metadata required")
                return
            
            data = json.loads(msg)
            token = data.get("token")
            filename = data.get("filename")
            
            if not token or not filename:
                ws.send(json.dumps({"status": "error", "message": "token and filename are required"}))
                ws.close(1008)
                return
                
            payload = jwt.decode(
                token,
                os.getenv("JWT_SECRET"),
                algorithms=["HS256"]
            )
            user_id = payload["user_id"]
        except Exception as exc:
            logger.warning("WebSocket initialization failed: %s", exc)
            ws.send(json.dumps({"status": "error", "message": "Authentication failed or invalid message format"}))
            ws.close(1008)
            return

    if not filename:
        ws.send(json.dumps({"status": "error", "message": "filename is required"}))
        ws.close(1008)
        return

    # Send ready signal to the client
    ws.send(json.dumps({
        "status": "ready",
        "message": "Authentication successful. Send the binary PDF file bytes now."
    }))

    try:
        # Receive the binary PDF data
        file_data = ws.receive()
        if not file_data:
            ws.send(json.dumps({"status": "error", "message": "No file data received"}))
            ws.close(1008)
            return
            
        if not isinstance(file_data, bytes):
            ws.send(json.dumps({"status": "error", "message": "Expected binary message containing the file content"}))
            ws.close(1008)
            return

        # Define progress callback to stream progress back to client
        def progress_callback(percent, message):
            try:
                ws.send(json.dumps({
                    "status": "processing",
                    "progress": percent,
                    "message": message
                }))
            except Exception as e:
                logger.warning("Failed to send WebSocket progress: %s", e)

        # Execute ingestion pipeline
        result = document_ingestion_service.ingest_pdf_from_bytes(
            user_id=user_id,
            pdf_bytes=file_data,
            filename=filename,
            progress_callback=progress_callback
        )

        if result.get("status") == "success":
            ws.send(json.dumps({
                "status": "success",
                "progress": 100,
                "message": "Document uploaded and parsed successfully!",
                "data": result
            }))
        else:
            ws.send(json.dumps({
                "status": "error",
                "message": result.get("message", "Document ingestion failed")
            }))

    except Exception as exc:
        logger.exception("WebSocket document upload failed")
        try:
            ws.send(json.dumps({"status": "error", "message": "Internal server error during ingestion"}))
        except Exception:
            pass
    finally:
        try:
            ws.close()
        except Exception:
            pass


# ------------------------------------------------
# SEARCH CIS CONTROL
# ------------------------------------------------

@api_bp.route("/generate-script", methods=["POST"])
@jwt_required
def search_control():
    """
    Search CIS control and generate audit/remediation scripts
    ---
    tags:
      - Script Generation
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
        model_id = data.get("model")

        if not document_id or not message:
            logger.warning("Search validation failed")
            return jsonify({
                "status": "error",
                "message": "document_id and message are required"
            }), 400

        llm_override = None
        if model_id:
            try:
                llm_override = LLMClient(model=model_id)
            except Exception as exc:
                logger.warning("Invalid model requested: %s — %s", model_id, exc)
                return jsonify({"status": "error", "message": f"Invalid model: {exc}"}), 400

        result = query_service.query(
            document_id=document_id,
            message=message,
            llm_model=llm_override,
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
            - document_id
            - message
          properties:
            document_id:
              type: string
              example: 69bc2e18adf3b42a23b272cc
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

        document_id = data.get("document_id")
        message = (data.get("message") or "").strip()
        model_id = data.get("model")

        if not document_id or not message:
            return jsonify({
                "status": "error",
                "message": "document_id and message are required"
            }), 400

        llm_override = None
        if model_id:
            try:
                llm_override = LLMClient(model=model_id)
            except Exception as exc:
                logger.warning("Invalid model requested: %s — %s", model_id, exc)
                return jsonify({"status": "error", "message": f"Invalid model: {exc}"}), 400

        result = chat_service.chat(
            document_id=document_id,
            message=message,
            llm_model=llm_override,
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


@api_bp.route("/documents/<string:document_id>/generate-all-scripts", methods=["POST"])
@jwt_required
def generate_scripts(document_id):
    """
    Generate audit and remediation scripts for all document headings
    ---
    tags:
      - Script Generation
    security:
      - Bearer: []
    parameters:
      - name: document_id
        in: path
        required: true
        type: string
        description: Document ID
    responses:
      200:
        description: Script generation started
    """

    logger.info(
        "Script generation requested | user_id=%s document_id=%s",
        g.user_id,
        document_id
    )

    try:
        data = request.get_json(silent=True) or {}
        model_id = data.get("model")

        script_service.start_background_generation(document_id, model=model_id)

        return jsonify({
            "status": "success",
            "message": "Script generation started"
        }), 200

    except Exception:

        logger.exception(
            "Script generation start failed | user_id=%s document_id=%s",
            g.user_id,
            document_id
        )

        return jsonify({
            "status": "error",
            "message": "Failed to start script generation"
        }), 500

@api_bp.route("/documents/<string:document_id>/cancel-generate", methods=["POST"])
@jwt_required
def cancel_generate_scripts(document_id):
    """
    Cancel an ongoing script generation process for a document
    ---
    tags:
      - Script Generation
    security:
      - Bearer: []
    parameters:
      - name: document_id
        in: path
        required: true
        type: string
        description: Document ID
    responses:
      200:
        description: Cancellation requested
    """
    logger.info("Script generation cancellation requested | user_id=%s document_id=%s", g.user_id, document_id)
    
    task_key = f"gen_scripts_{document_id}"
    db = MongoService()
    db.task_controls.update_one(
        {"_id": task_key},
        {"$set": {"cancel_requested": True, "user_id": g.user_id}},
        upsert=True
    )
    
    return jsonify({"status": "success", "message": "Cancellation requested"}), 200

    
@api_bp.route("/documents", methods=["GET"])
@jwt_required
def get_user_documents():
    """
    Get documents uploaded by the authenticated user
    ---
    tags:
      - Documents
    summary: Get all documents of logged-in user
    description: Returns the list of documents uploaded by the authenticated user.
    security:
      - Bearer: []

    responses:
      200:
        description: Successfully fetched user documents
        schema:
          type: object
          properties:
            status:
              type: string
              example: success
            data:
              type: array
              items:
                type: object
                properties:
                  document_id:
                    type: string
                    example: 65f3e4a21c9a8f2a1a0c1234
                  file_name:
                    type: string
                    example: audit_document.pdf
                  uploaded_at:
                    type: string
                    example: "2026-03-18T10:15:30Z"

      401:
        description: Unauthorized (Invalid or missing token)
        schema:
          type: object
          properties:
            status:
              type: string
              example: error
            message:
              type: string
              example: Unauthorized

      500:
        description: Internal server error
        schema:
          type: object
          properties:
            status:
              type: string
              example: error
            message:
              type: string
              example: Failed to fetch documents
    """

    logger.info("Document list requested | user_id=%s", g.user_id)

    try:
        documents = document_service.get_user_documents(g.user_id)

        return jsonify({
            "status": "success",
            "data": documents
        }), 200

    except Exception:

        logger.exception(
            "Document retrieval failed | user_id=%s",
            g.user_id
        )

        return jsonify({
            "status": "error",
            "message": "Failed to fetch documents"
        }), 500
    

@api_bp.route("/documents/<string:document_id>/headings", methods=["GET"])
@jwt_required
def get_document_headings(document_id):
    """
    Get headings for a document
    ---
    tags:
      - Documents
    security:
      - Bearer: []
    parameters:
      - name: document_id
        in: path
        required: true
        type: string
        description: Document ID
      - name: page
        in: query
        required: false
        type: integer
        default: 1
      - name: page_size
        in: query
        required: false
        type: integer
        default: 20
    responses:
      200:
        description: List of document headings
    """

    logger.info(
        "Headings requested | user_id=%s document_id=%s",
        g.user_id,
        document_id
    )

    try:
        page = int(request.args.get("page", 1))
        page_size = int(request.args.get("page_size", 20))

        data = document_service.get_document_headings(
            document_id=document_id,
            page=page,
            page_size=page_size
        )

        return jsonify({
            "status": "success",
            "data": data
        }), 200

    except Exception:
        logger.exception(
            "Failed to fetch headings | user_id=%s document_id=%s",
            g.user_id,
            document_id
        )

        return jsonify({
            "status": "error",
            "message": "Failed to fetch headings"
        }), 500
    

@api_bp.route("/documents/<document_id>/scripts", methods=["GET"])
@jwt_required
def get_document_scripts(document_id):
    """
    Get generated scripts for a document
    ---
    tags:
      - Documents
    security:
      - Bearer: []
    parameters:
      - name: document_id
        in: path
        required: true
        type: string
        description: Document ID
      - name: page
        in: query
        required: false
        type: integer
        default: 1
      - name: page_size
        in: query
        required: false
        type: integer
        default: 20
    responses:
      200:
        description: List of generated scripts
    """

    logger.info(
        "Scripts requested | user_id=%s document_id=%s",
        g.user_id,
        document_id
    )

    try:

        page = int(request.args.get("page", 1))
        page_size = int(request.args.get("page_size", 20))

        data = document_service.get_document_scripts(
            document_id=document_id,
            page=page,
            page_size=page_size
        )

        return jsonify({
            "status": "success",
            "data": data
        }), 200

    except Exception:

        logger.exception(
            "Failed to fetch scripts | user_id=%s document_id=%s",
            g.user_id,
            document_id
        )

        return jsonify({
            "status": "error",
            "message": "Failed to fetch scripts"
        }), 500
    

@api_bp.route("/documents/<document_id>/scripts/all", methods=["GET"])
@jwt_required
def get_all_document_scripts(document_id):
    """
    Get all scripts for a document (no pagination)
    ---
    tags:
      - Documents
    security:
      - Bearer: []
    parameters:
      - name: document_id
        in: path
        required: true
        type: string
    responses:
      200:
        description: All scripts for the document
        schema:
          type: object
          properties:
            status:
              type: string
              example: success
            data:
              type: array
              items:
                type: object
    """
    logger.info("All scripts requested | user_id=%s document_id=%s", g.user_id, document_id)

    try:
        scripts = document_service.get_all_document_scripts(document_id=document_id)
        return jsonify({"status": "success", "data": scripts}), 200

    except Exception:
        logger.exception("Failed to fetch all scripts | user_id=%s document_id=%s", g.user_id, document_id)
        return jsonify({"status": "error", "message": "Failed to fetch scripts"}), 500

__all__ = ["api_bp"]