from django.core.management.base import BaseCommand
from seil_service.models import Mailing


class Command(BaseCommand):
    help = "Вручную запустить рассылку по ID"

    def add_arguments(self, parser):
        parser.add_argument("mailing_id", type=int, help="ID рассылки")

    def handle(self, *args, **options):
        mailing_id = options["mailing_id"]

        try:
            mailing = Mailing.objects.get(id=mailing_id)
        except Mailing.DoesNotExist:
            self.stdout.write(
                self.style.ERROR(f"Рассылка с ID={mailing_id} не найдена.")
            )
            return

        result = mailing.send()

        if result["success"]:
            self.stdout.write(
                self.style.SUCCESS(
                    f"Рассылка ID={mailing_id} отправлена: "
                    f"всего {result['total']}, успешно {result['sent']}, ошибок {result['failed']}"
                )
            )
        else:
            self.stdout.write(
                self.style.WARNING(
                    f"Рассылка ID={mailing_id} не отправлена: {result['message']}"
                )
            )
