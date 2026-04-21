"""
Celery Scheduled Tasks — chạy tự động theo lịch định nghĩa trong settings.py

Danh sách job:
  1. send_due_date_reminders   — 8h sáng mỗi ngày
  2. send_weekly_summary       — 9h sáng thứ Hai
  3. cleanup_expired_tokens    — 2h sáng mỗi ngày
  4. auto_archive_old_tasks    — 3h sáng mỗi ngày
  5. check_overdue_tasks       — mỗi 6 tiếng
"""

from curses import echo
import logging
from datetime import timedelta
from celery import shared_task
from django.utils import timezone
from django.core.mail import send_mail
from django.conf import settings
from django.db.models import Count, Q

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
# 1. Gửi nhắc nhở task sắp đến hạn
# ─────────────────────────────────────────────────────────────────────────────
@shared_task(name="apps.tasks.tasks.send_due_date_reminders", bind=True, max_retries=3)
def send_due_date_reminders(self):
    """
    Tìm tất cả task sắp đến hạn trong 24h tới và gửi email nhắc nhở
    cho người được giao.
    """
    from .models import Task

    tomorrow = timezone.now().date() + timedelta(days=1)
    tasks = (
        Task.objects
        .filter(
            due_date=tomorrow,
            assignee__isnull=False,
            status__in=["todo", "in_progress", "in_review"],
            is_archived=False,
        )
        .select_related("assignee", "project", "project__workspace")
    )

    sent = 0
    for task in tasks:
        try:
            send_mail(
                subject=f"⏰ Task sắp đến hạn: {task.title}",
                message=(
                    f"Xin chào {task.assignee.display_name},\n\n"
                    f"Task '{task.title}' trong project '{task.project.name}' "
                    f"sẽ đến hạn vào ngày mai ({tomorrow.strftime('%d/%m/%Y')}).\n\n"
                    f"Trạng thái hiện tại: {task.get_status_display()}\n"
                    f"Độ ưu tiên: {task.get_priority_display()}\n\n"
                    f"Hãy hoàn thành đúng hạn nhé!\n\nTask Manager"
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[task.assignee.email],
                fail_silently=False,
            )
            sent += 1
        except Exception as exc:
            logger.error(f"Gửi nhắc nhở thất bại cho task {task.id}: {exc}")

    logger.info(f"[send_due_date_reminders] Đã gửi {sent}/{tasks.count()} email nhắc nhở")
    return {"sent": sent, "total": tasks.count()}


# ─────────────────────────────────────────────────────────────────────────────
# 2. Tóm tắt hoạt động workspace — gửi thứ Hai hàng tuần
# ─────────────────────────────────────────────────────────────────────────────
@shared_task(name="apps.tasks.tasks.send_weekly_summary", bind=True, max_retries=3)
def send_weekly_summary(self):
    """
    Tổng hợp hoạt động 7 ngày qua của từng workspace và gửi cho owner.
    """
    from apps.workspaces.models import Workspace
    from .models import Task

    week_ago = timezone.now() - timedelta(days=7)
    workspaces = Workspace.objects.prefetch_related("owner")

    sent = 0
    for ws in workspaces:
        stats = Task.objects.filter(project__workspace=ws).aggregate(
            completed=Count("id", filter=Q(status="done", updated_at__gte=week_ago)),
            created=Count("id", filter=Q(created_at__gte=week_ago)),
            overdue=Count("id", filter=Q(
                due_date__lt=timezone.now().date(),
                status__in=["todo", "in_progress", "in_review"]
            )),
        )

        try:
            send_mail(
                subject=f"📊 Tóm tắt tuần — {ws.name}",
                message=(
                    f"Xin chào {ws.owner.display_name},\n\n"
                    f"Đây là tóm tắt hoạt động tuần qua của workspace '{ws.name}':\n\n"
                    f"  ✅ Task hoàn thành : {stats['completed']}\n"
                    f"  🆕 Task mới tạo   : {stats['created']}\n"
                    f"  ❗ Task quá hạn    : {stats['overdue']}\n\n"
                    f"Chúc bạn một tuần làm việc hiệu quả!\n\nTask Manager"
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[ws.owner.email],
                fail_silently=True,
            )
            sent += 1
        except Exception as exc:
            logger.error(f"Gửi weekly summary thất bại cho workspace {ws.id}: {exc}")

    logger.info(f"[send_weekly_summary] Gửi {sent} workspace summaries")
    return {"sent": sent}


# ─────────────────────────────────────────────────────────────────────────────
# 3. Dọn dẹp JWT token hết hạn
# ─────────────────────────────────────────────────────────────────────────────
@shared_task(name="apps.tasks.tasks.cleanup_expired_tokens")
def cleanup_expired_tokens():
    """
    Xoá các OutstandingToken và BlacklistedToken đã hết hạn
    để giữ database gọn nhẹ.
    """
    from rest_framework_simplejwt.token_blacklist.models import (
        OutstandingToken, BlacklistedToken
    )

    now = timezone.now()

    # Xoá blacklisted token có outstanding token đã hết hạn
    blacklisted_deleted, _ = BlacklistedToken.objects.filter(
        token__expires_at__lt=now
    ).delete()

    # Xoá outstanding token đã hết hạn và không bị blacklist
    outstanding_deleted, _ = OutstandingToken.objects.filter(
        expires_at__lt=now,
        blacklistedtoken__isnull=True
    ).delete()

    logger.info(
        f"[cleanup_expired_tokens] Xoá {outstanding_deleted} outstanding + "
        f"{blacklisted_deleted} blacklisted tokens"
    )
    return {"outstanding_deleted": outstanding_deleted, "blacklisted_deleted": blacklisted_deleted}


# ─────────────────────────────────────────────────────────────────────────────
# 4. Tự động archive task đã done > 30 ngày
# ─────────────────────────────────────────────────────────────────────────────
@shared_task(name="apps.tasks.tasks.auto_archive_old_tasks")
def auto_archive_old_tasks(days: int = 30):
    """
    Archive các task đã 'done' quá 30 ngày (hoặc số ngày tuỳ chỉnh).
    """
    from .models import Task

    cutoff = timezone.now() - timedelta(days=days)
    updated = Task.objects.filter(
        status="done",
        updated_at__lt=cutoff,
        is_archived=False,
    ).update(is_archived=True)

    logger.info(f"[auto_archive_old_tasks] Đã archive {updated} task cũ")
    return {"archived": updated}


# ─────────────────────────────────────────────────────────────────────────────
# 5. Kiểm tra task quá hạn và gửi cảnh báo cho assignee
# ─────────────────────────────────────────────────────────────────────────────
@shared_task(name="apps.tasks.tasks.check_overdue_tasks")
def check_overdue_tasks():
    """
    Tìm task quá hạn (due_date < hôm nay, chưa done/cancelled)
    và gửi cảnh báo cho người được giao task.
    Chỉ gửi 1 lần/ngày để tránh spam.
    """
    from .models import Task
    from apps.notifications.models import Notification

    today = timezone.now().date()
    overdue_tasks = Task.objects.filter(
        due_date__lt=today,
        status__in=["todo", "in_progress", "in_review"],
        assignee__isnull=False,
        is_archived=False,
    ).select_related("assignee", "project")

    created = 0
    for task in overdue_tasks:
        # Tránh tạo duplicate notification trong cùng 1 ngày
        already_notified = Notification.objects.filter(
            recipient=task.assignee,
            task=task,
            notification_type="overdue",
            created_at__date=today,
        ).exists()

        if not already_notified:
            Notification.objects.create(
                recipient=task.assignee,
                task=task,
                notification_type="overdue",
                message=f"Task '{task.title}' đã quá hạn {(today - task.due_date).days} ngày!",
            )
            created += 1

    logger.info(f"[check_overdue_tasks] Tạo {created} overdue notifications")
    return {"notifications_created": created}


# ─────────────────────────────────────────────────────────────────────────────
# 6. Task chạy thủ công — gửi email tức thì khi có assignee mới
# ─────────────────────────────────────────────────────────────────────────────
@shared_task(name="apps.tasks.tasks.notify_task_assigned", bind=True, max_retries=3)
def notify_task_assigned(self, task_id: str, assigned_by_id: str):
    """
    Gửi email ngay khi task được giao cho ai đó.
    Được trigger từ signal hoặc view, KHÔNG phải scheduled.
    """
    from .models import Task
    from django.contrib.auth import get_user_model

    User = get_user_model()
    try:
        task = Task.objects.select_related("assignee", "project").get(pk=task_id)
        assigned_by = User.objects.get(pk=assigned_by_id)

        if task.assignee:
            send_mail(
                subject=f"📌 Bạn được giao task: {task.title}",
                message=(
                    f"Xin chào {task.assignee.display_name},\n\n"
                    f"{assigned_by.display_name} vừa giao cho bạn task:\n\n"
                    f"  📌 {task.title}\n"
                    f"  📁 Project: {task.project.name}\n"
                    f"  🎯 Ưu tiên: {task.get_priority_display()}\n"
                    + (f"  📅 Hạn: {task.due_date.strftime('%d/%m/%Y')}\n" if task.due_date else "")
                    + f"\nChúc bạn hoàn thành tốt!\n\nTask Manager"
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[task.assignee.email],
                fail_silently=False,
            )
    except Exception as exc:
        logger.error(f"notify_task_assigned failed for task {task_id}: {exc}")
        raise self.retry(exc=exc, countdown=60)
