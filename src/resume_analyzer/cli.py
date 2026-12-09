"""Command-line interface."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence

from . import __version__
from .ai import AIReviewError, review_resume
from .analyzer import analyze
from .models import AnalysisResult
from .parser import ResumeParseError, extract_text


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="resume-analyzer",
        description="Analyze a resume for ATS-friendliness and job-description match.",
    )
    p.add_argument("resume", help="Path to resume (.pdf, .docx, .txt, .md)")
    p.add_argument("-j", "--job", help="Path to a job description text file to match against")
    p.add_argument("--ai", action="store_true",
                   help="Add an AI review (needs `pip install anthropic` and ANTHROPIC_API_KEY)")
    p.add_argument("--model", help="Claude model for --ai (default: env RESUME_ANALYZER_MODEL)")
    p.add_argument("-f", "--format", choices=("text", "json"), default="text")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def format_report(r: AnalysisResult) -> str:
    lines = [
        f"Overall score : {r.overall_score}/100",
        f"ATS score     : {r.ats_score}/100",
        f"Word count    : {r.word_count}",
        f"Sections      : {', '.join(r.sections_found) or 'none detected'}",
        f"Skills ({len(r.skills)})  : {', '.join(r.skills) or 'none detected'}",
        f"Action verbs  : {r.action_verb_ratio:.0%} of {r.bullet_count} bullets",
        f"Quantified    : {r.metrics_ratio:.0%} of bullets",
    ]
    if r.job_match:
        jm = r.job_match
        lines += [
            "",
            f"Job match     : {jm.score}/100",
            f"  Matched     : {', '.join(jm.matched_skills) or '-'}",
            f"  Missing     : {', '.join(jm.missing_skills) or '-'}",
        ]
    if r.suggestions:
        lines += ["", "Suggestions:"] + [f"  - {s}" for s in r.suggestions]
    if r.ai_review:
        lines += _format_ai(r.ai_review)
    return "\n".join(lines)


def _format_ai(ai) -> list[str]:
    lines = ["", f"AI review ({ai.model})", f"  {ai.summary}"]
    if ai.fit_score is not None:
        lines.append(f"  Job fit: {ai.fit_score}/100")
    for title, items in (("Strengths", ai.strengths), ("Weaknesses", ai.weaknesses),
                         ("Skill gaps", ai.skill_gaps), ("Next steps", ai.next_steps)):
        if items:
            lines += ["", f"  {title}:"] + [f"    - {i}" for i in items]
    if ai.bullet_rewrites:
        lines += ["", "  Suggested bullet rewrites:"]
        for rw in ai.bullet_rewrites:
            lines += [f"    before: {rw.original}", f"    after : {rw.improved}"]
    return lines


def main(argv: Sequence[str] | None = None, *, ai_client=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        resume = extract_text(args.resume)
        job = extract_text(args.job) if args.job else None
        result = analyze(resume, job)
    except (ResumeParseError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    exit_code = 0
    if args.ai:
        try:
            result.ai_review = review_resume(resume, job, client=ai_client, model=args.model)
        except AIReviewError as exc:
            print(f"warning: AI review skipped: {exc}", file=sys.stderr)
            exit_code = 2  # rule-based report is still printed below

    as_json = args.format == "json"
    print(json.dumps(result.to_dict(), indent=2) if as_json else format_report(result))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
