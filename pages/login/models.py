from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.core.validators import RegexValidator
from django.db import models
from django_countries.fields import CountryField


class UserManager(BaseUserManager):
    # krijon userat me email, jo me username
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Email is required")
        email = self.normalize_email(email).lower()
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save()
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    KOSOVO = "kosovo"
    FOREIGN = "foreign"
    CITIZENSHIP_TYPES = [
        (KOSOVO, "Citizen of the Republic of Kosovo"),
        (FOREIGN, "Foreign citizen"),
    ]
    GENDERS = [("male", "Male"), ("female", "Female")]

    username = None
    email = models.EmailField("Email", unique=True)

    # shtetas i Kosoves apo i huaj
    citizenship_type = models.CharField(max_length=10, choices=CITIZENSHIP_TYPES, default=KOSOVO)

    # numri personal: 10 shifra; te huajt e kan veq nese kan leje qendrimi
    personal_id = models.CharField(
        "Personal number", max_length=10, unique=True, null=True, blank=True,
        validators=[RegexValidator(r"^\d{10}$", "Personal number must have exactly 10 digits.")],
    )

    # keto jon veq per te huajt
    has_residence_permit = models.BooleanField(default=False)
    parent_name = models.CharField("Parent's name", max_length=150, blank=True)
    passport_number = models.CharField(
        "Passport number", max_length=20, unique=True, null=True, blank=True,
        validators=[RegexValidator(r"^[A-Za-z0-9]{5,20}$", "Enter a valid passport number (letters and numbers only).")],
    )
    place_of_birth = models.CharField("Place of birth", max_length=100, blank=True)
    date_of_birth = models.DateField("Date of birth", null=True, blank=True)
    gender = models.CharField(max_length=10, choices=GENDERS, blank=True)
    citizenship = CountryField("Citizenship", blank=True)

    # kontakti
    phone_number = models.CharField(
        "Phone number", max_length=16,
        validators=[RegexValidator(r"^\+\d{8,15}$", "Enter a valid phone number.")],
    )


    # kur e ka pranu deklaraten
    declaration_accepted_at = models.DateTimeField(null=True, blank=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["phone_number"]

    objects = UserManager()