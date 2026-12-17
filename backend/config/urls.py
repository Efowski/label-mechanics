 
from django.contrib import admin
from django.urls import path, include

from django.views.generic import TemplateView
from django.urls import re_path
 
 
urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('apps.core.urls')),
    path('api/', include('apps.economics.urls')),
    path("api/", include("apps.campaigns.urls")),
    path("api-auth/", include("rest_framework.urls")),
    re_path(
    r"^(?!(?:api|api-auth|admin|static)(?:/|$)).*$",
    TemplateView.as_view(template_name="index.html"),
    name="react-app",
),
]
