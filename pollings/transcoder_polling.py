import time
import logging
import threading
from services.transcoder_service import get_job_status, hls_master_url

logger = logging.getLogger(__name__)

def poll_transcode_job(app, lesson_id: int, job_name: str, interval_seconds: int = 15, max_attempts: int = 80):
    def _worker():
        from models import db
        from models.lesson import Lesson

        for _ in range(max_attempts):
            time.sleep(interval_seconds)
            try:
                state = get_job_status(job_name)
            except Exception:
                logger.exception("transcoder status error: lesson_id=%s", lesson_id)
                continue

            if state not in ("SUCCEEDED", "FAILED"):
                continue

            # Har bir DB ishi uchun qisqa app context: ulanish tezda pool'ga qaytadi
            try:
                with app.app_context():
                    lesson = db.session.get(Lesson, lesson_id)
                    if lesson:
                        if state == "SUCCEEDED":
                            lesson.transcode_status = "READY"
                            lesson.video_url = hls_master_url(lesson_id)
                        else:
                            lesson.transcode_status = "FAILED"
                        db.session.commit()
            except Exception:
                logger.exception("transcoder DB update error: lesson_id=%s", lesson_id)
            return

        logger.warning("transcoder polling timed out: lesson_id=%s", lesson_id)

    thread = threading.Thread(target=_worker, daemon=True)
    thread.start()

def resume_pending_transcodes(app):
    """Server qayta ishga tushganda PROCESSING holatida qolgan darslar pollingini davom ettiradi."""
    from models.lesson import Lesson

    try:
        with app.app_context():
            pending = [
                (lesson.id, lesson.transcode_job_name)
                for lesson in Lesson.query.filter_by(transcode_status="PROCESSING").all()
                if lesson.transcode_job_name
            ]
    except Exception:
        logger.exception("could not load pending transcode jobs")
        return

    for lesson_id, job_name in pending:
        logger.info("resuming transcode polling: lesson_id=%s", lesson_id)
        poll_transcode_job(app, lesson_id, job_name)
