from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from academics.models import Discipline, StudentGroup
from results.models import Attempt, AttemptAnswer
from tests.models import AnswerOption, Question, Test

User = get_user_model()

GROUP_NAME = "ИКБО-01-23"
DISC_NAME = "Базы данных"
TEST_PUBLISHED_TITLE = "DEMO: HTTP и REST API"
TEST_DRAFT_TITLE = "DEMO: Черновик (не опубликован)"


class Command(BaseCommand):
    help = "Заполняет БД тестовыми данными для проверки API (группа, преподаватель, студент, дисциплины, тесты)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset-attempts",
            action="store_true",
            help="Удалить демо-попытки и создать заново (если менялись вопросы).",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        reset_attempts = options["reset_attempts"]

        group, _ = StudentGroup.objects.get_or_create(
            name=GROUP_NAME,
            defaults={"direction": "Прикладная информатика"},
        )

        teacher, _ = User.objects.get_or_create(
            username="teacher_demo",
            defaults={
                "email": "teacher@demo.local",
                "first_name": "Демо",
                "last_name": "Преподаватель",
                "role": User.Role.TEACHER,
                "is_staff": True,
                "is_superuser": False,
            },
        )
        teacher.role = User.Role.TEACHER
        teacher.is_staff = True
        teacher.set_password("TeacherDemo123")
        teacher.save()

        student, _ = User.objects.get_or_create(
            username="student_demo",
            defaults={
                "email": "student@demo.local",
                "first_name": "Демо",
                "last_name": "Студент",
                "role": User.Role.STUDENT,
                "group": group,
            },
        )
        student.role = User.Role.STUDENT
        student.group = group
        student.set_password("StudentDemo123")
        student.save()

        discipline, _ = Discipline.objects.update_or_create(
            name=DISC_NAME,
            group=group,
            defaults={"teacher": teacher},
        )

        # Опубликованный тест с вопросами (single-choice)
        pub_test, _ = Test.objects.update_or_create(
            discipline=discipline,
            title=TEST_PUBLISHED_TITLE,
            defaults={
                "created_by": teacher,
                "is_published": True,
                "attempts_allowed": 3,
                "time_limit_seconds": None,
            },
        )
        # Попытки ссылаются на вопросы — сначала удаляем, иначе повторный seed ломает FK
        Attempt.objects.filter(test=pub_test).delete()
        pub_test.questions.all().delete()
        q1 = Question.objects.create(
            test=pub_test,
            text="Что означает аббревиатура HTTP?",
            topic="Web",
            points=1,
            order=1,
        )
        AnswerOption.objects.bulk_create(
            [
                AnswerOption(question=q1, text="HyperText Transfer Protocol", is_correct=True),
                AnswerOption(question=q1, text="High Transfer Text Protocol", is_correct=False),
                AnswerOption(question=q1, text="Hyperlink Text Transport Protocol", is_correct=False),
            ]
        )
        q2 = Question.objects.create(
            test=pub_test,
            text="Какой статус HTTP означает «успешно создано»?",
            topic="HTTP",
            points=1,
            order=2,
        )
        AnswerOption.objects.bulk_create(
            [
                AnswerOption(question=q2, text="201 Created", is_correct=True),
                AnswerOption(question=q2, text="200 OK", is_correct=False),
                AnswerOption(question=q2, text="204 No Content", is_correct=False),
            ]
        )
        max_score = sum(
            pub_test.questions.values_list("points", flat=True)
        )

        # Черновик для проверки POST .../publish/
        draft_test, _ = Test.objects.update_or_create(
            discipline=discipline,
            title=TEST_DRAFT_TITLE,
            defaults={
                "created_by": teacher,
                "is_published": False,
                "attempts_allowed": 1,
            },
        )
        Attempt.objects.filter(test=draft_test).delete()
        draft_test.questions.all().delete()
        dq = Question.objects.create(
            test=draft_test,
            text="Вопрос в черновике",
            topic="draft",
            points=1,
            order=1,
        )
        AnswerOption.objects.bulk_create(
            [
                AnswerOption(question=dq, text="Верно", is_correct=True),
                AnswerOption(question=dq, text="Неверно", is_correct=False),
            ]
        )

        if reset_attempts:
            Attempt.objects.filter(student=student, test=pub_test).delete()

        # Одна завершённая попытка для GET /api/v1/results/my/
        if not Attempt.objects.filter(student=student, test=pub_test).exists():
            attempt = Attempt.objects.create(
                student=student,
                test=pub_test,
                status=Attempt.Status.GRADED,
                score=1,
                max_score=max_score,
                finished_at=timezone.now(),
            )
            # Только первый вопрос отвечен верно
            opt1_ok = q1.options.filter(is_correct=True).first()
            AttemptAnswer.objects.create(
                attempt=attempt,
                question=q1,
                selected_option=opt1_ok,
                is_correct=True,
                points_awarded=1,
            )
            opt2_wrong = q2.options.filter(is_correct=False).first()
            AttemptAnswer.objects.create(
                attempt=attempt,
                question=q2,
                selected_option=opt2_wrong,
                is_correct=False,
                points_awarded=0,
            )

        self.stdout.write(self.style.SUCCESS("Демо-данные готовы.\n"))
        self.stdout.write("--- Учётные записи (JWT / admin)\n")
        self.stdout.write("  Преподаватель: teacher_demo / TeacherDemo123\n")
        self.stdout.write("  Студент:       student_demo / StudentDemo123\n")
        self.stdout.write("--- Сущности\n")
        self.stdout.write(f"  Группа: {group.name} (id={group.id})\n")
        self.stdout.write(f"  Дисциплина: {discipline.name} (id={discipline.id})\n")
        self.stdout.write(f"  Тест опубликован: «{pub_test.title}» id={pub_test.id}\n")
        self.stdout.write(f"  Тест черновик:    «{draft_test.title}» id={draft_test.id}\n")
        self.stdout.write("--- Примеры запросов (браузер: http://127.0.0.1:8000)\n")
        self.stdout.write("  POST /api/v1/auth/login/  body: {\"username\":\"student_demo\",\"password\":\"StudentDemo123\"}\n")
        self.stdout.write(f"  GET  /api/v1/tests/  (студент видит id={pub_test.id})\n")
        self.stdout.write(f"  GET  /api/v1/tests/{pub_test.id}/\n")
        self.stdout.write("  GET  /api/v1/results/my/\n")
        self.stdout.write("  (преподаватель) POST /api/v1/tests/  body: {\"title\":\"Новый тест\",\"discipline_id\":<id>}\n")
        self.stdout.write(f"  (преподаватель) POST /api/v1/tests/{draft_test.id}/publish/\n")
