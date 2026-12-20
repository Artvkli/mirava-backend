import json
from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from content.demo import ARTICLES, PRODUCTS, PROJECTS
from content.models import (
    Article,
    Copy,
    GalleryImage,
    Landing,
    Product,
    Project,
    Question,
    Service,
    Topic,
)


def save_image(instance, url):
    source = settings.BASE_DIR / "media" / url.removeprefix("/media/")
    with source.open("rb") as stream:
        instance.image = File(stream, name=source.name)
        instance.full_clean()
        instance.save()


class Command(BaseCommand):
    help = "Load optional examples only into empty development collections."

    @transaction.atomic
    def handle(self, *args, **kwargs):
        if not settings.DEBUG:
            raise CommandError("Demo data is available only in development.")
        if Landing.objects.exists() or Copy.objects.exists():
            raise CommandError("Use an isolated database for demos.")
        for model, records in [
            (Article, ARTICLES),
            (Product, PRODUCTS),
            (Project, PROJECTS),
        ]:
            if model.objects.exists():
                continue
            for record in records:
                data = record.copy()
                gallery = data.pop("gallery", [])
                url = data.pop("image_url")
                if model == Project:
                    for key in ("project_url", "client_name"):
                        data[key] = data.get(key) or ""
                entry = model(is_published=True, **data)
                save_image(entry, url)
                for item in gallery:
                    save_image(GalleryImage(project=entry, alt=item["alt"]), item["url"])
        root = Path(__file__).resolve().parents[2]
        if not Topic.objects.exists():
            for record in json.loads((root / "topics.json").read_text()):
                items = record.pop("items")
                topic = Topic.objects.create(is_published=True, slug=record.pop("id"), **record)
                for item in items:
                    Question.objects.create(topic=topic, is_published=True, **item)
        if not Service.objects.exists():
            for record in json.loads((root / "services.json").read_text()):
                Service.objects.create(**record)
