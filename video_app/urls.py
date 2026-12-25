from django.urls import path

from . import views

app_name = "video_app"

urlpatterns = [
    path("", views.video_list_view, name="list"),
    path("<int:pk>/", views.video_detail_view, name="detail"),
    path("saved/", views.saved_list_view, name="saved"),
    path("<int:pk>/save/", views.video_save_view, name="save"),
    path("<int:pk>/content/", views.video_content_view, name="content"),
]
