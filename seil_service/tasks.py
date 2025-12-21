from celery import shared_task
from django.utils import timezone

from .models import Mailing


@shared_task
def update_mailing_statuses():
    now = timezone.now()
    print(f"Задача запущена. Текущее время (UTC): {now}")

    updated_count = 0

    """Переводим 'created' → 'started'"""
    for mailing in Mailing.objects.filter(status="created", start_send__lte=now):
        print(f"Запускаем рассылку ID={mailing.id}, start_send={mailing.start_send}")
        mailing.status = "started"
        mailing.save()
        updated_count += 1

    """Переводим 'started' → 'completed'"""
    for mailing in Mailing.objects.filter(status="started", end_time__lte=now):
        print(f"Завершаем рассылку ID={mailing.id}, end_time={mailing.end_time}")
        mailing.status = "completed"
        mailing.save()
        updated_count += 1

    print(f"Обновлено статусов: {updated_count}")
    return updated_count
