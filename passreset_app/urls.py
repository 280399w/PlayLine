from django.urls import path

from . import views

app_name = 'passreset_app'

urlpatterns = [
    path('', views.request_view, name='request'),
    path('done/', views.done_view, name='done'),
    path('reset/<uidb64>/<token>/', views.confirm_view, name='confirm'),
    path('complete/', views.complete_view, name='complete'),
]