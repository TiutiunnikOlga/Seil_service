from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from user.views import EmailVerificationView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("user/", include("user.urls", namespace="user")),
    path(
        "login/email-confirm/<str:token>/",
        EmailVerificationView.as_view(),
        name="email_confirm",
    ),
    path("seil_service/", include("seil_service.urls", namespace="seil_service")),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
