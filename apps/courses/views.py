from django.shortcuts import get_object_or_404
from .permissions import CourseAccess, check_course
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from apps.courses.services import CourseService
from apps.courses.serializers import CourseSerializer, LessonSerializer
from .services import QuizService
from .serializers import QuizSerializer, QuizCreateSerializer
from rest_framework.parsers import MultiPartParser, FormParser
from django.http import FileResponse, Http404
from .services import CourseService
from drf_spectacular.utils import extend_schema
from .serializers import CourseCoverSerializer, CourseSerializer, LessonSerializer
from .jobs import get_job_status, get_job_owner
from .serializers import CourseCreatedSerializer, JobStatusSerializer
from django.db.models import Count
from rest_framework import generics
from .serializers import CourseSerializer
from .models import Lesson, Course, Quiz
from rest_framework.permissions import IsAuthenticated, AllowAny, IsAuthenticatedOrReadOnly
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError
from .serializers import UserRegistrationSerializer, UserProfileSerializer, LogoutSerializer

class CourseListCreateView(APIView):
    permission_classes = [CourseAccess]
    queryset = Course.objects.all()
    serializer_class = CourseSerializer

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = CourseService()

    @extend_schema(responses=CourseSerializer(many=True))
    def get(self, request):
        courses = self.service.get_all_courses()
        serializer = CourseSerializer(courses, many=True)
        return Response(serializer.data)

    @extend_schema(request=CourseSerializer, responses={201: CourseCreatedSerializer})
    def post(self, request):
        serializer = CourseSerializer(data=request.data)
        if serializer.is_valid():
            try:
                teacher = request.user if request.user.is_authenticated else None

                if not teacher:
                    from django.contrib.auth import get_user_model
                    User = get_user_model()
                    teacher = User.objects.first()
                    if not teacher:
                        return Response({"detail": "Спочатку створіть хоча б одного користувача/викладача"}, status=status.HTTP_400_BAD_REQUEST)

                course = self.service.create_course(
                    title=serializer.validated_data['title'],
                    description=serializer.validated_data.get('description'),
                    teacher=teacher,
                    location=serializer.validated_data.get('location')
                )
                return Response(CourseCreatedSerializer(course).data, status=status.HTTP_201_CREATED)
            except ValueError as e:
                return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class CourseDetailView(APIView):
    permission_classes = [CourseAccess]
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = CourseService()

    def get(self, request, pk):
        course = self.service.get_course_details(pk)
        if not course:
            return Response({"detail": "Курс не знайдено"}, status=status.HTTP_404_NOT_FOUND)
        return Response(CourseSerializer(course).data)

    @extend_schema(request=CourseSerializer, responses={200: CourseSerializer})
    def put(self, request, pk):
        check_course(request.user, get_object_or_404(Course, pk=pk))
        serializer = CourseSerializer(data=request.data, partial=True)
        if serializer.is_valid():
            updated_course = self.service.update_course(pk, **serializer.validated_data)
            if not updated_course:
                return Response({"detail": "Курс не знайдено"}, status=status.HTTP_404_NOT_FOUND)
            return Response(CourseSerializer(updated_course).data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        check_course(request.user, get_object_or_404(Course, pk=pk), delete=True)
        success = self.service.delete_course(pk)
        if not success:
            return Response({"detail": "Курс не знайдено"}, status=status.HTTP_404_NOT_FOUND)
        return Response(status=status.HTTP_204_NO_CONTENT)

class CourseCoverView(APIView):
    permission_classes = [CourseAccess]
    parser_classes = [MultiPartParser, FormParser]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = CourseService()

    def get(self, request, pk):
        try:
            image_file = self.service.get_course_cover(pk)
            return FileResponse(image_file.open('rb'))
        except ValueError as e:
            raise Http404(str(e))

    @extend_schema(
        request={
            'multipart/form-data': {
                'type': 'object',
                'properties': {
                    'cover_image': {
                        'type': 'string',
                        'format': 'binary',
                    }
                },
                'required': ['cover_image'],
            }
        }
    )
    
    def post(self, request, pk):
        check_course(request.user, get_object_or_404(Course, pk=pk))
        file_obj = request.FILES.get('cover_image')
        try:
            self.service.upload_course_cover(pk, file_obj)
            return Response({"detail": "Обкладинку успішно завантажено."}, status=status.HTTP_200_OK)
        except ValueError as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)

@extend_schema(request=LessonSerializer, responses=LessonSerializer)
class LessonCreateView(APIView):
    permission_classes = [CourseAccess]
    queryset = Lesson.objects.all()
    serializer_class = LessonSerializer

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = CourseService()

    def post(self, request, course_id):
        check_course(request.user, get_object_or_404(Course, pk=course_id))
        serializer = LessonSerializer(data=request.data)
        if serializer.is_valid():
            try:
                data = serializer.validated_data
                lesson = self.service.add_lesson_to_course(
                    course_id=course_id,
                    title=data['title'],
                    content=data['content'],
                    order=data.get('order', 1)
                )
                return Response(LessonSerializer(lesson).data, status=status.HTTP_201_CREATED)
            except ValueError as e:
                return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

@extend_schema(request=QuizSerializer, responses=QuizSerializer)
class QuizCreateView(APIView):
    permission_classes = [CourseAccess]
    queryset = Quiz.objects.all()
    serializer_class = QuizSerializer
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = QuizService()

    def post(self, request, lesson_id):
        check_course(request.user, get_object_or_404(Lesson.objects.select_related("course"), pk=lesson_id).course)
        serializer = QuizSerializer(data=request.data)
        if serializer.is_valid():
            try:
                quiz = self.service.create_quiz(
                    lesson_id=lesson_id,
                    title=serializer.validated_data['title']
                )
                return Response(QuizSerializer(quiz).data, status=status.HTTP_201_CREATED)
            except ValueError as e:
                return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class JobStatusView(APIView):
    permission_classes = [IsAuthenticated]
    @extend_schema(responses=JobStatusSerializer)
    def get(self, request, job_id):
        job_status = get_job_status(job_id)
        if not job_status:
            return Response({"detail": "Job not found"}, status=status.HTTP_404_NOT_FOUND)
        if get_job_owner(job_id) != request.user.pk and not (request.user.is_superuser or request.user.role == "ADMIN"):
            return Response({"detail": "Forbidden"}, status=403)
        return Response({"job_id": job_id, "status": job_status}, status=status.HTTP_200_OK)

class CourseListView(generics.ListAPIView):
    queryset = Course.objects.prefetch_related("lessons").order_by("created_at", "id")
    serializer_class = CourseSerializer

class RegisterView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(request=UserRegistrationSerializer, responses=UserProfileSerializer)
    def post(self, request):
        serializer = UserRegistrationSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            return Response(UserProfileSerializer(user).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class CurrentUserView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses=UserProfileSerializer)
    def get(self, request):
        serializer = UserProfileSerializer(request.user)
        return Response(serializer.data, status=status.HTTP_200_OK)

class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(request=LogoutSerializer, responses={204: None})
    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        if serializer.is_valid():
            try:
                refresh_token = serializer.validated_data['refresh']
                token = RefreshToken(refresh_token)
                if str(token["user_id"]) != str(request.user.pk):
                    return Response({"detail": "Forbidden"}, status=403)
                token.blacklist()
                return Response(status=status.HTTP_204_NO_CONTENT)
            except TokenError:
                return Response({"detail": "Недійсний або прострочений токен."}, status=status.HTTP_401_UNAUTHORIZED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)