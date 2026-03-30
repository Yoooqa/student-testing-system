from django.conf import settings
from django.db import models


class Attempt(models.Model):
    class Status(models.TextChoices):
        IN_PROGRESS = "in_progress", "In progress"
        SUBMITTED = "submitted", "Submitted"
        GRADED = "graded", "Graded"

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="attempts",
        limit_choices_to={"role": "student"},
    )
    test = models.ForeignKey("tests.Test", on_delete=models.CASCADE, related_name="attempts")
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.IN_PROGRESS)
    score = models.IntegerField(default=0)
    max_score = models.IntegerField(default=0)

    class Meta:
        indexes = [models.Index(fields=["student", "test", "started_at"])]


class AttemptAnswer(models.Model):
    attempt = models.ForeignKey(Attempt, on_delete=models.CASCADE, related_name="answers")
    question = models.ForeignKey("tests.Question", on_delete=models.CASCADE)
    selected_option = models.ForeignKey(
        "tests.AnswerOption",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="+",
    )
    is_correct = models.BooleanField(default=False)
    points_awarded = models.IntegerField(default=0)

    class Meta:
        unique_together = ("attempt", "question")
