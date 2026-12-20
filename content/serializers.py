from rest_framework import serializers as s

from .models import (
    Article,
    Company,
    GalleryImage,
    Landing,
    PageMetadata,
    Product,
    Project,
    Question,
    Service,
    Testimonial,
    Topic,
)


class Block(s.Serializer):
    title = s.CharField()
    description = s.CharField()


class Section(s.Serializer):
    heading = s.CharField()
    paragraphs = s.ListField(child=s.CharField())
    points = s.ListField(child=s.CharField(), required=False)


class Answer(s.Serializer):
    id = s.CharField()
    question = s.CharField()
    answer = s.CharField()


class EntrySerializer(s.ModelSerializer):
    image_url = s.CharField(source="image.url")
    tags = s.ListField(child=s.CharField())


class Link(s.ModelSerializer):
    class Meta:
        model = Article
        fields = ("slug", "title")


class LandingLink(s.ModelSerializer):
    class Meta:
        model = Landing
        fields = ("slug", "section", "title", "description", "updated_at", "slot")


class LandingSerializer(s.ModelSerializer):
    related = LandingLink(many=True)
    reading = Link(many=True)
    faq = Answer(many=True)

    class Meta:
        model = Landing
        fields = LandingLink.Meta.fields + (
            "related",
            "reading",
            "faq",
            "cta",
            "seo_title",
            "meta_description",
            "challenge",
            "solution",
            "capabilities",
            "example",
            "rollout",
            "controls",
            "measures",
        )


class ArticleSerializer(EntrySerializer):
    related = Link(many=True)
    landings = LandingLink(many=True)
    faq = Answer(many=True)
    sections = Section(many=True)

    class Meta:
        model = Article
        fields = [
            "id",
            "slug",
            "title",
            "excerpt",
            "category",
            "reading_time",
            "image_url",
            "published_at",
            "author",
            "tags",
            "featured",
            "introduction",
            "sections",
            "conclusion",
            "faq",
            "references",
            "cta",
            "seo_title",
            "meta_description",
            "related",
            "landings",
            "updated_at",
        ]


class ProductSerializer(EntrySerializer):
    capabilities = s.ListField(child=s.CharField())
    benefits = Block(many=True)
    faq = Answer(many=True)

    class Meta:
        model = Product
        fields = [
            "id",
            "slug",
            "name",
            "eyebrow",
            "summary",
            "description",
            "image_url",
            "tags",
            "capabilities",
            "benefits",
            "faq",
        ]


class GallerySerializer(s.ModelSerializer):
    url = s.CharField(source="image.url")

    class Meta:
        model = GalleryImage
        fields = ("url", "alt")


class ProjectSerializer(EntrySerializer):
    gallery = GallerySerializer(many=True)
    challenges = Block(many=True)
    solution = Block(many=True)
    faq = Answer(many=True)

    class Meta:
        model = Project
        fields = [
            "id",
            "slug",
            "title",
            "category",
            "summary",
            "description",
            "image_url",
            "client_name",
            "project_url",
            "completed_at",
            "tags",
            "challenges",
            "solution",
            "faq",
            "gallery",
            "is_featured",
        ]


class QuestionSerializer(s.ModelSerializer):
    class Meta:
        model = Question
        fields = ("question", "answer")


class TopicSerializer(s.ModelSerializer):
    id = s.CharField(source="slug")
    items = QuestionSerializer(many=True)

    class Meta:
        model = Topic
        fields = ("id", "eyebrow", "title", "description", "items")


class TestimonialSerializer(s.ModelSerializer):
    image = s.CharField(source="image.url")

    class Meta:
        model = Testimonial
        fields = ("id", "author", "quote", "image")


class ServiceSerializer(s.ModelSerializer):
    slug = s.SlugField(required=False)

    class Meta:
        model = Service
        fields = ("slot", "title", "description", "slug")


class CompanySerializer(s.ModelSerializer):
    class Meta:
        model = Company
        fields = ("email", "phone", "address", "latitude", "longitude", "hero", "about")


class ProductLink(s.ModelSerializer):
    class Meta:
        model = Product
        fields = ("name", "slug")


class MetadataSerializer(s.ModelSerializer):
    class Meta:
        model = PageMetadata
        fields = ("path", "title", "description")


class SiteSerializer(s.Serializer):
    copy = s.DictField(child=s.CharField())
    landings = LandingLink(many=True)
    pages = MetadataSerializer(many=True)
    company = CompanySerializer(allow_null=True)
    project_count = s.IntegerField()
    category_count = s.IntegerField()
    products = ProductLink(many=True)
    services = ServiceSerializer(many=True)
    topics = TopicSerializer(many=True)
    testimonials = TestimonialSerializer(many=True)


class Query(s.Serializer):
    limit = s.IntegerField(min_value=1, max_value=100, default=20)
    offset = s.IntegerField(min_value=0, max_value=2147483647, default=0)
    q = s.CharField(min_length=2, max_length=100, required=False)


class FilterQuery(Query):
    category = s.CharField(max_length=100, required=False)
    featured = s.BooleanField(required=False)
