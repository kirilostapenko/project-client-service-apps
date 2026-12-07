from rest_framework_simplejwt.serializers import TokenObtainPairSerializer, TokenRefreshSerializer
from rest_framework_simplejwt.exceptions import InvalidToken
from .permissions import authorities
from .models import User

class CourseTokenSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token['role'] = user.role
        token['authority'] = sorted(authorities(user))
        return token

class CourseRefreshSerializer(TokenRefreshSerializer):
    def validate(self, attrs):
        token = self.token_class(attrs['refresh'])
        user = User.objects.filter(pk=token['user_id'], is_active=True).first()
        if user is None: raise InvalidToken('User unavailable')
        # Parent validates blacklist and rotates the token. Rebuild claims before signing.
        token['role'] = user.role
        token['authority'] = sorted(authorities(user))
        return super().validate({'refresh': str(token)})
