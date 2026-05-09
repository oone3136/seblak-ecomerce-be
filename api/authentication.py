import jwt
from django.conf import settings
from rest_framework import authentication, exceptions
from .models import Users

class CustomJWTAuthentication(authentication.BaseAuthentication):
    def authenticate(self, request):
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return None

        token = auth_header.split(' ')[1]
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=['HS256'])
            user_id = payload.get('user_id')
            if not user_id:
                raise exceptions.AuthenticationFailed('Token tidak valid')
            
            user = Users.objects.get(id=user_id)
        except (jwt.ExpiredSignatureError, jwt.DecodeError, Users.DoesNotExist):
            raise exceptions.AuthenticationFailed('Token tidak valid atau kedaluwarsa')

        return (user, None)