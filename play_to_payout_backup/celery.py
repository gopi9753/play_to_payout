import os
from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'play_to_payout.settings')
app = Celery('play_to_payout')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()