from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.forms import BooleanField

from user.models import User


class StyleFormMixin:
    """Миксин для добавления стилей Bootstrap к полям формы"""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            if isinstance(field, BooleanField):
                field.widget.attrs["class"] = "form-check-input"
            else:
                field.widget.attrs["class"] = "form-control"


class UserForm(StyleFormMixin, forms.ModelForm):
    """Форма редактирования профиля пользователя"""

    class Meta:
        model = User
        fields = [
            "phone",
            "avatar",
            "country",
            "comment",
        ]
        widgets = {
            "avatar": forms.FileInput(attrs={"placeholder": "Выберите фото"}),
            "country": forms.TextInput(attrs={"placeholder": "Введите страну"}),
            "comment": forms.Textarea(
                attrs={"placeholder": "Введите комментарий", "rows": 3}
            ),
        }


class LoginRegisterForm(StyleFormMixin, UserCreationForm):
    """Форма регистрации пользователя"""

    class Meta:
        model = User
        fields = [
            "email",
            "phone",
            "avatar",
            "country",
            "comment",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name in self.fields:
            self.fields[field_name].help_text = ""

        self.fields["email"].widget.attrs.update({"placeholder": "example@domain.com"})
        self.fields["phone"].widget.attrs.update({"placeholder": "+7 (999) 123-45-67"})

    def clean(self):
        """Проверка совпадения паролей"""
        cleaned_data = super().clean()
        password1 = cleaned_data.get("password1")
        password2 = cleaned_data.get("password2")

        if password1 and password2 and password1 != password2:
            raise forms.ValidationError("Пароли не совпадают.")
        return cleaned_data

    def save(self, commit=True):
        """Сохранение пользователя с установкой пароля"""
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password1"])
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
        return user
