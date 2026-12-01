import phonenumbers
from django.core.exceptions import ValidationError
import re

class LetterNumberSymbolValidator:
    # passwordi duhet me pas shkronje, numer edhe simbol
    def validate(self, password, user=None):
        has_letter = any(c.isalpha() for c in password)
        has_number = any(c.isdigit() for c in password)
        has_symbol = any(not c.isalnum() for c in password)

        if not (has_letter and has_number and has_symbol):
            raise ValidationError(
                "Password must contain at least one letter, one number and one symbol."
            )

    def get_help_text(self):
        return "Your password must contain at least one letter, one number and one symbol."


def normalize_phone(value):
    # e kontrollon numrin per qdo shtet edhe e kthen ne formen +XXXXXXXX
    # pa kod shteti (p.sh. 044 123 456) e merr si numer te Kosoves
    try:
        number = phonenumbers.parse(value, "XK")
    except phonenumbers.NumberParseException:
        raise ValidationError("Enter a valid phone number, e.g. +383 44 123 456 or +49 151 2345 6789.")

    if not phonenumbers.is_valid_number(number):
        raise ValidationError("This phone number is not valid for its country.")

    return phonenumbers.format_number(number, phonenumbers.PhoneNumberFormat.E164)


NAME_PATTERN = re.compile(r"^[^\W\d_]+([ '\-][^\W\d_]+)*$")


def validate_name(value):
    # veq shkronja (edhe ë, ç...), plus hapesire, - ose ' mes fjaleve
    if not NAME_PATTERN.match(value.strip()):
        raise ValidationError("Use letters only. Spaces, hyphens (-) and apostrophes (') are allowed.")