from django.contrib import admin

from user.models import User


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = (
        "email",
        "username",
        "phone",
        "country",
        "comment",
    )
    search_fields = ("email", "username")
    list_filter = (
        "username",
        "country",
    )
