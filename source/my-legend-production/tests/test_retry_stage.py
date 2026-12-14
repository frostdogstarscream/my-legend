"""Retryable stage failures re-enter the queue with a backoff and an audit event."""
from test_production_contracts import production_request
from test_production_queue import env  # noqa: F401  (pytest fixture)


def test_retry_stage_requeues_and_keeps_history(env):
    repo, _ = env
    job_id = repo.create("alice", production_request())
    stage = repo.claim("worker-1", 30)
    assert stage["job_id"] == job_id
    assert stage["attempts"] == 0

    repo.retry_stage(stage, 5)

    row = repo.get(job_id, "alice")
    target = next(s for s in row["stages"] if s["name"] == stage["name"])
    assert target["status"] == "queued"
    assert target["error_code"] is None
    with repo.transaction() as db:
        event = db.execute("SELECT details FROM events WHERE job_id=%s AND event_type='stage_retry'",
                           (job_id,)).fetchone()
        later = db.execute("SELECT available_at>now() AS later FROM stages WHERE job_id=%s AND name=%s",
                           (job_id, stage["name"])).fetchone()["later"]
    assert event["details"]["attempt"] == 1
    assert later is True
