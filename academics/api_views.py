from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Discipline, StudentGroup


class GroupListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        groups = StudentGroup.objects.all().order_by("name")
        return Response(
            [{"id": g.id, "name": g.name, "direction": g.direction} for g in groups]
        )


class DisciplineListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        qs = Discipline.objects.select_related("group", "teacher")
        if getattr(user, "role", None) == "student":
            qs = qs.filter(group_id=user.group_id) if user.group_id else qs.none()
        elif getattr(user, "role", None) == "teacher":
            qs = qs.filter(teacher_id=user.id)

        qs = qs.order_by("name")
        return Response(
            [
                {
                    "id": d.id,
                    "name": d.name,
                    "group": {"id": d.group_id, "name": d.group.name},
                    "teacher_id": d.teacher_id,
                }
                for d in qs
            ]
        )
