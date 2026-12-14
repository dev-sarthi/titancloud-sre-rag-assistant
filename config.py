import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")
PDF = ROOT / os.getenv("PDF_PATH", "data/titancloud_sre_incident_runbook_50p.pdf")
MODEL = os.getenv("EMBEDDER", "bow")
DB = ROOT / "chroma_db"
os.environ["ANONYMIZED_TELEMETRY"] = "False"
os.environ["HF_HUB_OFFLINE"] = "1"
