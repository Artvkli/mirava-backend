from django.db.models import Prefetch, Q
from django.utils import timezone
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework.pagination import BasePagination
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import ReadOnlyModelViewSet

from . import serializers as s
from .models import (
    Article,
    Company,
    Copy,
    Landing,
    PageMetadata,
    Product,
    Project,
    Question,
    Service,
    Testimonial,
    Topic,
)


class Pages(BasePagination):
    def paginate_queryset(self, queryset, request, view):
        data = view.filters
        offset, limit = data["offset"], data["limit"]
        self.meta = {"offset": offset, "limit": limit, "total": queryset.count()}
        return queryset[offset : offset + limit]

    def get_paginated_response(self, data):
        return Response({"items": data, "meta": self.meta})

    def get_paginated_response_schema(self, schema):
        return {
            "type": "object",
            "required": ["items", "meta"],
            "properties": {
                "items": schema,
                "meta": {
                    "type": "object",
                    "required": ["total", "offset", "limit"],
                    "properties": {k: {"type": "integer"} for k in ("total", "offset", "limit")},
                },
            },
        }


class Catalog(ReadOnlyModelViewSet):
    lookup_field = "slug"
    lookup_value_regex = "[a-zA-Z0-9_-]+"
    pagination_class = Pages
    query = s.FilterQuery
    featured = "featured"

    def filter_queryset(self, qs):
        if self.action != "list":
            return qs
        query = self.query(data=self.request.query_params.dict())
        query.is_valid(raise_exception=True)
        self.filters = data = query.validated_data
        if "q" in data:
            search = Q()
            for field in self.search_fields:
                search |= Q(**{f"{field}__icontains": data["q"]})
            qs = qs.filter(search)
        if "category" in data:
            qs = qs.filter(category=data["category"])
        if "featured" in data:
            qs = qs.filter(**{self.featured: data["featured"]})
        return qs


@extend_schema_view(list=extend_schema(parameters=[s.FilterQuery]))
class Articles(Catalog):
    queryset = Article.objects.filter(is_published=True).order_by(
        "-featured", "sort_order", "-published_at", "pk"
    )
    serializer_class = s.ArticleSerializer
    search_fields = ("title", "excerpt", "introduction")

    def get_queryset(self):
        live = super().get_queryset().filter(published_at__lte=timezone.now())
        return live.prefetch_related(
            Prefetch("related", queryset=live),
            Prefetch("landings", queryset=Landing.objects.filter(is_published=True)),
        )


class Landings(Catalog):
    queryset = Landing.objects.filter(is_published=True)
    serializer_class = s.LandingSerializer
    query = s.Query
    search_fields = ("title", "description", "challenge")

    def get_queryset(self):
        return (
            super()
            .get_queryset()
            .prefetch_related(
                Prefetch("related", queryset=self.queryset.all()),
                Prefetch(
                    "reading",
                    queryset=Article.objects.filter(
                        is_published=True, published_at__lte=timezone.now()
                    ),
                ),
            )
        )


@extend_schema_view(list=extend_schema(parameters=[s.Query]))
class Products(Catalog):
    queryset = Product.objects.filter(is_published=True)
    serializer_class = s.ProductSerializer
    query = s.Query
    search_fields = ("name", "summary", "description")


@extend_schema_view(list=extend_schema(parameters=[s.FilterQuery]))
class Projects(Catalog):
    queryset = (
        Project.objects.filter(is_published=True)
        .order_by("-is_featured", "sort_order", "pk")
        .prefetch_related("gallery")
    )
    serializer_class = s.ProjectSerializer
    featured = "is_featured"
    search_fields = ("title", "summary", "description")


class Site(APIView):
    @extend_schema(responses=s.SiteSerializer)
    def get(self, request):
        projects = Project.objects.filter(is_published=True)
        questions = Question.objects.filter(is_published=True)
        topics = Topic.objects.filter(is_published=True).prefetch_related(
            Prefetch("items", queryset=questions)
        )
        live = list(Landing.objects.filter(is_published=True))
        featured = sorted([page for page in live if page.slot], key=lambda page: page.slot)
        return Response(
            s.SiteSerializer(
                {
                    "project_count": projects.count(),
                    "category_count": projects.order_by().values("category").distinct().count(),
                    "company": Company.objects.first(),
                    "pages": PageMetadata.objects.order_by("path"),
                    "products": Product.objects.filter(is_published=True).only("slug", "name")[:3],
                    "services": featured
                    if live or Landing.objects.exists()
                    else Service.objects.order_by("slot"),
                    "landings": live,
                    "copy": dict(Copy.objects.values_list("key", "text")),
                    "topics": [t for t in topics if t.items.all()],
                    "testimonials": Testimonial.objects.filter(is_published=True),
                }
            ).data
        )
