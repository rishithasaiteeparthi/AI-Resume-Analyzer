"""Core resume analysis and scoring logic. Pure functions, no I/O."""

from __future__ import annotations

import re

from .models import AnalysisResult, ContactInfo, JobMatch
from .skills import extract_keywords, extract_skills

SECTION_ALIASES: dict[str, tuple[str, ...]] = {
    "summary": ("summary", "profile", "objective", "about me", "professional summary"),
    "experience": (
        "experience", "work experience", "professional experience",
        "employment history", "work history",
    ),
    "education": ("education", "academic background", "qualifications"),
    "skills": ("skills", "technical skills", "core competencies", "technologies"),
    "projects": ("projects", "personal projects", "key projects"),
    "certifications": ("certifications", "certificates", "licenses"),
}
REQUIRED_SECTIONS = ("experience", "education", "skills")

ACTION_VERBS = frozenset(
    """achieved administered analyzed architected automated built collaborated created
    delivered deployed designed developed drove enhanced established executed implemented
    improved increased integrated launched led managed mentored migrated optimized
    orchestrated owned planned reduced refactored resolved scaled shipped simplified
    spearheaded streamlined supported tested trained transformed wrote""".split()
)

BULLET_RE = re.compile(r"^\s*(?:[-•*–·▪●◦]|\d+[.)])\s+(.*\S)")
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE_RE = re.compile(
    r"(?<!\d)(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{3,5}\)?[\s.-]?)\d{3}[\s.-]?\d{3,4}(?!\d)"
)
LINKEDIN_RE = re.compile(r"(?:https?://)?(?:www\.)?linkedin\.com/in/[\w\-%]+/?", re.I)
GITHUB_RE = re.compile(r"(?:https?://)?(?:www\.)?github\.com/[\w\-]+/?", re.I)
METRIC_RE = re.compile(
    r"\$\s?\d|\d+(?:[.,]\d+)?\s?(?:%|x\b|k\b|m\b|million|billion|users|customers|ms\b|requests)",
    re.I,
)


def analyze(resume_text: str, job_description: str | None = None) -> AnalysisResult:
    """Analyze ``resume_text`` and optionally compare it to ``job_description``."""
    if not resume_text or not resume_text.strip():
        raise ValueError("Resume text is empty.")

    words = re.findall(r"\b\w+\b", resume_text)
    contact = extract_contact(resume_text)
    found, missing = detect_sections(resume_text)
    skills = extract_skills(resume_text)
    bullets = extract_bullets(resume_text)
    verb_ratio = _ratio(sum(_starts_with_action_verb(b) for b in bullets), len(bullets))
    metric_ratio = _ratio(sum(bool(METRIC_RE.search(b)) for b in bullets), len(bullets))

    ats = (
        _contact_score(contact)
        + _section_score(found)
        + _impact_score(verb_ratio, metric_ratio, bool(bullets))
        + _length_score(len(words))
        + _skills_score(len(skills))
    )

    job_match = match_job(resume_text, skills, job_description) if job_description else None
    overall = ats if job_match is None else 0.4 * ats + 0.6 * job_match.score

    result = AnalysisResult(
        ats_score=round(ats, 1),
        overall_score=round(overall, 1),
        word_count=len(words),
        contact=contact,
        sections_found=found,
        sections_missing=missing,
        skills=skills,
        bullet_count=len(bullets),
        action_verb_ratio=round(verb_ratio, 2),
        metrics_ratio=round(metric_ratio, 2),
        job_match=job_match,
    )
    result.suggestions = build_suggestions(result)
    return result


# --- extraction helpers -----------------------------------------------------------------


def extract_contact(text: str) -> ContactInfo:
    email = EMAIL_RE.search(text)
    phone = next((m.group().strip() for m in PHONE_RE.finditer(text)
                  if sum(c.isdigit() for c in m.group()) >= 10), None)
    linkedin = LINKEDIN_RE.search(text)
    github = GITHUB_RE.search(text)
    return ContactInfo(
        email=email.group() if email else None,
        phone=phone,
        linkedin=linkedin.group() if linkedin else None,
        github=github.group() if github else None,
    )


def detect_sections(text: str) -> tuple[list[str], list[str]]:
    """Return (sections found, required sections missing)."""
    found: set[str] = set()
    for line in text.splitlines():
        heading = re.sub(r"[^a-z ]", "", line.lower()).strip()
        if not heading or len(heading) > 40:
            continue
        for name, aliases in SECTION_ALIASES.items():
            if heading in aliases:
                found.add(name)
    ordered = [s for s in SECTION_ALIASES if s in found]
    missing = [s for s in REQUIRED_SECTIONS if s not in found]
    return ordered, missing


def extract_bullets(text: str) -> list[str]:
    return [m.group(1) for line in text.splitlines() if (m := BULLET_RE.match(line))]


def _starts_with_action_verb(bullet: str) -> bool:
    first = re.match(r"[A-Za-z]+", bullet)
    return bool(first) and first.group().lower() in ACTION_VERBS


# --- job matching -----------------------------------------------------------------------


def match_job(resume_text: str, resume_skills: list[str], job_description: str) -> JobMatch:
    jd_skills = extract_skills(job_description)
    matched = [s for s in jd_skills if s in resume_skills]
    missing = [s for s in jd_skills if s not in resume_skills]

    jd_keywords = extract_keywords(job_description)
    overlap = _ratio(len(jd_keywords & extract_keywords(resume_text)), len(jd_keywords))

    # Skills dominate when the JD names any; otherwise fall back to keyword overlap.
    if jd_skills:
        score = 100 * (0.7 * _ratio(len(matched), len(jd_skills)) + 0.3 * overlap)
    else:
        score = 100 * overlap
    return JobMatch(round(score, 1), matched, missing, round(overlap, 2))


# --- scoring (weights sum to 100) -------------------------------------------------------


def _contact_score(c: ContactInfo) -> float:  # 15
    return (6 if c.email else 0) + (4 if c.phone else 0) + (3 if c.linkedin else 0) + (
        2 if c.github else 0
    )


def _section_score(found: list[str]) -> float:  # 25
    required = sum(s in found for s in REQUIRED_SECTIONS) * 6
    optional = min(sum(s in found for s in ("summary", "projects", "certifications")), 2) * 3.5
    return required + optional


def _impact_score(verb_ratio: float, metric_ratio: float, has_bullets: bool) -> float:  # 30
    if not has_bullets:
        return 0.0
    return 15 * verb_ratio + 15 * min(1.0, metric_ratio / 0.4)


def _length_score(word_count: int) -> float:  # 10
    if 350 <= word_count <= 900:
        return 10.0
    if word_count < 350:
        return 10.0 * word_count / 350
    return max(0.0, 10.0 - (word_count - 900) / 150)


def _skills_score(skill_count: int) -> float:  # 20
    return 20.0 * min(1.0, skill_count / 10)


def _ratio(part: float, whole: float) -> float:
    return part / whole if whole else 0.0


# --- suggestions ------------------------------------------------------------------------


def build_suggestions(r: AnalysisResult) -> list[str]:
    tips: list[str] = []
    if not r.contact.email:
        tips.append("Add a professional email address.")
    if not r.contact.phone:
        tips.append("Add a phone number so recruiters can reach you.")
    if not r.contact.linkedin:
        tips.append("Include your LinkedIn profile URL.")
    for section in r.sections_missing:
        tips.append(f"Add a clearly labeled '{section.title()}' section; ATS parsers look for it.")
    if r.bullet_count == 0:
        tips.append("Use bullet points to describe achievements; paragraphs are hard to scan.")
    else:
        if r.action_verb_ratio < 0.6:
            tips.append("Start more bullets with strong action verbs (built, led, optimized).")
        if r.metrics_ratio < 0.3:
            tips.append("Quantify impact: add numbers, percentages or scale to more bullets.")
    if r.word_count < 350:
        tips.append("Resume looks thin; expand on projects, impact and responsibilities.")
    elif r.word_count > 900:
        tips.append("Resume is long; trim to the most relevant content (1-2 pages).")
    if len(r.skills) < 6:
        tips.append("List more relevant technical skills, using standard names.")
    if r.job_match and r.job_match.missing_skills:
        tips.append(
            "Missing skills from the job description: " + ", ".join(r.job_match.missing_skills)
            + ". Add them only if you genuinely have them."
        )
    return tips
