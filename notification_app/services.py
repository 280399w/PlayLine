from django.utils import timezone

from .models import NotificationJob


def enqueue(*, user_ids, notice_type, event, text):
    """業務更新と同じトランザクション内で送信ジョブを登録する（M-22）。"""
    now = timezone.now()
    for user_id in set(user_ids):
        NotificationJob.objects.get_or_create(
            event_key=f"{event}:{user_id}",
            defaults={"user_id": user_id, "notice_type": notice_type, "payload": {"text": text},
                      "next_attempt_at": now, "created_at": now})
