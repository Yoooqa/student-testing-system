from django.urls import path

from .api_views import AttemptDetailView, AttemptSubmitView, MyResultsView, StartAttemptView

urlpatterns = [
    path("tests/<int:test_id>/attempts/", StartAttemptView.as_view(), name="attempts-start"),
    path("attempts/<int:attempt_id>/", AttemptDetailView.as_view(), name="attempts-detail"),
    path("attempts/<int:attempt_id>/submit/", AttemptSubmitView.as_view(), name="attempts-submit"),
    path("results/my/", MyResultsView.as_view(), name="results-my"),
]
