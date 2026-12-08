"""Google authorization code flow; Google tokens never leave the server."""
import base64
import hashlib
import secrets
import time
from urllib.parse import urlencode
import requests
from django.conf import settings
from django.core import signing
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.contrib.auth.hashers import make_password
from django.db import IntegrityError, transaction
from django.http import JsonResponse, HttpResponseRedirect
from django.views.decorators.http import require_GET
from .models import User
from .tokens import CourseTokenSerializer

COOKIE = 'google_oauth_attempt'
SALT = 'courses.google.oauth.v1'


def finish(data, status=200):
    response = JsonResponse(data, status=status)
    response.delete_cookie(COOKIE, path='/auth/google/', samesite='Lax')
    return secure_headers(response)


def secure_headers(response):
    response['Cache-Control'] = 'no-store'
    response['Pragma'] = 'no-cache'
    response['Referrer-Policy'] = 'no-referrer'
    return response


def failure():
    return finish({'detail': 'Google sign-in failed. Restart sign-in in the same browser.'}, 400)


@require_GET
def google_login(request):
    if not settings.GOOGLE_ENABLED:
        return finish({'detail': 'Google sign-in is disabled'}, 503)
    if not request.is_secure():
        return failure()
    state = secrets.token_urlsafe(32)
    verifier = secrets.token_urlsafe(64)
    correlation = secrets.token_urlsafe(32)
    request.session['google_oauth'] = {'state': state, 'verifier': verifier, 'correlation': correlation, 'created': time.time()}
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip('=')
    params = {'client_id': settings.GOOGLE_CLIENT_ID, 'redirect_uri': settings.GOOGLE_REDIRECT_URI,
              'response_type': 'code', 'scope': 'openid profile email', 'state': state,
              'code_challenge': challenge, 'code_challenge_method': 'S256', 'prompt': 'select_account'}
    response = HttpResponseRedirect('https://accounts.google.com/o/oauth2/v2/auth?' + urlencode(params))
    response.set_cookie(COOKIE, signing.dumps(correlation, salt=SALT), max_age=600, secure=True, httponly=True, samesite='Lax', path='/auth/google/')
    return secure_headers(response)


def resolve_user(profile):
    google_id = profile.get('sub')
    email = profile.get('email')
    if not isinstance(google_id, str) or not google_id.strip() or len(google_id) > 255 or not isinstance(email, str) or len(email) > 254 or profile.get('email_verified') is not True:
        raise ValidationError('Invalid Google profile')
    email = email.strip().lower()
    validate_email(email)
    with transaction.atomic():
        user = User.objects.filter(google_id=google_id).first()
        if user:
            return user
        if User.objects.filter(email__iexact=email).exists():
            raise IntegrityError('Email conflict')
        return User.objects.create(google_id=google_id, email=email,
            username='google_' + secrets.token_hex(24), role=User.Role.STUDENT,
            first_name=str(profile.get('given_name') or '')[:150], last_name=str(profile.get('family_name') or '')[:150],
            password=make_password(secrets.token_urlsafe(48), hasher='bcrypt_sha256'))


@require_GET
def google_callback(request):
    if not settings.GOOGLE_ENABLED:
        return finish({'detail': 'Google sign-in is disabled'}, 503)
    attempt = request.session.pop('google_oauth', None)
    try:
        correlation = signing.loads(request.COOKIES.get(COOKIE, ''), salt=SALT, max_age=600)
        if (not request.is_secure() or not attempt or request.GET.get('error') or not request.GET.get('code')
            or not secrets.compare_digest(attempt['state'], request.GET.get('state', ''))
            or not secrets.compare_digest(attempt['correlation'], correlation)
            or time.time() - attempt['created'] > 600):
            return failure()
        token = requests.post('https://oauth2.googleapis.com/token', data={
            'code': request.GET['code'], 'client_id': settings.GOOGLE_CLIENT_ID,
            'client_secret': settings.GOOGLE_CLIENT_SECRET, 'redirect_uri': settings.GOOGLE_REDIRECT_URI,
            'grant_type': 'authorization_code', 'code_verifier': attempt['verifier']}, timeout=15)
        token.raise_for_status()
        access = token.json()['access_token']
        profile = requests.get('https://openidconnect.googleapis.com/v1/userinfo', headers={'Authorization': 'Bearer ' + access}, timeout=15)
        profile.raise_for_status()
        user = resolve_user(profile.json())
        if not user.is_active:
            return failure()
        refresh = CourseTokenSerializer.get_token(user)
        return finish({'refresh': str(refresh), 'access': str(refresh.access_token)})
    except IntegrityError:
        return finish({'detail': 'Account conflict. Sign in using the original method.'}, 409)
    except (signing.BadSignature, requests.RequestException, ValidationError, ValueError, KeyError, TypeError, AttributeError):
        return failure()
