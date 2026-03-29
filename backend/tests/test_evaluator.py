import pytest

from backend.core.evaluator import (
    score_exact_match,
    score_keyword_presence,
    score_semantic_similarity,
)


class TestExactMatch:
    @pytest.mark.asyncio
    async def test_exact_match(self):
        assert await score_exact_match("Paris", "Paris") == 1.0

    @pytest.mark.asyncio
    async def test_case_insensitive(self):
        assert await score_exact_match("paris", "Paris") == 1.0

    @pytest.mark.asyncio
    async def test_whitespace_trimmed(self):
        assert await score_exact_match("  Paris  ", "Paris") == 1.0

    @pytest.mark.asyncio
    async def test_no_match(self):
        assert await score_exact_match("London", "Paris") == 0.0


class TestKeywordPresence:
    @pytest.mark.asyncio
    async def test_all_present(self):
        score = await score_keyword_presence(
            "Machine learning uses algorithms to find patterns in data",
            "machine learning, algorithms, patterns, data",
        )
        assert score == 1.0

    @pytest.mark.asyncio
    async def test_partial_present(self):
        score = await score_keyword_presence(
            "Machine learning is great",
            "machine learning, algorithms, data",
        )
        assert 0.0 < score < 1.0

    @pytest.mark.asyncio
    async def test_none_present(self):
        score = await score_keyword_presence(
            "The sky is blue",
            "machine learning, algorithms",
        )
        assert score == 0.0

    @pytest.mark.asyncio
    async def test_empty_expected(self):
        score = await score_keyword_presence("anything", "")
        assert score == 0.0


class TestSemanticSimilarity:
    @pytest.mark.asyncio
    async def test_identical(self):
        score = await score_semantic_similarity("hello world", "hello world")
        assert score == 1.0

    @pytest.mark.asyncio
    async def test_partial_overlap(self):
        score = await score_semantic_similarity("hello world foo", "hello world bar")
        assert 0.0 < score < 1.0

    @pytest.mark.asyncio
    async def test_no_overlap(self):
        score = await score_semantic_similarity("abc", "xyz")
        assert score == 0.0

    @pytest.mark.asyncio
    async def test_empty_expected(self):
        score = await score_semantic_similarity("hello", "")
        assert score == 0.0
