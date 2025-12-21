from django import forms
from django.forms import BooleanField, ModelForm

from seil_service.models import Client, Mailing, Message


class StyleFormMixin:

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            if isinstance(field, BooleanField):
                field.widget.attrs["class"] = "form-check-input"
            else:
                field.widget.attrs["class"] = "form-control"


class MessageForm(StyleFormMixin, ModelForm):
    '''Форма для создания и редактирования сообщения рассылки.'''

    class Meta:
        model = Message
        fields = [
            "subject_of_letter",
            "description",
        ]
        labels = {
            "subject_of_letter": "Тема письма",
            "description": "Текст сообщения",
        }
        widgets = {
            "description": forms.Textarea(
                attrs={"rows": 5, "placeholder": "Введите текст письма..."}
            ),
        }


class MailingForm(ModelForm):
    '''Форма для создания и редактирования рассылки.'''

    class Meta:
        model = Mailing
        fields = [
            "message",
            "recipients",
            "start_send",
            "end_time",
        ]
        labels = {
            "message": "Сообщение",
            "recipients": "Получатели",
            "start_send": "Дата и время начала",
            "end_time": "Дата и время окончания",
        }
        widgets = {
            "start_send": forms.DateTimeInput(
                attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"
            ),
            "end_time": forms.DateTimeInput(
                attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"
            ),
            "recipients": forms.CheckboxSelectMultiple(
                attrs={"class": "list-unstyled"}
            ),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)

        if user:
            '''Фильтруем только клиентов этого пользователя.'''
            self.fields["recipients"].queryset = Client.objects.filter(owner=user)
        else:
            '''На случай, если user не передан — пустой queryset.'''
            self.fields["recipients"].queryset = Client.objects.none()


class MailingModeratorForm(StyleFormMixin, ModelForm):

    class Meta:
        model = Mailing
        fields = ("status",)
        labels = {
            "status": "Изменить статус рассылки",
        }


class ClientForm(forms.ModelForm):
    class Meta:
        model = Client
        fields = ["name", "email"]

        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "Иван"}),
            "email": forms.EmailInput(attrs={"placeholder": "ivanov@exampe.ru"}),
        }
        labels = {"name": "Имя получателя", "email": "Email адрес получателя"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
