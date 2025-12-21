import os

from celery import Celery
from celery.schedules import crontab


os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

app = Celery("seil_service")

'''Загружаем настройки из Django'''
app.config_from_object("django.conf:settings", namespace="CELERY")

'''Автоматически находит задачи в файлах tasks.py'''
app.autodiscover_tasks()

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

app = Celery("seil_service")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()

'''Периодические задачи'''
app.conf.beat_schedule = {
    "update-mailing-statuses": {
        "task": "seil_service.tasks.update_mailing_statuses",
        "schedule": crontab(
            minute="*/5"
        ),
    },
}
