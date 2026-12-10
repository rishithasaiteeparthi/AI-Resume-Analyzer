\# AI Resume Analyzer



\[!\[CI](https://github.com/rishithasaiteeparthi/AI-Resume-Analyzer/actions/workflows/ci.yml/badge.svg)](https://github.com/rishithasaiteeparthi/AI-Resume-Analyzer/actions)



A hybrid resume analyzer. A fast, deterministic \*\*rule-based engine\*\* scores

ATS-friendliness and job-description match, and an optional \*\*AI review (Claude)\*\*

adds human-style feedback: strengths, weaknesses, skill gaps, rewritten bullets and next steps.



\## Features



\- \*\*AI review\*\* via the Anthropic Claude API (`--ai`): structured, validated JSON feedback

&#x20; with bullet rewrites that never invent facts (unknown metrics become `\[X%]` placeholders)

\- Reads `.pdf`, `.docx`, `.txt`, `.md`

\- Detects contact info (email, phone, LinkedIn, GitHub) and standard sections

\- Extracts skills from a 40+ skill taxonomy with aliases (`k8s` → kubernetes, `Postgres` → sql)

\- Measures impact: share of bullets with action verbs and quantified results

\- Job-description match: matched / missing skills and keyword overlap

\- Text or JSON output; usable as a CLI or a library



\## Install



Requires Python 3.10 or newer.



```bash

git clone https://github.com/rishithasaiteeparthi/AI-Resume-Analyzer.git

cd AI-Resume-Analyzer

python -m venv .venv

```



Activate the virtual environment:



```bash

\# Windows

.venv\\Scripts\\activate



\# macOS / Linux

source .venv/bin/activate

```



Then install:



```bash

pip install -e ".\[all]"        # use ".\[all,dev]" to run tests

```



\## AI setup



Set your Anthropic API key (get one at https://console.anthropic.com):



```bash

\# Windows (cmd)

set ANTHROPIC\_API\_KEY=your-key



\# Windows (PowerShell)

$env:ANTHROPIC\_API\_KEY="your-key"



\# macOS / Linux

export ANTHROPIC\_API\_KEY="your-key"

```



Run with the AI review:



```bash

resume-analyzer my\_resume.pdf --job job.txt --ai

```



Override the model with `--model` or the `RESUME\_ANALYZER\_MODEL` environment variable.

Without `--ai`, everything runs offline and for free. If the AI call fails, the rule-based

report is still printed and the exit code is 2.



Privacy note: with `--ai`, resume text is sent to the Anthropic API. Never commit your API key.



\## Usage



```bash

resume-analyzer examples/sample\_resume.txt

resume-analyzer my\_resume.pdf --job job\_description.txt

resume-analyzer my\_resume.docx -f json

```



As a library:



```python

from resume\_analyzer import analyze, extract\_text



result = analyze(extract\_text("resume.pdf"), extract\_text("job.txt"))

print(result.overall\_score, result.job\_match.missing\_skills)

```



\## How scoring works



ATS score (0-100): contact info 15 · sections 25 · impact (action verbs + metrics) 30 ·

length 10 · skills 20. With a job description, overall = 40% ATS + 60% job match.

Weights are plain functions in `analyzer.py`, so they're easy to tune.



\## Project layout



```

src/resume\_analyzer/

&#x20; analyzer.py   rule-based scoring (pure

