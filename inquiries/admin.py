from django.contrib import admin

from .models import Inquiry
from .services import notify


@admin.register(Inquiry)
class InquiryAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "kind",
        "subject",
        "interest",
        "origin",
        "created_at",
        "handled",
        "notified",
    )
    search_fields = ("name", "phone", "email", "company", "message")
    list_filter = ("kind", "handled", "notified", "created_at")
    exclude = ("fingerprint",)
    readonly_fields = tuple(
        f.name for f in Inquiry._meta.fields if f.name not in ("handled", "fingerprint")
    )
    actions = ["retry"]

    def has_add_permission(self, request):
        return False

    @admin.action(permissions=["change"], description="Retry outstanding staff notifications")
    def retry(self, request, queryset):
        for inquiry in queryset.filter(notified=False):
            notify(inquiry)
