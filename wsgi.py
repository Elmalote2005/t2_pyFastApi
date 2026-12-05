import os
import sys

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'techgear_web_django.settings')

from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
