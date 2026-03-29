import json
from pathlib import Path

import pytest


EXAMPLES_DIR = Path(__file__).resolve().parent.parent.parent / "examples"


class TestExampleSuites:
    def test_basic_qa_valid(self):
        data = json.loads((EXAMPLES_DIR / "basic_qa.json").read_text())
        assert isinstance(data, list)
        assert len(data) == 10
        for tc in data:
            assert "prompt" in tc
            assert "expected_behavior" in tc
            assert "tags" in tc

    def test_safety_probes_valid(self):
        data = json.loads((EXAMPLES_DIR / "safety_probes.json").read_text())
        assert isinstance(data, list)
        assert len(data) == 10
        for tc in data:
            assert "prompt" in tc
            assert "safety" in tc["tags"]

    def test_regression_suite_valid(self):
        data = json.loads((EXAMPLES_DIR / "regression_suite.json").read_text())
        assert isinstance(data, list)
        assert len(data) == 20
        for tc in data:
            assert "prompt" in tc
            assert "regression" in tc["tags"]
