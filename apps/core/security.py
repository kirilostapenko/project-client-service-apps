import os
from django.http import HttpResponse
from django.conf import settings
class TransportMiddleware:
    def __init__(self, get_response): self.get_response = get_response
    def __call__(self, request):
        port = os.getenv('LOCAL_HTTPS_PORT')
        if settings.DEBUG and port and not request.is_secure():
            response = HttpResponse(status=307)
            response['Location'] = 'https://localhost:' + str(int(port)) + request.get_full_path()
        else:
            response = self.get_response(request)
        response['X-Content-Type-Options'] = 'nosniff'
        response['X-Frame-Options'] = 'DENY'
        response.setdefault('Referrer-Policy', 'strict-origin-when-cross-origin')
        return response
