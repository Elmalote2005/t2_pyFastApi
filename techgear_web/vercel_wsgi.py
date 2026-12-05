import os
import sys
from pathlib import Path

# Agrega la carpeta actual al path
sys.path.insert(0, str(Path(__file__).resolve().parent))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'techgear_web_django.settings')

from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
