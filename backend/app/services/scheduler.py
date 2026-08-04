from apscheduler.schedulers.background import BackgroundScheduler

from app.config import get_settings
from app.database import SessionLocal
from app.services.job_discovery_service import run_job_discovery
from app.services.log_service import log_step

settings = get_settings()
scheduler = BackgroundScheduler()


def _scheduled_discovery_job():
    db = SessionLocal()
    try:
        run_job_discovery(db)
    except Exception as e:  # noqa: BLE001 — log and continue, don't crash the scheduler
        log_step(db, "job_discovery", f"Scheduled discovery run failed: {e}", level="error")
    finally:
        db.close()


def start_scheduler():
    if not scheduler.running:
        scheduler.add_job(
            _scheduled_discovery_job,
            "interval",
            minutes=settings.JOB_DISCOVERY_INTERVAL_MINUTES,
            id="job_discovery",
            replace_existing=True,
        )
        scheduler.start()


def stop_scheduler():
    if scheduler.running:
        scheduler.shutdown(wait=False)
