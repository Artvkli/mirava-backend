import tempfile
from datetime import timedelta
from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.utils import timezone
from PIL import Image

from .models import Article, Company, Product, Project, Question, Testimonial
from .validators import image_file


class CatalogTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        directory = tempfile.TemporaryDirectory()
        cls.addClassCleanup(directory.cleanup)
        settings = override_settings(MEDIA_ROOT=directory.name)
        settings.enable()
        cls.addClassCleanup(settings.disable)
        with override_settings(DEBUG=True):
            call_command("seed_demo")
            call_command("seed_demo")

    def test_collection_contract(self):
        for endpoint, model in [
            ("articles", Article),
            ("projects", Project),
            ("products", Product),
        ]:
            path = "/api/v1/" + endpoint
            data = self.client.get(path, {"limit": 1, "offset": 1}).json()
            self.assertEqual(data["meta"], {"total": 3, "limit": 1, "offset": 1})
            self.assertEqual(len(data["items"]), 1)
            item = data["items"][0]
            self.assertTrue(item["image_url"].startswith("/media/"))
            detail = path + "/" + item["slug"]
            self.assertEqual(self.client.get(detail).json(), item)
            model.objects.filter(pk=item["id"]).update(is_published=False)
            self.assertEqual(self.client.get(detail).status_code, 404)
            self.assertEqual(self.client.get(path).json()["meta"]["total"], 2)
            self.assertEqual(
                self.client.post(path, {}, content_type="application/json").status_code,
                405,
            )
            self.assertEqual(self.client.delete(detail).status_code, 405)
            self.assertEqual(self.client.get(path + "?limit=101").status_code, 400)
            self.assertEqual(self.client.get(path + "?offset=-1").status_code, 400)

    def test_filters_and_gallery(self):
        with self.assertNumQueries(3):
            data = self.client.get("/api/v1/projects?category=corporate&featured=true").json()
        self.assertEqual(data["meta"]["total"], 1)
        self.assertTrue(data["items"][0]["gallery"][0]["url"].startswith("/media/"))
        self.assertEqual(
            self.client.get("/api/v1/articles", {"q": "طراحی"}).json()["meta"]["total"],
            1,
        )
        Article.objects.update(published_at=timezone.now() + timedelta(days=1))
        self.assertFalse(self.client.get("/api/v1/articles").json()["items"])

    def test_site(self):
        self.assertEqual(len(self.client.get("/api/v1/site").json()["services"]), 4)
        self.assertTrue(self.client.get("/api/v1/site").json()["topics"])
        Question.objects.update(is_published=False)
        self.assertEqual(self.client.get("/api/v1/site").json()["topics"], [])
        with self.assertRaises(ValidationError):
            Company(latitude=20).full_clean()
        item = Article.objects.first()
        item.sections = [{"heading": "a", "paragraphs": [1]}]
        with self.assertRaises(ValidationError):
            item.full_clean()

    def test_images(self):
        data = BytesIO()
        Image.new("RGB", (10, 10)).save(data, "PNG")
        for name, body in [
            ("ok.png", b"bad"),
            ("wrong.jpg", data.getvalue()),
            ("huge.png", b"a" * 5300000),
        ]:
            with self.assertRaises(ValidationError):
                image_file(SimpleUploadedFile(name, body))
        entry = Testimonial(
            image=SimpleUploadedFile("portrait.png", data.getvalue()),
            author="team",
            quote="thanks",
            is_published=True,
        )
        entry.full_clean()
        entry.save()
        self.addCleanup(entry.image.delete, False)
        self.assertNotIn("portrait", entry.image.url)
        self.assertEqual(
            self.client.get("/api/v1/site").json()["testimonials"][0]["image"],
            entry.image.url,
        )

    def test_staff_access(self):
        client = Client(enforce_csrf_checks=True)
        path = "/admin/content/article/"
        self.assertEqual(client.get(path).status_code, 302)
        self.assertEqual(client.post("/admin/login/", {}).status_code, 403)
        staff = get_user_model().objects.create(username="editor", is_staff=True)
        client.force_login(staff)
        self.assertEqual(client.get(path).status_code, 403)
        self.assertEqual(client.get("/admin/inquiries/inquiry/").status_code, 403)
        staff.is_superuser = True
        staff.save()
        self.assertEqual(client.get(path).status_code, 200)
        for url in [
            "content/article",
            "content/project",
            "content/product",
            "content/topic",
            "content/company",
            "content/testimonial",
        ]:
            self.assertEqual(client.get(f"/admin/{url}/add/").status_code, 200)
        self.assertEqual(client.get("/admin/inquiries/inquiry/").status_code, 200)
        self.assertEqual(client.get("/health").status_code, 200)

    def test_staff_publish_and_edit(self):
        from secrets import token_urlsafe

        password = token_urlsafe(24)
        get_user_model().objects.create_superuser("staff", password=password)
        self.assertTrue(self.client.login(username="staff", password=password))
        path = "/admin/content/product/add/"
        data = BytesIO()
        Image.new("RGB", (10, 10)).save(data, "JPEG")
        fields = {
            "slug": "release",
            "name": "Example",
            "sort_order": "1",
            "summary": "Summary",
            "description": "Description",
            "eyebrow": "New",
            "image": SimpleUploadedFile("cover.jpg", data.getvalue()),
            "_save": "Save",
        }
        self.assertEqual(self.client.post(path, fields).status_code, 302)
        entry = Product.objects.get(slug="release")
        self.assertEqual(self.client.get("/api/v1/products/release").status_code, 404)
        del fields["image"]
        path = f"/admin/content/product/{entry.pk}/change/"
        self.assertEqual(self.client.post(path, {**fields, "tags": "{}"}).status_code, 200)
        self.assertEqual(self.client.post(path, {**fields, "is_published": "on"}).status_code, 302)
        self.assertEqual(self.client.get("/api/v1/products/release").json()["benefits"], [])
