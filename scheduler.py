# backend/scheduler.py
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from backend.database import SessionLocal
from backend import models
import logging
from bot import daily_task_for_config

logger = logging.getLogger("bot")

scheduler = AsyncIOScheduler(timezone="Asia/Karachi")


def schedule_checkin(cfg):
    """Add or replace a single checkin job"""
    job_id = f"daily_task_{cfg.id}"
    scheduler.add_job(
        daily_task_for_config,
        "cron",
        hour=cfg.schedule_time.hour,
        minute=cfg.schedule_time.minute,
        args=[cfg],
        id=job_id,
        replace_existing=True
    )
    logger.info(f"Scheduled checkin {cfg.name} at {cfg.schedule_time}")


def reschedule_all_checkins():
    """Clear and reload all jobs from DB"""
    scheduler.remove_all_jobs()
    db = SessionLocal()
    try:
        checkins = db.query(models.Checkin).all()
        for cfg in checkins:
            schedule_checkin(cfg)
    finally:
        db.close()



