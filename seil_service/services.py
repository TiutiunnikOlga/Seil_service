from django.core.cache import cache

from config.settings import CACHE_ENABLED
from seil_service.models import Mailing


def get_mail_from_cache():
    """Получает данные по рассылкам из кэша, если он включен"""
    if not CACHE_ENABLED:
        return Mailing.objects.all()
    key = "mail_list"
    mail = cache.get(key)
    if mail is not None:
        return mail
    mail = Mailing.objects.all()
    cache.set(key, mail, 60 * 15)
    return mail
