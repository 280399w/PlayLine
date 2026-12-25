from django.urls import path
from django.views.generic import RedirectView

from . import views

app_name = "entry_app"

urlpatterns = [
    path("", RedirectView.as_view(pattern_name="entry_app:mine")),
    path("<int:tournament_id>/", views.entry_view, name="register"),
               path("mine/", views.my_tournaments_view, name="mine"),
               path("<int:entry_id>/check-in/", views.check_in_view, name="check_in"),
               path("<int:entry_id>/correct-check-in/", views.correct_check_in_view,
                    name="correct_check_in")]
