from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator, URLValidator
from django.db import models
from django.utils import timezone

from . import validators as v


def image():
    return models.ImageField(upload_to=v.upload_path, validators=[v.image_file])


def items(validator, example):
    return models.JSONField(default=list, blank=True, validators=[validator], help_text=example)


BLOCK = '[{"title":"…","description":"…"}]'
FAQ = '[{"id":"intro","question":"…","answer":"…"}]'


class Ordered(models.Model):
    sort_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
        ordering = ("sort_order", "pk")


class Published(Ordered):
    is_published = models.BooleanField(default=False, db_index=True)

    class Meta(Ordered.Meta):
        abstract = True


class Entry(Published):
    slug = models.SlugField(max_length=180, unique=True)
    image = image()
    tags = items(v.strings, '["…"]')

    class Meta(Published.Meta):
        abstract = True

    def clean(self):
        super().clean()
        errors = {}
        for field in self._meta.fields:
            if isinstance(field, models.JSONField):
                value = getattr(self, field.name)
                if value is None:
                    setattr(self, field.name, [])
                elif not isinstance(value, list):
                    errors[field.name] = "Enter a JSON array."
        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return self.slug


class Article(Entry):
    title = models.CharField(max_length=250)
    category = models.CharField(max_length=100, db_index=True)
    excerpt = models.TextField()
    reading_time = models.CharField(max_length=50)
    published_at = models.DateTimeField(default=timezone.now, db_index=True)
    author = models.CharField(max_length=120)
    featured = models.BooleanField(default=False)
    introduction = models.TextField()
    sections = items(v.sections, '[{"heading":"…","paragraphs":["…"],"points":[]}]')
    conclusion = models.TextField()
    seo_title = models.CharField(max_length=100, blank=True)
    meta_description = models.CharField(max_length=300, blank=True)
    faq = items(v.faq, FAQ)
    references = items(v.references, '[{"title":"…","url":"https://…"}]')
    cta = models.CharField(max_length=100, blank=True)
    related = models.ManyToManyField("self", blank=True)


class Product(Entry):
    name = models.CharField(max_length=250)
    eyebrow = models.CharField(max_length=250)
    summary = models.TextField()
    description = models.TextField()
    capabilities = items(v.strings, '["…"]')
    benefits = items(v.blocks, BLOCK)
    faq = items(v.faq, FAQ)


class Project(Entry):
    title = models.CharField(max_length=250)
    category = models.CharField(
        max_length=20,
        choices=[(s, s) for s in ("ai", "startup", "services", "corporate", "store")],
        db_index=True,
    )
    summary = models.TextField()
    description = models.TextField()
    client_name = models.CharField(max_length=180, blank=True)
    project_url = models.URLField(
        max_length=500, blank=True, validators=[URLValidator(schemes=["https", "http"])]
    )
    completed_at = models.DateTimeField(null=True, blank=True)
    challenges = items(v.blocks, BLOCK)
    solution = items(v.blocks, BLOCK)
    faq = items(v.faq, FAQ)
    is_featured = models.BooleanField(default=False)


class GalleryImage(Ordered):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="gallery")
    image = image()
    alt = models.CharField(max_length=250)

    def __str__(self):
        return self.alt


class Topic(Published):
    slug = models.SlugField(unique=True)
    eyebrow = models.CharField(max_length=100)
    title = models.CharField(max_length=200)
    description = models.TextField()

    def __str__(self):
        return self.eyebrow


class Question(Published):
    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name="items")
    question = models.CharField(max_length=300)
    answer = models.TextField()

    def __str__(self):
        return self.question


class Testimonial(Published):
    author = models.CharField(max_length=100)
    quote = models.TextField(max_length=600)
    image = image()

    def __str__(self):
        return self.author


class Service(models.Model):
    slot = models.PositiveSmallIntegerField(unique=True, choices=[(i, str(i)) for i in range(1, 5)])
    title = models.CharField(max_length=60)
    description = models.CharField(max_length=200)

    def __str__(self):
        return self.title


class Company(models.Model):
    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=40, blank=True)
    address = models.CharField(max_length=300, blank=True)
    latitude = models.FloatField(
        null=True,
        blank=True,
        validators=[MinValueValidator(-90), MaxValueValidator(90)],
    )
    longitude = models.FloatField(
        null=True,
        blank=True,
        validators=[MinValueValidator(-180), MaxValueValidator(180)],
    )
    hero = models.CharField(max_length=350, blank=True)
    about = models.TextField(blank=True)

    class Meta:
        verbose_name_plural = "Company settings"
        constraints = [models.CheckConstraint(condition=models.Q(id=1), name="one_company")]

    def clean(self):
        if (self.latitude is None) != (self.longitude is None) or (
            self.latitude is not None and not self.address
        ):
            raise ValidationError("Provide both coordinates and the office address for the map.")

    def __str__(self):
        return "Mirava"


class PageMetadata(models.Model):
    paths = (
        "/",
        "/about",
        "/contact",
        "/faq",
        "/blogs",
        "/services",
        "/industries",
        "/products",
        "/projects",
    )
    path = models.CharField(max_length=16, unique=True, choices=[(p, p) for p in paths])
    title = models.CharField(max_length=100)
    description = models.CharField(max_length=300)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "Page metadata"

    def __str__(self):
        return self.path


class Landing(Published):
    section = models.CharField(
        max_length=12, choices=[("services", "خدمات"), ("industries", "صنایع")]
    )
    slug = models.SlugField(unique=True)
    slot = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        unique=True,
        choices=[(i, str(i)) for i in range(1, 5)],
        help_text="Featured service position on homepage",
    )
    title = models.CharField(max_length=80)
    description = models.CharField(max_length=200)
    seo_title = models.CharField(max_length=100)
    meta_description = models.CharField(max_length=300)
    challenge = models.TextField()
    solution = models.TextField()
    capabilities = items(v.strings, '["…"]')
    example = models.TextField()
    rollout = models.TextField()
    controls = models.TextField()
    measures = models.TextField()
    faq = items(v.faq, FAQ)
    cta = models.CharField(max_length=100)
    related = models.ManyToManyField("self", blank=True)
    reading = models.ManyToManyField(Article, related_name="landings", blank=True)

    def clean(self):
        if self.slot and self.section != "services":
            raise ValidationError({"slot": "Only services can occupy a service slot."})

    def __str__(self):
        return self.title


class Copy(models.Model):
    key = models.SlugField(unique=True)
    text = models.TextField()

    class Meta:
        verbose_name_plural = "Site copy and navigation"

    def __str__(self):
        return self.key
