from django.contrib import admin
from django.utils.html import format_html

from .models import (
    Article,
    Company,
    Copy,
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

admin.site.site_header = "Mirava | میراوا"


class PublicationAdmin(admin.ModelAdmin):
    list_display = ("__str__", "is_published", "sort_order", "updated_at")
    list_editable = ("is_published", "sort_order")
    list_filter = ("is_published",)
    readonly_fields = ("created_at", "updated_at")


class IllustratedAdmin(PublicationAdmin):
    readonly_fields = PublicationAdmin.readonly_fields + ("preview",)

    def preview(self, obj):
        return (
            format_html('<img width="140" src="{}" alt="">', obj.image.url)
            if obj and obj.image
            else "—"
        )


class GalleryInline(admin.TabularInline):
    model = GalleryImage
    extra = 0


@admin.register(Article)
class ArticleAdmin(IllustratedAdmin):
    filter_horizontal = ("related",)
    search_fields = ("title", "slug", "author")
    list_filter = ("category", "featured", "is_published")
    list_display = (
        "title",
        "published_at",
        "featured",
        "is_published",
        "sort_order",
        "updated_at",
    )


@admin.register(Product)
class ProductAdmin(IllustratedAdmin):
    search_fields = ("name", "slug", "summary")
    list_display = ("name", "is_published", "sort_order", "updated_at")


@admin.register(Project)
class ProjectAdmin(IllustratedAdmin):
    search_fields = ("title", "slug", "client_name")
    list_filter = ("category", "is_featured", "is_published")
    list_display = (
        "title",
        "category",
        "is_featured",
        "is_published",
        "sort_order",
        "updated_at",
    )
    inlines = [GalleryInline]


class QuestionInline(admin.StackedInline):
    model = Question
    extra = 0


@admin.register(Topic)
class TopicAdmin(PublicationAdmin):
    search_fields = ("title", "eyebrow", "items__question")
    inlines = [QuestionInline]


@admin.register(Testimonial)
class TestimonialAdmin(IllustratedAdmin):
    search_fields = ("author", "quote")


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return super().has_add_permission(request) and not Company.objects.exists()


admin.site.register(Service)


@admin.register(PageMetadata)
class PageMetadataAdmin(admin.ModelAdmin):
    list_display = ("path", "title", "updated_at")
    search_fields = ("title", "description")


@admin.register(Landing)
class LandingAdmin(PublicationAdmin):
    list_filter = ("section", "is_published")
    search_fields = ("title", "slug", "challenge")
    filter_horizontal = ("related", "reading")


@admin.register(Copy)
class CopyAdmin(admin.ModelAdmin):
    list_display = ("key", "text")
    search_fields = ("key", "text")
