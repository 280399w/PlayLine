from django.urls import path

from . import views

app_name = "notification_app"

urlpatterns = [path("", views.notification_list_view, name="list")]
