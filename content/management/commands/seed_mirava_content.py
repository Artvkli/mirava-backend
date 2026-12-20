"""Insert-only release. Only add links involving a fresh record. Never republish archived work."""

import hashlib
import json
from pathlib import Path

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from content.models import Article, Company, Copy, Landing, PageMetadata, Question, Topic
from content.validators import image_file

ROOT = Path(__file__).resolve().parents[2] / "editorial"


def read(name):
    return json.loads((ROOT / f"{name}.json").read_text())


class Command(BaseCommand):
    help = "Insert missing Persian MIRAVA content without replacing existing edits."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true")
        parser.add_argument("--confirm-production", action="store_true")

    def insert(self, model, key, values):
        existing = model.objects.filter(**key).first()
        if existing:
            self.skipped += 1
            return existing, False
        obj = model(**{**values, **key})
        obj.full_clean(exclude=["image"] if model is Article else None)
        obj.save(force_insert=True)
        self.created += 1
        return obj, True

    def cover(self, index):
        data = (ROOT / f"service-{index}.png").read_bytes()
        name = f"images/{hashlib.sha256(data).hexdigest()[:32]}.png"
        if default_storage.exists(name):
            with default_storage.open(name) as stream:
                if stream.read() != data:
                    raise CommandError(f"Different content at {name}")
        else:
            image_file(ContentFile(data, name=name))
            self.covers[name] = data
        return name

    @transaction.atomic
    def handle(self, *args, **options):
        self.preview = options["dry_run"]
        if not settings.DEBUG and not self.preview and not options["confirm_production"]:
            raise CommandError("Live writes require explicit --confirm-production.")
        from content.demo import ARTICLES, PRODUCTS, PROJECTS
        from content.models import Product, Project

        for model, examples in [(Article, ARTICLES), (Product, PRODUCTS), (Project, PROJECTS)]:
            if model.objects.filter(
                is_published=True, slug__in=[item["slug"] for item in examples]
            ).exists():
                raise CommandError(
                    "Review and archive published demo entries in admin before inserting content."
                )
        self.skipped = self.created = 0
        self.covers = {}
        site = read("site")
        self.insert(Company, {"pk": 1}, site["company"])
        for key, text in site["copy"].items():
            self.insert(Copy, {"key": key}, {"text": text})
        for row in site["pages"]:
            self.insert(PageMetadata, {"path": row.pop("path")}, row)
        for row in site["topics"]:
            items = row.pop("items")
            topic, new = self.insert(
                Topic, {"slug": row.pop("slug")}, {**row, "is_published": True}
            )
            if new:
                for q in items:
                    self.insert(
                        Question,
                        {"topic": topic, "question": q.pop("question")},
                        {**q, "is_published": True},
                    )
        articles, landings, edges = {}, {}, []
        fresh_articles = set()
        for number, slug in enumerate(site["articles"], 1):
            row = read(slug)
            links = row.pop("links")
            if existing := Article.objects.filter(slug=slug).first():
                articles[number] = existing
                self.skipped += 1
                continue
            minutes = max(
                1, round(len(json.dumps(row["sections"], ensure_ascii=False).split()) / 180)
            )
            row.update(
                is_published=True,
                reading_time=f"{minutes} دقیقه مطالعه".translate(
                    str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
                ),
                image=self.cover(row.pop("cover", (number - 1) % 4 + 1)),
            )
            article, _ = self.insert(Article, {"slug": slug}, row)
            articles[number] = article
            fresh_articles.add(number)
            edges.append((article, links, articles))
        for row in read("services") + read("industries"):
            slug = row["slug"]
            links, reading = row.pop("links"), row.pop("articles")
            page, new = self.insert(Landing, {"slug": slug}, {**row, "is_published": True})
            landings[slug] = page
            for i in reading:
                if new or i in fresh_articles:
                    page.reading.add(articles[i])
            if new:
                edges.append((page, links, landings))
        for page, links, targets in edges:
            page.related.add(*(targets[key] for key in links if key in targets))
        if self.preview:
            transaction.set_rollback(True)
        else:
            for name, data in self.covers.items():
                if default_storage.save(name, ContentFile(data)) != name:
                    raise CommandError("Cover storage conflict")
        self.stdout.write(
            f"{'Preview' if self.preview else 'Inserted'} {self.created}, preserved {self.skipped}"
        )
