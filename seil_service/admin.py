from django.contrib import admin

from seil_service.models import Mailing, Message


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ("subject_of_letter", "description")
    search_fields = ("subject_of_letter",)
    list_filter = ("subject_of_letter",)


@admin.register(Mailing)
class MailingAdmin(admin.ModelAdmin):
    list_display = (
        "start_send",
        "end_time",
        "status",
        "message",
    )
    search_fields = ("status",)
    list_filter = ("status",)
