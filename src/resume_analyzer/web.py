"""Streamlit web interface. Run locally with: streamlit run streamlit_app.py"""

from __future__ import annotations

import streamlit as st

from .ai import DEFAULT_MODEL, AIReviewError, create_client, review_resume
from .analyzer import analyze
from .models import AIReview, AnalysisResult
from .parser import ResumeParseError, extract_text_from_bytes

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
REPO_URL = "https://github.com/rishithasaiteeparthi/AI-Resume-Analyzer"


def main() -> None:
    st.set_page_config(page_title="AI Resume Analyzer", page_icon="📄", layout="wide")
    st.title("📄 AI Resume Analyzer")
    st.caption("ATS score, job-description match and optional Claude-powered feedback.")

    api_key, model = _sidebar()

    resume_col, job_col = st.columns(2)
    with resume_col:
        st.subheader("Resume")
        upload = st.file_uploader("Upload (PDF, DOCX, TXT, MD)", type=["pdf", "docx", "txt", "md"])
        pasted = st.text_area("...or paste the resume text", height=180)
    with job_col:
        st.subheader("Job description (optional)")
        job_text = st.text_area("Job description", height=300, label_visibility="collapsed")

    use_ai = st.checkbox(
        "Add AI review (enter your Anthropic API key in the sidebar)",
        value=bool(api_key),
        disabled=not api_key,
    )

    if not st.button("Analyze", type="primary"):
        return

    resume_text = _read_resume(upload, pasted)
    if resume_text is None:
        return

    job = job_text.strip() or None
    result = analyze(resume_text, job)

    if use_ai and api_key:
        with st.spinner("Asking Claude for a detailed review..."):
            try:
                client = create_client(api_key)
                result.ai_review = review_resume(
                    resume_text, job, client=client, model=model or None
                )
            except AIReviewError as exc:
                st.warning(f"AI review skipped: {exc}")

    _render(result)


def _sidebar() -> tuple[str, str]:
    with st.sidebar:
        st.header("AI settings")
        api_key = st.text_input(
            "Anthropic API key",
            type="password",
            help="Optional. Used only for this session and never stored.",
        ).strip()
        model = st.text_input("Model", value=DEFAULT_MODEL).strip()
        st.info(
            "Without a key you still get the free rule-based analysis. "
            "With a key, your resume text is sent to the Anthropic API."
        )
        st.markdown(f"[Source code on GitHub]({REPO_URL})")
    return api_key, model


def _read_resume(upload, pasted: str) -> str | None:
    if upload is not None:
        data = upload.getvalue()
        if len(data) > MAX_UPLOAD_BYTES:
            st.error("File is larger than 5 MB.")
            return None
        try:
            return extract_text_from_bytes(data, upload.name)
        except ResumeParseError as exc:
            st.error(str(exc))
            return None
    if pasted.strip():
        return pasted
    st.error("Upload a resume or paste its text first.")
    return None


def _md(text: str) -> str:
    """Escape '$' so dollar amounts are not rendered as math."""
    return text.replace("$", r"\$")


def _bullets(items: list[str]) -> str:
    return "\n".join(f"- {_md(item)}" for item in items)


def _render(result: AnalysisResult) -> None:
    st.divider()
    columns = st.columns(3 if result.job_match else 2)
    columns[0].metric("Overall score", f"{result.overall_score}/100")
    columns[1].metric("ATS score", f"{result.ats_score}/100")
    if result.job_match:
        columns[2].metric("Job match", f"{result.job_match.score}/100")
    st.progress(int(round(result.overall_score)))

    left, right = st.columns(2)
    with left:
        st.subheader("Profile")
        contact = result.contact
        st.markdown(
            f"- **Email:** {contact.email or '-'}\n"
            f"- **Phone:** {contact.phone or '-'}\n"
            f"- **LinkedIn:** {contact.linkedin or '-'}\n"
            f"- **GitHub:** {contact.github or '-'}"
        )
        st.markdown(f"**Sections found:** {', '.join(result.sections_found) or 'none'}")
        st.markdown(f"**Skills ({len(result.skills)}):** {', '.join(result.skills) or 'none'}")
        st.markdown(
            f"**Action verbs:** {result.action_verb_ratio:.0%} of {result.bullet_count} bullets  \n"
            f"**Quantified bullets:** {result.metrics_ratio:.0%}  \n"
            f"**Word count:** {result.word_count}"
        )
    with right:
        st.subheader("Suggestions")
        if result.suggestions:
            st.markdown(_bullets(result.suggestions))
        else:
            st.success("No major issues found.")

    if result.job_match:
        st.subheader("Job match details")
        matched, missing = st.columns(2)
        matched.markdown("**Matched skills**")
        matched.markdown(_bullets(result.job_match.matched_skills) or "-")
        missing.markdown("**Missing skills**")
        missing.markdown(_bullets(result.job_match.missing_skills) or "-")

    if result.ai_review:
        _render_ai(result.ai_review)


def _render_ai(ai: AIReview) -> None:
    st.divider()
    st.subheader("🤖 AI review")
    st.caption(f"Model: {ai.model}")
    st.info(_md(ai.summary))
    if ai.fit_score is not None:
        st.metric("AI job-fit score", f"{ai.fit_score}/100")
    for title, items in (
        ("Strengths", ai.strengths),
        ("Weaknesses", ai.weaknesses),
        ("Skill gaps", ai.skill_gaps),
        ("Next steps", ai.next_steps),
    ):
        if items:
            st.markdown(f"**{title}**")
            st.markdown(_bullets(items))
    if ai.bullet_rewrites:
        st.markdown("**Suggested bullet rewrites**")
        for rewrite in ai.bullet_rewrites:
            before, after = _md(rewrite.original), _md(rewrite.improved)
            st.markdown(f"**Before:** {before}\n\n**After:** {after}")
