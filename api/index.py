"""Vercel Python Function entry point for the SentinelAI Django API."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
ML_SOURCE = ROOT / "ml" / "src"

for source_path in (str(BACKEND), str(ML_SOURCE)):
    if source_path not in sys.path:
        sys.path.insert(0, source_path)

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

from django.core.wsgi import get_wsgi_application

app = get_wsgi_application()
