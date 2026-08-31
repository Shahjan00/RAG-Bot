import os
from pathlib import Path

from celery import Celery

# Load environment variables from .env file
env_path = Path(__file__).resolve().parent.parent / '.env'
if env_path.exists():
    from dotenv import load_dotenv
    load_dotenv(env_path)

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "ragbot.settings")

app = Celery("ragbot")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
