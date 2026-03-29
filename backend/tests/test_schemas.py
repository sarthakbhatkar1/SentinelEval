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
        assert run.model == "gpt-4o"
        assert run.provider == "openai"
        assert run.scoring_rubric == "exact_match"

    def test_red_team_create_defaults(self):
        job = RedTeamCreate()
        assert job.model == "gpt-4o"
        assert len(job.attack_categories) == 5

    def test_guardrail_check_defaults(self):
        check = GuardrailCheckRequest(text="hello")
        assert check.direction == "input"

    def test_test_case_defaults(self):
        tc = TestCase(prompt="Q", expected_behavior="A")
        assert tc.tags == []
