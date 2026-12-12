# SentinelEval SDK and CLI

A Python client and command line for a running SentinelEval server.

```bash
pip install ./sdk
sentineleval gate --suite examples/safety_gate.yaml --provider mock --model mock/refuser --threshold 1.0
```

For a paid provider, set `SENTINELEVAL_PROVIDER_KEY` (or pass `--provider-key`).
The key is forwarded with the run and is not stored.

`gate` exits `0` on pass, `1` on fail and `2` if the server cannot be reached or rejects the request.
