from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.utils import timezone

from .models import IdentityDocument, User
from .validators import normalize_phone, validate_name


# dokumentet: veq foto ose pdf, deri 5 MB
MAX_FILE_SIZE = 5 * 1024 * 1024


def validate_file_size(file):
    if file.size > MAX_FILE_SIZE:
        raise ValidationError("The file is too large. The maximum size is 5 MB.")


def document_field():
    return forms.FileField(
        required=False,
        validators=[FileExtensionValidator(["jpg", "jpeg", "png", "pdf"]), validate_file_size],
        widget=forms.FileInput(attrs={"accept": ".jpg,.jpeg,.png,.pdf", "class": "upload-input"}),
    )


# cilat foto i duhen secilit
KOSOVO_DOCUMENTS = [IdentityDocument.ID_FRONT, IdentityDocument.ID_BACK, IdentityDocument.ID_SELFIE]
FOREIGN_DOCUMENTS = [IdentityDocument.PASSPORT, IdentityDocument.PASSPORT_SELFIE]


class SignUpForm(UserCreationForm):
    first_name = forms.CharField(max_length=150, required=True, validators=[validate_name])
    last_name = forms.CharField(max_length=150, required=True, validators=[validate_name])

    gender = forms.ChoiceField(choices=User.GENDERS, widget=forms.RadioSelect, required=False)


    declaration = forms.BooleanField(required=True)

    # dokumentet e identitetit (emrat jon te njejt si llojet te IdentityDocument)
    id_front = document_field()
    id_back = document_field()
    id_selfie = document_field()
    passport = document_field()
    passport_selfie = document_field()

    class Meta(UserCreationForm.Meta):
        model = User
        fields = (
            "citizenship_type", "has_residence_permit", "personal_id",
            "first_name", "last_name", "parent_name", "passport_number",
            "place_of_birth", "date_of_birth", "gender", "citizenship",
            "email", "phone_number", 
        )
        widgets = {
            "citizenship_type": forms.RadioSelect,
            "date_of_birth": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # pa tekste ndihmese, gabimet dalin veq mas submit-it
        for field in self.fields.values():
            field.help_text = ""
            if isinstance(field.widget, (forms.TextInput, forms.EmailInput, forms.PasswordInput)):
                field.widget.attrs["placeholder"] = "Type here..."

        # emri i prindit edhe vendi i lindjes: veq shkronja
        self.fields["parent_name"].validators.append(validate_name)
        self.fields["place_of_birth"].validators.append(validate_name)

    def clean_email(self):
        return self.cleaned_data["email"].strip().lower()

    def clean_phone_number(self):
        return normalize_phone(self.cleaned_data["phone_number"])

    def clean_personal_id(self):
        # bosh = None, qe mos me u perplas "unique"
        return self.cleaned_data.get("personal_id") or None

    def clean_passport_number(self):
        value = self.cleaned_data.get("passport_number")
        return value.upper() if value else None

    def clean(self):
        data = super().clean()
        citizenship_type = data.get("citizenship_type")

        if citizenship_type == User.KOSOVO:
            if not data.get("personal_id") and "personal_id" not in self.errors:
                self.add_error("personal_id", "Personal number is required.")

            # shtetasit e Kosoves s'i plotesojn keto
            data["has_residence_permit"] = False
            data["parent_name"] = ""
            data["passport_number"] = None
            data["place_of_birth"] = ""
            data["date_of_birth"] = None
            data["gender"] = ""
            data["citizenship"] = ""

        if citizenship_type == User.FOREIGN:
            required = {
                "parent_name": "Parent's name is required.",
                "passport_number": "Passport number is required.",
                "place_of_birth": "Place of birth is required.",
                "date_of_birth": "Date of birth is required.",
                "gender": "Please select a gender.",
                "citizenship": "Please select your citizenship.",
            }
            for name, message in required.items():
                if not data.get(name) and name not in self.errors:
                    self.add_error(name, message)

            # numri personal veq me leje qendrimi
            if data.get("has_residence_permit"):
                if not data.get("personal_id") and "personal_id" not in self.errors:
                    self.add_error("personal_id", "Personal number is required with a residence permit.")
            else:
                data["personal_id"] = None


        # fotot e duhura sipas shtetesise, te tjerat hiqen
        needed = KOSOVO_DOCUMENTS if citizenship_type == User.KOSOVO else FOREIGN_DOCUMENTS
        for name in KOSOVO_DOCUMENTS + FOREIGN_DOCUMENTS:
            if name in needed:
                if not data.get(name) and name not in self.errors:
                    self.add_error(name, "Please upload this photo.")
            else:
                data[name] = None

        return data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.declaration_accepted_at = timezone.now()
        if commit:
            user.save()
            self.save_documents(user)
        return user

    def save_documents(self, user):
        # qdo foto ruhet si IdentityDocument i lidhur me userin
        for name in KOSOVO_DOCUMENTS + FOREIGN_DOCUMENTS:
            file = self.cleaned_data.get(name)
            if file:
                IdentityDocument.objects.create(user=user, kind=name, file=file)


class LoginForm(AuthenticationForm):
    # login me numer personal (ose pasaporte per te huajt) + password
    username = forms.CharField(label="Personal number or passport number")

    error_messages = {
        **AuthenticationForm.error_messages,
        "invalid_login": "Personal number or password is incorrect.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs["placeholder"] = "Type here..."
        self.fields["password"].widget.attrs["placeholder"] = "Type here..."