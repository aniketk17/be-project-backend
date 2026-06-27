from flask import Blueprint, request, jsonify, g, Response
from bson import ObjectId
from app.services.vm_service import VMService
from app.services.document_service import DocumentService
from app.middleware.jwt_middleware import jwt_required
from app.db.mongo_service import MongoService
import logging

vm_bp = Blueprint("vm", __name__)
vm_service = VMService()
document_service = DocumentService()
logger = logging.getLogger(__name__)


# ─────────────────────────────────────────
# SAVE VM CREDENTIALS (PEM FILE UPLOAD)
# ─────────────────────────────────────────
@vm_bp.route("/vm/credentials/upload", methods=["POST"])
@jwt_required
def save_credentials_with_file():
    """
    Save VM credentials by uploading a .pem file directly
    ---
    tags:
      - VM Manager
    security:
      - Bearer: []
    consumes:
      - multipart/form-data
    parameters:
      - in: formData
        name: pem_file
        type: file
        required: true
        description: Your .pem private key file
      - in: formData
        name: vm_host
        type: string
        required: true
        example: "13.235.33.203"
      - in: formData
        name: vm_user
        type: string
        required: true
        example: "ubuntu"
      - in: formData
        name: vm_port
        type: integer
        required: false
        example: 22
      - in: formData
        name: label
        type: string
        required: false
        example: "My Ubuntu VM"
    responses:
      200:
        description: VM credentials saved successfully
        schema:
          type: object
          properties:
            status:
              type: string
              example: success
            vm_id:
              type: string
              example: "67f2a1bc3e4d5f6a7b8c9d0e"
      400:
        description: Validation error
    """
    vm_host = request.form.get("vm_host")
    vm_user = request.form.get("vm_user")
    vm_port = int(request.form.get("vm_port", 22))
    label   = request.form.get("label")

    if not vm_host or not vm_user:
        return jsonify({"error": "vm_host and vm_user are required"}), 400

    if "pem_file" not in request.files:
        return jsonify({"error": "pem_file is required"}), 400

    pem_file = request.files["pem_file"]

    if pem_file.filename == "":
        return jsonify({"error": "No file selected"}), 400

    if not pem_file.filename.endswith(".pem"):
        return jsonify({"error": "File must be a .pem file"}), 400

    # Read pem content directly as string — no need to save on disk
    vm_key = pem_file.read().decode("utf-8")

    try:
        vm_id = vm_service.save_vm_credentials(
            user_id = g.user_id,
            vm_host = vm_host,
            vm_user = vm_user,
            vm_key  = vm_key,
            vm_port = vm_port,
            label   = label,
        )
        return jsonify({"status": "success", "vm_id": vm_id})

    except ValueError as e:
        return jsonify({"error": str(e)}), 400


# ─────────────────────────────────────────
# GET ALL VMs FOR LOGGED-IN USER
# ─────────────────────────────────────────
@vm_bp.route("/vm/credentials", methods=["GET"])
@jwt_required
def get_credentials():
    """
    Get all saved VMs for the logged-in user
    ---
    tags:
      - VM Manager
    security:
      - Bearer: []
    responses:
      200:
        description: List of saved VMs
        schema:
          type: object
          properties:
            status:
              type: string
              example: success
            vms:
              type: array
              items:
                type: object
                properties:
                  vm_id:
                    type: string
                    example: "67f2a1bc3e4d5f6a7b8c9d0e"
                  label:
                    type: string
                    example: "My Ubuntu VM"
                  vm_host:
                    type: string
                    example: "13.235.33.203"
                  vm_user:
                    type: string
                    example: "ubuntu"
                  vm_port:
                    type: integer
                    example: 22
                  has_key:
                    type: boolean
                    example: true
                  created_at:
                    type: string
                    example: "2026-03-23T10:00:00"
    """
    vms = vm_service.get_user_vms(user_id=g.user_id)
    return jsonify({"status": "success", "vms": vms})


# ─────────────────────────────────────────
# DELETE A VM
# ─────────────────────────────────────────
@vm_bp.route("/vm/credentials/<vm_id>", methods=["DELETE"])
@jwt_required
def delete_credential(vm_id):
    """
    Delete a saved VM credential
    ---
    tags:
      - VM Manager
    security:
      - Bearer: []
    parameters:
      - in: path
        name: vm_id
        required: true
        type: string
        example: "67f2a1bc3e4d5f6a7b8c9d0e"
    responses:
      200:
        description: VM deleted successfully
        schema:
          type: object
          properties:
            status:
              type: string
              example: success
            message:
              type: string
              example: "VM deleted"
      404:
        description: VM not found or access denied
    """
    deleted = vm_service.delete_vm(user_id=g.user_id, vm_id=vm_id)
    if not deleted:
        return jsonify({"error": "VM not found or access denied"}), 404
    return jsonify({"status": "success", "message": "VM deleted"})


# ─────────────────────────────────────────
# PING A VM
# ─────────────────────────────────────────
@vm_bp.route("/vm/<vm_id>/ping", methods=["GET"])
@jwt_required
def ping_vm(vm_id):
    """
    Ping a saved VM to check SSH connectivity
    ---
    tags:
      - VM Manager
    security:
      - Bearer: []
    parameters:
      - in: path
        name: vm_id
        required: true
        type: string
        example: "67f2a1bc3e4d5f6a7b8c9d0e"
    responses:
      200:
        description: VM is reachable
        schema:
          type: object
          properties:
            status:
              type: string
              example: success
            reachable:
              type: boolean
              example: true
      503:
        description: VM is unreachable
      404:
        description: VM not found
    """
    try:
        result = vm_service.ping_vm(user_id=g.user_id, vm_id=vm_id)
        if result["exit_code"] == 0:
            return jsonify({"status": "success", "reachable": True})
        return jsonify({"status": "error", "reachable": False, "detail": result["stderr"]}), 503

    except ValueError as e:
        return jsonify({"error": str(e)}), 404


# ─────────────────────────────────────────
# EXECUTE SCRIPT ON A VM
# ─────────────────────────────────────────
@vm_bp.route("/vm/<vm_id>/execute", methods=["POST"])
@jwt_required
def execute_script(vm_id):
    """
    Execute a script on a saved VM
    ---
    tags:
      - VM Manager
    security:
      - Bearer: []
    parameters:
      - in: path
        name: vm_id
        required: true
        type: string
        example: "67f2a1bc3e4d5f6a7b8c9d0e"
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - script
          properties:
            script:
              type: string
              example: "echo Hello from Vedant\nwhoami\ndate"
            interpreter:
              type: string
              enum: [bash, python3, sh, perl]
              default: bash
              example: bash
    responses:
      200:
        description: Script executed successfully
        schema:
          type: object
          properties:
            status:
              type: string
              example: success
            data:
              type: object
              properties:
                stdout:
                  type: string
                  example: "Hello from Vedant\nubuntu\n"
                stderr:
                  type: string
                  example: ""
                exit_code:
                  type: integer
                  example: 0
      207:
        description: Script ran but returned errors
      400:
        description: Missing script field
      404:
        description: VM not found
    """
    data = request.get_json()

    if not data or "script" not in data:
        return jsonify({"error": "'script' is required"}), 400

    script = data["script"].strip()
    if not script:
        return jsonify({"error": "'script' cannot be empty"}), 400

    try:
        result = vm_service.execute_on_vm(
            user_id     = g.user_id,
            vm_id       = vm_id,
            script      = script,
            interpreter = data.get("interpreter", "bash"),
        )

        status = 200 if result["exit_code"] == 0 else 207
        return jsonify({"status": "success", "data": result}), status

    except ValueError as e:
        return jsonify({"error": str(e)}), 404


@vm_bp.route("/vm/<vm_id>/execute/document/<document_id>", methods=["POST"])
@jwt_required
def execute_document_scripts(vm_id, document_id):
    """
    Execute audit+remediation scripts from a document on a saved VM.
    For each script: run audit → if passed, skip remediation.
    If audit fails → run remediation automatically.
    ---
    tags:
      - VM Manager
    security:
      - Bearer: []
    parameters:
      - in: path
        name: vm_id
        required: true
        type: string
        example: "67f2a1bc3e4d5f6a7b8c9d0e"
      - in: path
        name: document_id
        required: true
        type: string
        example: "67f2a1bc3e4d5f6a7b8c9d0e"
      - in: body
        name: body
        schema:
          type: object
          properties:
            interpreter:
              type: string
              enum: [bash, python3, sh, perl]
              default: bash
    responses:
      200:
        description: All audits passed, no remediations needed
      207:
        description: Some audits failed (remediations were attempted)
      400:
        description: No scripts found for document
      404:
        description: VM not found
      500:
        description: Internal error
    """
    data        = request.get_json(silent=True) or {}
    interpreter = data.get("interpreter", "bash")

    # ── Fetch all scripts ────────────────────────────────────────────────────
    try:
        scripts = document_service.get_all_document_scripts(document_id=document_id)
    except Exception:
        logger.exception("Failed to fetch scripts | document_id=%s", document_id)
        return jsonify({"status": "error", "message": "Failed to fetch scripts"}), 500

    if not scripts:
        return jsonify({"status": "error", "message": "No scripts found for this document"}), 400

    # ── Execute on VM ────────────────────────────────────────────────────────
    try:
        result = vm_service.execute_document_scripts_on_vm(
            user_id     = g.user_id,
            vm_id       = vm_id,
            document_id = document_id,
            scripts     = scripts,
            interpreter = interpreter,
        )

        summary     = result["summary"]
        http_status = 200 if summary["audit_failed"] == 0 else 207

        return jsonify({
            "status":  "success",
            "summary": summary,
            "results": result["results"],
        }), http_status

    except ValueError as e:
        return jsonify({"error": str(e)}), 404

    except Exception:
        logger.exception(
            "Execution failed | user_id=%s vm_id=%s document_id=%s",
            g.user_id, vm_id, document_id
        )
        return jsonify({"status": "error", "message": "Execution failed"}), 500

@vm_bp.route("/vm/<vm_id>/execute/document/<document_id>/cancel", methods=["POST"])
@jwt_required
def cancel_execute_document(vm_id, document_id):
    """
    Cancel an ongoing document scan on a VM
    ---
    tags:
      - VM Manager
    security:
      - Bearer: []
    parameters:
      - in: path
        name: vm_id
        required: true
        type: string
      - in: path
        name: document_id
        required: true
        type: string
    responses:
      200:
        description: Cancellation requested
    """
    logger.info("VM scan cancellation requested | user_id=%s vm_id=%s document_id=%s", g.user_id, vm_id, document_id)
    
    task_key = f"vm_scan_{vm_id}_{document_id}"
    db = MongoService()
    db.task_controls.update_one(
        {"_id": task_key},
        {"$set": {"cancel_requested": True, "user_id": g.user_id}},
        upsert=True
    )
    
    return jsonify({"status": "success", "message": "Cancellation requested"}), 200

# ─────────────────────────────────────────
# GET VM SCAN LOGS
# ─────────────────────────────────────────
@vm_bp.route("/vm/scan-logs", methods=["GET"])
@jwt_required
def get_vm_scan_logs():
    """
    Get all VM scan logs for the logged-in user.
    ---
    tags:
      - VM Manager
    security:
      - Bearer: []
    parameters:
      - in: query
        name: vm_id
        required: false
        type: string
        description: Filter logs by a specific VM
    responses:
      200:
        description: List of scan logs
        schema:
          type: object
          properties:
            status:
              type: string
              example: success
            logs:
              type: array
              items:
                type: object
    """
    vm_id = request.args.get("vm_id")
    
    logs = vm_service.get_vm_scan_logs(user_id=g.user_id, vm_id=vm_id)
    return jsonify({"status": "success", "logs": logs})


# ─────────────────────────────────────────
# EXPORT SCAN LOG AS PDF REPORT
# ─────────────────────────────────────────
@vm_bp.route("/vm/scan-logs/<log_id>/export-pdf", methods=["GET"])
@jwt_required
def export_scan_log_pdf(log_id):
    """
    Export a scan log as a professional compliance PDF report
    ---
    tags:
      - VM Manager
    security:
      - Bearer: []
    parameters:
      - in: path
        name: log_id
        required: true
        type: string
    responses:
      200:
        description: PDF file download
        content:
          application/pdf: {}
      404:
        description: Scan log not found
    """
    from app.services.pdf_service import generate_scan_report

    db = MongoService()
    try:
        log = db.vm_scan_logs.find_one({
            "_id":     ObjectId(log_id),
            "user_id": g.user_id,
        })
    except Exception:
        return jsonify({"error": "Invalid log ID"}), 400

    if not log:
        return jsonify({"error": "Scan log not found"}), 404

    # Enrich with VM metadata if not already present
    if "vm_label" not in log:
        vm = db.vm_credentials.find_one({"_id": ObjectId(log["vm_id"])}) if log.get("vm_id") else None
        log["vm_label"] = vm["label"]   if vm else "Unknown VM"
        log["vm_host"]  = vm["vm_host"] if vm else ""
        log["vm_user"]  = vm["vm_user"] if vm else ""

    # Format created_at for display
    if hasattr(log.get("created_at"), "strftime"):
        log["created_at"] = log["created_at"].strftime("%Y-%m-%d %H:%M UTC")

    try:
        pdf_bytes = generate_scan_report(log)
    except Exception as e:
        logger.exception("PDF generation failed for log %s", log_id)
        return jsonify({"error": "PDF generation failed", "detail": str(e)}), 500

    filename = f"compliance_report_{log_id[:8]}.pdf"
    return Response(
        pdf_bytes,
        mimetype="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename={filename}",
            "Content-Length":      str(len(pdf_bytes)),
        }
    )