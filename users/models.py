from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        STUDENT = "student", "Student"
        TEACHER = "teacher", "Teacher"

    role = models.CharField(max_length=20, choices=Role.choices)
    group = models.ForeignKey(
        "academics.StudentGroup",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="students",
    )
