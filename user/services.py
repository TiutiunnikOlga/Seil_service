from django.core.cache import cache

from config.settings import CACHE_ENABLED
from user.models import User


def get_user_from_cache():
    if not CACHE_ENABLED:
        return User.objects.all()

    key = "user_list"
    users = cache.get(key)

    if users is not None:
        return users

    users = list(User.objects.all())

    cache.set(key, users, 900)

    return users
