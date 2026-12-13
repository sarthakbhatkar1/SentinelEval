import uuid

import pytest

from backend.core import runner, sse
from backend.models.database import async_session, init_db
from backend.models.tables import EvalRun, RedTeamJob
from backend.schemas.api import EvalRunCreate, RedTeamCreate


@pytest.fixture(autouse=True)
async def schema():
    await init_db()


async def _add(row):
    async with async_session() as db:
        db.add(row)
        await db.commit()
    return row


async def _get(model, key):
    async with async_session() as db:
        return await db.get(model, key)


def _eval_run(**kw):
    return EvalRun(
        run_id=uuid.uuid4(), suite_name="runner", model="mock/echo", provider="mock", **kw
    )


async def test_run_failure_is_recorded_without_the_key(monkeypatch):
    async def boom(**_):
        raise RuntimeError("bad key sk-secret")

    monkeypatch.setattr(runner, "run_evaluation", boom)
    row = await _add(_eval_run())
    queue = sse.subscribe(row.run_id)
    body = EvalRunCreate(suite_name="runner", test_cases=[], api_key="sk-secret")

    await runner.execute_run_in_background(row.run_id, body)

    saved = await _get(EvalRun, row.run_id)
    assert saved.status == "failed"
    assert saved.error_message == "bad key [REDACTED]"
    assert queue.get_nowait()["event"] == "done"


async def test_red_team_failure_marks_job_failed(monkeypatch):
    async def boom(**_):
        raise RuntimeError("boom")

    monkeypatch.setattr(runner, "run_red_team", boom)
    job = await _add(RedTeamJob(job_id=uuid.uuid4(), model="mock/echo", provider="mock"))

    await runner.execute_redteam_in_background(job.job_id, RedTeamCreate())

    assert (await _get(RedTeamJob, job.job_id)).status == "failed"


async def test_orphaned_red_team_job_is_reset_without_orphaned_runs():
    await runner.reset_orphaned_runs()
    job = await _add(RedTeamJob(job_id=uuid.uuid4(), model="m", provider="mock", status="running"))
    await runner.reset_orphaned_runs()
    assert (await _get(RedTeamJob, job.job_id)).status == "failed"


async def test_orphaned_run_is_reset():
    row = await _add(_eval_run(status="running"))
    await runner.reset_orphaned_runs()
    assert (await _get(EvalRun, row.run_id)).status == "failed"


async def test_sse_stream_ends_on_done():
    run_id = uuid.uuid4()
    queue = sse.subscribe(run_id)
    sse.publish(run_id, "result", {"n": 1})
    sse.publish_done(run_id)
    events = [chunk async for chunk in sse.event_stream(run_id, queue)]
    assert [e.split("\n")[0] for e in events] == ["event: result", "event: done"]
