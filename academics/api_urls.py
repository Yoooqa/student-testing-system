from django.urls import path

from .api_views import DisciplineListView, GroupListView

urlpatterns = [
    path("groups/", GroupListView.as_view(), name="groups-list"),
    path("disciplines/", DisciplineListView.as_view(), name="disciplines-list"),
]
