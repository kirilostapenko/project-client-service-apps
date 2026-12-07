from rest_framework.permissions import BasePermission, SAFE_METHODS
from rest_framework.exceptions import PermissionDenied
from .models import User

ROLE_AUTHORITIES = {
    'STUDENT': {'EnrollmentsCreate', 'EnrollmentsReadOwn'},
    'TEACHER': {'CoursesCreate', 'CoursesUpdateOwn', 'EnrollmentsReadCourse'},
    'ADMIN': {'CoursesCreate', 'CoursesUpdateAny', 'CoursesDelete', 'EnrollmentsReadAny', 'TeachersManage', 'EnrollmentsCreate', 'EnrollmentsReadOwn'},
}

def authorities(user):
    if not user.is_authenticated: return set()
    result = set(ROLE_AUTHORITIES.get(user.role, set()))
    if user.is_superuser: result |= ROLE_AUTHORITIES['ADMIN']
    return result

class CourseAccess(BasePermission):
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS: return True
        return bool(authorities(request.user) & {'CoursesCreate', 'CoursesUpdateOwn', 'CoursesUpdateAny'})

def check_course(user, course, delete=False):
    rights = authorities(user)
    if delete:
        allowed = 'CoursesDelete' in rights
    else:
        allowed = 'CoursesUpdateAny' in rights or ('CoursesUpdateOwn' in rights and course.teacher_id == user.pk)
    if not allowed: raise PermissionDenied('Недостатньо прав для цього курсу.')
