from django.http import JsonResponse
from django.views.decorators.http import require_GET

from .models import Reservation


@require_GET
def reservation_api(request):
    if not request.user.is_authenticated:
        return JsonResponse(
            {"error": "Требуется авторизация"}, status=403
        )

    rows = Reservation.objects.filter(
        user=request.user
    ).order_by("pk")

    data = list(rows.values("id", "purpose", "confirmed"))

    return JsonResponse(data, safe=False)
