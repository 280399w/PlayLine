from django.urls import path

from . import views

app_name = "edit_user_information_app"

urlpatterns = [path("", views.profile_view, name="profile")]
