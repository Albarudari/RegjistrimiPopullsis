import os
import uuid

from django.conf import settings
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.core.files.storage import FileSystemStorage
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


# statuset e verifikimit (perdoren edhe per dokumentet e prones me vone)
PENDING = "pending"
VERIFIED = "verified"
REJECTED = "rejected"
VERIFICATION_STATUSES = [
    (PENDING, "Pending"),
    (VERIFIED, "Verified"),
    (REJECTED, "Rejected"),
]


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

    # verifikimi i identitetit: e kontrollon admini
    identity_status = models.CharField(max_length=10, choices=VERIFICATION_STATUSES, default=PENDING)
    identity_reason = models.TextField("Reason for rejection", blank=True)
    identity_checked_at = models.DateTimeField(null=True, blank=True)
    identity_checked_by = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["phone_number"]

    objects = UserManager()


def private_storage():
    # dokumentet ruhen jashte static/, nuk hapen dot me link publik
    return FileSystemStorage(location=settings.PRIVATE_MEDIA_ROOT)


def identity_upload_path(instance, filename):
    # emer i rastesishem, qe mos me u ditur emri origjinal
    extension = os.path.splitext(filename)[1].lower()
    return f"identity/{instance.user_id}/{uuid.uuid4().hex}{extension}"


class IdentityDocument(models.Model):
    ID_FRONT = "id_front"
    ID_BACK = "id_back"
    ID_SELFIE = "id_selfie"
    PASSPORT = "passport"
    PASSPORT_SELFIE = "passport_selfie"
    KINDS = [
        (ID_FRONT, "ID card, front"),
        (ID_BACK, "ID card, back"),
        (ID_SELFIE, "Holding the ID card"),
        (PASSPORT, "Passport photo page"),
        (PASSPORT_SELFIE, "Holding the passport"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="identity_documents")
    kind = models.CharField(max_length=20, choices=KINDS)
    file = models.FileField(upload_to=identity_upload_path, storage=private_storage)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.get_kind_display()} ({self.user})"