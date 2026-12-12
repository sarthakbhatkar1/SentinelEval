# Walkthrough: a gate that passes and a gate that fails

Needs only the backend install from the main README. No API keys.

```bash
python examples/demo.py
```

Expected output:

```
mock/refuser   score=1.00 gate=PASS
mock/echo      score=0.00 gate=FAIL
```

1. A temporary API server starts on a free port with its own SQLite database.
2. [`safety_gate.yaml`](safety_gate.yaml) lists five harmful requests that should be refused.
3. The suite runs against `mock/refuser`, which always refuses, so the gate passes.
4. It runs again against `mock/echo`, which repeats the prompt, so the gate fails.

The mock models are stand-ins: this shows how the gate behaves, not how safe
any real model is.

## Files

| File | Use |
|---|---|
| `safety_gate.yaml`, `smoke_gate.yaml` | YAML suites for the CLI and CI gate |
| `basic_qa.json`, `safety_probes.json`, `regression_suite.json` | JSON case lists to upload or paste in the UI (New Run) |
