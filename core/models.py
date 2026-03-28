from django.db import models
from django.contrib.auth.models import AbstractUser

# Пользователь
class User(AbstractUser):
    ROLE_CHOICES = [
        ("student", "Student"),
        ("teacher", "Teacher"),
    ]
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)


# Группа
class Group(models.Model):
    name = models.CharField(max_length=100)
    direction = models.CharField(max_length=100)


# Дисциплина
class Discipline(models.Model):
    name = models.CharField(max_length=100)
    group = models.ForeignKey(Group, on_delete=models.CASCADE)


# Тест
class Test(models.Model):
    title = models.CharField(max_length=100)
    discipline = models.ForeignKey(Discipline, on_delete=models.CASCADE)


# Вопрос
class Question(models.Model):
    text = models.TextField()
    topic = models.CharField(max_length=100)


# Ответ
class Answer(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    text = models.TextField()
    is_correct = models.BooleanField(default=False)


# Результат
class Result(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    test = models.ForeignKey(Test, on_delete=models.CASCADE)
    score = models.IntegerField()