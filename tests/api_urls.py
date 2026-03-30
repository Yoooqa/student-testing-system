from django.urls import path

from .api_views import TestDetailView, TestListCreateView, TestPublishView

urlpatterns = [
    path("tests/", TestListCreateView.as_view(), name="tests-list-create"),
    path("tests/<int:test_id>/", TestDetailView.as_view(), name="tests-detail"),
    path("tests/<int:test_id>/publish/", TestPublishView.as_view(), name="tests-publish"),
]
