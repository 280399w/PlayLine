from django.urls import path

from . import views

app_name = "billing_app"

urlpatterns = [path("", views.billing_view, name="index")]
