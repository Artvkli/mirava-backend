from django.db import models


class Inquiry(models.Model):
    kind = models.CharField(
        max_length=16, choices=[(s, s) for s in ("contact", "consultation", "question")]
    )
    name = models.CharField(max_length=120)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    interest = models.SlugField(blank=True)
    origin = models.CharField(max_length=210, blank=True)
    subject = models.CharField(max_length=30, blank=True)
    company = models.CharField(max_length=160, blank=True)
    message = models.TextField(blank=True)
    fingerprint = models.CharField(max_length=64, unique=True)
    handled = models.BooleanField(default=False)
    notified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self):
        return f"{self.kind} #{self.pk}"
