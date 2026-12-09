from pathlib import Path

import pytest

from resume_analyzer import ResumeParseError, analyze, extract_text
from resume_analyzer.analyzer import detect_sections, extract_contact
from resume_analyzer.cli import main
from resume_analyzer.skills import extract_skills

EXAMPLES = Path(__file__).parent.parent / "examples"
RESUME = (EXAMPLES / "sample_resume.txt").read_text()
JOB = (EXAMPLES / "sample_job.txt").read_text()


def test_contact_extraction():
    c = extract_contact(RESUME)
    assert c.email == "jane.doe@example.com"
    assert c.phone and "555" in c.phone
    assert c.linkedin and c.github


def test_sections_detected_and_missing():
    found, missing = detect_sections("EXPERIENCE\nfoo\nSkills:\nbar")
    assert {"experience", "skills"} <= set(found)
    assert missing == ["education"]


def test_skill_extraction_handles_symbols_and_aliases():
    skills = extract_skills("I use C++, C#, Node.js, k8s and Postgres.")
    assert {"c++", "c#", "node.js", "kubernetes", "sql"} <= set(skills)
    assert "java" not in extract_skills("I love javascript")


def test_good_resume_scores_high():
    r = analyze(RESUME)
    assert r.ats_score >= 70
    assert r.action_verb_ratio > 0.8
    assert r.metrics_ratio >= 0.5


def test_job_match_reports_missing_skills():
    r = analyze(RESUME, JOB)
    assert r.job_match is not None
    assert "terraform" in r.job_match.missing_skills
    assert "python" in r.job_match.matched_skills
    assert any("terraform" in s for s in r.suggestions)


def test_weak_resume_gets_suggestions():
    r = analyze("I am a hard worker looking for a job.")
    assert r.ats_score < 20
    assert len(r.suggestions) >= 4


def test_empty_text_raises():
    with pytest.raises(ValueError):
        analyze("   ")


def test_parser_errors(tmp_path):
    with pytest.raises(ResumeParseError):
        extract_text(tmp_path / "missing.txt")
    bad = tmp_path / "resume.xyz"
    bad.write_text("x")
    with pytest.raises(ResumeParseError):
        extract_text(bad)


def test_cli_json_and_error(capsys):
    assert main([str(EXAMPLES / "sample_resume.txt"), "-f", "json"]) == 0
    assert '"ats_score"' in capsys.readouterr().out
    assert main(["nope.txt"]) == 1
