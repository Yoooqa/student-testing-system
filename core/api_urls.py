from django.urls import path

from .api_views import MeView

urlpatterns = [
    path('users/me/', MeView.as_view(), name='users-me'),
]
