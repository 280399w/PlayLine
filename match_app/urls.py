from django.urls import path
from django.views.generic import RedirectView

from . import views

app_name = "match_app"

urlpatterns = [
    path("", RedirectView.as_view(pattern_name="entry_app:mine")),
    path("<int:tournament_id>/", views.bracket_view, name="bracket")]
