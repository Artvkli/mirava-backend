import json
import logging
import re

from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone
from django.utils.crypto import salted_hmac

from content.models import Landing, Project, Question, Service

from .models import Inquiry

logger = logging.getLogger(__name__)


def notify(inquiry):
    if not settings.NOTIFY_TO or inquiry.notified:
        return
    try:
        sent = send_mail(
            f"Mirava {inquiry.kind} #{inquiry.pk}",
            "A request is waiting in Django admin. Sign in to review it.",
            settings.DEFAULT_FROM_EMAIL,
            [settings.NOTIFY_TO],
        )
    except Exception:
        logger.error("Notification failed for inquiry %s", inquiry.pk)
        return
    if sent:
        inquiry.notified = True
        inquiry.save(update_fields=["notified", "updated_at"])
    else:
        logger.warning("Notification not accepted for inquiry %s", inquiry.pk)


def receive(kind, data):
    # Atomic unique key for identical normalized submissions during a ten-minute window.
    window = int(timezone.now().timestamp()) // 600
    payload = json.dumps([kind, data, window], sort_keys=True)
    key = salted_hmac("inquiry", payload, algorithm="sha256").hexdigest()
    inquiry, created = Inquiry.objects.get_or_create(
        fingerprint=key, defaults={"kind": kind, **data}
    )
    if created:
        notify(inquiry)
    return created


def words(text):
    return set(re.findall(r"\w{3,}", text.replace("ي", "ی").replace("ك", "ک").lower())) - {
        "است",
        "چیست",
        "میراوا",
        "برای",
        "دارم",
        "کنم",
        "شما",
        "چطور",
        "چگونه",
        "خواهم",
    }


def answer(text):
    tokens = words(text)
    if tokens & {"مشاوره", "ایده", "تماس"}:
        return "برای شروع، موضوع و نیازتان را در فرم تماس با ما بنویسید تا تیم میراوا با شما تماس بگیرد."
    if tokens & {"پروژه", "کارها"}:
        titles = Project.objects.filter(is_published=True).values_list("title", flat=True)[:4]
        if titles:
            return "در بخش پروژه‌ها ببینید: " + "، ".join(titles)
    if "خدمات" in tokens:
        services = (
            Landing.objects.filter(is_published=True, section="services")
            if Landing.objects.exists()
            else Service.objects.order_by("slot")
        )
        titles = services.values_list("title", flat=True)
        if titles:
            return "خدمات میراوا: " + "، ".join(titles)
    entries = Question.objects.filter(topic__is_published=True, is_published=True).values_list(
        "question", "answer"
    )
    score, reply = max(
        ((len(tokens & words(q)), a) for q, a in entries),
        key=lambda pair: pair[0],
        default=(0, ""),
    )
    return (
        reply
        if score
        else "پاسخ دقیقی در سوالات متداول پیدا نشد. لطفاً از فرم تماس با ما استفاده کنید."
    )
