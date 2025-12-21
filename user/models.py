import secrets

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Создаем модель пользователя"""

    email = models.EmailField(unique=True, verbose_name="email")
    name = None
    phone = models.CharField(
        max_length=35,
        verbose_name="Телефон",
        blank=True,
        null=True,
        help_text="Ваш номер телефона",
    )
    avatar = models.ImageField(
        upload_to="users/avatars/",
        verbose_name="Аватар",
        blank=True,
        null=True,
        help_text="Загрузите аватар (изображение)",
    )
    country = models.TextField(
        max_length=35,
        verbose_name="Страна",
        blank=True,
        null=True,
        help_text="Введите название Вашей страны",
    )
    comment = models.TextField(
        max_length=250, verbose_name="Комментарий", help_text="Введите комментарий"
    )
    token = models.CharField(
        max_length=65, blank=True, null=True, help_text="Токен для активации аккаунта"
    )
    reset_token = models.CharField(max_length=64, blank=True, null=True)
    is_manager = models.BooleanField(default=False)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

    def generate_token(self):
        self.token = secrets.token_urlsafe(32)
        self.save()

    def generate_reset_token(self):
        self.reset_token = secrets.token_urlsafe(32)
        self.save()

    class Meta:
        verbose_name = "Получатель рассылки"
        verbose_name_plural = "Получатели рассылок"
        permissions = [
            ("can_view_all_mailings", "Может просматривать все рассылки"),
            ("can_block_users", "Может блокировать пользователей"),
            ("can_disable_mailings", "Может отключать рассылки"),
        ]

    def __str__(self):
        return f"{self.username} ({self.email})"
