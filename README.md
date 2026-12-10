# AI Resume Analyzer

[![CI](https://github.com/rishithasaiteeparthi/AI-Resume-Analyzer/actions/workflows/ci.yml/badge.svg)](https://github.com/rishithasaiteeparthi/AI-Resume-Analyzer/actions)

A hybrid resume analyzer. A fast, deterministic **rule-based engine** scores
ATS-friendliness and job-description match, and an optional **AI review (Claude)**
adds human-style feedback: strengths, weaknesses, skill gaps, rewritten bullets and next steps.

## Features

- **Web app** (Streamlit): upload a resume, paste a job description, see scores and feedback
- **AI review** via the Anthropic Claude API: structured, validated JSON feedback
  with bullet rewrites that never invent facts (unknown metrics become `[X%]` placeholders)
- Reads `.pdf`, `.docx`, `.txt`, `.md`
- Detects contact info (email, phone, LinkedIn, GitHub) and standard sections
- Extracts skills from a 40+ skill taxonomy with aliases (`k8s` → kubernetes, `Postgres` → sql)
- Measures impact: share of bullets with action verbs and quantified results
- Job-description match: matched / missing skills and keyword overlap
- Text or JSON output; usable as a web app, a CLI or a library

## Web app

Run it locally:

```bash
pip install -e ".[web]"
streamlit run streamlit_app.py
```

Open http://localhost:8501. The AI review is optional: paste your Anthropic API key in the
sidebar (it is used for the current session only and never stored). Without a key you still get
the free, offline rule-based analysis.

## Install (command line)

Requires Python 3.10 or newer.

```bash
git clone https://github.com/rishithasaiteeparthi/AI-Resume-Analyzer.git
cd AI-Resume-Analyzer
python -m venv .venv
```

Activate the virtual environment:

```bash
# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate
```

Then install:

```bash
pip install -e ".[all]"        # use ".[all,dev]" to run tests
```

## AI setup (command line)

Set your Anthropic API key (get one at https://console.anthropic.com):

```bash
# Windows (cmd)
set ANTHROPIC_API_KEY=your-key

# Windows (PowerShell)
$env:ANTHROPIC_API_KEY="your-key"

# macOS / Linux
export ANTHROPIC_API_KEY="your-key"
```

Run with the AI review:

```bash
resume-analyzer my_resume.pdf --job job.txt --ai
```

Override the model with `--model` or the `RESUME_ANALYZER_MODEL` environment variable.
Without `--ai`, everything runs offline and for free. If the AI call fails, the rule-based
report is still printed and the exit code is 2.

Privacy note: with the AI review, resume text is sent to the Anthropic API. Never commit your API key.

## Usage

```bash
resume-analyzer examples/sample_resume.txt
resume-analyzer my_resume.pdf --job job_description.txt
resume-analyzer my_resume.docx -f json
```

As a library:

```python
from resume_analyzer import analyze, extract_text

result = analyze(extract_text("resume.pdf"), extract_text("job.txt"))
print(result.overall_score, result.job_match.missing_skills)
```

## How scoring works

ATS score (0-100): contact info 15 · sections 25 · impact (action verbs + metrics) 30 ·
length 10 · skills 20. With a job description, overall = 40% ATS + 60% job match.
Weights are plain functions in `analyzer.py`, so they're easy to tune.

## Project layout

```
streamlit_app.py        web app entry point
requirements.txt        dependencies for Streamlit Cloud
src/resume_analyzer/
  analyzer.py   rule-based scoring (pure functions)
  ai.py         Claude review: prompt, API call, JSON validation
  web.py        Streamlit user interface
  parser.py     file reading
  skills.py     skill taxonomy, keyword extraction
  models.py     dataclasses
  cli.py        command-line interface
tests/          pytest suite
```

## Development

```bash
pip install -e ".[all,dev]"
ruff check .
pytest --cov=resume_analyzer
```

## Roadmap ideas

Embedding-based semantic matching · section-wise scoring · DOCX/PDF report export.

## License

MIT
