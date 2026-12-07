import logging
import threading
import time
import uuid
from queue import Queue, Full

logger = logging.getLogger(__name__)
JOBS_DB = {}
JOB_OWNERS = {}
_lock = threading.Lock()
_queue = Queue(maxsize=100)
_worker = None


def create_background_job(owner_id=None):
    job_id = str(uuid.uuid4())
    with _lock:
        JOBS_DB[job_id] = "pending"
        JOB_OWNERS[job_id] = owner_id
    return job_id


def update_job_status(job_id, status):
    with _lock:
        JOBS_DB[job_id] = status


def get_job_status(job_id):
    with _lock:
        return JOBS_DB.get(job_id)


def send_course_confirmation(course_id, title):
    time.sleep(2)
    logger.warning("Course creation confirmed: id=%s, title=%s", course_id, title)


def process_job(job_id, course_id, title):
    update_job_status(job_id, "processing")
    try:
        send_course_confirmation(course_id, title)
    except Exception:
        logger.exception("Course confirmation failed: %s", job_id)
        update_job_status(job_id, "failed")
    else:
        update_job_status(job_id, "done")


def _run():
    while True:
        item = _queue.get()
        try:
            process_job(*item)
        finally:
            _queue.task_done()


def submit_job(job_id, course_id, title):
    global _worker
    try:
        with _lock:
            if _worker is None or not _worker.is_alive():
                _worker = threading.Thread(target=_run, daemon=True)
                _worker.start()
        _queue.put_nowait((job_id, course_id, title))
    except (Full, RuntimeError):
        update_job_status(job_id, "failed")


def get_job_owner(job_id):
    with _lock:
        return JOB_OWNERS.get(job_id)
