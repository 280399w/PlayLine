from django.urls import path
from django.views.generic import RedirectView

from . import views

app_name = "spectator_app"

urlpatterns = [
    path("", RedirectView.as_view(pattern_name="spectator_app:players")),
    
    path("players/", views.player_list_view, name="players"),
    path("players/<int:pk>/", views.player_detail_view, name="player"),
    path("players/<int:pk>/favorite/", views.favorite_view, name="favorite"),
    path("favorites/", views.favorites_view, name="favorites"),
    path("watch/<int:tournament_id>/", views.watch_view, name="watch"),
]
