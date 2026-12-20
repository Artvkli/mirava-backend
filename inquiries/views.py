from drf_spectacular.utils import extend_schema
from rest_framework.generics import GenericAPIView
from rest_framework.response import Response

from . import serializers as s
from .services import answer, receive


class Submission(GenericAPIView):
    throttle_scope = "submit"

    @extend_schema(responses={201: s.Receipt, 200: s.Receipt})
    def post(self, request):
        form = self.get_serializer(data=request.data)
        form.is_valid(raise_exception=True)
        created = receive(self.kind, form.validated_data)
        return Response({"received": True}, status=201 if created else 200)


class Contact(Submission):
    kind = "contact"
    serializer_class = s.Contact


class Consultation(Submission):
    kind = "consultation"
    serializer_class = s.Consultation


class Question(Submission):
    kind = "question"
    serializer_class = s.QuestionForm


class Assistant(GenericAPIView):
    serializer_class = s.Prompt
    throttle_scope = "assistant"

    @extend_schema(responses=s.Reply)
    def post(self, request):
        form = self.get_serializer(data=request.data)
        form.is_valid(raise_exception=True)
        return Response({"answer": answer(form.validated_data["message"])})
