from django.urls import path

from . import views
from .views import (ClientCreateView, ClientListView, MailingCreateView,
                    MailingDetailView, MessageCreateView, SendMailingView)

app_name = "seil_service"

urlpatterns = [
    path("mailing_list/", views.mailing_list, name="my_mailings"),
    path("<int:pk>/", MailingDetailView.as_view(), name="mailing_detail"),
    path("all/", views.AllMailingsView.as_view(), name="all_mailings"),
    path("block/<int:user_id>/", views.block_user, name="block_user"),
    path("disable/<int:mailing_id>/", views.disable_mailing, name="disable_mailing"),
    path("create_mail/", MailingCreateView.as_view(), name="create_mail"),
    path("create_message/", MessageCreateView.as_view(), name="create_message"),
    path(
        "mailing/<int:pk>/update/",
        views.MailingUpdateView.as_view(),
        name="mailing_update",
    ),
    path(
        "mailing/<int:pk>/delete/",
        views.MailingDeleteView.as_view(),
        name="mailing_delete",
    ),
    path("mailing/<int:pk>/send/", SendMailingView.as_view(), name="send_mailing"),
    path("my_clients/", ClientListView.as_view(), name="my_clients"),
    path("create_client/", ClientCreateView.as_view(), name="create_client"),
    path("", views.HomeView.as_view(), name="home"),
]
