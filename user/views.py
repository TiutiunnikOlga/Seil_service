import logging
import secrets

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.cache import cache
from django.core.mail import send_mail
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import (CreateView, DeleteView, DetailView, FormView,
                                  ListView, UpdateView)

from config.settings import EMAIL_HOST_USER
from user.forms import LoginRegisterForm, UserForm
from user.models import User

logger = logging.getLogger(__name__)


class UserCreateView(CreateView):
    model = User
    form_class = LoginRegisterForm
    template_name = "user/register.html"
    success_url = reverse_lazy("user:login")

    def form_valid(self, form):
        try:
            user = form.save(commit=False)
            user.is_active = False
            user.token = secrets.token_hex(16)
            user.save()

            scheme = "https" if self.request.is_secure() else "http"
            host = self.request.get_host()
            url = f"{scheme}://{host}{reverse('email_confirm', args=[user.token])}"

            send_mail(
                subject="Подтверждение почты",
                message=f"Спасибо за регистрацию. Перейдите по ссылке: {url}",
                from_email=EMAIL_HOST_USER,
                recipient_list=[user.email],
                fail_silently=False,
            )
            logger.info(f"Письмо подтверждения отправлено на {user.email}")
            cache.delete("user_list")
            messages.success(
                self.request, "Регистрация успешна. Проверьте почту для подтверждения."
            )
            return super().form_valid(form)

        except Exception as e:
            logger.error(f"Ошибка при регистрации: {e}", exc_info=True)
            messages.error(
                self.request, "Не удалось отправить письмо. Попробуйте позже."
            )
            if hasattr(form, "instance") and form.instance.pk:
                form.instance.delete()
            return self.form_invalid(form)


class EmailVerificationView(View):
    def get(self, request, token):
        try:
            user = get_object_or_404(User, token=token)
            if user.is_active:
                messages.info(request, "Ваш аккаунт уже активирован.")
            else:
                user.is_active = True
                user.token = None
                user.save()
                logger.info(f"Аккаунт активирован: {user.email}")
                messages.success(request, "Ваш email подтверждён. Теперь можно войти.")
            return redirect("user:login")
        except Exception as e:
            logger.error(f"Ошибка активации: {e}", exc_info=True)
            messages.error(request, "Ссылка подтверждения недействительна.")
            return redirect("user:home")


class UserListView(ListView):
    model = User
    template_name = "user/user_list.html"
    context_object_name = "users"

    CACHE_TIMEOUT = 60 * 15

    def get_queryset(self):
        if not self.request.user.is_manager:
            logger.warning(
                f"Пользователь {self.request.user} попытался получить доступ к списку пользователей"
            )
            return User.objects.none()

        cache_key = "user_list_all"

        cached_users = cache.get(cache_key)
        if cached_users is not None:
            logger.info("UserListView: Данные получены из кэша")
            return cached_users

        try:
            users = User.objects.all().order_by("date_joined")
            cache.set(cache_key, users, timeout=self.CACHE_TIMEOUT)
            logger.info("UserListView: Данные сохранены в кэш")
            return users
        except Exception as e:
            logger.error(f"Ошибка при получении списка пользователей: {e}")
            return User.objects.none()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = "Список пользователей сервиса"
        context["total_users"] = self.object_list.count()
        return context


class UserDetailView(DetailView):
    model = User
    template_name = "user/user_detail.html"


class UserUpdateView(LoginRequiredMixin, UpdateView):
    model = User
    form_class = UserForm
    template_name = "user/user_form.html"

    def get_success_url(self):
        return reverse("user:profile", kwargs={"pk": self.object.pk})


class UserDeleteView(LoginRequiredMixin, DeleteView):
    model = User
    template_name = "user/user_confirm_delete.html"
    success_url = reverse_lazy("user:logout")

    def dispatch(self, request, *args, **kwargs):
        self.object = self.get_object()
        if not (
            request.user == self.object or request.user.has_perm("user.delete_user")
        ):
            logger.warning(
                f"Запрет на удаление: {self.object.email} (пользователь: {request.user.email})"
            )
            return HttpResponseForbidden("У вас нет прав.")
        return super().dispatch(request, *args, **kwargs)

    def delete(self, request, *args, **kwargs):
        user = self.get_object()
        logger.info(f"Пользователь удалён: {user.email}")
        cache.delete("user:users_list")
        messages.success(request, "Пользователь удалён.")
        return super().delete(request, *args, **kwargs)


class LoginView(View):
    template_name = "user/login.html"

    def get(self, request):
        return render(request, self.template_name, {"email": ""})

    def post(self, request):
        email = request.POST.get("email")
        password = request.POST.get("password")

        if not email or not password:
            messages.error(request, "Заполните email и пароль.")
            return render(request, self.template_name, {"email": email})

        try:
            user = User.objects.get(email=email)
            if user.check_password(password):
                if user.is_active:
                    login(request, user)
                    return redirect("seil_service:my_mailings")
                else:
                    messages.error(request, "Почта не подтверждена.")
            else:
                messages.error(request, "Неверный пароль.")
        except User.DoesNotExist:
            messages.error(request, "Пользователь с таким email не найден.")

        return render(request, self.template_name, {"email": email})


class FlexibleLogoutView(View):
    next_page = reverse_lazy("user:home")

    def get(self, request):
        """Показываем страницу подтверждения выхода"""
        return render(request, "user/logout_confirm.html")

    def post(self, request):
        """Обработка выхода при POST"""
        if request.user.is_authenticated:
            username = (
                request.user.get_full_name().strip()
                if request.user.get_full_name()
                else request.user.email
            )
            logout(request)
            messages.info(request, "Вы вышли из системы.")
            logger.info(f"Выход: {username}")
        return redirect(self.next_page)


class PasswordResetRequestView(FormView):
    template_name = "user/reset_request.html"
    success_url = reverse_lazy("user:login")

    def get(self, request, *args, **kwargs):
        return render(request, self.template_name)

    def post(self, request, *args, **kwargs):
        email = request.POST.get("email")
        try:
            user = User.objects.get(email=email, is_active=True)
            user.reset_token = secrets.token_hex(32)
            user.save()
            reset_url = request.build_absolute_uri(
                reverse("user:reset_password", args=[user.reset_token])
            )
            send_mail(
                subject="Сброс пароля",
                message=f"Перейдите по ссылке, чтобы сбросить пароль: {reset_url}",
                from_email=EMAIL_HOST_USER,
                recipient_list=[email],
                fail_silently=False,
            )
            messages.success(request, "Ссылка для сброса отправлена на ваш email.")
            logger.info(f"Сброс пароля: ссылка отправлена на {email}")
        except User.DoesNotExist:
            pass  # Безопасно: не раскрываем существование email
        messages.info(request, "Если email существует, вы получите письмо.")
        return redirect("user:login")


class PasswordResetConfirmView(View):
    template_name = "user/reset_form.html"

    def get(self, request, token):
        try:
            User.objects.get(reset_token=token, is_active=True)
            return render(request, self.template_name)
        except User.DoesNotExist:
            messages.error(request, "Ссылка недействительна.")
            return redirect("user:login")

    def post(self, request, token):
        try:
            user = User.objects.get(reset_token=token, is_active=True)
        except User.DoesNotExist:
            messages.error(request, "Ссылка недействительна.")
            return redirect("user:login")

        password = request.POST.get("password")
        if len(password) < 8:
            messages.error(request, "Пароль должен быть не менее 8 символов.")
            return render(request, self.template_name)

        user.set_password(password)
        user.reset_token = None
        user.save()
        messages.success(request, "Пароль успешно изменён. Войдите с новым паролем.")
        logger.info(f"Пароль сброшен для: {user.email}")
        return redirect("user:login")


class HomeView(View):
    def get(self, request):
        return render(request, "user/home.html")
