from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/login/", auth_views.LoginView.as_view(template_name="registration/login.html"), name="login"),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("", include("booking.urls")),
]
admin.site.site_header = "SLot · Администрирование"
admin.site.site_title = "SLot Admin"
admin.site.index_title = "Управление оборудованием и бронированиями"
