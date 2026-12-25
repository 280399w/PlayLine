from django.urls import path

from . import views

app_name = "userdelete_app"

urlpatterns = [path("", views.delete_view, name="delete")]
