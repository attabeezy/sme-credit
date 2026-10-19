"""Run with: python -m streamlit run streamlit_app.py."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from sme_insight.dashboard import main

if __name__ == "__main__":
    main()
