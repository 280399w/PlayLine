from datetime import timedelta

from django.core.mail import send_mail
from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from notification_app.models import Notification, NotificationJob


class Command(BaseCommand):
    help = "送信待ちの通知を送る（M-23）。3回失敗したら打ち切る。"

    def handle(self, *args, **options):
        now = timezone.now()
        with transaction.atomic():
            jobs = list(NotificationJob.objects.select_for_update().filter(
                Q(status="pending", next_attempt_at__lte=now)
                | Q(status="processing", locked_until__lt=now),
                notice_type__in=["result", "stream"]).select_related("user")[:50])
            for job in jobs:
                job.status, job.locked_until = "processing", now + timedelta(minutes=30)
                job.save()
        for job in jobs:
            text = job.payload["text"]
            try:
                send_mail("Play Line からのお知らせ", text, None, [job.user.email])
                job.status = "sent"
            except Exception as exc:
                self.stderr.write(f"job {job.pk}: {type(exc).__name__}")
                job.status = "failed" if job.attempt_count >= 2 else "pending"
                job.next_attempt_at = timezone.now() + timedelta(minutes=5)
            job.attempt_count += 1
            job.locked_until = None
            with transaction.atomic():
                job.save()
                if job.status != "pending":
                    Notification.objects.create(
                        user=job.user, notice_type=job.notice_type, content=text,
                        status=job.status, job=job,
                        sent_at=timezone.now() if job.status == "sent" else None)
