import os
import sys
from pathlib import Path

# Esto asegura que Python encuentre la carpeta raíz del proyecto
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'techgear_web_django.settings')

from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
