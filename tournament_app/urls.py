from django.urls import path

from . import views

app_name = "tournament_app"

urlpatterns = [
    path("", views.tournament_list_view, name="tournament_list"),
    path("create/", views.tournament_create_view, name="create"),
    path("<int:pk>/edit/", views.tournament_edit_view, name="edit"),
    path("<int:pk>/", views.tournament_detail_view, name="detail"),
]