"""
URL configuration for multilateralfund project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include, re_path
from django.views.generic import RedirectView

from dj_rest_auth.views import (
    PasswordResetView,
    PasswordResetConfirmView,
)
from core.api.views import ADFSLoginView, CustomLoginView, CustomTokenRefreshView
from core.api.views.users import AuthDebugView

# from api import urls as apis_urls

from core.admin.base import TaggedAdminSite

admin_site = TaggedAdminSite(name="admin")
admin.site.__class__ = TaggedAdminSite

# from api import urls as apis_urls

urlpatterns = [
    path("admin/explorer/", include("explorer.urls")),
    path("admin/", admin.site.urls),
    # Overriding the dj_rest_auth token view to return long-lived tokens if needed.
    # dj_rest_auth's own patterns accept an optional trailing slash, so these
    # overrides must too, or the slash-less URL would reach the default view.
    re_path(r"^api/auth/login/?$", CustomLoginView.as_view(), name="rest_login"),
    path("api/auth/adfs-login/", ADFSLoginView.as_view(), name="adfs_login"),
    # Overriding the dj_rest_auth refresh view to keep long-lived tokens if needed
    re_path(
        r"^api/auth/token/refresh/?$",
        CustomTokenRefreshView.as_view(),
        name="token_refresh",
    ),
    path("api/auth/", include("dj_rest_auth.urls")),
    path(
        "api/auth/password_reset/", PasswordResetView.as_view(), name="password_reset"
    ),
    path(
        "api/auth/password_reset_confirm/<uidb64>/<token>/",
        PasswordResetConfirmView.as_view(),
        name="password_reset_confirm",
    ),
    path(
        "reset-password/<uidb64>/<token>/",
        PasswordResetConfirmView.as_view(),
        name="reset_password_frontend",
    ),
    path("api/", include("core.api.urls")),
    path("", RedirectView.as_view(pattern_name="admin:index")),
] + static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

if settings.ADFS_ENABLED:
    urlpatterns += [
        path("oauth2/", include("django_auth_adfs.urls")),
        path("api/oauth2/", include("django_auth_adfs.drf_urls")),
        path("api/auth-debug/", AuthDebugView.as_view(), name="auth-debug"),
    ]

if settings.ENABLE_DEBUG_BAR:
    try:
        import debug_toolbar

        urlpatterns = [path("__debug__/", include(debug_toolbar.urls))] + urlpatterns
    except ImportError:
        pass
