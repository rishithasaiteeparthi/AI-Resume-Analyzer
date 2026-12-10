"""Resume Analyzer: score resumes for ATS-friendliness and job-description match."""

from .ai import AIReviewError, review_resume
from .analyzer import analyze
from .models import AIReview, AnalysisResult
from .parser import ResumeParseError, extract_text

__all__ = [
    "analyze", "review_resume", "AnalysisResult", "AIReview",
    "extract_text", "ResumeParseError", "AIReviewError",
]
__version__ = "2.1.0"
