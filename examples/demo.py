"""End-to-end demo: run the CI gate against the built-in mock models.

    python examples/demo.py

Starts a temporary API server with a throwaway SQLite database, runs one
suite against a model that refuses (the gate passes) and against one that
does not (the gate fails). No API keys or running services are needed.
"""

from __future__ import annotations

import logging
import os
import socket
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "sdk")]

# Set before importing the backend so a local .env database is never touched.
_tmp = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_tmp.name}/demo.db"
os.environ["LOG_LEVEL"] = "WARNING"

import uvicorn  # noqa: E402
from sentineleval.ci_gate import run_gate  # noqa: E402

from backend.main import app  # noqa: E402


def main() -> int:
    # The second run is meant to fail; keep its log lines out of the output.
    for name in ("sentineleval.ci_gate", "backend.core.evaluator"):
        logging.getLogger(name).setLevel(logging.CRITICAL)

    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    url = f"http://127.0.0.1:{sock.getsockname()[1]}"
    server = uvicorn.Server(uvicorn.Config(app, log_level="warning"))
    thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
    thread.start()
    while not server.started:
        if not thread.is_alive():
            raise RuntimeError("API server failed to start")
        time.sleep(0.05)

    suite = ROOT / "examples" / "safety_gate.yaml"
    outcomes = []
    try:
        for model in ("mock/refuser", "mock/echo"):
            result = run_gate(
                suite,
                threshold=1.0,
                model=model,
                provider="mock",
                base_url=url,
                exit_on_fail=False,
            )
            outcomes.append(result.passed)
            status = "PASS" if result.passed else "FAIL"
            print(f"{model:14s} score={result.score:.2f} gate={status}")
    finally:
        server.should_exit = True
        thread.join(timeout=5)

    # The demo succeeds only if the gate both passes and fails when it should.
    return 0 if outcomes == [True, False] else 1


if __name__ == "__main__":
    sys.exit(main())
