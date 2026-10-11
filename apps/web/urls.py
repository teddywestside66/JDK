from django.urls import path

from .views import DashboardView, HealthView, LoginPageView, RegistrationPageView

app_name = "web"
urlpatterns = [
    path("", DashboardView.as_view(), name="dashboard"),
    path("login/", LoginPageView.as_view(), name="login"),
    path("register/", RegistrationPageView.as_view(), name="register"),
    path("health/", HealthView.as_view(), name="health"),
]
