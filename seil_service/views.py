from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.mixins import (LoginRequiredMixin,
                                        PermissionRequiredMixin)

from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.cache import cache_page
from django.views.generic import (CreateView, DeleteView, DetailView, ListView,
                                  TemplateView, UpdateView)

from seil_service.forms import MailingForm, MailingModeratorForm, MessageForm
from seil_service.models import Client, MailAttempt, Mailing, Message
from seil_service.services import get_mail_from_cache
from user.models import User


@method_decorator(cache_page(60 * 15), name="dispatch")
class MailingListView(ListView):
    model = Mailing
    template_name = "seil_service/mailing_list.html"
    context_object_name = "mailings"


@method_decorator(cache_page(60 * 15), name="dispatch")
class MailingDetailView(DetailView):
    model = Mailing
    template_name = "seil_service/mailing_detail.html"
    context_object_name = "mailings"


@login_required
def mailing_list(request):
    mailings = Mailing.objects.filter(owner=request.user)
    return render(request, "seil_service/mailing_list.html", {"mailings": mailings})


@login_required
def mailing_detail(request, pk):
    mailing = get_object_or_404(Mailing, pk=pk, user=request.user)
    attempts = mailing.attempts.all()
    return render(
        request,
        "seil_service/mailing_detail.html",
        {"mailing": mailing, "attempts": attempts},
    )


@permission_required("user.can_block_users")
def block_user(request, user_id):
    user = get_object_or_404(User, id=user_id)
    user.is_active = False
    user.save()
    messages.success(request, f"Пользователь {user.username} заблокирован")
    return redirect("all_users")


@permission_required("user.can_disable_mailings")
def disable_mailing(request, mailing_id):
    mailing = get_object_or_404(Mailing, id=mailing_id)
    mailing.status = "completed"
    mailing.save()
    messages.success(request, f"Рассылка #{mailing.id} отключена")
    return redirect("all_mailings")


class ClientListView(ListView):
    model = Client
    fields = ["name", "email"]
    context_object_name = "recipients"

    def get_queryset(self):
        return Client.objects.filter(owner=self.request.user)


class ClientCreateView(CreateView):
    model = Client
    fields = ["name", "email"]
    success_url = reverse_lazy("seil_service:my_mailings")

    def form_valid(self, form):
        client = form.save(commit=False)
        client.owner = self.request.user
        client.save()
        return super().form_valid(form)


class ClientUpdateView(LoginRequiredMixin, UpdateView):
    model = Client
    fields = ["name", "email", "phone", "tag"]
    template_name = "seil_service/client_form.html"

    def dispatch(self, request, *args, **kwargs):
        client = self.get_object()
        if client.owner != request.user and not request.user.is_manager:
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        if self.request.user.is_manager:
            return Client.objects.all()
        return Client.objects.filter(owner=self.request.user)


class MessageCreateView(CreateView):
    model = Message
    form_class = MessageForm
    success_url = reverse_lazy("seil_service:my_mailings")

    def form_valid(self, form):
        return super().form_valid(form)


class AllMailingsView(PermissionRequiredMixin, ListView):
    model = Mailing
    template_name = "seil_service/all_mailings.html"
    context_object_name = "mailings"
    permission_required = "seil_service.can_view_all_mailings"

    def get_queryset(self):
        return get_mail_from_cache()


class MailingDetailView(DetailView):
    model = Mailing

    def get_queryset(self):
        user = self.request.user
        if user.has_perm("seil_service.can_view_all_mailings"):
            return Mailing.objects.all()
        return Mailing.objects.filter(owner=user)


class MailingCreateView(LoginRequiredMixin, CreateView):
    model = Mailing
    form_class = MailingForm
    success_url = reverse_lazy("seil_service:my_mailings")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def form_valid(self, form):
        mailing = form.save(commit=False)
        mailing.owner = self.request.user
        mailing.save()

        recipients = form.cleaned_data.get("recipients")
        if recipients:
            mailing.recipients.set(recipients)

        return super().form_valid(form)


class MailingUpdateView(LoginRequiredMixin, UpdateView):
    model = Mailing
    form_class = MailingForm
    success_url = reverse_lazy("seil_service:my_mailings")

    def get_form_class(self):
        user = self.request.user
        if user == self.object.owner:
            return MailingForm
        if user.has_perm("seil_service.can_unpublish_mail"):
            return MailingModeratorForm
        raise PermissionDenied

    def form_valid(self, form):
        if isinstance(form, MailingModeratorForm):
            return super().form_valid(form)
        return super().form_valid(form)


class MailingDeleteView(LoginRequiredMixin, DeleteView):
    model = Mailing
    success_url = reverse_lazy("seil_service:my_mailings")

    def get_queryset(self):
        """Пользователь может удалять только свои рассылки"""
        return self.model.objects.filter(owner=self.request.user)


class SendMailingView(View):
    def post(self, request, pk):
        mailing = get_object_or_404(Mailing, pk=pk)

        result = mailing.send()

        if result["success"]:
            messages.success(
                request,
                f"Рассылка отправлена: {result['sent']} успешных, {result['failed']} ошибок.",
            )
        else:
            messages.warning(request, result["message"])

        return redirect("seil_service:my_mailings")


class HomeView(TemplateView):
    template_name = "seil_service/home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user

        '''Все рассылки пользователя'''
        user_mailings = Mailing.objects.filter(owner=user)

        '''Все попытки по рассылкам пользователя'''
        user_attempts = MailAttempt.objects.filter(mailing__owner=user)

        '''Считаем статистику'''
        total_sent = user_attempts.count()
        success_count = user_attempts.filter(status="success").count()
        failed_count = user_attempts.filter(status="failed").count()

        '''Активные рассылки'''
        now = timezone.now()
        active_mailings = user_mailings.filter(
            status="started", start_send__lte=now, end_time__gte=now
        ).count()

        '''Общее количество рассылок'''
        total_mailings = user_mailings.count()

        '''Уникальные клиенты'''
        total_clients = Client.objects.filter(owner=user).count()

        '''Добавляем в контекст'''
        context.update(
            {
                "total_mailings": total_mailings,
                "active_mailings": active_mailings,
                "total_clients": total_clients,
                "total_sent": total_sent,
                "success_count": success_count,
                "failed_count": failed_count,
            }
        )

        return context
