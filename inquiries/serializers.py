import re
import unicodedata

from rest_framework import serializers as s


def phone_number(value):
    number = "".join(str(unicodedata.decimal(c)) if c.isdecimal() else c for c in value)
    number = re.sub(r"[ ()-]", "", number)
    if not re.fullmatch(r"\+?[0-9]{7,15}", number):
        raise s.ValidationError("Invalid phone number.")
    return number


class Form(s.Serializer):
    interest = s.SlugField(required=False, allow_blank=True, max_length=50)
    origin = s.RegexField(
        r"^/(?:[a-zA-Z0-9_-]+(?:/[a-zA-Z0-9_-]+)?)?$",
        max_length=210,
        required=False,
        allow_blank=True,
    )

    def validate_interest(self, value):
        from content.models import Landing

        if (
            value
            and not Landing.objects.filter(
                section="services", slug=value, is_published=True
            ).exists()
        ):
            raise s.ValidationError("Unknown service.")
        return value

    name = s.CharField(max_length=120, min_length=2)
    website = s.CharField(required=False, allow_blank=True, max_length=0, write_only=True)

    def validate(self, attrs):
        attrs.pop("website", None)
        return attrs


class Consultation(Form):
    subject = s.ChoiceField(choices=["website", "app", "seo", "ai", "automation", "analytics"])
    phone = s.CharField(max_length=32)

    def validate_phone(self, value):
        return phone_number(value)


class Contact(Consultation):
    subject = s.ChoiceField(
        choices=[
            "website",
            "application",
            "ai",
            "data",
            "consultation",
            "estimate",
            "assessment",
            "other",
        ]
    )
    company = s.CharField(required=False, allow_blank=True, max_length=160, default="")
    message = s.CharField(max_length=5000)
    email = s.EmailField(max_length=254, required=False, allow_blank=True)


class QuestionForm(Form):
    contact = s.CharField(max_length=254)
    question = s.CharField(max_length=5000, source="message")

    def validate(self, attrs):
        attrs = super().validate(attrs)
        contact = attrs.pop("contact")
        if "@" in contact:
            attrs["email"] = s.EmailField().run_validation(contact)
        else:
            attrs["phone"] = phone_number(contact)
        return attrs


class Receipt(s.Serializer):
    received = s.BooleanField()


class Prompt(s.Serializer):
    message = s.CharField(max_length=500)


class Reply(s.Serializer):
    answer = s.CharField()
