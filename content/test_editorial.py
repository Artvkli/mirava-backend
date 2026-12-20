import tempfile
from datetime import timedelta
from io import StringIO
from pathlib import Path

from django.contrib import admin
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from django.utils import timezone

from inquiries.models import Inquiry

from .models import Article, Company, Copy, Landing, PageMetadata, Question


class EditorialTests(TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.enterContext(override_settings(MEDIA_ROOT=directory.name, DEBUG=True))

    def seed(self, **options):
        output = StringIO()
        call_command("seed_mirava_content", stdout=output, **options)
        return output.getvalue()

    def test_preview_live_guard_and_repeat(self):
        with override_settings(DEBUG=False):
            with self.assertRaises(CommandError):
                self.seed()
            self.seed(dry_run=True)
        self.assertFalse(Company.objects.exists())
        self.assertFalse(list(self.root.iterdir()))
        self.seed()
        page = Landing.objects.get(slug="ai")
        page.title = "عنوان ویرایش‌شده"
        page.is_published = False
        page.save()
        page.related.clear()
        Question.objects.first().delete()
        self.assertIn("Inserted 0,", self.seed())
        page.refresh_from_db()
        self.assertFalse(page.is_published)
        self.assertEqual(page.title, "عنوان ویرایش‌شده")
        self.assertFalse(page.related.exists())
        self.assertEqual(Question.objects.count(), 8)
        self.assertEqual(len(list(self.root.glob("images/*.png"))), 4)

    def test_incremental_guide_keeps_editor_choices(self):
        self.seed()
        page = Landing.objects.get(slug="ai")
        page.reading.clear()
        Article.objects.get(slug="enterprise-ai-cost").delete()
        self.assertIn("Inserted 1,", self.seed())
        guide = Article.objects.get(slug="enterprise-ai-cost")
        self.assertEqual(list(page.reading.all()), [guide])
        self.assertCountEqual(
            guide.related.values_list("slug", flat=True), ["ai-applications", "agentic-ai"]
        )
        guide.related.clear()
        page.reading.clear()
        self.assertIn("Inserted 0,", self.seed())
        self.assertFalse(guide.related.exists())
        self.assertFalse(page.reading.exists())

    def test_publication_links_and_admin(self):
        self.seed()
        for model in [Copy, Company, Landing, Article, PageMetadata, Inquiry]:
            self.assertTrue(admin.site.is_registered(model))
        self.assertEqual(Article.objects.count(), 12)
        self.assertEqual(Landing.objects.filter(section="industries").count(), 10)
        self.assertEqual(Landing.objects.filter(section="services").count(), 9)
        for page in Landing.objects.all():
            self.assertTrue(page.reading.exists())
            self.assertTrue(page.related.filter(section="services").exists())
            if page.section == "services":
                self.assertTrue(page.related.filter(section="industries").exists())
        for article in Article.objects.all():
            self.assertTrue(article.landings.filter(section="services").exists())
            self.assertTrue(article.related.exists())
            self.assertGreaterEqual(len(article.references), 2)
            self.assertTrue(article.image.storage.exists(article.image.name))
        page = Landing.objects.get(slug="ai")
        article = page.reading.first()
        article.published_at = timezone.now() + timedelta(days=1)
        article.save()
        self.assertNotIn(
            article.slug,
            [a["slug"] for a in self.client.get("/api/v1/landings/ai").json()["reading"]],
        )
        page.is_published = False
        page.save()
        self.assertEqual(self.client.get("/api/v1/landings/ai").status_code, 404)
        self.assertNotIn(
            "ai", [p["slug"] for p in self.client.get("/api/v1/site").json()["landings"]]
        )
        for item in self.client.get("/api/v1/articles").json()["items"]:
            self.assertNotIn("ai", [p["slug"] for p in item["landings"]])
            self.assertNotIn(article.slug, [a["slug"] for a in item["related"]])

    def test_qualified_inquiry(self):
        self.seed()
        data = {
            "name": "آزمایش",
            "phone": "۰۹۱۲۱۲۳۴۵۶۷",
            "subject": "consultation",
            "message": "بررسی تطبیق فاکتور",
            "interest": "accounting",
            "origin": "/services/accounting",
        }
        for update, status in [
            ({"interest": "finance"}, 400),
            ({"origin": "https://example.org"}, 400),
            ({}, 201),
            ({}, 200),
        ]:
            response = self.client.post(
                "/api/v1/contact", data | update, content_type="application/json"
            )
            self.assertEqual(response.status_code, status)
        inquiry = Inquiry.objects.get()
        self.assertEqual(inquiry.interest, "accounting")
        self.assertEqual(inquiry.origin, "/services/accounting")
        self.assertFalse(inquiry.email)
        self.assertEqual(response.json(), {"received": True})

    def test_release_links_resolve_to_intended_records(self):
        from .management.commands.seed_mirava_content import read

        self.seed()
        slugs = read("site")["articles"]
        self.assertEqual(len(slugs), len(set(slugs)))

        def check_links(manager, expected):
            self.assertCountEqual(manager.values_list("slug", flat=True), expected)

        def article_links(numbers):
            for number in numbers:
                self.assertIn(number, range(1, len(slugs) + 1))
                yield slugs[number - 1]

        # Both self-relations are symmetrical, so compare undirected edges.
        def check_graph(model, graph):
            expected = {frozenset((a, b)) for a, targets in graph.items() for b in targets}
            rows = model.objects.filter(related__isnull=False).values_list("slug", "related__slug")
            self.assertEqual({frozenset(pair) for pair in rows}, expected)

        articles = {}
        for slug in slugs:
            with self.subTest(article=slug):
                row = read(slug)
                self.assertEqual(row["slug"], slug)
                articles[slug] = list(article_links(row["links"]))
        check_graph(Article, articles)
        landings = {}
        for row in read("services") + read("industries"):
            with self.subTest(landing=row["slug"]):
                page = Landing.objects.get(slug=row["slug"])
                check_links(page.reading, article_links(row["articles"]))
                landings[row["slug"]] = row["links"]
        check_graph(Landing, landings)
