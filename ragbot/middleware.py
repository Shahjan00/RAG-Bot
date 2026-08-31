from django.conf import settings
from django.http import HttpResponse


class SimpleCORSMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        origin = request.headers.get("Origin")

        if request.method == "OPTIONS":
            response = HttpResponse(status=200)
        else:
            response = self.get_response(request)

        return self.add_cors_headers(request, response, origin)

    def add_cors_headers(self, request, response, origin):
        allowed_origins = getattr(settings, "CORS_ALLOWED_ORIGINS", [])

        if not origin or origin == "null":
            response["Access-Control-Allow-Origin"] = "*"
        elif "*" in allowed_origins:
            response["Access-Control-Allow-Origin"] = "*"
        elif origin in allowed_origins:
            response["Access-Control-Allow-Origin"] = origin
            response["Vary"] = "Origin"
        else:
            return response

        response["Access-Control-Allow-Methods"] = "GET, POST, PUT, PATCH, DELETE, OPTIONS"
        response["Access-Control-Allow-Headers"] = "Content-Type, Authorization, X-API-Key, X-Public-Key"
        response["Access-Control-Max-Age"] = "86400"
        return response
