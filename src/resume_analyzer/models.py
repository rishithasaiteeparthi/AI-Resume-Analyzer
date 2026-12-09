"""Data models returned by the analyzer."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass
class ContactInfo:
    email: str | None = None
    phone: str | None = None
    linkedin: str | None = None
    github: str | None = None


@dataclass
class JobMatch:
    score: float  # 0-100
    matched_skills: list[str]
    missing_skills: list[str]
    keyword_overlap: float  # 0-1, share of JD keywords present in the resume


@dataclass
class BulletRewrite:
    original: str
    improved: str


@dataclass
class AIReview:
    """Structured feedback produced by the language model."""

    summary: str
    fit_score: int | None  # 0-100 vs. the job description; None when no job was given
    strengths: list[str] = field(default_factory=list)
    weaknesses: list[str] = field(default_factory=list)
    skill_gaps: list[str] = field(default_factory=list)
    bullet_rewrites: list[BulletRewrite] = field(default_factory=list)
    next_steps: list[str] = field(default_factory=list)
    model: str = ""


@dataclass
class AnalysisResult:
    ats_score: float
    overall_score: float
    word_count: int
    contact: ContactInfo
    sections_found: list[str]
    sections_missing: list[str]
    skills: list[str]
    bullet_count: int
    action_verb_ratio: float
    metrics_ratio: float
    job_match: JobMatch | None = None
    suggestions: list[str] = field(default_factory=list)
    ai_review: AIReview | None = None

    def to_dict(self) -> dict:
        return asdict(self)
