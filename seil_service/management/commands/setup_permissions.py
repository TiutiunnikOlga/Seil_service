from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    def handle(self, *args, **options):
        group, created = Group.objects.get_or_create(name="Менеджеры")

        '''Собираем все нужные права'''
        permissions = Permission.objects.filter(
            codename__in=[
                "can_view_all",
                "can_change_status",
                "can_block_user",
            ],
            content_type__model__in=["mailing", "client", "message"],
        )

        group.permissions.set(permissions)

        self.stdout.write(
            self.style.SUCCESS('Группа "Менеджеры" успешно настроена с правами.')
        )
