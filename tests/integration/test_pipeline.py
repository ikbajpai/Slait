"""Integration tests — full pipeline with mock LLM."""

import json
from pathlib import Path

import pytest

from slait.config.schema import AppConfig, LLMConfig, OutputConfig
from slait.pipeline.runner import PipelineError, run


@pytest.fixture
def good_session_file(tmp_path) -> Path:
    content = json.dumps({"messages": [
        {"role": "user", "content": "I need to add pagination to the user list API endpoint."},
        {
            "role": "assistant",
            "content": (
                "Before I start, let me make sure I understand:\n"
                "1. You want server-side pagination (limit/offset or cursor-based)?\n"
                "2. Should the response include total count?\n"
                "3. What's the current endpoint?"
            ),
        },
        {"role": "user", "content": "Yes, limit/offset. Include total count. It's GET /api/users."},
        {
            "role": "assistant",
            "content": (
                "Here's my plan:\n"
                "1. Add `limit` and `offset` query params (defaults: limit=20, offset=0)\n"
                "2. Query the DB with LIMIT/OFFSET\n"
                "3. Return `{items: [...], total: N, limit: N, offset: N}`\n\n"
                "```python\n"
                "@app.get('/api/users')\n"
                "def get_users(limit: int = 20, offset: int = 0, db: Session = Depends(get_db)):\n"
                "    total = db.query(User).count()\n"
                "    users = db.query(User).offset(offset).limit(limit).all()\n"
                "    return {'items': users, 'total': total, 'limit': limit, 'offset': offset}\n"
                "```"
            ),
        },
        {"role": "user", "content": "Looks good. Does this handle the case where offset > total?"},
        {
            "role": "assistant",
            "content": (
                "Good catch — yes, SQLAlchemy will simply return an empty list when offset >= total, "
                "so the response will be `{items: [], total: N, limit: N, offset: N}`. "
                "That's the standard behavior and usually desirable. "
                "If you want an error instead, add: `if offset >= total and total > 0: raise HTTPException(400)`"
            ),
        },
    ]})
    path = tmp_path / "good_session.json"
    path.write_text(content)
    return path


@pytest.fixture
def no_llm_config():
    return AppConfig(
        llm=LLMConfig(provider="none"),
        output=OutputConfig(format="json"),
        rubric="default",
    )


class TestPipelineIntegration:
    def test_full_pipeline_no_llm(self, good_session_file, no_llm_config):
        """Full pipeline runs without LLM and produces a JSON report."""
        result = run(no_llm_config, good_session_file)
        assert result
        data = json.loads(result)
        assert "overall" in data
        assert data["overall"]["score"] >= 1.0
        assert data["overall"]["score"] <= 5.0

    def test_pipeline_raises_on_missing_file(self, no_llm_config, tmp_path):
        with pytest.raises(PipelineError):
            run(no_llm_config, tmp_path / "nonexistent.json")

    def test_pipeline_output_to_file(self, good_session_file, no_llm_config, tmp_path):
        output_file = tmp_path / "report.json"
        run(no_llm_config, good_session_file, output_file)
        assert output_file.exists()
        data = json.loads(output_file.read_text())
        assert "overall" in data

    def test_pipeline_produces_category_scores(self, good_session_file, no_llm_config):
        result = run(no_llm_config, good_session_file)
        data = json.loads(result)
        category_names = [c["name"] for c in data["categories"]]
        assert "problem_understanding" in category_names
        assert "decomposition_planning" in category_names

    def test_good_session_scores_above_average(self, good_session_file, no_llm_config):
        """A well-structured session should score above 2.5 on rule-based evaluation."""
        result = run(no_llm_config, good_session_file)
        data = json.loads(result)
        assert data["overall"]["score"] >= 2.5
