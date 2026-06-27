import logging
import threading
from datetime import datetime, timezone
from bson import ObjectId
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

logger = logging.getLogger(__name__)

# ── Lazy imports inside the job to avoid circular deps ────────────
def _run_scan_job(schedule_id: str):
    """Called by APScheduler in a background thread for each scheduled scan."""
    from app.db.mongo_service import MongoService
    from app.services.vm_service import VMService
    from app.services.document_service import DocumentService

    db    = MongoService()
    vm_svc  = VMService()
    doc_svc = DocumentService()

    # 1. Load the schedule document
    sched = db.scheduled_scans.find_one({"_id": ObjectId(schedule_id)})
    if not sched:
        logger.warning("Scheduled scan %s not found — removing job", schedule_id)
        return

    if not sched.get("enabled", True):
        logger.info("Scheduled scan %s is disabled — skipping", schedule_id)
        return

    vm_id       = sched["vm_id"]
    document_id = sched["document_id"]
    user_id     = sched["user_id"]
    interpreter = sched.get("interpreter", "bash")

    logger.info("Running scheduled scan %s  vm=%s  doc=%s", schedule_id, vm_id, document_id)

    # 2. Mark as running
    db.scheduled_scans.update_one(
        {"_id": ObjectId(schedule_id)},
        {"$set": {"last_run": datetime.now(timezone.utc), "last_run_status": "running"}}
    )

    try:
        # 3. Fetch scripts for the document
        scripts = doc_svc.get_all_document_scripts(document_id=document_id)
        if not scripts:
            raise ValueError("No scripts found for document")

        # 4. Execute
        result = vm_svc.execute_document_scripts_on_vm(
            user_id     = user_id,
            vm_id       = vm_id,
            document_id = document_id,
            scripts     = scripts,
            interpreter = interpreter,
            schedule_id = schedule_id,
        )
        summary = result["summary"]
        status  = "passed" if summary["audit_failed"] == 0 else "partial"

        db.scheduled_scans.update_one(
            {"_id": ObjectId(schedule_id)},
            {"$set": {
                "last_run_status": status,
                "last_run_summary": summary,
            }}
        )
        logger.info("Scheduled scan %s finished — status=%s", schedule_id, status)

    except Exception as exc:
        logger.exception("Scheduled scan %s failed: %s", schedule_id, exc)
        db.scheduled_scans.update_one(
            {"_id": ObjectId(schedule_id)},
            {"$set": {"last_run_status": "error", "last_run_error": str(exc)}}
        )


class SchedulerService:
    """Singleton APScheduler wrapper."""

    _instance = None
    _lock     = threading.Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._scheduler = BackgroundScheduler(timezone="UTC")
                cls._instance._started   = False
        return cls._instance

    # ── Lifecycle ────────────────────────────────────────────────
    def start(self):
        if self._started:
            return
        self._scheduler.start()
        self._started = True
        logger.info("APScheduler started")
        self._reload_all()

    def shutdown(self):
        if self._started:
            self._scheduler.shutdown(wait=False)
            self._started = False

    # ── Internal helpers ─────────────────────────────────────────
    def _build_trigger(self, schedule_doc: dict):
        """Build an APScheduler trigger from a schedule document."""
        stype = schedule_doc.get("schedule_type", "interval")

        if stype == "cron":
            # raw cron expression, e.g. "0 2 * * 1"
            parts = schedule_doc["cron_expression"].split()
            return CronTrigger(
                minute=parts[0], hour=parts[1],
                day=parts[2], month=parts[3], day_of_week=parts[4],
                timezone="UTC"
            )
        elif stype == "daily":
            hour   = schedule_doc.get("hour", 0)
            minute = schedule_doc.get("minute", 0)
            return CronTrigger(hour=hour, minute=minute, timezone="UTC")
        elif stype == "weekly":
            day_of_week = schedule_doc.get("day_of_week", "sun")
            hour        = schedule_doc.get("hour", 0)
            minute      = schedule_doc.get("minute", 0)
            return CronTrigger(day_of_week=day_of_week, hour=hour, minute=minute, timezone="UTC")
        else:  # interval (default)
            hours = schedule_doc.get("interval_hours", 24)
            return IntervalTrigger(hours=hours)

    def _job_id(self, schedule_id: str) -> str:
        return f"scan_{schedule_id}"

    def _reload_all(self):
        """Load all enabled schedules from DB into APScheduler on startup."""
        from app.db.mongo_service import MongoService
        db = MongoService()
        for sched in db.scheduled_scans.find({"enabled": True}):
            try:
                self.register(sched)
            except Exception as e:
                logger.warning("Could not reload schedule %s: %s", sched["_id"], e)

    # ── Public API ───────────────────────────────────────────────
    def register(self, schedule_doc: dict):
        """Add or replace an APScheduler job for a schedule document."""
        sid     = str(schedule_doc["_id"])
        job_id  = self._job_id(sid)
        trigger = self._build_trigger(schedule_doc)

        if self._scheduler.get_job(job_id):
            self._scheduler.remove_job(job_id)

        self._scheduler.add_job(
            func      = _run_scan_job,
            trigger   = trigger,
            args      = [sid],
            id        = job_id,
            name      = schedule_doc.get("label", sid),
            replace_existing = True,
            misfire_grace_time = 300,
        )
        logger.info("Registered APScheduler job %s", job_id)

    def unregister(self, schedule_id: str):
        """Remove an APScheduler job."""
        job_id = self._job_id(schedule_id)
        if self._scheduler.get_job(job_id):
            self._scheduler.remove_job(job_id)
            logger.info("Removed APScheduler job %s", job_id)

    def run_now(self, schedule_id: str):
        """Fire a job immediately (in a daemon thread) without touching the schedule."""
        t = threading.Thread(target=_run_scan_job, args=(schedule_id,), daemon=True)
        t.start()

    def next_run(self, schedule_id: str):
        """Return the next_run_time for a job, or None."""
        job = self._scheduler.get_job(self._job_id(schedule_id))
        if job and job.next_run_time:
            return job.next_run_time.isoformat()
        return None
