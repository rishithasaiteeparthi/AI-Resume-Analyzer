"""Entry point for Streamlit (local run and Streamlit Community Cloud)."""

import sys
from pathlib import Path

# Lets the app run without `pip install -e .` (for example on Streamlit Cloud).
sys.path.insert(0, str(Path(__file__).parent / "src"))

from resume_analyzer.web import main  # noqa: E402

main()
