import os
import django
from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.base")
django.setup()

from channels.routing import ProtocolTypeRouter

application = ProtocolTypeRouter({
    "http": get_asgi_application(),
})