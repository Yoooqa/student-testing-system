from django.db import transaction
from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from results.models import Attempt, AttemptAnswer
from tests.models import AnswerOption, Question, Test


def _is_student(user) -> bool:
    return getattr(user, "role", None) == "student"


class StartAttemptView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, test_id: int):
        user = request.user
        if not _is_student(user):
            return Response({"detail": "Only students can start attempts."}, status=403)

        try:
            test = Test.objects.select_related("discipline").get(id=test_id, is_published=True)
        except Test.DoesNotExist:
            return Response({"detail": "Not found."}, status=404)

        if not user.group_id or test.discipline.group_id != user.group_id:
            return Response({"detail": "Not found."}, status=404)

        attempts_count = Attempt.objects.filter(student_id=user.id, test_id=test.id).count()
        if attempts_count >= test.attempts_allowed:
            return Response({"detail": "Attempts limit reached."}, status=400)

        max_score = (
            Question.objects.filter(test_id=test.id)
            .values_list("points", flat=True)
        )
        max_score = sum(max_score) if max_score else 0

        attempt = Attempt.objects.create(student=user, test=test, max_score=max_score)
        return Response({"id": attempt.id, "status": attempt.status, "max_score": attempt.max_score}, status=201)


class AttemptSubmitView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, attempt_id: int):
        user = request.user
        if not _is_student(user):
            return Response({"detail": "Only students can submit attempts."}, status=403)

        try:
            attempt = (
                Attempt.objects.select_related("test")
                .select_for_update()
                .get(id=attempt_id, student_id=user.id)
            )
        except Attempt.DoesNotExist:
            return Response({"detail": "Not found."}, status=404)

        if attempt.status != Attempt.Status.IN_PROGRESS:
            return Response({"detail": "Attempt already submitted."}, status=400)

        answers = (request.data or {}).get("answers")
        if not isinstance(answers, list):
            return Response({"detail": "answers must be a list."}, status=400)

        questions = {q.id: q for q in Question.objects.filter(test_id=attempt.test_id)}
        options = {
            o.id: o
            for o in AnswerOption.objects.filter(question__test_id=attempt.test_id).select_related("question")
        }

        AttemptAnswer.objects.filter(attempt_id=attempt.id).delete()

        score = 0
        for item in answers:
            if not isinstance(item, dict):
                continue
            q_id = item.get("question_id")
            opt_id = item.get("selected_option_id")
            if q_id not in questions:
                continue

            q = questions[q_id]
            selected = options.get(opt_id) if opt_id is not None else None
            is_correct = bool(selected and selected.question_id == q_id and selected.is_correct)
            points_awarded = q.points if is_correct else 0
            score += points_awarded

            AttemptAnswer.objects.create(
                attempt=attempt,
                question=q,
                selected_option=selected if (selected and selected.question_id == q_id) else None,
                is_correct=is_correct,
                points_awarded=points_awarded,
            )

        attempt.score = score
        attempt.status = Attempt.Status.GRADED
        attempt.finished_at = timezone.now()
        attempt.save(update_fields=["score", "status", "finished_at"])

        return Response({"id": attempt.id, "status": attempt.status, "score": attempt.score, "max_score": attempt.max_score})


class AttemptDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, attempt_id: int):
        user = request.user
        qs = Attempt.objects.select_related("test", "student")
        if _is_student(user):
            qs = qs.filter(student_id=user.id)

        try:
            attempt = qs.get(id=attempt_id)
        except Attempt.DoesNotExist:
            return Response({"detail": "Not found."}, status=404)

        return Response(
            {
                "id": attempt.id,
                "test_id": attempt.test_id,
                "student_id": attempt.student_id,
                "status": attempt.status,
                "score": attempt.score,
                "max_score": attempt.max_score,
                "started_at": attempt.started_at,
                "finished_at": attempt.finished_at,
            }
        )


class MyResultsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        if not _is_student(user):
            return Response({"detail": "Only students can view this endpoint."}, status=403)

        attempts = (
            Attempt.objects.select_related("test")
            .filter(student_id=user.id)
            .order_by("-started_at")[:50]
        )
        return Response(
            [
                {
                    "id": a.id,
                    "test_id": a.test_id,
                    "test_title": a.test.title,
                    "status": a.status,
                    "score": a.score,
                    "max_score": a.max_score,
                    "started_at": a.started_at,
                    "finished_at": a.finished_at,
                }
                for a in attempts
            ]
        )
