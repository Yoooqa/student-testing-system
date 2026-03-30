from django.db.models import Prefetch
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from academics.models import Discipline
from .models import AnswerOption, Question, Test


def _is_teacher(user) -> bool:
    return getattr(user, "role", None) == "teacher" or bool(getattr(user, "is_staff", False))


class TestListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        qs = Test.objects.select_related("discipline", "created_by")

        if getattr(user, "role", None) == "student":
            if user.group_id:
                qs = qs.filter(is_published=True, discipline__group_id=user.group_id)
            else:
                qs = qs.none()
        elif getattr(user, "role", None) == "teacher":
            qs = qs.filter(created_by_id=user.id)

        qs = qs.order_by("-id")
        return Response(
            [
                {
                    "id": t.id,
                    "title": t.title,
                    "discipline_id": t.discipline_id,
                    "is_published": t.is_published,
                }
                for t in qs
            ]
        )

    def post(self, request):
        if not _is_teacher(request.user):
            return Response({"detail": "Only teachers can create tests."}, status=403)

        title = (request.data or {}).get("title")
        discipline_id = (request.data or {}).get("discipline_id")

        if not title or not discipline_id:
            return Response({"detail": "title and discipline_id are required."}, status=400)

        try:
            discipline = Discipline.objects.get(id=discipline_id, teacher_id=request.user.id)
        except Discipline.DoesNotExist:
            return Response({"detail": "Discipline not found."}, status=404)

        test = Test.objects.create(title=title, discipline=discipline, created_by=request.user)
        return Response({"id": test.id, "title": test.title, "discipline_id": test.discipline_id}, status=201)


class TestDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, test_id: int):
        user = request.user
        options_qs = AnswerOption.objects.only("id", "question_id", "text", "is_correct")
        questions_qs = Question.objects.prefetch_related(Prefetch("options", queryset=options_qs)).order_by("order", "id")

        try:
            test = (
                Test.objects.select_related("discipline")
                .prefetch_related(Prefetch("questions", queryset=questions_qs))
                .get(id=test_id)
            )
        except Test.DoesNotExist:
            return Response({"detail": "Not found."}, status=404)

        if getattr(user, "role", None) == "student":
            if not test.is_published or (user.group_id and test.discipline.group_id != user.group_id):
                return Response({"detail": "Not found."}, status=404)

        if getattr(user, "role", None) == "teacher" and test.created_by_id != user.id:
            return Response({"detail": "Not found."}, status=404)

        payload = {
            "id": test.id,
            "title": test.title,
            "discipline_id": test.discipline_id,
            "is_published": test.is_published,
            "questions": [],
        }

        for q in test.questions.all():
            q_payload = {"id": q.id, "text": q.text, "topic": q.topic, "points": q.points, "order": q.order}
            if getattr(user, "role", None) == "student":
                q_payload["options"] = [{"id": o.id, "text": o.text} for o in q.options.all()]
            else:
                q_payload["options"] = [{"id": o.id, "text": o.text, "is_correct": o.is_correct} for o in q.options.all()]
            payload["questions"].append(q_payload)

        return Response(payload)


class TestPublishView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, test_id: int):
        if not _is_teacher(request.user):
            return Response({"detail": "Only teachers can publish tests."}, status=403)

        try:
            test = Test.objects.get(id=test_id, created_by_id=request.user.id)
        except Test.DoesNotExist:
            return Response({"detail": "Not found."}, status=404)

        if not test.questions.exists():
            return Response({"detail": "Cannot publish test without questions."}, status=400)

        has_any_correct = AnswerOption.objects.filter(question__test_id=test.id, is_correct=True).exists()
        if not has_any_correct:
            return Response({"detail": "Cannot publish test without correct answers."}, status=400)

        test.is_published = True
        test.save(update_fields=["is_published"])
        return Response({"id": test.id, "is_published": True})
