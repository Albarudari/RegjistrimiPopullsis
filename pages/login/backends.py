from django.contrib.auth.backends import ModelBackend

from .models import User


class PersonalNumberBackend(ModelBackend):
    # login me numer personal ose me numer pasaporte, plus password
    def authenticate(self, request, username=None, password=None, **kwargs):
        if not username or not password:
            return None

        value = username.strip()
        user = User.objects.filter(personal_id=value).first()
        if user is None:
            user = User.objects.filter(passport_number__iexact=value).first()

        if user and user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None