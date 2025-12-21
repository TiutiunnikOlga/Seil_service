from django.core.mail import send_mail
from django.db import models
from django.utils import timezone

from user.models import User


class Client(models.Model):
    """Модель клиент рассылки"""

    name = models.CharField(max_length=100, verbose_name="Имя")
    email = models.EmailField(verbose_name="Email")
    owner = models.ForeignKey(
        User, on_delete=models.CASCADE, verbose_name="Владелец", null=False, blank=False
    )

    def __str__(self):
        return f"{self.name} ({self.email})"

    class Meta:
        permissions = [
            ("can_view_all", "Может просматривать все"),
        ]


class Message(models.Model):
    """Модель получаемого сообщения"""

    subject_of_letter = models.CharField(
        max_length=50, verbose_name="Тема письма", help_text="Тема"
    )
    description = models.TextField(
        max_length=500, verbose_name="Текст сообщения", help_text="Текст сообщения"
    )

    def __str__(self):
        return self.subject_of_letter

    class Meta:
        permissions = [
            ("can_view_all", "Может просматривать все"),
        ]


class Mailing(models.Model):
    """Модель рассылки сообщений"""

    STATUS = [
        ("created", "Создана"),
        ("started", "Запущена"),
        ("completed", "Завершена"),
    ]
    start_send = models.DateTimeField(verbose_name="Дата и время первой отправки")
    end_time = models.DateTimeField(verbose_name="Дата и время окончания рассылки")
    status = models.CharField(
        max_length=15, choices=STATUS, default="created", verbose_name="Статус рассылки"
    )
    message = models.ForeignKey(
        Message, verbose_name="Сообщение", on_delete=models.CASCADE
    )
    recipients = models.ManyToManyField(
        Client, verbose_name="Получатели рассылки", related_name="created_mailings"
    )

    total_sent = models.IntegerField(default=0, verbose_name="Всего отправлено")
    success_count = models.IntegerField(default=0, verbose_name="Успешно доставлено")
    failed_count = models.IntegerField(default=0, verbose_name="Ошибки отправки")
    owner = models.ForeignKey(
        User,
        related_name="mailings",
        verbose_name="Владелец",
        help_text="Укажите владельца",
        blank=True,
        null=True,
        on_delete=models.SET_NULL,
    )

    def __str__(self):
        return f"Рассылка #{self.id} - {self.message.subject_of_letter}"

    def send(self):
        now = timezone.now()

        """Проверка: возможности отправки."""
        if not (self.start_send <= now <= self.end_time):
            return {
                "success": False,
                "message": "Рассылка неактивна: текущее время вне диапазона отправки.",
            }

        sent_count = 0
        failed_count = 0

        for client in self.recipients.all():
            try:
                send_mail(
                    subject=self.message.subject,
                    message=self.message.body,
                    from_email=None,
                    recipient_list=[client.email],
                    fail_silently=False,
                )

                MailAttempt.objects.create(
                    mailing=self, client=client, status="success"
                )
                sent_count += 1

            except Exception as e:
                MailAttempt.objects.create(
                    mailing=self, client=client, status="failed", error_message=str(e)
                )
                failed_count += 1

        self.total_sent += sent_count + failed_count
        self.success_count += sent_count
        self.failed_count += failed_count
        self.save()

        return {
            "success": True,
            "sent": sent_count,
            "failed": failed_count,
            "total": sent_count + failed_count,
        }

    class Meta:
        permissions = [
            ("can_view_all", "Может просматривать все"),
            ("can_block_user", "Может блокировать пользователей"),
            ("can_change_status", "Может менять статус рассылки"),
        ]


class MailAttempt(models.Model):
    """Модель попытки рассылки"""

    STATUS = [
        ("success", "Успешно"),
        ("failed", "Не успешно"),
    ]
    attempted_at = models.DateTimeField(
        auto_now_add=True, verbose_name="Дата и время попытки"
    )
    status = models.CharField(
        max_length=20, choices=STATUS, verbose_name="Статус выполнения"
    )
    server_response = models.TextField(
        blank=True, null=True, verbose_name="Ответ сервера"
    )
    mailing = models.ForeignKey(
        Mailing,
        on_delete=models.CASCADE,
        related_name="attempts",
        verbose_name="Рассылка",
    )
    client = models.ForeignKey(
        "Client", on_delete=models.CASCADE, null=True, blank=True
    )
    error_message = models.TextField(null=True, blank=True)

    class Meta:
        verbose_name = "Попытка рассылки"
        verbose_name_plural = "Попытки рассылки"
        ordering = ["-attempted_at"]

    def __str__(self):
        return f"Попытка {self.status} для рассылки #{self.mailing.id}"
