import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from resume_analyzer import AIReviewError, review_resume
from resume_analyzer.ai import build_user_prompt, parse_review
from resume_analyzer.cli import main

EXAMPLES = Path(__file__).parent.parent / "examples"
RESUME = (EXAMPLES / "sample_resume.txt").read_text()
JOB = (EXAMPLES / "sample_job.txt").read_text()

GOOD = {
    "summary": "Strong backend profile.",
    "fit_score": 82.4,
    "strengths": ["Quantified impact"],
    "weaknesses": ["No Terraform"],
    "skill_gaps": ["terraform", "kafka"],
    "bullet_rewrites": [
        {"original": "Built APIs", "improved": "Built REST APIs serving [X] users"}
    ],
    "next_steps": ["Add a cloud certification"],
}


class FakeClient:
    """Mimics anthropic.Anthropic().messages.create."""

    def __init__(self, text=None, error=None):
        self.calls = []
        self._text, self._error = text, error
        self.messages = SimpleNamespace(create=self._create)

    def _create(self, **kwargs):
        self.calls.append(kwargs)
        if self._error:
            raise self._error
        return SimpleNamespace(content=[SimpleNamespace(type="text", text=self._text)])


def test_review_parses_valid_response():
    client = FakeClient(json.dumps(GOOD))
    review = review_resume(RESUME, JOB, client=client, model="test-model")
    assert review.fit_score == 82
    assert review.skill_gaps == ["terraform", "kafka"]
    assert review.bullet_rewrites[0].improved.endswith("[X] users")
    assert review.model == "test-model"
    assert client.calls[0]["model"] == "test-model"


def test_fit_score_is_none_without_job():
    review = review_resume(RESUME, client=FakeClient(json.dumps(GOOD)))
    assert review.fit_score is None


def test_handles_markdown_fences_and_preamble():
    raw = "Here you go:\n```json\n" + json.dumps(GOOD) + "\n```"
    assert parse_review(raw, has_job=True).summary == "Strong backend profile."


def test_score_is_clamped():
    assert parse_review(json.dumps({**GOOD, "fit_score": 500}), has_job=True).fit_score == 100
    assert parse_review(json.dumps({**GOOD, "fit_score": "n/a"}), has_job=True).fit_score is None


def test_invalid_responses_raise():
    for bad in ("not json at all", "[1, 2]", json.dumps({"strengths": []})):
        with pytest.raises(AIReviewError):
            parse_review(bad, has_job=False)


def test_api_failure_is_wrapped():
    with pytest.raises(AIReviewError):
        review_resume(RESUME, client=FakeClient(error=RuntimeError("rate limited")))


def test_prompt_wraps_inputs_and_truncates():
    prompt = build_user_prompt("x" * 50_000, "job")
    assert "<resume>" in prompt and "<job_description>" in prompt
    assert len(prompt) < 41_000


def test_cli_ai_flag_prints_review(capsys):
    client = FakeClient(json.dumps(GOOD))
    code = main([str(EXAMPLES / "sample_resume.txt"), "--ai"], ai_client=client)
    out = capsys.readouterr().out
    assert code == 0
    assert "AI review" in out and "Strong backend profile." in out


def test_cli_ai_failure_still_prints_rule_based_report(capsys):
    code = main([str(EXAMPLES / "sample_resume.txt"), "--ai"],
                ai_client=FakeClient(error=RuntimeError("boom")))
    assert code == 2
    assert "ATS score" in capsys.readouterr().out
