from django.test import Client
from rest_framework.test import APITestCase
from .models import User, Course, Enrollment

class Stage6Tests(APITestCase):
    def setUp(self):
        self.teacher = User.objects.create_user(username='teacher', role='TEACHER', password='TestPassword123')
        self.other = User.objects.create_user(username='other', role='TEACHER')
        self.student = User.objects.create_user(username='student', password='TestPassword123')
        self.course = Course.objects.create(title="O'Reilly", teacher=self.teacher, description='<b>text</b>')
        self.url = f'/api/courses/{self.course.pk}/'
    def test_permissions(self):
        self.assertEqual(self.client.put(self.url, {'title':'new'}).status_code, 401)
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.put(self.url, {'title':'new'}).status_code, 403)
        self.course.refresh_from_db()
        self.assertEqual(self.course.title, "O'Reilly")
        self.client.force_authenticate(self.teacher)
        self.assertEqual(self.client.put(self.url, {'title':'new'}).status_code, 200)
        self.assertEqual(self.client.delete(self.url).status_code, 403)
    def test_search_and_card(self):
        self.assertEqual(len(self.client.get('/api/courses/search/', {'title': "O'Reilly"}).data), 1)
        self.assertEqual(self.client.get('/api/courses/search/', {'title': "' OR '1'='1"}).data, [])
        self.assertContains(self.client.get(self.url+'card/'), '&lt;b&gt;text&lt;/b&gt;')
    def test_csrf(self):
        c = Client(enforce_csrf_checks=True)
        c.force_login(self.student)
        url = self.url+'enroll-form/'
        self.assertEqual(c.post(url).status_code, 403)
        self.assertFalse(Enrollment.objects.exists())
        c.get(url)
        self.assertEqual(c.post(url, {'csrfmiddlewaretoken': c.cookies['csrftoken'].value}).status_code, 200)
        self.assertTrue(Enrollment.objects.exists())
    def test_headers_and_cors(self):
        for url in ['/health', '/missing/']:
            r = self.client.get(url)
            self.assertEqual(r['X-Frame-Options'], 'DENY')
            self.assertEqual(r['X-Content-Type-Options'], 'nosniff')
            self.assertEqual(r['Referrer-Policy'], 'strict-origin-when-cross-origin')
        r = self.client.options('/api/courses/', HTTP_ORIGIN='http://localhost:3000', HTTP_ACCESS_CONTROL_REQUEST_METHOD='GET', HTTP_ACCESS_CONTROL_REQUEST_HEADERS='x-demo')
        self.assertEqual(r['Access-Control-Allow-Origin'], 'http://localhost:3000')
        r = self.client.options('/api/courses/', HTTP_ORIGIN='http://localhost:3001', HTTP_ACCESS_CONTROL_REQUEST_METHOD='GET')
        self.assertNotIn('Access-Control-Allow-Origin', r)
