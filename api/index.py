import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'smart_recipe_generator.settings')

from django.core.wsgi import get_wsgi_application

app = get_wsgi_application()
handler = app