from unittest.mock import patch

from django.core import mail
from django.core.cache import cache
from django.test import TestCase, override_settings

from content.models import Question, Topic

from .models import Inquiry
from .services import notify


@override_settings(NOTIFY_TO="staff@example.org")
class Submissions(TestCase):
    def setUp(self):
        cache.clear()
        self.contact = {
            "name": "محمد",
            "phone": "۰۹۱۲۱۲۳۴۵۶۷",
            "email": "user@example.org",
            "subject": "data",
            "message": "test",
        }

    def submit(self, kind, **data):
        return self.client.post("/api/v1/" + kind, data, content_type="application/json")

    def test_contact(self):
        self.assertEqual(self.submit("contact", **self.contact, handled=True).status_code, 201)
        self.assertEqual(self.submit("contact", **self.contact).status_code, 200)
        entry = Inquiry.objects.get()
        self.assertFalse(entry.handled)
        self.assertTrue(entry.notified)
        self.assertEqual(entry.phone, "09121234567")
        self.assertEqual(len(mail.outbox), 1)
        self.assertNotIn(entry.email, mail.outbox[0].body)
        self.assertEqual(self.client.get("/api/v1/contact").status_code, 405)

    def test_failures(self):
        for data in [
            {"phone": "bad"},
            {"subject": "invalid"},
            {"email": "bad"},
            {"name": " "},
            {"message": ""},
            {"website": "spam"},
        ]:
            self.assertEqual(self.submit("contact", **(self.contact | data)).status_code, 400)
        self.assertEqual(
            self.submit("question", name="name", contact="bad", question="why").status_code,
            400,
        )
        self.assertEqual(
            self.submit("consultation", name="name", subject="other", phone="12345678").status_code,
            400,
        )
        self.assertFalse(Inquiry.objects.exists())

    def test_mail_retry(self):
        with (
            patch("inquiries.services.send_mail", side_effect=OSError),
            self.assertLogs("inquiries.services"),
        ):
            self.assertEqual(
                self.submit(
                    "consultation", name="name", subject="app", phone="+49 12345678"
                ).status_code,
                201,
            )
        entry = Inquiry.objects.get()
        self.assertFalse(entry.notified)
        notify(entry)
        self.assertTrue(entry.notified)

    def test_question_and_throttle(self):
        for contact in ["test@example.org", "123456789"]:
            self.assertEqual(
                self.submit("question", name="name", contact=contact, question="why").status_code,
                201,
            )
        for _ in range(8):
            self.submit("contact", **self.contact)
        self.assertEqual(self.submit("contact", **self.contact).status_code, 429)

    def test_assistant(self):
        topic = Topic.objects.create(slug="start", is_published=True)
        item = Question.objects.create(
            topic=topic, question="هزینه پروژه", answer="published", is_published=True
        )
        self.assertEqual(self.submit("assistant", message="هزینه").json()["answer"], item.answer)
        topic.is_published = False
        topic.save()
        self.assertNotEqual(self.submit("assistant", message="هزینه").json()["answer"], item.answer)
        self.assertEqual(self.submit("assistant", message=" ").status_code, 400)
