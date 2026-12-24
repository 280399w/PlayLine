from django.urls import path

from . import views

app_name = 'signup_app'

urlpatterns = [
    path('', views.signup_view, name='signup'),
    path('complete/', views.complete_view, name='complete'),
]