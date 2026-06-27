from flask import Blueprint, request, jsonify, g
from bson import ObjectId
from datetime import datetime, timezone
from app.db.mongo_service import MongoService
from app.middleware.jwt_middleware import jwt_required
from app.services.scheduler_service import SchedulerService
import logging

schedule_bp = Blueprint("schedule", __name__)
db          = MongoService()
scheduler   = SchedulerService()
logger      = logging.getLogger(__name__)


def _serialize(doc: dict) -> dict:
    """Convert a MongoDB scheduled_scan document to a JSON-safe dict."""
    sid = str(doc["_id"])
    return {
        "schedule_id":      sid,
        "label":            doc.get("label", "Untitled"),
        "vm_id":            doc.get("vm_id"),
        "vm_label":         doc.get("vm_label", "Unknown VM"),
        "document_id":      doc.get("document_id"),
        "document_name":    doc.get("document_name", "Unknown Document"),
        "interpreter":      doc.get("interpreter", "bash"),
        "schedule_type":    doc.get("schedule_type", "interval"),
        "interval_hours":   doc.get("interval_hours"),
        "hour":             doc.get("hour"),
        "minute":           doc.get("minute"),
        "day_of_week":      doc.get("day_of_week"),
        "cron_expression":  doc.get("cron_expression"),
        "enabled":          doc.get("enabled", True),
        "created_at":       doc["created_at"].isoformat() if doc.get("created_at") else None,
        "last_run":         doc["last_run"].isoformat() if doc.get("last_run") else None,
        "last_run_status":  doc.get("last_run_status"),
        "last_run_summary": doc.get("last_run_summary"),
        "next_run":         scheduler.next_run(sid),
    }


# ─────────────────────────────────────────────────
# LIST all scheduled scans for the logged-in user
# ─────────────────────────────────────────────────
@schedule_bp.route("/scheduled-scans", methods=["GET"])
@jwt_required
def list_schedules():
    """
    List all scheduled scans for the current user
    ---
    tags:
      - Scheduled Scans
    security:
      - Bearer: []
    responses:
      200:
        description: List of scheduled scans
    """
    docs = db.scheduled_scans.find({"user_id": g.user_id}).sort("created_at", -1)
    return jsonify({"status": "success", "schedules": [_serialize(d) for d in docs]})


# ─────────────────────────────────────────────────
# CREATE a new scheduled scan
# ─────────────────────────────────────────────────
@schedule_bp.route("/scheduled-scans", methods=["POST"])
@jwt_required
def create_schedule():
    """
    Create a new scheduled scan
    ---
    tags:
      - Scheduled Scans
    security:
      - Bearer: []
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required:
            - vm_id
            - document_id
            - schedule_type
          properties:
            label:
              type: string
            vm_id:
              type: string
            document_id:
              type: string
            interpreter:
              type: string
              default: bash
            schedule_type:
              type: string
              enum:
                - interval
                - daily
                - weekly
                - cron
            interval_hours:
              type: integer
            hour:
              type: integer
            minute:
              type: integer
            day_of_week:
              type: string
            cron_expression:
              type: string
    responses:
      201:
        description: Schedule created
    """
    data = request.get_json() or {}

    vm_id       = data.get("vm_id", "").strip()
    document_id = data.get("document_id", "").strip()
    stype       = data.get("schedule_type", "interval")

    if not vm_id or not document_id:
        return jsonify({"error": "vm_id and document_id are required"}), 400

    # Enrich with VM and document labels for display
    try:
        vm   = db.vm_credentials.find_one({"_id": ObjectId(vm_id), "user_id": g.user_id})
        vm_label = vm["label"] if vm else "Unknown VM"
    except Exception:
        vm_label = "Unknown VM"

    doc_label = data.get("document_name", "Unknown Document")

    doc = {
        "user_id":          g.user_id,
        "label":            data.get("label") or f"{vm_label} — auto audit",
        "vm_id":            vm_id,
        "vm_label":         vm_label,
        "document_id":      document_id,
        "document_name":    doc_label,
        "interpreter":      data.get("interpreter", "bash"),
        "schedule_type":    stype,
        "interval_hours":   data.get("interval_hours", 24),
        "hour":             data.get("hour", 0),
        "minute":           data.get("minute", 0),
        "day_of_week":      data.get("day_of_week", "sun"),
        "cron_expression":  data.get("cron_expression", ""),
        "enabled":          True,
        "created_at":       datetime.now(timezone.utc),
        "last_run":         None,
        "last_run_status":  None,
        "last_run_summary": None,
    }

    result = db.scheduled_scans.insert_one(doc)
    doc["_id"] = result.inserted_id

    # Register into APScheduler
    try:
        scheduler.register(doc)
    except Exception as e:
        logger.warning("Could not register APScheduler job: %s", e)

    return jsonify({"status": "success", "schedule": _serialize(doc)}), 201


# ─────────────────────────────────────────────────
# UPDATE a schedule (enable/disable, change interval)
# ─────────────────────────────────────────────────
@schedule_bp.route("/scheduled-scans/<schedule_id>", methods=["PATCH"])
@jwt_required
def update_schedule(schedule_id):
    """
    Update a scheduled scan (toggle enable, change interval, etc.)
    ---
    tags:
      - Scheduled Scans
    security:
      - Bearer: []
    parameters:
      - in: path
        name: schedule_id
        required: true
        type: string
    responses:
      200:
        description: Updated schedule
      404:
        description: Not found
    """
    data = request.get_json() or {}

    try:
        sched = db.scheduled_scans.find_one({
            "_id":     ObjectId(schedule_id),
            "user_id": g.user_id,
        })
    except Exception:
        return jsonify({"error": "Invalid ID"}), 400

    if not sched:
        return jsonify({"error": "Schedule not found"}), 404

    allowed = {"label", "enabled", "schedule_type", "interval_hours", "hour",
               "minute", "day_of_week", "cron_expression", "interpreter"}
    updates = {k: v for k, v in data.items() if k in allowed}

    if updates:
        db.scheduled_scans.update_one({"_id": ObjectId(schedule_id)}, {"$set": updates})
        sched.update(updates)

    # Re-register or remove from APScheduler
    if sched.get("enabled", True):
        try:
            scheduler.register(sched)
        except Exception as e:
            logger.warning("APScheduler re-register failed: %s", e)
    else:
        scheduler.unregister(schedule_id)

    updated = db.scheduled_scans.find_one({"_id": ObjectId(schedule_id)})
    return jsonify({"status": "success", "schedule": _serialize(updated)})


# ─────────────────────────────────────────────────
# DELETE a schedule
# ─────────────────────────────────────────────────
@schedule_bp.route("/scheduled-scans/<schedule_id>", methods=["DELETE"])
@jwt_required
def delete_schedule(schedule_id):
    """
    Delete a scheduled scan
    ---
    tags:
      - Scheduled Scans
    security:
      - Bearer: []
    parameters:
      - in: path
        name: schedule_id
        required: true
        type: string
    responses:
      200:
        description: Deleted
      404:
        description: Not found
    """
    try:
        result = db.scheduled_scans.delete_one({
            "_id":     ObjectId(schedule_id),
            "user_id": g.user_id,
        })
    except Exception:
        return jsonify({"error": "Invalid ID"}), 400

    if result.deleted_count == 0:
        return jsonify({"error": "Schedule not found"}), 404

    scheduler.unregister(schedule_id)
    return jsonify({"status": "success", "message": "Schedule deleted"})


# ─────────────────────────────────────────────────
# RUN NOW — fire immediately
# ─────────────────────────────────────────────────
@schedule_bp.route("/scheduled-scans/<schedule_id>/run-now", methods=["POST"])
@jwt_required
def run_now(schedule_id):
    """
    Immediately trigger a scheduled scan
    ---
    tags:
      - Scheduled Scans
    security:
      - Bearer: []
    parameters:
      - in: path
        name: schedule_id
        required: true
        type: string
    responses:
      202:
        description: Scan triggered in background
      404:
        description: Not found
    """
    try:
        sched = db.scheduled_scans.find_one({
            "_id":     ObjectId(schedule_id),
            "user_id": g.user_id,
        })
    except Exception:
        return jsonify({"error": "Invalid ID"}), 400

    if not sched:
        return jsonify({"error": "Schedule not found"}), 404

    scheduler.run_now(schedule_id)
    return jsonify({"status": "success", "message": "Scan triggered in background"}), 202
