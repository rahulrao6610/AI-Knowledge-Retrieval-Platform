
from django.http import JsonResponse
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny


@api_view(["GET"])
@permission_classes([AllowAny])
def health_check(request):
    return JsonResponse({
        "status": "success",
        "message": "AI Knowledge Platform backend is running",
        "service": "Django REST API"
    })

