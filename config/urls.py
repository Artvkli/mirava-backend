from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.db import DatabaseError
from django.http import JsonResponse
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.routers import SimpleRouter

from content import views
from content.models import Company
from inquiries import views as forms
from inquiries.models import Inquiry

router = SimpleRouter(trailing_slash=False)
router.register("landings", views.Landings)
router.register("articles", views.Articles)
router.register("products", views.Products)
router.register("projects", views.Projects)


def health(request):
    try:
        Inquiry.objects.exists()
        Company.objects.exists()
    except DatabaseError:
        return JsonResponse({"ready": False}, status=503)
    return JsonResponse({"ready": True})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("health", health),
    path("schema", SpectacularAPIView.as_view(), name="schema"),
    path("docs", SpectacularSwaggerView.as_view(url_name="schema")),
    path("api/v1/", include(router.urls)),
    path("api/v1/site", views.Site.as_view()),
    path("api/v1/contact", forms.Contact.as_view()),
    path("api/v1/question", forms.Question.as_view()),
    path("api/v1/consultation", forms.Consultation.as_view()),
    path("api/v1/assistant", forms.Assistant.as_view()),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
