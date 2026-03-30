from django.http import JsonResponse


def backend_root(request):
    """
    Корень сайта для локальной проверки. В браузере открывайте http://127.0.0.1:8000/
    или http://localhost:8000/ — адрес 0.0.0.0 только для прослушивания внутри контейнера.
    """
    return JsonResponse(
        {
            "service": "student-testing-system",
            "ok": True,
            "browser_hint": "Use http://127.0.0.1:8000/ or http://localhost:8000/ — not http://0.0.0.0:8000/",
            "links": {
                "admin": "/admin/",
                "jwt_login": "/api/v1/auth/login/",
                "jwt_refresh": "/api/v1/auth/refresh/",
                "users_me": "/api/v1/users/me/",
            },
        }
    )
