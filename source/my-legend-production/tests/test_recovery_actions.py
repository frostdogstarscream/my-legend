"""Recovery actions follow the classified error, not just the job status."""
from my_legend_production.production.recovery import flow_recovery


def row(status="failed"):
    return {"status": status, "request": {"output": "h5"}}


def job(status="failed", detail=None):
    return {"id": "j1", "status": status, "artifacts": [], "unsettled_calls": 0,
            "error_detail": detail or {}, "stages": []}


def test_retryable_failure_offers_retry_without_resume():
    actions = flow_recovery(row(), {"sound": job(detail={"code": "RATE_LIMITED", "retryable": True})}, [])["actions"]
    assert "retry" in actions
    assert "resume" not in actions


def test_auth_failure_is_not_retryable():
    actions = flow_recovery(row(), {"sound": job(detail={"code": "AUTH_FAILED", "retryable": False})}, [])["actions"]
    assert "retry" not in actions


def test_unknown_calls_still_query_before_any_retry():
    sound = job(status="needs_input", detail={"code": "RATE_LIMITED", "retryable": True})
    sound["unsettled_calls"] = 1
    calls = [{"call_key": "story:planning-budget", "state": "unknown", "stage_name": "story",
              "stage_status": "needs_input"}]
    data = flow_recovery(row("needs_input"), {"sound": sound}, calls)
    assert data["actions"] == ["reconcile", "remake"]
