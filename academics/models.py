from django.conf import settings
from django.db import models


class StudentGroup(models.Model):
    name = models.CharField(max_length=100, unique=True)
    direction = models.CharField(max_length=100)

    def __str__(self) -> str:
        return self.name


class Discipline(models.Model):
    name = models.CharField(max_length=100)
    group = models.ForeignKey(StudentGroup, on_delete=models.CASCADE, related_name="disciplines")
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="disciplines_taught",
        limit_choices_to={"role": "teacher"},
    )

    class Meta:
        unique_together = ("name", "group")

    def __str__(self) -> str:
        return f"{self.name} ({self.group})"
