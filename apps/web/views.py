from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.shortcuts import redirect
from django.views import View
from django.views.generic import TemplateView


class GuestPageView(TemplateView):
    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("web:dashboard")
        return super().dispatch(request, *args, **kwargs)


class LoginPageView(GuestPageView):
    template_name = "auth.html"
    extra_context = {"is_registration": False}


class RegistrationPageView(GuestPageView):
    template_name = "auth.html"
    extra_context = {"is_registration": True}


class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = "dashboard.html"


class HealthView(View):
    def get(self, request):
        return JsonResponse({"status": "ok"})
