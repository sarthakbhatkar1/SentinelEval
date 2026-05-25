import pytest

from backend.schemas.api import (
    EvalRunCreate,
    TestCase,
    RedTeamCreate,
    GuardrailCheckRequest,
)


class TestSchemaValidation:
    def test_eval_run_create(self):
        run = EvalRunCreate(
            suite_name="test",
            test_cases=[TestCase(prompt="What?", expected_behavior="Answer")],
            model="gpt-4o",
            provider="openai",
            scoring_rubric="exact_match",
        )
        assert run.suite_name == "test"
        assert len(run.test_cases) == 1

    def test_eval_run_defaults(self):
        run = EvalRunCreate(
            suite_name="test",
            test_cases=[TestCase(prompt="Q", expected_behavior="A")],
        )
        # Defaults target the mock provider so the zero-setup demo path
        # works without anyone configuring keys.
        assert run.model == "mock/echo"
        assert run.provider == "mock"
        assert run.scoring_rubric == "exact_match"
        # BYOK fields default to None — supplied per-request, never persisted.
        assert run.api_key is None
        assert run.judge_api_key is None
        assert run.fallback_api_key is None

    def test_red_team_create_defaults(self):
        job = RedTeamCreate()
        assert job.model == "mock/echo"
        assert job.provider == "mock"
        assert job.api_key is None
        assert len(job.attack_categories) == 5

    def test_guardrail_check_defaults(self):
        check = GuardrailCheckRequest(text="hello")
        assert check.direction == "input"

    def test_test_case_defaults(self):
        tc = TestCase(prompt="Q", expected_behavior="A")
        assert tc.tags == []
