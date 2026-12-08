from unittest.mock import patch
from urllib.parse import parse_qs, urlparse
from django.test import TestCase, override_settings
from .models import User

@override_settings(GOOGLE_ENABLED=True, GOOGLE_CLIENT_ID='test', GOOGLE_CLIENT_SECRET='test')
class GoogleTests(TestCase):
    def start(self):
        response = self.client.get('/auth/google/login', secure=True)
        self.assertEqual(response.status_code, 302)
        params = parse_qs(urlparse(response['Location']).query)
        self.assertEqual(params['code_challenge_method'], ['S256'])
        return params['state'][0]

    def callback(self, profile):
        state = self.start()
        with patch('apps.courses.google_oauth.requests.post') as post, patch('apps.courses.google_oauth.requests.get') as get:
            post.return_value.json.return_value = {'access_token': 'mock'}
            get.return_value.json.return_value = profile
            return self.client.get('/auth/google/callback', {'code': 'mock', 'state': state}, secure=True)

    def test_success_repeat_and_jwt(self):
        profile = {'sub': '123', 'email': 'new@example.com', 'email_verified': True}
        response = self.callback(profile)
        self.assertEqual(response.status_code, 200)
        user = User.objects.get(google_id='123')
        self.assertEqual(user.role, 'STUDENT')
        password = user.password
        self.assertEqual(self.client.get('/api/auth/me/', HTTP_AUTHORIZATION='Bearer '+response.json()['access']).status_code, 200)
        user.role = 'TEACHER'
        user.save()
        self.assertEqual(self.callback(profile).status_code, 200)
        user.refresh_from_db()
        self.assertEqual(user.role, 'TEACHER')
        self.assertEqual(user.password, password)
        self.assertEqual(User.objects.filter(google_id='123').count(), 1)

    def test_failures(self):
        self.assertEqual(self.client.get('/auth/google/callback', secure=True).status_code, 400)
        self.start()
        self.assertEqual(self.client.get('/auth/google/callback', {'code':'mock','state':'wrong'}, secure=True).status_code, 400)
        self.assertEqual(self.callback({'sub':'123','email':'a@example.com','email_verified':False}).status_code, 400)
        User.objects.create_user(username='local', email='a@example.com', password='LocalPassword123')
        self.assertEqual(self.callback({'sub':'123','email':'a@example.com','email_verified':True}).status_code, 409)
        self.assertEqual(User.objects.count(), 1)

    @override_settings(GOOGLE_ENABLED=False)
    def test_disabled(self):
        self.assertEqual(self.client.get('/auth/google/login', secure=True).status_code, 503)
