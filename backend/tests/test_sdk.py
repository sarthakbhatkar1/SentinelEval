import json

import httpx
import pytest
from fastapi.testclient import TestClient
from sentineleval import ci_gate, cli, decorators
from sentineleval.client import AsyncSentinelEvalClient, SentinelEvalClient
from typer.testing import CliRunner

from backend.main import app

SUITE = "examples/safety_gate.yaml"


@pytest.fixture
def api(monkeypatch):
    """Route the SDK's HTTP client into the real app, in process."""
    with TestClient(app) as test_client:

        def make(**kwargs):
            client = SentinelEvalClient(base_url="http://testserver")
            client._client = TestClient(app)
            return client

        monkeypatch.setattr(ci_gate, "SentinelEvalClient", make)
        monkeypatch.setattr(cli, "_make_client", lambda *_: make())
        yield make()
        del test_client


def test_gate_waits_and_passes(api):
    result = ci_gate.run_gate(SUITE, threshold=1.0, model="mock/refuser", provider="mock")
    assert result.passed and result.score == 1.0
    assert "PASS" in str(result)


def test_gate_fails_and_exits(api):
    with pytest.raises(SystemExit) as exit_info:
        ci_gate.run_gate(SUITE, threshold=1.0, model="mock/echo", provider="mock")
    assert exit_info.value.code == 1


def test_gate_waits_past_pending_and_fails_a_failed_run(monkeypatch):
    states = iter(["pending", "running", "failed"])

    def handler(request):
        if request.method == "POST":
            return httpx.Response(200, json={"data": {"run_id": "r1"}})
        data = {"run_id": "r1", "status": next(states), "score": 1.0}
        return httpx.Response(200, json={"success": True, "data": data})

    def make(**_):
        client = SentinelEvalClient()
        client._client = httpx.Client(base_url="http://x", transport=httpx.MockTransport(handler))
        return client

    monkeypatch.setattr(ci_gate, "SentinelEvalClient", make)
    result = ci_gate.run_gate(SUITE, threshold=0.5, exit_on_fail=False)
    assert result.passed is False


def test_provider_key_is_sent_in_the_body_not_the_url():
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(200, json={"data": {}})

    client = SentinelEvalClient(api_key="token")
    client._client = httpx.Client(base_url="http://x", transport=httpx.MockTransport(handler))
    client.run_yaml_suite(SUITE, provider_key="sk-secret")
    client.run_redteam(provider_key="sk-secret", attack_categories=["jailbreak"])

    assert all("sk-secret" not in str(r.url) for r in seen)
    assert all(b"sk-secret" in r.read() for r in seen)
    assert seen[0].headers["content-type"].startswith("multipart/form-data")
    assert seen[1].url.path == "/api/v1/redteam"


def test_wait_times_out_and_reports_missing_runs():
    with pytest.raises(TimeoutError):
        SentinelEvalClient._wait(lambda: {"data": {"status": "running"}}, "x", 0, 0)
    with pytest.raises(RuntimeError, match="Run not found"):
        SentinelEvalClient._wait(lambda: {"success": False, "error": "Run not found"}, "x", 1, 0)


def test_cli_commands(api):
    runner = CliRunner()
    mock = ["--provider", "mock", "--model", "mock/refuser"]

    assert runner.invoke(cli.app, ["gate", "-s", SUITE, "-t", "1.0", *mock]).exit_code == 0
    failing = ["gate", "-s", SUITE, "-t", "1.0", "--provider", "mock", "--model", "mock/echo"]
    assert runner.invoke(cli.app, failing).exit_code == 1
    assert runner.invoke(cli.app, ["gate", "-s", "missing.yaml"]).exit_code == 1

    run = runner.invoke(cli.app, ["run", "-s", SUITE, *mock])
    assert "completed" in run.output
    run_id = api.list_runs(limit=1)["data"][0]["run_id"]
    assert run_id in runner.invoke(cli.app, ["status", run_id, "--json"]).output
    assert "safety-gate" in runner.invoke(cli.app, ["status", run_id]).output

    redteam = runner.invoke(cli.app, ["redteam", *mock, "-c", "jailbreak"])
    assert "completed" in redteam.output
    assert "mock" in runner.invoke(cli.app, ["providers"]).output
    assert api.health()["success"]


def test_cli_main_reports_connection_errors(monkeypatch, capsys):
    def boom():
        raise httpx.ConnectError("refused")

    monkeypatch.setattr(cli, "app", boom)
    with pytest.raises(SystemExit) as exit_info:
        cli.main()
    assert exit_info.value.code == 2
    assert "refused" in capsys.readouterr().out


def test_eval_on_call_returns_result_and_runs_gate(monkeypatch):
    calls = []
    monkeypatch.setattr(ci_gate, "run_gate", lambda **kw: calls.append(kw))
    wrapped = decorators.eval_on_call(SUITE, blocking=True)(lambda x: x * 2)
    assert wrapped(2) == 4
    assert calls[0]["suite_path"] == SUITE


async def test_async_client_posts_suite():
    def handler(request):
        return httpx.Response(200, json=json.loads(request.content))

    async with AsyncSentinelEvalClient() as client:
        client._client = httpx.AsyncClient(
            base_url="http://x", transport=httpx.MockTransport(handler)
        )
        assert (await client.run_suite("s", []))["suite_name"] == "s"
