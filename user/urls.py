from django.conf import settings
from django.conf.urls.static import static

from django.urls import path

from . import views

app_name = "user"

urlpatterns = [
    path("register/", views.UserCreateView.as_view(), name="register"),
    path("login/", views.LoginView.as_view(), name="login"),
    path("logout/", views.FlexibleLogoutView.as_view(), name="logout"),
    path("logout/confirm/", views.FlexibleLogoutView.as_view(), name="logout_confirm"),
    path(
        "password/reset/",
        views.PasswordResetRequestView.as_view(),
        name="password_reset",
    ),
    path(
        "password/reset/<str:token>/",
        views.PasswordResetConfirmView.as_view(),
        name="reset_password",
    ),
    path(
        "email-confirm/<str:token>/",
        views.EmailVerificationView.as_view(),
        name="email_confirm",
    ),
    path("profile/<int:pk>/", views.UserDetailView.as_view(), name="profile"),
    path("profile/<int:pk>/edit/", views.UserUpdateView.as_view(), name="edit"),
    path("profile/<int:pk>/delete/", views.UserDeleteView.as_view(), name="delete"),
    path("user_list/", views.UserListView.as_view(), name="user_list"),
    path("", views.HomeView.as_view(), name="home"),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
