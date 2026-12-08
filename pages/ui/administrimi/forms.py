from django import forms

from pages.db.administrimi.models import HelpRequest
from pages.login.validators import validate_name


class HelpRequestForm(forms.ModelForm):
    class Meta:
        model = HelpRequest
        fields = ("name", "email", "topic", "message")
        labels = {
            "name": "Your name",
            "email": "Your email",
            "topic": "What do you need help with?",
            "message": "Message",
        }
        widgets = {
            "message": forms.Textarea(attrs={"rows": 6, "placeholder": "Tell us what happened..."}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # veq shkronja, njejt si te sign up
        self.fields["name"].validators.append(validate_name)
        self.fields["name"].widget.attrs["placeholder"] = "Type here..."
        self.fields["email"].widget.attrs["placeholder"] = "We will answer you here"

    def clean_email(self):
        return self.cleaned_data["email"].strip().lower()
