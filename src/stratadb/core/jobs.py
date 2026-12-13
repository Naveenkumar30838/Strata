from datetime import datetime
import queue
import threading
import uuid

from stratadb.core.runner import run_migration
from stratadb.models import MigrationRequest


class MigrationJob:
    def __init__(self, job_id: str):
        self.job_id = job_id
        self.cancel_event = threading.Event()
        self.lock = threading.Lock()
        self.history: list[dict] = []
        self.subscribers: list[queue.Queue] = []
        self.finished = False

    def publish(self, event_type: str, data: dict) -> None:
        event = {
            "type": event_type,
            "timestamp": datetime.now().strftime("%H:%M:%S"),
            **data,
        }
        with self.lock:
            self.history.append(event)
            if event_type == "finished":
                self.finished = True
            for sub in list(self.subscribers):
                sub.put(event)

    def subscribe(self) -> tuple[list[dict], queue.Queue | None]:
        with self.lock:
            snapshot = list(self.history)
            if self.finished:
                return snapshot, None
            sub: queue.Queue = queue.Queue()
            self.subscribers.append(sub)
            return snapshot, sub

    def unsubscribe(self, sub: queue.Queue) -> None:
        with self.lock:
            if sub in self.subscribers:
                self.subscribers.remove(sub)


class JobManager:
    def __init__(self):
        self.jobs: dict[str, MigrationJob] = {}
        self.lock = threading.Lock()

    def start_job(self, req: MigrationRequest) -> str:
        job_id = uuid.uuid4().hex[:12]
        job = MigrationJob(job_id)
        with self.lock:
            self.jobs[job_id] = job

        def worker():
            try:
                job.publish("log", {"message": "Starting Strata migration job..."})
                run_migration(
                    src_cfg=req.source,
                    dst_cfg=req.destination,
                    options=req.options,
                    on_log=lambda msg: job.publish("log", {"message": msg}),
                    on_progress=lambda val, txt: job.publish(
                        "progress",
                        {"value": round(val, 4), "label": txt},
                    ),
                    cancel_event=job.cancel_event,
                )
                status = "cancelled" if job.cancel_event.is_set() else "completed"
                job.publish("finished", {"status": status, "error": ""})
            except Exception as exc:
                job.publish("log", {"message": f"ERROR: {exc}"})
                job.publish("finished", {"status": "failed", "error": str(exc)})

        threading.Thread(target=worker, daemon=True).start()
        return job_id

    def get_job(self, job_id: str) -> MigrationJob | None:
        with self.lock:
            return self.jobs.get(job_id)

    def cancel_job(self, job_id: str) -> bool:
        job = self.get_job(job_id)
        if job is None:
            return False
        job.cancel_event.set()
        job.publish("log", {"message": "Cancellation requested. Stopping after current batch..."})
        return True