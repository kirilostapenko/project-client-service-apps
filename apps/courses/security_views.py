from django.shortcuts import get_object_or_404, render
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_protect
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema, OpenApiParameter
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied
from .models import Course, Enrollment, User
from .serializers import CourseSerializer
from .permissions import authorities

class TeacherRoleView(APIView):
    permission_classes = [IsAuthenticated]
    def change(self, request, pk, grant):
        if 'TeachersManage' not in authorities(request.user): raise PermissionDenied()
        user = get_object_or_404(User, pk=pk)
        if user.is_superuser or user.role == 'ADMIN': raise PermissionDenied()
        user.role = 'TEACHER' if grant else 'STUDENT'
        user.save(update_fields=['role'])
        return Response({'id': user.pk, 'role': user.role})
    def put(self, request, pk): return self.change(request, pk, True)
    def delete(self, request, pk): return self.change(request, pk, False)

class CourseSearchView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        parameters=[OpenApiParameter(name='title', type=str, location=OpenApiParameter.QUERY, description='Точна назва курсу', required=False)],
        responses=CourseSerializer(many=True),
    )
    def get(self, request):
        return Response(CourseSerializer(Course.objects.filter(title=request.query_params.get('title', '')).prefetch_related('lessons'), many=True).data)

class EnrollmentView(APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request, pk):
        course = get_object_or_404(Course, pk=pk)
        rights = authorities(request.user)
        rows = Enrollment.objects.filter(course=course)
        if 'EnrollmentsReadAny' not in rights and not ('EnrollmentsReadCourse' in rights and course.teacher_id == request.user.pk):
            rows = rows.filter(student=request.user)
        return Response(list(rows.values('id', 'student_id', 'course_id', 'enrolled_at')))
    def post(self, request, pk):
        if 'EnrollmentsCreate' not in authorities(request.user): raise PermissionDenied()
        course = get_object_or_404(Course, pk=pk)
        row, created = Enrollment.objects.get_or_create(course=course, student=request.user)
        return Response({'id': row.pk}, status=201 if created else 409)

def course_card(request, pk):
    return render(request, 'courses/card.html', {'course': get_object_or_404(Course, pk=pk)})

@login_required
@csrf_protect
@require_http_methods(['GET', 'POST'])
def enrollment_form(request, pk):
    from django.http import HttpResponseForbidden
    course = get_object_or_404(Course, pk=pk)
    if 'EnrollmentsCreate' not in authorities(request.user): return HttpResponseForbidden()
    if request.method == 'POST': Enrollment.objects.get_or_create(course=course, student=request.user)
    return render(request, 'courses/enroll.html', {'course': course, 'enrolled': Enrollment.objects.filter(course=course, student=request.user).exists()})
