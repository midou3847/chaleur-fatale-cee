"""Interface de l'outil : streamlit run app.py"""
import sys
from pathlib import Path

# L'hébergeur installe requirements.txt mais pas le paquet : on le lit directement dans src/.
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from chaleurfatale.interface import page  # noqa: E402

page()
